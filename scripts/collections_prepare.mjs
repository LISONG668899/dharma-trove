import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const script = fileURLToPath(new URL('./collections_build.py', import.meta.url))
for (const [command, args] of [['python3', []], ['python', []], ['py', ['-3']]]) {
  const check = spawnSync(command, [...args, '--version'], { encoding: 'utf8' })
  if (check.error || check.status !== 0 || !check.stdout.includes('Python 3')) continue
  const run = spawnSync(command, [...args, script, ...process.argv.slice(2)], { stdio: 'inherit' })
  if (run.error) throw run.error
  process.exit(run.status ?? 1)
}
throw new Error('Python 3 is required to prepare the four Tibetan collections.')
