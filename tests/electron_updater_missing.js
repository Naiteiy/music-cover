// QA: update found but no asset for this platform -> modal offers release page instead of one-click upgrade.
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const waitFor = async (fn, ms = 30000, step = 150) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (_e) {} await sleep(step); }
    return null;
  };
  const out = { checks: {}, texts: {} };
  const modal = await waitFor(() => document.querySelector('[data-testid="update-modal"]'), 30000);
  out.checks.modalShown = !!modal;
  if (!modal) return out;
  const primary = document.querySelector('[data-testid="update-primary"]');
  out.texts.primary = (primary ? primary.textContent : '').trim();
  out.texts.modal = (modal.innerText || '').slice(0, 260);
  out.checks.primaryOpensRelease = out.texts.primary.includes('打开发布页');
  out.checks.noUpgradeLabel = !out.texts.primary.includes('立即升级');
  out.checks.hasRecheck = [...modal.querySelectorAll('button')].some((b) => (b.textContent || '').includes('重新检查'));
  out.checks.forceNote = (modal.innerText || '').includes('强制升级');
  return out;
})()
