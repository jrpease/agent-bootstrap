import { readFileSync } from 'node:fs'
import { parse } from './parse.mjs'
import { resolveRequest, formatRequest } from './resolve.mjs'
import { resolveAccount, writePin, PIN_FILE } from './account.mjs'
import { models } from './router.mjs'

const pkg = JSON.parse(readFileSync(new URL('../package.json', import.meta.url)))

export async function main(argv) {
  const parsed = parse(argv)
  if (parsed.version) {
    console.log(pkg.version)
    return
  }

  // `account` is handled before resolveRequest, which only accepts image/video.
  // It must never need a key, so it works before the vault is set up.
  if (parsed.command === 'account') {
    if (parsed.prompt) {
      console.log(`pinned ${writePin(process.cwd(), parsed.prompt)}`)
      return
    }
    const { account, source } = resolveAccount()
    console.log(account ? `${account}  (from ${source})` : `no account resolved — pin one with: studio-gen account <name>  (writes ./${PIN_FILE})`)
    return
  }

  // `models` reads no key and no account: it only describes the routes.
  if (parsed.command === 'models') {
    const m = models()
    console.log(parsed.json ? JSON.stringify(m, null, 2) : formatModels(m))
    return
  }

  const req = resolveRequest(parsed)
  if (parsed.dryRun) {
    console.log(formatRequest(req))
    return
  }
  const { runImage } = await import('./image.mjs')
  const { runVideo } = await import('./video.mjs')
  const out = req.command === 'image' ? await runImage(req) : await runVideo(req)
  console.log(out)
}

function formatModels(m) {
  const rows = m.routes.map((r) => [
    r.name, r.kind, r.provider,
    r.seconds ? secs(r.seconds) : '',
    r.ratios ? r.ratios.join(' ') : '',
    r.frames ? 'yes' : '',
    r.bestFor.join(', '),
  ])
  const head = ['model', 'kind', 'provider', 'seconds', 'ratios', '--from/--to', 'best for']
  const w = head.map((h, i) => Math.max(h.length, ...rows.map((r) => r[i].length)))
  const line = (r) => r.map((c, i) => c.padEnd(w[i])).join('  ').trimEnd()
  return [`champions as of ${m.date} (${m.source})`, '', line(head), ...rows.map(line)].join('\n')
}

// 3,4,…,15 reads as 3–15s; a gappy list like 4,6,8 stays a list.
function secs(xs) {
  const run = xs.every((x, i) => i === 0 || x === xs[i - 1] + 1)
  return run ? `${xs[0]}–${xs.at(-1)}s` : `${xs.join(',')}s`
}
