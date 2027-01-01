// QA: full non-dry one-click upgrade (download -> SHA -> extract -> helper swap -> app exits).
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const waitFor = async (fn, ms = 30000, step = 150) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (_e) {} await sleep(step); }
    return null;
  };
  const modal = await waitFor(() => document.querySelector('[data-testid="update-modal"]'), 30000);
  if (!modal) return { error: 'modal not shown' };
  const primary = document.querySelector('[data-testid="update-primary"]');
  primary.click();
  await sleep(150000);
  return { error: 'app did not exit after upgrade' };
})()
