/**
 * Lightweight, sanitised Markdown renderer for in-app release notes (GitHub release body).
 * Supports: headings (#..####), paragraphs, bold, inline code, fenced code, links (http/https only),
 * autolinks, unordered/ordered lists, blockquotes, hr and tables.
 * All raw HTML is escaped first; only whitelisted tags generated here are emitted.
 */
function escapeHtml(s: string): string {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function escapeAttr(s: string): string {
  return escapeHtml(s)
}

function safeUrl(raw: string): string | null {
  try {
    const u = new URL(String(raw || '').replace(/&amp;/g, '&'))
    if (u.protocol === 'http:' || u.protocol === 'https:') return u.toString()
  } catch (_err) {
    /* invalid url */
  }
  return null
}

function inline(raw: string): string {
  const tokens: string[] = []
  const stash = (html: string): string => {
    tokens.push(html)
    return `\u0000${tokens.length - 1}\u0000`
  }
  let s = escapeHtml(raw)
  s = s.replace(/`([^`\n]+)`/g, (_m, code: string) => stash(`<code>${code}</code>`))
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, text: string, url: string) => {
    const safe = safeUrl(url)
    if (!safe) return text
    return stash(`<a href="${escapeAttr(safe)}" target="_blank" rel="noopener noreferrer">${text}</a>`)
  })
  s = s.replace(/&lt;(https?:\/\/[^\s&]+)&gt;/g, (m, url: string) => {
    const safe = safeUrl(url)
    if (!safe) return m
    return stash(`<a href="${escapeAttr(safe)}" target="_blank" rel="noopener noreferrer">${url}</a>`)
  })
  s = s.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>')
  s = s.replace(/~~([^~\n]+)~~/g, '<del>$1</del>')
  s = s.replace(/\u0000(\d+)\u0000/g, (_m, idx: string) => tokens[Number(idx)] || '')
  return s
}

function splitRow(line: string): string[] {
  let s = line.trim()
  if (s.startsWith('|')) s = s.slice(1)
  if (s.endsWith('|')) s = s.slice(0, -1)
  return s.split('|').map((c) => c.trim())
}

function isTableSeparator(line: string): boolean {
  const cells = splitRow(line)
  return cells.length > 0 && cells.every((c) => /^:?-{2,}:?$/.test(c))
}

/** Render markdown to sanitised HTML (empty string for empty input). */
export function renderMarkdown(md: string): string {
  const src = String(md == null ? '' : md).replace(/\r\n?/g, '\n').replace(/\u0000/g, '').trim()
  if (!src) return ''
  const lines = src.split('\n')
  const out: string[] = []
  let i = 0

  const startsBlock = (line: string): boolean =>
    /^\s*```/.test(line) ||
    /^#{1,6}\s+/.test(line) ||
    /^\s*>\s?/.test(line) ||
    /^\s*[-*+]\s+/.test(line) ||
    /^\s*\d+[.)]\s+/.test(line) ||
    /^\s*([-*_])(?:\s*\1){2,}\s*$/.test(line) ||
    /^\s*\|/.test(line)

  while (i < lines.length) {
    const line = lines[i]
    if (!line.trim()) {
      i++
      continue
    }
    const fence = line.match(/^\s*```(\w*)\s*$/)
    if (fence) {
      const lang = fence[1] || ''
      const buf: string[] = []
      i++
      while (i < lines.length && !/^\s*```\s*$/.test(lines[i])) {
        buf.push(lines[i])
        i++
      }
      i++
      out.push(`<pre><code${lang ? ` class="lang-${escapeAttr(lang)}"` : ''}>${escapeHtml(buf.join('\n'))}</code></pre>`)
      continue
    }
    const h = line.match(/^(#{1,6})\s+(.*)$/)
    if (h) {
      const level = Math.min(4, Math.max(2, h[1].length + 1))
      out.push(`<h${level}>${inline(h[2].trim())}</h${level}>`)
      i++
      continue
    }
    if (/^\s*([-*_])(?:\s*\1){2,}\s*$/.test(line)) {
      out.push('<hr>')
      i++
      continue
    }
    if (/^\s*\|/.test(line) && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
      const header = splitRow(line)
      i += 2
      const rows: string[][] = []
      while (i < lines.length && /^\s*\|/.test(lines[i])) {
        rows.push(splitRow(lines[i]))
        i++
      }
      const th = header.map((c) => `<th>${inline(c)}</th>`).join('')
      const trs = rows.map((r) => `<tr>${header.map((_h, idx) => `<td>${inline(r[idx] || '')}</td>`).join('')}</tr>`).join('')
      out.push(`<div class="md-table-wrap"><table><thead><tr>${th}</tr></thead><tbody>${trs}</tbody></table></div>`)
      continue
    }
    if (/^\s*>\s?/.test(line)) {
      const buf: string[] = []
      while (i < lines.length && /^\s*>\s?/.test(lines[i])) {
        buf.push(lines[i].replace(/^\s*>\s?/, ''))
        i++
      }
      out.push(`<blockquote>${renderMarkdown(buf.join('\n'))}</blockquote>`)
      continue
    }
    if (/^\s*[-*+]\s+/.test(line)) {
      const items: string[] = []
      while (i < lines.length && (/^\s*[-*+]\s+/.test(lines[i]) || (/^\s{2,}\S/.test(lines[i]) && items.length))) {
        if (/^\s*[-*+]\s+/.test(lines[i])) items.push(lines[i].replace(/^\s*[-*+]\s+/, ''))
        else items[items.length - 1] += ' ' + lines[i].trim()
        i++
      }
      out.push(`<ul>${items.map((it) => `<li>${inline(it)}</li>`).join('')}</ul>`)
      continue
    }
    if (/^\s*\d+[.)]\s+/.test(line)) {
      const items: string[] = []
      while (i < lines.length && (/^\s*\d+[.)]\s+/.test(lines[i]) || (/^\s{2,}\S/.test(lines[i]) && items.length))) {
        if (/^\s*\d+[.)]\s+/.test(lines[i])) items.push(lines[i].replace(/^\s*\d+[.)]\s+/, ''))
        else items[items.length - 1] += ' ' + lines[i].trim()
        i++
      }
      out.push(`<ol>${items.map((it) => `<li>${inline(it)}</li>`).join('')}</ol>`)
      continue
    }
    const buf: string[] = [line.trim()]
    i++
    while (i < lines.length && lines[i].trim() && !startsBlock(lines[i])) {
      buf.push(lines[i].trim())
      i++
    }
    out.push(`<p>${inline(buf.join(' '))}</p>`)
  }
  return out.join('\n')
}
