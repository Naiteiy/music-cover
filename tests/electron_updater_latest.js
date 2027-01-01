// QA: startup check when already latest -> silent (no modal); Settings manual check -> "already latest" toast/status.
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const waitFor = async (fn, ms = 30000, step = 150) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (_e) {} await sleep(step); }
    return null;
  };
  const out = { checks: {}, texts: {} };
  await sleep(4500);
  out.checks.noModalOnStartup = !document.querySelector('[data-testid="update-modal"]');
  location.hash = '#/settings';
  const card = await waitFor(() => document.querySelector('[data-testid="settings-update"]'), 30000);
  out.checks.settingsCardVisible = !!card;
  if (!card) { out.texts.body = (document.body.innerText || '').slice(0, 260); return out; }
  out.texts.card = (card.innerText || '').slice(0, 260);
  out.checks.showsCurrentVersion = (card.innerText || '').includes('v0.2.8');
  const btn = document.querySelector('[data-testid="settings-check-update"]');
  out.checks.buttonEnabled = !!btn && !btn.disabled;
  out.texts.buttonBefore = (btn ? btn.textContent : '').trim();
  btn.click();
  // Startup check already set the card status to "latest"; wait for the MANUAL check toast + button re-enabled.
  await waitFor(() => [...document.querySelectorAll('.toast')].some((t) => (t.innerText || '').includes('已是最新版本')), 15000);
  await sleep(500);
  out.texts.cardAfter = (card.innerText || '').slice(0, 320);
  out.texts.toast = [...document.querySelectorAll('.toast')].map((t) => (t.innerText || '').trim()).join(' | ');
  out.checks.statusLatest = (card.innerText || '').includes('已是最新版本') && !(card.innerText || '').includes('正在检查更新');
  out.checks.toastLatest = out.texts.toast.includes('已是最新版本');
  out.checks.noModalAfterCheck = !document.querySelector('[data-testid="update-modal"]');
  out.checks.releaseNotesLink = !!card.querySelector('[data-testid="settings-release-notes"]');
  return out;
})()
