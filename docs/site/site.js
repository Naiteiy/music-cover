/* ==========================================================================
   MusicCover Studio · 发布页脚本 (vanilla JS, no dependencies)
   - 自动识别当前设备 → 高亮下载卡片 & 主按钮
   - 读取 GitHub 最新 Release → 下载直链 / 版本 / 大小 / SHA-256 全部指向最新发布
   - 截图切换 + 灯箱、FAQ 手风琴、滚动显现、数字滚动、进度条、复制校验值等
   ========================================================================== */
(function () {
  'use strict';

  var REPO = 'Naiteiy/music-cover';
  var API_LATEST = 'https://api.github.com/repos/' + REPO + '/releases/latest';
  var RELEASE_PAGE = 'https://github.com/' + REPO + '/releases/latest';
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  /* ----------------------------------------------------------------------
     Toast
     ---------------------------------------------------------------------- */
  var toastEl = $('#toast');
  var toastTimer = null;
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('is-show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('is-show'); }, 1900);
  }

  /* ----------------------------------------------------------------------
     Latest release (always point downloads to the latest Release)
     ---------------------------------------------------------------------- */
  var ASSET_MATCHERS = [
    { key: 'arm64-dmg', re: /-arm64\.dmg$/i },
    { key: 'arm64-zip', re: /-arm64\.zip$/i },
    { key: 'x64-dmg', re: /-x64\.dmg$/i },
    { key: 'x64-zip', re: /-x64\.zip$/i },
    { key: 'x64-setup', re: /-x64-setup\.exe$/i },
    { key: 'x64-win-zip', re: /-x64-win\.zip$/i }
  ];
  var SHA_FALLBACK = {
    'arm64-dmg': '5abd018c82b7c902e17e39da7c1b194405831cdb14601246d8c32e9026ec7450',
    'arm64-zip': 'fe45571744574b090693fc0765a03765c1d69c19376c545b7e1ac2e80a0a174d',
    'x64-dmg': '11bdb9493b12ad2dbea259dcec6e1f1078b7f3bd86dde989e12dac887ad05a5a',
    'x64-zip': 'a87a40a575b9149c7a896d0659dee0cfe45c7d286eba7e846c834571a6add295',
    'x64-setup': '2396b29f608db11ce13434671854f00a993206a4232f5366888b79e9ec9bf515',
    'x64-win-zip': 'caa66c8d66261c531ac5722009fc4c36e586dcb08e4180249d5956316ce11c13'
  };
  var shaMap = Object.assign({}, SHA_FALLBACK);
  var assetUrls = {};
  var latestVersion = 'v0.2.8';

  function fmtMiB(bytes) {
    if (!bytes && bytes !== 0) return '';
    return (bytes / 1048576).toFixed(1).replace(/\.0$/, '') + ' MiB';
  }
  function fmtBytes(bytes) {
    return Number(bytes).toLocaleString('en-US');
  }
  function shortSha(sha) {
    return sha.slice(0, 8) + '…' + sha.slice(-6);
  }

  function applyVersion(ver) {
    latestVersion = 'v' + ver;
    $$('[data-latest-version]').forEach(function (el) {
      var wantV = el.textContent.trim().charAt(0) === 'v';
      el.textContent = (wantV ? 'v' : '') + ver;
    });
  }

  function applyAsset(key, asset) {
    if (!asset || !asset.browser_download_url) return;
    assetUrls[key] = asset.browser_download_url;
    $$('[data-asset="' + key + '"]').forEach(function (a) {
      a.href = asset.browser_download_url;
      a.setAttribute('download', '');
    });
    if (asset.size) {
      $$('[data-size="' + key + '"]').forEach(function (el) { el.textContent = fmtMiB(asset.size); });
      $$('[data-size-bytes="' + key + '"]').forEach(function (el) { el.textContent = fmtBytes(asset.size); });
    }
    var digest = (asset.digest || '').replace(/^sha256:/i, '');
    if (digest) {
      shaMap[key] = digest;
      $$('[data-sha="' + key + '"]').forEach(function (el) { el.textContent = digest; });
      $$('[data-sha-short="' + key + '"]').forEach(function (el) { el.textContent = shortSha(digest); });
      $$('[data-copy-sha="' + key + '"]').forEach(function (el) { el.dataset.copy = digest; });
    }
  }

  function loadLatestRelease() {
    if (!window.fetch) return;
    var ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, 7000);
    fetch(API_LATEST, { headers: { Accept: 'application/vnd.github+json' }, signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (rel) {
        clearTimeout(timer);
        if (!rel || !rel.tag_name) return;
        var ver = String(rel.tag_name).replace(/^v/i, '');
        applyVersion(ver);
        (rel.assets || []).forEach(function (a) {
          for (var i = 0; i < ASSET_MATCHERS.length; i++) {
            if (ASSET_MATCHERS[i].re.test(a.name || '')) { applyAsset(ASSET_MATCHERS[i].key, a); break; }
          }
        });
        // Note: hero/CTA/nav download entries scroll to the on-page #download section;
        // only the download cards' buttons/asset rows point directly at the latest assets
        // (fallback: releases/latest when the API is unavailable or asset names change).
        document.documentElement.dataset.latest = ver;
      })
      .catch(function () { clearTimeout(timer); /* keep static v0.2.8 values + latest-release links */ });
  }

  /* ----------------------------------------------------------------------
     Device detection → hero CTA + highlight matching download card
     ---------------------------------------------------------------------- */
  var device = { card: 'mac-arm64', asset: 'arm64-dmg', label: 'macOS 版（Apple Silicon）', short: 'macOS · Apple Silicon' };

  function detectDevice() {
    var ua = navigator.userAgent || '';
    var plat = navigator.platform || '';
    var isMac = /Mac/i.test(plat) || /Macintosh|Mac OS X/i.test(ua);
    var isWin = /Win/i.test(plat) || /Windows/i.test(ua);
    if (isWin) {
      device = { card: 'win-x64', asset: 'x64-setup', label: 'Windows 版（x64）', short: 'Windows · x64' };
      return Promise.resolve(device);
    }
    if (isMac) {
      // Default to Apple Silicon; try to refine with UA-CH architecture when available.
      device = { card: 'mac-arm64', asset: 'arm64-dmg', label: 'macOS 版（Apple Silicon）', short: 'macOS · Apple Silicon' };
      if (navigator.userAgentData && navigator.userAgentData.getHighEntropyValues) {
        return navigator.userAgentData.getHighEntropyValues(['architecture', 'bitness']).then(function (v) {
          if (v && v.architecture === 'x86' && /Intel/i.test(ua)) {
            device = { card: 'mac-x64', asset: 'x64-dmg', label: 'macOS 版（Intel）', short: 'macOS · Intel' };
          } else if (v && v.architecture === 'x86') {
            device = { card: 'mac-x64', asset: 'x64-dmg', label: 'macOS 版（Intel）', short: 'macOS · Intel' };
          }
          return device;
        }).catch(function () { return device; });
      }
      return Promise.resolve(device);
    }
    // Unknown platform → default macOS Apple Silicon
    device = { card: 'mac-arm64', asset: 'arm64-dmg', label: 'macOS 版（Apple Silicon）', short: 'macOS · Apple Silicon' };
    return Promise.resolve(device);
  }

  function applyDevice() {
    var devEl = $('#hero-device');
    if (devEl) devEl.textContent = device.short;
    var isWin = device.card === 'win-x64';
    var labelEl = $('#hero-download-label');
    if (labelEl) labelEl.textContent = isWin ? '下载 Windows 版' : '下载 macOS 版';
    var hero = $('#hero-download');
    if (hero) {
      // Always scroll to the on-page download section; actual files are there.
      hero.href = '#download';
      hero.dataset.jump = device.card;
      hero.removeAttribute('target');
      hero.removeAttribute('rel');
    }
    // Secondary button: the other platform, always visible in the hero.
    var alt = $('#hero-download-alt');
    if (alt) {
      var altLabel = $('#hero-download-alt-label');
      var altUse = alt.querySelector('svg use');
      alt.href = '#download';
      if (isWin) {
        alt.dataset.jump = 'mac-arm64';
        if (altLabel) altLabel.textContent = '下载 macOS 版';
        if (altUse) altUse.setAttribute('href', '#i-apple');
      } else {
        alt.dataset.jump = 'win-x64';
        if (altLabel) altLabel.textContent = '下载 Windows 版';
        if (altUse) altUse.setAttribute('href', '#i-windows');
      }
    }
    $$('.dl-card[data-os-card]').forEach(function (card) {
      if (card.dataset.osCard === device.card) {
        card.classList.add('is-current');
        var title = $('.dl-os h3', card);
        if (title && !$('.pill-current', card)) {
          var pill = document.createElement('span');
          pill.className = 'pill pill-accent pill-current';
          pill.innerHTML = '<span class="dot dot-live"></span>当前设备';
          title.appendChild(pill);
        }
      }
    });
  }

  /* ----------------------------------------------------------------------
     Screens gallery + lightbox
     ---------------------------------------------------------------------- */
  var screens = [
    { t: '首页', tab: '首页', d: '工作区、新建项目与最近项目一屏可达；右上角可进入任务中心与设置。', src: 'screenshots/01-home.png' },
    { t: '新建项目', tab: '新建项目', d: '选择原唱/伴奏与项目名；支持 .ncm 自动解密、视频提取音轨与内嵌专辑封面。', src: 'screenshots/03-new-project.png' },
    { t: '分离（项目线）', tab: '分离', d: '阶段进度：导入 → 分离 → 音色 → 混音；UVR 分离、去混响、降噪与可选多人声分轨。', src: 'screenshots/04-project-separate.png' },
    { t: '换声（项目线）', tab: '换声', d: '选模型与保存点、试听、批量转换；变调、rmvpe/fcpe、index_rate、protect 可调。', src: 'screenshots/05-project-voice.png' },
    { t: '混音台', tab: '混音台', d: 'Logic 风格每轨一行；左列 4 行（head / meta / 响度 / 操作行）；顶部 Master；波形可按住拖动。', src: 'screenshots/06-project-mixer.png' },
    { t: '项目进度', tab: '项目进度', d: '项目线把导入 → 分离 → 音色 → 混音的阶段进度与产物合并展示，随时可回到任一步继续。', src: 'screenshots/27-project-progress-merged.png' },
    { t: '工具 · 分离台', tab: '工具 · 分离', d: '不建项目也能用：分离台、音色转换、人声训练、混音台四页工具，同样支持任务进度与导出。', src: 'screenshots/07-tool-separate.png' },
    { t: '工具 · 音色转换', tab: '工具 · 换声', d: '选模型与保存点、调变调与 rmvpe/fcpe 等参数，试听或批量转换；也可导入自己的 RVC 模型。', src: 'screenshots/08-tool-voice.png' },
    { t: '工具 · 人声训练', tab: '人声训练', d: '整理数据集、设置参数、查看进度与日志；训练完成的模型可直接用于换声。', src: 'screenshots/09-tool-train.png' },
    { t: '设置 · 界面语言', tab: '设置 / 语言', d: '设置页：运行环境、引擎与依赖、数据与工作区清理、界面语言（简体中文 / English）与版本信息。', src: 'screenshots/36-settings-language.png' },
    { t: 'English 界面', tab: 'English', d: '一键切 English：9 条路由与后端可见消息英译；1280/1440 无横滚、混音台布局不破版。', src: 'screenshots/38-home-en.png' },
    { t: '首次安装', tab: '首次安装', d: '首次启动按引导安装运行环境（约 10–40 分钟）；v0.2.3 起自动包含约 1.5 GB 缺失模型，失败不中止可重试。', src: 'screenshots/12-setup-firstrun.png' }
  ];
  var currentScreen = 0;

  var tabsEl = $('#screen-tabs');
  var thumbsEl = $('#screen-thumbs');
  var stageImg = $('#stage-img');
  var stageTitle = $('#stage-title');
  var stageDesc = $('#stage-desc');

  function buildGallery() {
    if (!tabsEl || !thumbsEl || !stageImg) return;
    screens.forEach(function (s, i) {
      var tab = document.createElement('button');
      tab.type = 'button';
      tab.className = 'screen-tab' + (i === 0 ? ' is-active' : '');
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-selected', i === 0 ? 'true' : 'false');
      tab.dataset.screen = String(i);
      tab.textContent = s.tab;
      tabsEl.appendChild(tab);

      var thumb = document.createElement('button');
      thumb.type = 'button';
      thumb.className = 'screen-thumb' + (i === 0 ? ' is-active' : '');
      thumb.dataset.screen = String(i);
      thumb.setAttribute('aria-label', '查看截图：' + s.t);
      thumb.innerHTML = '<img loading="lazy" src="' + s.src + '" alt="' + s.t + ' 缩略图" width="2880" height="1840"><span>' + s.tab + '</span>';
      thumbsEl.appendChild(thumb);
    });
    // Event delegation
    [tabsEl, thumbsEl].forEach(function (root) {
      root.addEventListener('click', function (e) {
        var btn = e.target.closest('[data-screen]');
        if (btn) showScreen(parseInt(btn.dataset.screen, 10));
      });
    });
    var prev = $('#screen-prev'), next = $('#screen-next');
    if (prev) prev.addEventListener('click', function () { showScreen((currentScreen - 1 + screens.length) % screens.length); });
    if (next) next.addEventListener('click', function () { showScreen((currentScreen + 1) % screens.length); });
    stageImg.addEventListener('click', function () { openLightbox(currentScreen); });
    stageImg.style.cursor = 'zoom-in';
  }

  function showScreen(i) {
    if (isNaN(i) || i < 0 || i >= screens.length) return;
    currentScreen = i;
    var s = screens[i];
    $$('.screen-tab, .screen-thumb').forEach(function (el) {
      var on = parseInt(el.dataset.screen, 10) === i;
      el.classList.toggle('is-active', on);
      if (el.classList.contains('screen-tab')) el.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    if (stageTitle) stageTitle.textContent = s.t;
    if (stageDesc) stageDesc.textContent = s.d;
    if (stageImg.getAttribute('data-src') === s.src) return;
    stageImg.setAttribute('data-src', s.src);
    var pre = new Image();
    pre.onload = function () {
      stageImg.src = s.src;
      stageImg.alt = 'MusicCover Studio 截图：' + s.t;
      stageImg.classList.add('is-active');
    };
    pre.onerror = function () { stageImg.src = s.src; stageImg.classList.add('is-active'); };
    pre.src = s.src;
    // keep active thumb in view
    var activeThumb = thumbsEl && thumbsEl.querySelector('.screen-thumb.is-active');
    if (activeThumb && activeThumb.scrollIntoView) {
      try { activeThumb.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: reduceMotion ? 'auto' : 'smooth' }); } catch (e) {}
    }
  }

  /* ---- lightbox ---- */
  var lightbox = $('#lightbox');
  var lbImg = $('#lightbox-img');
  var lbCaption = $('#lightbox-caption');
  var lbCount = $('#lightbox-count');
  var lastFocus = null;

  function renderLightbox(i) {
    currentScreen = (i + screens.length) % screens.length;
    var s = screens[currentScreen];
    if (lbImg) { lbImg.src = s.src; lbImg.alt = 'MusicCover Studio 截图：' + s.t; }
    if (lbCaption) lbCaption.innerHTML = '<strong>' + s.t + '</strong> · ' + s.d;
    if (lbCount) lbCount.textContent = (currentScreen + 1) + ' / ' + screens.length;
  }
  function openLightbox(i) {
    if (!lightbox) return;
    lastFocus = document.activeElement;
    renderLightbox(i);
    lightbox.hidden = false;
    lightbox.classList.add('is-open');
    document.body.style.overflow = 'hidden';
    var close = $('#lightbox-close');
    if (close) close.focus();
  }
  function closeLightbox() {
    if (!lightbox) return;
    lightbox.classList.remove('is-open');
    lightbox.hidden = true;
    document.body.style.overflow = '';
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  function bindLightbox() {
    if (!lightbox) return;
    var close = $('#lightbox-close'), prev = $('#lightbox-prev'), next = $('#lightbox-next');
    if (close) close.addEventListener('click', closeLightbox);
    if (prev) prev.addEventListener('click', function () { renderLightbox(currentScreen - 1); });
    if (next) next.addEventListener('click', function () { renderLightbox(currentScreen + 1); });
    lightbox.addEventListener('click', function (e) {
      if (e.target === lightbox || e.target.classList.contains('lightbox-inner')) closeLightbox();
    });
    document.addEventListener('keydown', function (e) {
      if (!lightbox.classList.contains('is-open')) return;
      if (e.key === 'Escape') { e.preventDefault(); closeLightbox(); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); renderLightbox(currentScreen - 1); }
      else if (e.key === 'ArrowRight') { e.preventDefault(); renderLightbox(currentScreen + 1); }
    });
  }

  /* ----------------------------------------------------------------------
     FAQ accordion
     ---------------------------------------------------------------------- */
  function bindFaq() {
    var items = $$('.faq-item');
    if (!items.length) return;
    function setOpen(item, open) {
      var btn = $('.faq-q', item), panel = $('.faq-a', item);
      if (!btn || !panel) return;
      item.classList.toggle('is-open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      panel.style.maxHeight = open ? panel.scrollHeight + 'px' : '0px';
    }
    items.forEach(function (item) {
      var btn = $('.faq-q', item);
      if (!btn) return;
      if (item.classList.contains('is-open')) setOpen(item, true);
      btn.addEventListener('click', function () {
        var willOpen = !item.classList.contains('is-open');
        items.forEach(function (other) { setOpen(other, false); });
        if (willOpen) setOpen(item, true);
      });
    });
    window.addEventListener('resize', function () {
      items.forEach(function (item) {
        if (item.classList.contains('is-open')) {
          var panel = $('.faq-a', item);
          if (panel) panel.style.maxHeight = panel.scrollHeight + 'px';
        }
      });
    });
  }

  /* ----------------------------------------------------------------------
     Nav: scrolled state, mobile menu, active section
     ---------------------------------------------------------------------- */
  function bindNav() {
    var shell = $('#nav-shell');
    var toggle = $('#nav-toggle');
    var menu = $('#mobile-menu');
    function closeMenu() {
      if (!menu) return;
      menu.classList.remove('is-open');
      if (toggle) toggle.setAttribute('aria-expanded', 'false');
    }
    if (toggle && menu) {
      toggle.addEventListener('click', function () {
        var open = !menu.classList.contains('is-open');
        menu.classList.toggle('is-open', open);
        toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
      $$('a', menu).forEach(function (a) { a.addEventListener('click', closeMenu); });
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeMenu(); });
    }
    var links = $$('.nav-links a[data-nav]');
    var sections = links.map(function (a) { return document.getElementById(a.dataset.nav); }).filter(Boolean);
    if ('IntersectionObserver' in window && sections.length) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) {
            links.forEach(function (a) { a.classList.toggle('is-active', a.dataset.nav === en.target.id); });
          }
        });
      }, { rootMargin: '-40% 0px -55% 0px', threshold: 0 });
      sections.forEach(function (s) { io.observe(s); });
    }
    // scroll state handled in global scroll handler
  }

  /* ----------------------------------------------------------------------
     Reveal on scroll + counters
     ---------------------------------------------------------------------- */
  function bindReveal() {
    var els = $$('.reveal');
    if (!els.length) return;
    if (!('IntersectionObserver' in window) || reduceMotion) {
      els.forEach(function (el) { el.classList.add('is-in'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    els.forEach(function (el) { io.observe(el); });
  }

  function bindCounters() {
    var els = $$('[data-count]');
    if (!els.length) return;
    function run(el) {
      var target = parseInt(el.dataset.count, 10) || 0;
      if (reduceMotion) { el.textContent = String(target); return; }
      var start = null, dur = 1100;
      function frame(ts) {
        if (!start) start = ts;
        var p = Math.min(1, (ts - start) / dur);
        var eased = 1 - Math.pow(1 - p, 3);
        el.textContent = String(Math.round(target * eased));
        if (p < 1) requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
    }
    if (!('IntersectionObserver' in window)) { els.forEach(run); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { run(en.target); io.unobserve(en.target); }
      });
    }, { threshold: 0.5 });
    els.forEach(function (el) { io.observe(el); });
  }

  /* ----------------------------------------------------------------------
     Scroll progress, sticky nav, back-to-top
     ---------------------------------------------------------------------- */
  function bindScroll() {
    var bar = $('#scroll-progress');
    var shell = $('#nav-shell');
    var toTop = $('#to-top');
    var ticking = false;
    function update() {
      ticking = false;
      var y = window.scrollY || window.pageYOffset || 0;
      var h = document.documentElement.scrollHeight - window.innerHeight;
      if (bar) bar.style.transform = 'scaleX(' + (h > 0 ? Math.min(1, y / h) : 0) + ')';
      if (shell) shell.classList.toggle('is-scrolled', y > 12);
      if (toTop) toTop.classList.toggle('is-show', y > 640);
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }, { passive: true });
    update();
    if (toTop) toTop.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
    });
  }

  /* ----------------------------------------------------------------------
     Copy buttons
     ---------------------------------------------------------------------- */
  function legacyCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      ta.style.top = '0';
      document.body.appendChild(ta);
      ta.select();
      ta.setSelectionRange(0, ta.value.length);
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) { return false; }
  }
  function copyText(text) {
    return new Promise(function (resolve, reject) {
      var settled = false;
      function ok() { if (!settled) { settled = true; resolve(); } }
      function fail() {
        if (settled) return;
        if (legacyCopy(text)) ok();
        else { settled = true; reject(new Error('copy failed')); }
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        var timer = setTimeout(fail, 650);
        navigator.clipboard.writeText(text).then(function () { clearTimeout(timer); ok(); })
          .catch(function () { clearTimeout(timer); fail(); });
      } else {
        fail();
      }
    });
  }
  function bindCopy() {
    function handler(e) {
      var btn = e.target.closest('[data-copy], [data-copy-sha]');
      if (!btn) return;
      e.preventDefault();
      var key = btn.dataset.copySha;
      var text = btn.dataset.copy || (key ? shaMap[key] : '') || '';
      if (!text) return;
      copyText(text).then(function () {
        toast('已复制 SHA-256 · ' + shortSha(text));
        var hadText = btn.textContent.trim().length > 0;
        if (hadText) {
          var old = btn.textContent;
          btn.classList.add('is-done');
          btn.textContent = '已复制';
          setTimeout(function () { btn.classList.remove('is-done'); btn.textContent = old; }, 1500);
        }
      }).catch(function () { toast('复制失败，请手动选择文本复制'); });
    }
    document.addEventListener('click', handler);
  }

  /* ----------------------------------------------------------------------
     Hero subtle tilt
     ---------------------------------------------------------------------- */
  function bindTilt() {
    var visual = $('#hero-visual');
    if (!visual || reduceMotion || !window.matchMedia('(hover: hover)').matches) return;
    var wrap = $('.hero-shot-wrap', visual);
    if (!wrap) return;
    var raf = null;
    visual.addEventListener('pointermove', function (e) {
      if (raf) return;
      raf = requestAnimationFrame(function () {
        raf = null;
        var r = visual.getBoundingClientRect();
        var px = (e.clientX - r.left) / r.width - 0.5;
        var py = (e.clientY - r.top) / r.height - 0.5;
        wrap.style.transform = 'rotateY(' + (-2.4 + px * 5.2).toFixed(2) + 'deg) rotateX(' + (1.2 - py * 3.6).toFixed(2) + 'deg) translateY(-2px)';
      });
    });
    visual.addEventListener('pointerleave', function () {
      if (raf) { cancelAnimationFrame(raf); raf = null; }
      wrap.style.transform = '';
    });
  }

  /* ----------------------------------------------------------------------
     Jump-to-download: flash the matching download card when arriving at #download
     ---------------------------------------------------------------------- */
  function bindJumpToDownload() {
    function flash(card) {
      if (!card) return;
      card.classList.add('is-flash');
      setTimeout(function () { card.classList.remove('is-flash'); }, 2200);
    }
    function cardFor(link) {
      if (link.dataset.jump) return $('.dl-card[data-os-card="' + link.dataset.jump + '"]');
      return $('.dl-card.is-current') || $('.dl-card[data-os-card]');
    }
    // Smooth scroll implemented with rAF so it works consistently across browsers
    // (and is testable); falls back to an instant jump when reduced motion is on.
    function scrollToY(targetTop) {
      var start = window.pageYOffset || window.scrollY || 0;
      var dist = targetTop - start;
      if (reduceMotion || Math.abs(dist) < 2) { window.scrollTo(0, targetTop); return; }
      try {
        window.scrollTo({ top: targetTop, behavior: 'smooth' });
      } catch (e) {
        window.scrollTo(0, targetTop);
        return;
      }
      // Safety net: if smooth scrolling is unsupported/blocked (or interrupted),
      // make sure we still land on the target card.
      setTimeout(function () {
        var now = window.pageYOffset || window.scrollY || 0;
        if (Math.abs(now - targetTop) > 2) {
          var html = document.documentElement;
          var prev = html.style.scrollBehavior;
          html.style.scrollBehavior = 'auto';
          window.scrollTo(0, targetTop);
          html.style.scrollBehavior = prev;
        }
      }, 1100);
    }
    function cardTop(card) {
      var nav = $('#nav-shell');
      var navH = nav ? nav.offsetHeight : 68;
      return Math.max(0, card.getBoundingClientRect().top + (window.pageYOffset || window.scrollY || 0) - navH - 12);
    }
    function ensureVisible(card) {
      // Make sure reveal animations already ran for the download section, so a
      // programmatic jump never lands on invisible (opacity: 0) cards.
      var section = card.closest ? card.closest('section') : null;
      if (section) {
        $$('.reveal', section).forEach(function (el) { el.classList.add('is-in'); });
      }
      card.classList.add('is-in');
    }
    function scrollToCard(card) {
      ensureVisible(card);
      scrollToY(cardTop(card));
      if (card.id && window.history && window.history.replaceState) {
        window.history.replaceState(null, '', '#' + card.id);
      }
      flash(card);
    }
    document.addEventListener('click', function (e) {
      var a = e.target.closest('a[href="#download"]');
      if (!a) return;
      var card = cardFor(a);
      if (!card) return;
      e.preventDefault();
      scrollToCard(card);
    });
    var hash = (window.location.hash || '').replace('#', '');
    if (hash && hash.indexOf('dl-') === 0) {
      var target = document.getElementById(hash);
      if (target && target.classList.contains('dl-card')) {
        setTimeout(function () {
          ensureVisible(target);
          scrollToY(cardTop(target));
          flash(target);
        }, 80);
      }
    }
  }

  /* ----------------------------------------------------------------------
     Boot
     ---------------------------------------------------------------------- */
  function boot() {
    buildGallery();
    bindLightbox();
    bindFaq();
    bindNav();
    bindReveal();
    bindCounters();
    bindScroll();
    bindCopy();
    bindTilt();
    // latest release (async) + device detection (async), then wire hero CTA
    loadLatestRelease();
    detectDevice().then(applyDevice);
    bindJumpToDownload();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
