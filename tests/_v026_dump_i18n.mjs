// v0.2.6 QA helper: load the English locale modules exactly as the app does (Node >= 23.6 strips TS types)
// and print a JSON dump of each dictionary + compiled regex rules (source/flags/replacement).
// Usage: node tests/_v026_dump_i18n.mjs   > /tmp/i18n-dump.json
import { pathToFileURL } from 'node:url'
import path from 'node:path'

const root = path.resolve(import.meta.dirname, '..')
const files = ['common', 'projects', 'voice', 'mixer', 'tools', 'update', 'backend']
const out = { node: process.version, files: {} }
for (const f of files) {
  const url = pathToFileURL(path.join(root, 'web/src/lib/locales/en', `${f}.ts`)).href
  try {
    const m = await import(url)
    const en = m.en || {}
    const rules = (m.rules || []).map((r) => {
      const re = r[0]
      const rep = r[1]
      return { source: re.source, flags: re.flags, repl: String(rep) }
    })
    out.files[f] = { en, rules }
  } catch (e) {
    out.files[f] = { error: `${e && e.name}: ${e && e.message}`.slice(0, 400) }
  }
}
process.stdout.write(JSON.stringify(out))
