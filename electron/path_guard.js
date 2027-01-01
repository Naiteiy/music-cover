'use strict'
/**
 * Path containment helpers for native file operations (reveal / staging).
 *
 * Why this exists:
 *  - The Python backend returns real paths (`Path.resolve()`), so when the
 *    workspace (or engines) directory is a symlink (e.g. the app-support
 *    `workspace` linked to a dev checkout), a file path returned by the backend
 *    resolves to the symlink *target*, which is lexically outside the symlink
 *    path held by Electron (`DATA_DIR` / `ENGINES_DIR`).
 *  - `isInsideDir` therefore accepts a path that is inside the root either
 *    lexically or after resolving symlinks on both sides. Anything else
 *    (including non-existent paths, unless lexically inside) is rejected.
 */
const fs = require('node:fs')
const path = require('node:path')

/** True when `target` is equal to or below `root` (lexically or via realpath). */
function isInsideDir(target, root) {
  if (typeof target !== 'string' || typeof root !== 'string' || !target || !root) return false
  const t = path.resolve(target)
  const r = path.resolve(root)
  const rel = path.relative(r, t)
  if (rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel))) return true
  try {
    const realT = fs.realpathSync(t)
    const realR = fs.realpathSync(r)
    const relReal = path.relative(realR, realT)
    return relReal === '' || (!relReal.startsWith('..') && !path.isAbsolute(relReal))
  } catch (_err) {
    return false
  }
}

/**
 * Candidate absolute paths for a reveal request.
 * `raw` may be:
 *  - an absolute path (backend realpath or frontend-joined workspace path);
 *  - a workspace-relative path (e.g. "exports/mix_x.wav");
 *  - a project-relative path (e.g. "exports/mix_x.wav" for a project export).
 * Only existing candidates are returned; caller still validates containment.
 */
function revealCandidates(raw, dataDir) {
  const expanded = String(raw == null ? '' : raw).trim()
  if (!expanded) return []
  const out = []
  const push = (p) => {
    if (p && !out.includes(p)) out.push(p)
  }
  if (path.isAbsolute(expanded)) {
    push(path.resolve(expanded))
    return out.filter((p) => fs.existsSync(p))
  }
  push(path.resolve(dataDir, expanded))
  try {
    const projectsDir = path.join(dataDir, 'projects')
    for (const name of fs.readdirSync(projectsDir)) {
      push(path.resolve(projectsDir, name, expanded))
    }
  } catch (_err) {
    /* projects dir missing → only workspace-relative candidate */
  }
  return out.filter((p) => fs.existsSync(p))
}

module.exports = { isInsideDir, revealCandidates }
