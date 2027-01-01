// Unit tests for web/src/lib/markdown.ts — run: node tests/unit_markdown.test.mjs
import assert from 'node:assert'
import fs from 'node:fs'
import { renderMarkdown } from '../web/src/lib/markdown.ts'

assert.equal(renderMarkdown(''), '')
assert.equal(renderMarkdown('   \n\n '), '')

const h = renderMarkdown('# Release v0.2.8\n\n## 修复\n\n### 细节')
assert.ok(h.includes('<h2>Release v0.2.8</h2>'), h)
assert.ok(h.includes('<h3>修复</h3>'), h)
assert.ok(h.includes('<h4>细节</h4>'), h)

const list = renderMarkdown('- 应用内更新\n- 修复 reveal\n  - 嵌套续行\n\n1. 第一步\n2. 第二步')
assert.ok(list.includes('<ul><li>应用内更新</li><li>修复 reveal</li><li>嵌套续行</li></ul>'), list)
assert.ok(list.includes('<ol><li>第一步</li><li>第二步</li></ol>'), list)

const inl = renderMarkdown('支持 **粗体**、`code`、[链接](https://example.com/a?b=1&c=2) 与 ~~删除~~。')
assert.ok(inl.includes('<strong>粗体</strong>'), inl)
assert.ok(inl.includes('<code>code</code>'), inl)
assert.ok(inl.includes('<a href="https://example.com/a?b=1&amp;c=2" target="_blank" rel="noopener noreferrer">链接</a>'), inl)
assert.ok(inl.includes('<del>删除</del>'), inl)

const xss = renderMarkdown('<script>alert(1)</script>\n\n<img src=x onerror=alert(2)>\n\n[bad](javascript:alert(1)) [ok](https://github.com/a)')
assert.ok(!xss.includes('<script>'), xss)
assert.ok(!xss.includes('<img'), xss)
assert.ok(xss.includes('&lt;script&gt;alert(1)&lt;/script&gt;'), xss)
assert.ok(!xss.includes('javascript:'), xss)
assert.ok(xss.includes('<a href="https://github.com/a"'), xss)

const table = renderMarkdown('| 附件 | 大小 |\n|---|---|\n| `a.zip` | 10 |\n| b.zip | 20 |')
assert.ok(table.includes('<table><thead><tr><th>附件</th><th>大小</th></tr></thead>'), table)
assert.ok(table.includes('<td><code>a.zip</code></td>'), table)
assert.ok(table.includes('<td>20</td>'), table)

const code = renderMarkdown('```bash\nnpm run build && echo "<ok>"\n```')
assert.ok(code.includes('<pre><code class="lang-bash">'), code)
assert.ok(code.includes('&lt;ok&gt;'), code)

const quote = renderMarkdown('> 注意\n> 升级前保存工作')
assert.ok(quote.includes('<blockquote><p>注意 升级前保存工作</p></blockquote>'), quote)

const notes = fs.readFileSync('docs/RELEASE_NOTES_v0.2.7.md', 'utf8')
const html = renderMarkdown(notes)
assert.ok(html.includes('<h2>'), 'release notes h2')
assert.ok(html.includes('<table>'), 'release notes table')
assert.ok(html.includes('28bfc763833781f4c62c6fd516e4ce2b3cce294895172f8d9f6bf9882a3b0d59'), 'release notes sha')
assert.ok(!/<script/i.test(html), 'no script in rendered notes')

console.log('ALL PASS unit_markdown')
