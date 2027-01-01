// QA: startup forced-update modal (mock feed), Escape must not close, click upgrade -> progress -> installing (dry).
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const waitFor = async (fn, ms = 30000, step = 150) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (_e) {} await sleep(step); }
    return null;
  };
  const out = { checks: {}, texts: {}, progressSamples: [] };
  const modal = await waitFor(() => document.querySelector('[data-testid="update-modal"]'), 30000);
  out.checks.modalShown = !!modal;
  if (!modal) { out.texts.body = (document.body.innerText || '').slice(0, 300); return out; }
  out.texts.title = (document.querySelector('#upd-title') || {}).textContent || '';
  out.texts.force = (document.querySelector('#upd-force-note') || {}).textContent || '';
  out.checks.titleHasVersion = out.texts.title.includes('v0.2.8');
  out.checks.titleHasCurrentToLatest = (modal.innerText || '').includes('v0.2.7') && (modal.innerText || '').includes('v0.2.8');
  out.checks.forceNote = out.texts.force.includes('强制升级');
  const notes = document.querySelector('[data-testid="update-notes"]');
  out.checks.notesRendered = !!notes;
  out.checks.notesHasHeading = !!(notes && notes.querySelector('h2, h3'));
  out.checks.notesHasTable = !!(notes && notes.querySelector('table'));
  out.checks.notesHasList = !!(notes && notes.querySelector('ul li'));
  out.checks.notesHasBold = !!(notes && notes.querySelector('strong'));
  out.texts.notes = (notes ? notes.innerText : '').slice(0, 120);
  const buttons = [...modal.querySelectorAll('button')];
  out.texts.buttons = buttons.map((b) => (b.textContent || '').trim());
  const primary = document.querySelector('[data-testid="update-primary"]');
  out.checks.hasPrimary = !!primary;
  out.checks.primaryUpgradeLabel = !!primary && (primary.textContent || '').includes('立即升级');
  out.checks.hasQuitButton = out.texts.buttons.some((t) => t.includes('退出应用'));
  out.checks.noCloseButton = !buttons.some((b) => {
    const label = (b.getAttribute('aria-label') || '') + ' ' + (b.textContent || '');
    return /^[×x✕]$/.test((b.textContent || '').trim()) || /关闭|close/i.test(label);
  });
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  await sleep(400);
  out.checks.escapeKeepsModal = !!document.querySelector('[data-testid="update-modal"]');
  primary.click();
  const t0 = Date.now();
  while (Date.now() - t0 < 90000) {
    const m = document.querySelector('[data-testid="update-modal"]');
    if (!m) break;
    const txt = m.innerText || '';
    const pct = (txt.match(/(\d+)\s*%/) || [])[1];
    if (pct != null) out.progressSamples.push(Number(pct));
    if (document.querySelector('[data-testid="update-error"]')) { out.checks.errorSeen = true; break; }
    if (txt.includes('正在安装更新并重启应用')) { out.checks.installingSeen = true; break; }
    await sleep(100);
  }
  out.progressSamples = out.progressSamples.slice(0, 15);
  out.checks.progressSeen = out.progressSamples.length > 0;
  out.checks.installingSeen = !!out.checks.installingSeen;
  out.checks.modalStillOpen = !!document.querySelector('[data-testid="update-modal"]');
  out.texts.error = (document.querySelector('[data-testid="update-error"]') || {}).innerText || '';
  out.texts.finalModal = ((document.querySelector('[data-testid="update-modal"]') || {}).innerText || '').slice(0, 200);
  return out;
})()
