// QA (renderer) script for reveal + copy_text native methods under a SYMLINKED workspace.
// Run: MC_REVEAL_DRY=1 <electron> <app> --headless --allow-multiple-instances --no-python \
//        --user-data-dir /tmp/mc-qa-ud --data-dir /tmp/mc-qa-link \
//        --test-js tests/electron_reveal_copy.js --test-wait 2 --test-timeout 60
(async () => {
  const api = window.musicCover && window.musicCover.api
  const out = { hasReveal: !!(api && api.reveal), hasCopyText: !!(api && api.copy_text), checks: {}, copyText: '' }
  if (!api) return out
  const real = '/tmp/mc-qa-target/projects/p_test/exports/mix_x.wav'
  const viaLink = '/tmp/mc-qa-link/projects/p_test/exports/mix_x.wav'
  const missing = '/tmp/mc-qa-target/projects/p_test/exports/nope.wav'
  out.checks.revealRealpathInSymlinkedRoot = await api.reveal(real)          // the reported bug (was false)
  out.checks.revealSymlinkPath = await api.reveal(viaLink)                   // logical path through symlink
  out.checks.revealProjectRelative = await api.reveal('exports/mix_x.wav')  // relative to project dir
  out.checks.revealMissingFile = await api.reveal(missing)                   // false (message shown)
  out.checks.revealOutsideRoot = await api.reveal('/etc/hosts')              // false (security)
  out.copyText = 'mc-copy-' + Date.now()
  out.checks.copyTextOk = await api.copy_text(out.copyText)
  return out
})()
