// ============================================================
// Cloudflare Pages 构建的最后一步（2026-12-01）：
// 古籍数据已由 GitHub Actions 上传到 R2，清单 docs/public/canon-version.json 已提交进仓库，
// 构建时随其他静态文件一起复制到 dist。这里只做两件事：
//   1. 确认 dist 里有这份清单（没有就说明数据还没同步，停止部署，免得读经页全部 404）；
//   2. 删除 dist/canon 里的部署副本——网页读经时由 functions/canon 从 R2 读取，
//      不删的话文件数会超过 Pages 两万个的上限。
// 不需要 R2 密钥，不联网，几秒钟完成。
// ============================================================
import { existsSync, readFileSync } from 'node:fs'
import { rm } from 'node:fs/promises'
import { join } from 'node:path'

const dist = 'docs/.vitepress/dist'
const manifest = join(dist, 'canon-version.json')
const onPages = process.env.CF_PAGES === '1'

if (!existsSync(manifest)) {
  if (onPages) {
    throw new Error('还没有古籍数据清单 docs/public/canon-version.json。请先等 GitHub 上的 “Canon data → R2” 工作流运行完成，它会自动提交这份清单并再次触发部署。')
  }
  console.log('本地构建：没有 canon-version.json，保留 dist/canon 静态文件。')
  process.exit(0)
}
const { version, files, collections } = JSON.parse(readFileSync(manifest, 'utf8'))
if (!/^[a-f0-9]{64}$/.test(version || '')) throw new Error('canon-version.json 格式不对')
await rm(join(dist, 'canon'), { recursive: true, force: true })
console.log(`古籍数据由 R2 提供：版本 ${version.slice(0, 12)}…，${files} 个文件，${collections.length} 部合集；已删除 dist/canon 部署副本。`)
