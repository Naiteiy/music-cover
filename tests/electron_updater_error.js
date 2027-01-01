// QA: startup check network error -> silent; manual check -> visible error (no modal).
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const waitFor = async (fn, ms = 30000, step = 150) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (_e) {} await sleep(step); }
    return null;
  };
  const out = { checks: {}, texts: {} };
  await sleep(4500);
  out.checks.noModalOnStartupError = !document.querySelector('[data-testid="update-modal"]');
  location.hash = '#/settings';
  const card = await waitFor(() => document.querySelector('[data-testid="settings-update"]'), 30000);
  out.checks.settingsCardVisible = !!card;
  if (!card) { out.texts.body = (document.body.innerText || '').slice(0, 260); return out; }
  const btn = document.querySelector('[data-testid="settings-check-update"]');
  btn.click();
  await waitFor(() => [...document.querySelectorAll('.toast')].some((t) => (t.innerText || '').includes('检查更新失败')), 15000);
  out.texts.cardAfter = (card.innerText || '').slice(0, 320);
  out.texts.toast = [...document.querySelectorAll('.toast')].map((t) => (t.innerText || '').trim()).join(' | ');
  out.checks.toastError = out.texts.toast.includes('检查更新失败');
  out.checks.statusError = /检查更新失败|失败|500/.test(card.innerText || '');
  out.checks.noModalOnError = !document.querySelector('[data-testid="update-modal"]');
  return out;
})()
