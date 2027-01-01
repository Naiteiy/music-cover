// QA screenshot helper: open Settings and leave the updater card in view.
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const waitFor = async (fn, ms = 30000, step = 150) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (_e) {} await sleep(step); }
    return null;
  };
  await sleep(3500);
  location.hash = '#/settings';
  const card = await waitFor(() => document.querySelector('[data-testid="settings-update"]'), 30000);
  if (card) card.scrollIntoView({ block: 'center' });
  await sleep(900);
  return { card: !!card, title: ((card || {}).innerText || '').slice(0, 120) };
})()
