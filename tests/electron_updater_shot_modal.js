// QA screenshot helper: wait for the forced update modal, leave it open for the host screenshot.
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const waitFor = async (fn, ms = 30000, step = 150) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (_e) {} await sleep(step); }
    return null;
  };
  const modal = await waitFor(() => document.querySelector('[data-testid="update-modal"]'), 30000);
  await sleep(600);
  return { modal: !!modal, title: ((document.querySelector('#upd-title') || {}).textContent || '').trim() };
})()
