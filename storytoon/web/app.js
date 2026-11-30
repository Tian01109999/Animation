/* StoryToon — giao diện HTML/JS (không dùng Gradio). Gọi API JSON tại /api/... của backend Python. */
(() => {
  'use strict';
  const $ = (sel, el = document) => el.querySelector(sel);
  const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
  const SHOT_HEADERS = ['Shot', 'Địa điểm', 'Khung', 'Camera', 'Nhân vật', 'Lời', 'Thẻ', 'Giây'];

  const S = { project: null, projects: [], steps: [], setupOk: true, tab: null, epoch: 0, scriptSaved: null,
              jobs: {}, target: null, picked: null, pickerToken: 0 };

  // ------------------------------------------------------------------ tiện ích
  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  }
  /** Markdown tối giản cho thông báo từ backend: **đậm**, _nghiêng_, [liên kết](https://…), xuống dòng. */
  function md(s) {
    return esc(s)
      .replace(/\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
      .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
      .replace(/(^|\s)_(.+?)_(?=\s|$)/g, '$1<i>$2</i>')
      .replace(/\n/g, '<br>');
  }
  function toast(msg, error = false) {
    const t = document.createElement('div');
    t.className = 'toast' + (error ? ' error' : '');
    t.innerHTML = md(msg);
    $('#toasts').appendChild(t);
    setTimeout(() => t.remove(), error ? 9000 : 5000);
  }
  async function api(method, url, body) {
    const opt = { method, headers: { 'Accept': 'application/json' }, cache: 'no-store' };
    if (method !== 'GET') opt.headers['X-StoryToon'] = '1';
    if (body !== undefined) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
    let r;
    try { r = await fetch(url, opt); }
    catch (e) { throw new Error('Không kết nối được bộ xử lý của app. Hãy thử lại.'); }
    if (r.status === 401) { location.href = '/account/login'; throw new Error('Cần đăng nhập 24Media.'); }
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || data.detail || ('Lỗi ' + r.status));
    return data;
  }
  const P = () => '/api/projects/' + encodeURIComponent(S.project);
  async function busy(btn, fn) {
    if (btn) { btn.disabled = true; btn.classList.add('spin'); }
    try { return await fn(); }
    catch (e) { toast(e.message, true); }
    finally { if (btn) { btn.disabled = false; btn.classList.remove('spin'); } }
  }
  function fillSelect(sel, options, value) {
    sel.innerHTML = options.map(o => `<option value="${esc(o.value)}">${esc(o.label)}</option>`).join('');
    if (value !== undefined && value !== null) sel.value = value;
  }
  function setLog(el, lines) { el.textContent = lines.join('\n'); el.scrollTop = el.scrollHeight; }

  // ------------------------------------------------------------------ job nền
  const LOGS = { breakdown: '#script-log', assets: '#assets-log', run: '#export-log' };
  const JOB_BUTTONS = ['#script-save', '#script-break', '#assets-auto', '#run-all', '#change-asset'];
  function setRunning(on) { JOB_BUTTONS.forEach(s => { $(s).disabled = on; }); }

  /** Theo dõi job: đẩy log lên ô tương ứng; gọi onTick mỗi nhịp, onDone khi xong. */
  function watchJob(id, kind, { onTick, onDone } = {}) {
    const epoch = S.epoch, logEl = $(LOGS[kind]);
    const lines = [];
    let since = 0, ticks = 0;
    S.jobs[kind] = id;
    setRunning(true);
    const step = async () => {
      if (epoch !== S.epoch) return;                    // đã đổi project → bỏ theo dõi (job vẫn chạy trên máy)
      let j;
      try { j = await api('GET', `/api/jobs/${id}?since=${since}`); }
      catch (e) { setTimeout(step, 2000); return; }
      if (epoch !== S.epoch) return;
      if (j.lines.length) { lines.push(...j.lines); if (lines.length > 3000) lines.splice(0, lines.length - 3000); setLog(logEl, lines); }
      since = j.next; ticks++;
      if (onTick) { try { await onTick(ticks, j); } catch (e) { /* bản xem trước, bỏ qua */ } }
      if (j.done) {
        delete S.jobs[kind];
        setRunning(false);
        if (j.error) toast('❌ ' + j.error, true);
        if (onDone) onDone(j);
        return;
      }
      setTimeout(step, 900);
    };
    step();
  }
  function attachJob(id, kind) {
    if (!id || !kind) return;
    if (kind === 'breakdown') watchBreakdown(id);
    else if (kind === 'assets') watchAssets(id);
    else if (kind === 'run') watchRun(id);
  }

  // ------------------------------------------------------------------ tab
  function showTab(name) {
    S.tab = name;
    $$('[role=tab]').forEach(t => t.setAttribute('aria-selected', String(t.dataset.tab === name)));
    $$('[role=tabpanel]').forEach(p => { p.hidden = p.dataset.panel !== name; });
    if (name === 'assets' && S.project && !S.assetsLoaded) loadAssetsSafe();
  }
  function loadAssetsSafe(fresh = false) { return loadAssets(fresh).catch(e => toast(e.message, true)); }
  $$('[role=tab]').forEach(t => t.addEventListener('click', () => { S.userTab = true; showTab(t.dataset.tab); }));
  // Người dùng có thể đã bấm tab trước khi app.js nạp xong (xử lý bằng script nhỏ trong index.html).
  S.userTab = !!window.storytoonTab;
  showTab(window.storytoonTab || 'script');

  // ------------------------------------------------------------------ project
  function renderProjects() {
    $('#project-name').textContent = S.project || 'Chưa có project — tạo mới bên phải';
    const menu = $('#project-menu');
    if (!S.projects.length) { menu.innerHTML = '<li class="empty">Chưa có project nào.</li>'; return; }
    menu.innerHTML = S.projects.map(n => `<li role="option" data-name="${esc(n)}" aria-label="${esc(n)}" class="${n === S.project ? 'active' : ''}">
      <span>${esc(n)}</span>
      <button type="button" class="project-trash" title="Xóa project ${esc(n)}" aria-label="Xóa project ${esc(n)}">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18M9 6V4h6v2M5 6l1 14h12l1-14M10 10v6M14 10v6"/></svg></button></li>`).join('');
  }
  function toggleMenu(open) {
    const menu = $('#project-menu');
    menu.hidden = !open;
    $('#project-btn').setAttribute('aria-expanded', String(open));
  }
  $('#project-btn').addEventListener('click', e => { e.stopPropagation(); toggleMenu($('#project-menu').hidden); });
  document.addEventListener('click', e => { if (!$('#project-picker').contains(e.target)) toggleMenu(false); });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    toggleMenu(false);
    if (!$('#confirm').hidden) $('#confirm').hidden = true;
    else if (!$('#picker').hidden) closePicker();
  });
  $('#project-menu').addEventListener('click', e => {
    const li = e.target.closest('li[data-name]');
    if (!li) return;
    const name = li.dataset.name;
    if (e.target.closest('.project-trash')) { askDelete(name); toggleMenu(false); return; }
    toggleMenu(false);
    selectProject(name);
  });

  let pendingDelete = null;
  function askDelete(name) {
    pendingDelete = name;
    $('#confirm-text').innerHTML = md(`**Xóa project “${name}” khỏi máy?** Toàn bộ kịch bản, âm thanh và video trong project sẽ bị xóa. Thao tác không thể hoàn tác.`);
    $('#confirm').hidden = false;
    $('#confirm-no').focus();
  }
  $('#confirm-no').addEventListener('click', () => { $('#confirm').hidden = true; pendingDelete = null; });
  $('#confirm-yes').addEventListener('click', () => busy($('#confirm-yes'), async () => {
    const name = pendingDelete;
    const r = await api('DELETE', '/api/projects/' + encodeURIComponent(name));
    $('#confirm').hidden = true; pendingDelete = null;
    S.projects = r.projects;
    toast(`Đã xóa project “${name}” khỏi máy.`);
    if (name === S.project) selectProject(S.projects[0] || null); else renderProjects();
  }));

  $('#new-project-form').addEventListener('submit', e => {
    e.preventDefault();
    const input = $('#new-project-name');
    busy($('#new-project-form button'), async () => {
      const r = await api('POST', '/api/projects', { name: input.value });
      input.value = '';
      S.projects = r.projects;
      toast(`Đã tạo project ${r.name}.`);
      selectProject(r.name);
      showTab('script');
    });
  });

  function selectProject(name) {
    S.project = name || null;
    S.epoch++; S.jobs = {}; S.assetsLoaded = false; S.target = null;
    setRunning(false);
    if (name) localStorage.setItem('storytoon.project', name);
    renderProjects();
    ['#script-log', '#assets-log', '#export-log'].forEach(s => { $(s).textContent = ''; });
    loadScript();
    loadFinal();
    if (S.tab === 'assets') loadAssetsSafe();
  }

  // ------------------------------------------------------------------ Kịch bản
  function renderShots(view) {
    const stats = $('#script-stats');
    stats.innerHTML = md(view.message || '');
    stats.classList.toggle('warn', !!view.partial);
    const t = $('#shots-table');
    if (!view.rows || !view.rows.length) { t.innerHTML = ''; return; }
    t.innerHTML = '<thead><tr>' + SHOT_HEADERS.map(h => `<th>${h}</th>`).join('') + '</tr></thead><tbody>' +
      view.rows.map(r => '<tr>' + r.map(c => `<td>${esc(c)}</td>`).join('') + '</tr>').join('') + '</tbody>';
  }
  async function loadScript() {
    const ta = $('#script-text');
    if (!S.project) { ta.value = ''; S.scriptSaved = null; renderShots({ message: '_Chưa chọn project._', rows: [] }); return; }
    const epoch = S.epoch;
    try {
      const r = await api('GET', P() + '/script');
      if (epoch !== S.epoch) return;
      ta.value = r.text; S.scriptSaved = r.text;
      renderShots(r.view);
      attachJob(r.job, r.job_kind);
    } catch (e) { toast(e.message, true); }
  }
  function watchBreakdown(id) {
    let stamp = null;
    watchJob(id, 'breakdown', {
      onTick: async (ticks) => {
        if (ticks % 3) return;                          // ~3 giây xem bảng shot tạm một lần
        const v = await api('GET', P() + '/shots?running=1');
        if (v.stamp && v.stamp !== stamp) { stamp = v.stamp; renderShots(v); }
      },
      onDone: async (j) => {
        const v = await api('GET', P() + '/shots').catch(() => null);
        if (v) renderShots(v);
        if (!j.error) toast('Đã cập nhật phân cảnh.');
        if (S.tab === 'assets') loadAssetsSafe(); else S.assetsLoaded = false;
      },
    });
  }
  async function startBreakdown(btn) {
    if (!S.project) { toast('Chưa chọn project.', true); return; }
    if (S.jobs.breakdown || S.starting) return;
    const text = $('#script-text').value;
    S.starting = true;
    try {
      await busy(btn, async () => {
        const r = await api('POST', P() + '/breakdown', { text });
        S.scriptSaved = text;
        $('#script-log').textContent = '';
        watchBreakdown(r.job);
      });
    } finally { S.starting = false; }
  }
  $('#script-save').addEventListener('click', e => startBreakdown(e.currentTarget));
  $('#script-break').addEventListener('click', e => startBreakdown(e.currentTarget));
  $('#script-text').addEventListener('blur', () => {
    // Rời ô nhập: kịch bản đổi → tự lưu và cập nhật phân cảnh.
    if (S.project && S.scriptSaved !== null && $('#script-text').value !== S.scriptSaved && !Object.keys(S.jobs).length)
      startBreakdown(null);
  });

  // ------------------------------------------------------------------ Kho assets
  async function loadAssets(fresh = false) {
    if (!S.project) { $('#target-list').innerHTML = '<li class="empty">Chưa chọn project.</li>'; showCurrent(); return; }
    const epoch = S.epoch;
    const r = await api('GET', P() + '/assets' + (fresh ? '?fresh=1' : ''));
    if (epoch !== S.epoch) return;
    S.assetsLoaded = true;
    const st = $('#assets-status');
    st.textContent = (r.ok ? '✅ ' : '⚠️ ') + r.message;
    st.classList.toggle('warn', !r.ok);
    const t = $('#assets-table');
    t.innerHTML = r.rows.length ? '<thead><tr><th>Loại</th><th>Nhân vật / địa điểm trong truyện</th><th>Asset đã gán</th></tr></thead><tbody>' +
      r.rows.map(x => `<tr><td>${esc(x.kind)}</td><td>${esc(x.name)}</td><td class="${x.missing ? 'missing' : ''}">${esc(x.asset)}</td></tr>`).join('') + '</tbody>' : '';
    const missing = new Set(r.rows.map((x, i) => x.missing ? i : -1).filter(i => i >= 0));
    if (!r.targets.some(x => x.id === S.target)) S.target = r.targets.length ? r.targets[0].id : null;
    $('#target-list').innerHTML = r.targets.length ? r.targets.map((x, i) =>
      `<li data-id="${esc(x.id)}" class="${x.id === S.target ? 'on' : ''} ${missing.has(i) ? 'missing' : ''}">${esc(x.label)}</li>`).join('')
      : '<li class="empty">Chưa có storyboard. Hãy tách kịch bản trước.</li>';
    await showCurrent();
  }
  async function showCurrent() {
    const img = $('#current-img');
    $('#change-asset').disabled = !S.target || !!Object.keys(S.jobs).length;
    if (!S.project || !S.target) {
      $('#current-title').textContent = ''; $('#current-label').textContent = 'Chọn project có storyboard và nhân vật / địa điểm cần gán.';
      img.hidden = true; return;
    }
    const epoch = S.epoch, target = S.target;
    const r = await api('GET', P() + '/assets/current?target=' + encodeURIComponent(target));
    if (epoch !== S.epoch || target !== S.target) return;
    $('#current-title').textContent = r.title;
    $('#current-label').textContent = r.assigned ? 'Đang gán: ' + r.label : '⚠️ ' + r.label;
    if (r.image) { img.src = r.image; img.hidden = false; } else { img.hidden = true; img.removeAttribute('src'); }
  }
  $('#target-list').addEventListener('click', e => {
    const li = e.target.closest('li[data-id]');
    if (!li) return;
    S.target = li.dataset.id;
    $$('#target-list li').forEach(x => x.classList.toggle('on', x === li));
    showCurrent().catch(err => toast(err.message, true));
  });
  $('#assets-refresh').addEventListener('click', e => busy(e.currentTarget, async () => {
    await loadAssets(true);
    toast('Đã kiểm tra và làm mới kho assets.');
  }));
  function watchAssets(id) {
    watchJob(id, 'assets', {
      onDone: (j) => { loadAssets().catch(() => {}); if (!j.error) toast('AI đã gán xong assets.'); },
    });
  }
  $('#assets-auto').addEventListener('click', e => busy(e.currentTarget, async () => {
    if (!S.project) throw new Error('Chọn project trước.');
    const r = await api('POST', P() + '/assets/auto');
    $('#assets-log').textContent = '';
    watchAssets(r.job);
  }));

  // ---- bảng chọn asset
  const filt = { gender: '', age: '', tags: new Set(), back: false };
  let traitsLoaded = false;
  function segInit(id, key) {
    $(id).addEventListener('click', e => {
      const b = e.target.closest('button');
      if (!b) return;
      $$(id + ' button').forEach(x => x.classList.toggle('on', x === b));
      filt[key] = b.dataset.v;
      loadCandidates();
    });
  }
  segInit('#f-gender', 'gender');
  segInit('#f-age', 'age');
  $('#f-back').addEventListener('change', e => { filt.back = e.target.checked; loadCandidates(); });
  let qTimer = null;
  $('#f-query').addEventListener('input', () => { clearTimeout(qTimer); qTimer = setTimeout(loadCandidates, 350); });
  $('#f-tags').addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b) return;
    b.classList.toggle('on');
    if (b.classList.contains('on')) filt.tags.add(b.dataset.v); else filt.tags.delete(b.dataset.v);
    $('#f-tags-count').textContent = filt.tags.size ? `(${filt.tags.size} đã chọn)` : '';
    loadCandidates();
  });
  async function loadTraits() {
    if (traitsLoaded) return;
    const r = await api('GET', '/api/traits');
    $('#f-tags').innerHTML = r.traits.map(t => `<button type="button" data-v="${esc(t.value)}">${esc(t.label)}</button>`).join('');
    traitsLoaded = true;
  }
  function resetFilters() {
    filt.gender = ''; filt.age = ''; filt.back = false; filt.tags.clear();
    $('#f-query').value = ''; $('#f-back').checked = false; $('#f-tags-count').textContent = '';
    ['#f-gender', '#f-age'].forEach(id => $$(id + ' button').forEach((b, i) => b.classList.toggle('on', i === 0)));
    $$('#f-tags button').forEach(b => b.classList.remove('on'));
  }
  async function loadCandidates() {
    const token = ++S.pickerToken;
    const g = $('#gallery');
    g.innerHTML = '<div class="msg spin">Đang tải asset phù hợp…</div>';
    const q = new URLSearchParams({ target: S.target, query: $('#f-query').value, gender: filt.gender, age: filt.age,
                                    tags: [...filt.tags].join(','), back: filt.back ? '1' : '0' });
    let r;
    try { r = await api('GET', P() + '/assets/candidates?' + q); }
    catch (e) { if (token === S.pickerToken) g.innerHTML = `<div class="msg">${esc(e.message)}</div>`; return; }
    if (token !== S.pickerToken) return;
    $$('#picker .people-only').forEach(el => { el.hidden = !r.people; });
    if (!r.items.length) { g.innerHTML = '<div class="msg">Không có asset phù hợp với bộ lọc này.</div>'; return; }
    if (!S.picked && r.items.some(x => x.id === r.current)) S.picked = r.current;
    g.innerHTML = r.items.map(x => `<div class="tile ${x.id === S.picked ? 'on' : ''} ${x.id === r.current ? 'cur' : ''}" data-id="${esc(x.id)}" title="${esc(x.caption)}">
      <img loading="lazy" src="${esc(x.thumb)}" alt=""><div class="cap">${esc(x.caption)}</div></div>`).join('');
    updatePicked(r.items);
  }
  let pickedItems = [];
  function updatePicked(items) {
    if (items) pickedItems = items;
    const it = pickedItems.find(x => x.id === S.picked);
    $('#picked-label').textContent = it ? 'Đã chọn: ' + it.caption : 'Chưa chọn asset.';
    $('#picker-save').disabled = !it;
  }
  $('#gallery').addEventListener('click', e => {
    const tile = e.target.closest('.tile');
    if (!tile) return;
    S.picked = tile.dataset.id;
    $$('#gallery .tile').forEach(t => t.classList.toggle('on', t === tile));
    updatePicked();
  });
  async function openPicker() {
    if (!S.target) return;
    S.picked = null; resetFilters();
    $('#picker').hidden = false;
    const people = S.target.startsWith('c:');
    $$('#picker .people-only').forEach(el => { el.hidden = !people; });
    if (people) await loadTraits().catch(() => {});
    await loadCandidates();
    $('#f-query').focus();
  }
  function closePicker() { $('#picker').hidden = true; S.pickerToken++; }
  $('#change-asset').addEventListener('click', e => busy(e.currentTarget, openPicker));
  $('#picker-close').addEventListener('click', closePicker);
  $('#picker-x').addEventListener('click', closePicker);
  $('#picker-save').addEventListener('click', e => busy(e.currentTarget, async () => {
    const r = await api('POST', P() + '/assets/assign', { target: S.target, asset: S.picked });
    $('#assets-log').textContent = r.message;
    toast(r.message);
    closePicker();
    await loadAssets();
  }));

  // ------------------------------------------------------------------ Xuất phim
  function renderSteps() {
    $('#steps').innerHTML = S.steps.map(s =>
      `<label class="check"><input type="checkbox" value="${esc(s.value)}" checked> ${esc(s.label)}</label>`).join('');
  }
  function showVideo(url) {
    const v = $('#final-video');
    if (url) { if (v.getAttribute('src') !== url) v.src = url; v.hidden = false; $('#final-empty').hidden = true; }
    else { v.pause(); v.removeAttribute('src'); v.load(); v.hidden = true; $('#final-empty').hidden = false; }
  }
  async function loadFinal() {
    if (!S.project) { showVideo(null); return; }
    const epoch = S.epoch;
    try { const r = await api('GET', P() + '/final'); if (epoch === S.epoch) showVideo(r.url); }
    catch (e) { showVideo(null); }
  }
  function watchRun(id) {
    watchJob(id, 'run', {
      onDone: (j) => {
        if (j.result && j.result.final) showVideo(j.result.final); else loadFinal();
        if (!j.error) toast('Đã dựng xong phim.');
        S.assetsLoaded = false;
        loadScript();
      },
    });
  }
  $('#run-all').addEventListener('click', e => busy(e.currentTarget, async () => {
    if (!S.project) throw new Error('Chưa chọn project.');
    const steps = $$('#steps input:checked').map(i => i.value);
    if (!steps.length) throw new Error('Chọn ít nhất một bước.');
    const r = await api('POST', P() + '/run', { steps, force: $('#force').checked });
    $('#export-log').textContent = '';
    watchRun(r.job);
  }));

  // ------------------------------------------------------------------ Tài khoản & Cài đặt
  let gptTimer = null;
  async function refreshGpt() {
    const r = await api('GET', '/api/gpt');
    $('#gpt-status').innerHTML = md(r.status);
    $('#gpt-account').innerHTML = md(r.header);
    return r;
  }
  function stopGptPoll() { if (gptTimer) { clearInterval(gptTimer); gptTimer = null; } }
  $('#gpt-login').addEventListener('click', e => busy(e.currentTarget, async () => {
    const r = await api('POST', '/api/gpt/login');
    $('#gpt-status').innerHTML = md(r.status);
    stopGptPoll();
    const deadline = Date.now() + 600000;
    let inflight = false;
    gptTimer = setInterval(async () => {
      if (inflight) return;
      inflight = true;
      try {
        const s = await refreshGpt();
        if (s.connected || Date.now() > deadline) stopGptPoll();
      } catch (err) { /* thử lại nhịp sau */ }
      finally { inflight = false; }
    }, 5000);
  }));
  $('#gpt-check').addEventListener('click', e => busy(e.currentTarget, refreshGpt));
  $('#gpt-logout').addEventListener('click', e => busy(e.currentTarget, async () => {
    stopGptPoll();
    const r = await api('POST', '/api/gpt/logout');
    toast(r.status);
    await refreshGpt();
  }));

  function voiceBody() {
    return { engine: $('#engine').value, language: $('#language').value, narrator: $('#voice-narrator').value,
             male: $('#voice-male').value, female: $('#voice-female').value, rate: $('#rate').value.trim(),
             watermark: $('#watermark').value.trim() };
  }
  function applyVoices(v) {
    fillSelect($('#voice-narrator'), v.choices, v.narrator);
    fillSelect($('#voice-male'), v.choices, v.male);
    fillSelect($('#voice-female'), v.choices, v.female);
    $('#sample-text').value = v.sample_text;
  }
  async function loadSettings() {
    const s = await api('GET', '/api/settings');
    fillSelect($('#engine'), s.engines, s.engine);
    fillSelect($('#language'), s.languages, s.language);
    applyVoices(s);
    $('#rate').value = s.rate; $('#watermark').value = s.watermark;
  }
  ['#engine', '#language'].forEach(id => $(id).addEventListener('change', async () => {
    const b = voiceBody();
    const q = new URLSearchParams({ engine: b.engine, language: b.language, narrator: b.narrator, male: b.male, female: b.female });
    try { applyVoices(await api('GET', '/api/voices?' + q)); } catch (e) { toast(e.message, true); }
  }));
  $('#sample-play').addEventListener('click', e => busy(e.currentTarget, async () => {
    const r = await api('POST', '/api/voice-preview', { ...voiceBody(), role: $('#sample-role').value });
    const a = $('#sample-audio');
    a.src = r.url; a.hidden = false;
    a.play().catch(() => {});
  }));
  $('#settings-save').addEventListener('click', e => busy(e.currentTarget, async () => {
    const r = await api('POST', '/api/settings', voiceBody());
    $('#settings-msg').textContent = r.message;
    toast(r.message);
  }));

  // ------------------------------------------------------------------ khởi động
  async function init() {
    let st;
    try { st = await api('GET', '/api/state'); }
    catch (e) { toast(e.message, true); return; }
    S.projects = st.projects; S.steps = st.steps; S.setupOk = st.setup_ok;
    if (!st.setup_ok && st.todo.length) {
      const w = $('#setup-warning');
      w.innerHTML = '<b>Cần cài đặt:</b> ' + esc(st.todo.join(' · '));
      w.hidden = false;
    }
    renderSteps();
    const saved = localStorage.getItem('storytoon.project');
    const first = [saved, st.default_project].find(n => n && st.projects.includes(n)) || st.projects[0] || null;
    if (!st.setup_ok && !S.userTab) showTab('settings');   // không giật tab người dùng vừa bấm
    selectProject(first);
    loadSettings().catch(e => toast(e.message, true));
    refreshGpt().catch(() => { $('#gpt-account').textContent = '🤖 Tài khoản GPT: không kiểm tra được'; });
  }
  init();
})();
