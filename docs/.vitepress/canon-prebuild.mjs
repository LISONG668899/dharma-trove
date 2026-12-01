// ============================================================
// Cloudflare Pages 构建的第一步（2026-12-01）：
// 古籍数据（docs/public/canon，一万多个文件）已由 GitHub Actions 上传到 R2，
// 网页读经时由 functions/canon 从 R2 读取。以前每次构建都要把这些文件
// 复制进 dist，再由 canon_finalize 删掉，白白耗时。
// 这里在 vitepress 构建之前，先把构建环境里的这份副本删掉，只影响本次构建，
// 不影响仓库里的文件。
// 只在 Cloudflare Pages 上、且古籍数据清单已存在时才删；本地构建不动。
// ============================================================
import { existsSync, readFileSync } from 'node:fs'
import { rm } from 'node:fs/promises'

const manifest = 'docs/public/canon-version.json'
const onPages = process.env.CF_PAGES === '1'

if (!onPages) {
  console.log('本地构建：保留 docs/public/canon。')
  process.exit(0)
}
if (!existsSync(manifest)) {
  console.log('还没有古籍数据清单，保留 docs/public/canon，由 canon_finalize 判断是否可以部署。')
  process.exit(0)
}
const { version } = JSON.parse(readFileSync(manifest, 'utf8'))
if (!/^[a-f0-9]{64}$/.test(version || '')) {
  console.log('古籍数据清单格式不对，保留 docs/public/canon，由 canon_finalize 报错。')
  process.exit(0)
}
await rm('docs/public/canon', { recursive: true, force: true })
console.log(`古籍数据由 R2 提供（版本 ${version.slice(0, 12)}…），构建时不再复制 docs/public/canon。`)
