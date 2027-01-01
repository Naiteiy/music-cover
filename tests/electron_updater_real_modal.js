// QA (real network): real /releases/latest -> forced modal with REAL release notes + REAL asset metadata.
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const waitFor = async (fn, ms = 40000, step = 200) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (_e) {} await sleep(step); }
    return null;
  };
  const out = { checks: {}, texts: {} };
  const modal = await waitFor(() => document.querySelector('[data-testid="update-modal"]'), 45000);
  out.checks.modalShownFromRealFeed = !!modal;
  if (!modal) { out.texts.body = (document.body.innerText || '').slice(0, 300); return out; }
  out.texts.title = (document.querySelector('#upd-title') || {}).textContent || '';
  out.texts.modalHead = (modal.innerText || '').slice(0, 420);
  const notes = document.querySelector('[data-testid="update-notes"]');
  out.texts.notes = (notes ? notes.innerText : '').slice(0, 420);
  out.checks.titleReal = out.texts.title.includes('v0.2.8');
  out.checks.metaHasRealAsset = (modal.innerText || '').includes('MusicCover.Studio-0.2.8-arm64.zip');
  out.checks.metaHasRealSize = (modal.innerText || '').includes('112.5 MB');
  out.checks.metaHasRealShaPrefix = (modal.innerText || '').includes('fe455717');
  out.checks.notesRealHeadings = !!(notes && notes.querySelector('h2, h3'));
  out.checks.notesRealTable = !!(notes && /MusicCover\.Studio-0\.2\.8-arm64\.dmg/.test(notes.innerText || ''));
  out.checks.notesHasNewFeature = (notes ? notes.innerText : '').includes('应用内更新');
  out.checks.notesHasFix = (notes ? notes.innerText : '').includes('在文件夹中显示');
  out.checks.notesHasRefs = (notes ? notes.innerText : '').includes('Refs #1');
  out.checks.notesHasNoPlaceholder = !(notes ? notes.innerText : '').includes('__');
  const primary = document.querySelector('[data-testid="update-primary"]');
  out.checks.primaryUpgrade = !!primary && (primary.textContent || '').includes('立即升级');
  out.checks.forceNote = (modal.innerText || '').includes('强制升级');
  out.checks.isLatestNotShown = !(modal.innerText || '').includes('已是最新版本');
  return out;
})()
