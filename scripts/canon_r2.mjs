// ============================================================
// 把古籍数据（docs/public/canon 下的全部 JSON）同步到 R2，并写出版本清单 canon-version.json。
//
// 2026-12-01 起，这一步只在 GitHub Actions（.github/workflows/canon-data.yml）里运行，
// 不再放进 Cloudflare Pages 的构建：Pages 构建有时间上限，下载原典、生成数据、上传几万个文件
// 都放在里面，就会超时失败。
//
// 用法：
//   node scripts/canon_r2.mjs --root docs/public/canon --manifest docs/public/canon-version.json
// 需要环境变量：CANON_R2_ACCOUNT_ID、CANON_R2_BUCKET、CANON_R2_ACCESS_KEY_ID、CANON_R2_SECRET_ACCESS_KEY
//
// 版本号由全部文件内容算出：内容不变，版本号就不变，R2 里已有的文件不会重复上传。
// ============================================================
import { createHash } from 'node:crypto'
import { readFile, readdir, writeFile } from 'node:fs/promises'
import { join, relative } from 'node:path'
import { S3Client, ListObjectsV2Command, PutObjectCommand } from '@aws-sdk/client-s3'

const arg = (name, fallback) => {
  const i = process.argv.indexOf(name)
  return i > 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback
}
const root = arg('--root', 'docs/public/canon')
const manifestPath = arg('--manifest', 'docs/public/canon-version.json')

const variables = ['CANON_R2_ACCOUNT_ID', 'CANON_R2_BUCKET', 'CANON_R2_ACCESS_KEY_ID', 'CANON_R2_SECRET_ACCESS_KEY']
const missing = variables.filter(name => !(process.env[name] || '').trim())
if (missing.length) throw new Error('缺少 R2 变量（请在 GitHub 仓库 Settings → Secrets 里添加）：' + missing.join(', '))

const client = new S3Client({
  region: 'auto',
  endpoint: `https://${process.env.CANON_R2_ACCOUNT_ID.trim()}.r2.cloudflarestorage.com`,
  credentials: {
    accessKeyId: process.env.CANON_R2_ACCESS_KEY_ID.trim(),
    secretAccessKey: process.env.CANON_R2_SECRET_ACCESS_KEY.trim(),
  },
  requestChecksumCalculation: 'WHEN_REQUIRED',
  responseChecksumValidation: 'WHEN_REQUIRED',
  maxAttempts: 8,
})
const bucket = process.env.CANON_R2_BUCKET.trim()

async function walk(dir) {
  const entries = await readdir(dir, { withFileTypes: true })
  const files = await Promise.all(entries.map(async entry => {
    const path = join(dir, entry.name)
    if (entry.isDirectory()) return walk(path)
    if (!entry.isFile() || !entry.name.endsWith('.json')) throw new Error(`Unexpected canon asset: ${path}`)
    return [path]
  }))
  return files.flat()
}

const paths = (await walk(root)).sort()
if (paths.length === 0) throw new Error('Canon directory is empty')
const snapshot = createHash('sha256')
const files = []
for (const path of paths) {
  const name = relative(root, path).replaceAll('\\', '/')
  const body = await readFile(path)
  snapshot.update(name).update('\0').update(createHash('sha256').update(body).digest())
  files.push({ path, name, size: body.length })
}
const version = snapshot.digest('hex')
const prefix = `canon/${version}/`

async function listObjects() {
  const objects = new Map()
  let token
  do {
    const page = await client.send(new ListObjectsV2Command({ Bucket: bucket, Prefix: prefix, ContinuationToken: token }))
    for (const object of page.Contents ?? []) objects.set(object.Key, object.Size)
    token = page.IsTruncated ? page.NextContinuationToken : undefined
  } while (token)
  return objects
}

const present = await listObjects()
const pending = files.filter(file => present.get(prefix + file.name) !== file.size)
console.log(`Canon R2: ${files.length} files, ${pending.length} to upload, snapshot ${version}`)
let cursor = 0
let completed = 0
await Promise.all(Array.from({ length: Math.min(48, pending.length) }, async () => {
  while (cursor < pending.length) {
    const file = pending[cursor++]
    await client.send(new PutObjectCommand({
      Bucket: bucket,
      Key: prefix + file.name,
      Body: await readFile(file.path),
      ContentType: 'application/json; charset=utf-8',
    }))
    if (++completed % 2000 === 0) console.log(`Canon R2 uploaded ${completed}/${pending.length}`)
  }
}))

const verified = await listObjects()
const bad = files.filter(file => verified.get(prefix + file.name) !== file.size)
if (bad.length) throw new Error(`Canon R2 verification failed for ${bad.length} files, e.g. ${bad[0].name}`)
await writeFile(manifestPath, JSON.stringify({
  version,
  files: files.length,
  collections: [...new Set(files.map(file => file.name.split('/')[0]))].sort(),
}) + '\n')
console.log(`Canon R2 verified ${files.length} files; manifest written to ${manifestPath}`)
