// QA (real network): installed 0.2.8 app -> startup silent + Settings manual check says "already latest".
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const waitFor = async (fn, ms = 40000, step = 200) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (_e) {} await sleep(step); }
    return null;
  };
  const out = { checks: {}, texts: {} };
  await sleep(4500);
  out.checks.noModalOnStartup = !document.querySelector('[data-testid="update-modal"]');
  location.hash = '#/settings';
  const card = await waitFor(() => document.querySelector('[data-testid="settings-update"]'), 40000);
  out.checks.settingsCardVisible = !!card;
  if (!card) { out.texts.body = (document.body.innerText || '').slice(0, 260); return out; }
  out.checks.showsCurrentVersion = (card.innerText || '').includes('v0.2.8');
  out.texts.cardBefore = (card.innerText || '').slice(0, 220);
  const btn = document.querySelector('[data-testid="settings-check-update"]');
  out.checks.buttonEnabled = !!btn && !btn.disabled;
  btn.click();
  await waitFor(() => [...document.querySelectorAll('.toast')].some((t) => (t.innerText || '').includes('已是最新版本')), 25000);
  await sleep(500);
  out.texts.toast = [...document.querySelectorAll('.toast')].map((t) => (t.innerText || '').trim()).join(' | ');
  out.texts.cardAfter = (card.innerText || '').slice(0, 320);
  out.checks.toastLatest = out.texts.toast.includes('已是最新版本');
  out.checks.statusLatest = (card.innerText || '').includes('已是最新版本') && !(card.innerText || '').includes('正在检查更新');
  out.checks.noModalAfterCheck = !document.querySelector('[data-testid="update-modal"]');
  return out;
})()
