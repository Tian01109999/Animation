/* StoryToon — giao diện HTML/JS (không dùng Gradio). Gọi API JSON tại /api/... của backend Python. */
(() => {
  'use strict';
  const $ = (sel, el = document) => el.querySelector(sel);
  const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
  const SHOT_HEADERS = ['Shot', 'Địa điểm', 'Khung', 'Camera', 'Nhân vật', 'Lời', 'Thẻ', 'Giây'];

  const S = { project: null, projects: [], steps: [], setupOk: true, tab: null, epoch: 0, scriptSaved: null,
              jobs: {}, target: null, picked: null, pickerToken: 0 };
  const T = { loaded: false };          // tab Thumbnail (mã ở cuối tệp)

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
  // options: [{label, value, group?}] — có `group` thì gom thành <optgroup> (vd giọng CapCut / Edge)
  function optionsHtml(options) {
    const opt = o => `<option value="${esc(o.value)}">${esc(o.label)}</option>`;
    if (!options.some(o => o.group)) return options.map(opt).join('');
    const groups = [];
    options.forEach(o => {
      const g = o.group || '';
      let last = groups[groups.length - 1];
      if (!last || last.name !== g) { last = { name: g, items: [] }; groups.push(last); }
      last.items.push(o);
    });
    return groups.map(g => g.name ? `<optgroup label="${esc(g.name)}">${g.items.map(opt).join('')}</optgroup>`
                                   : g.items.map(opt).join('')).join('');
  }
  function fillSelect(sel, options, value) {
    sel.innerHTML = optionsHtml(options);
    if (value !== undefined && value !== null) sel.value = value;
  }
  const LANG_BADGE = { th: '🇹🇭 TH', vi: '' };
  function projectLang(name) { return (S.languages || {})[name] || 'vi'; }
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
    if (name === 'thumb' && S.project && !T.loaded && window.storytoonThumb) window.storytoonThumb();
  }
  function loadAssetsSafe(fresh = false) { return loadAssets(fresh).catch(e => toast(e.message, true)); }
  $$('[role=tab]').forEach(t => t.addEventListener('click', () => { S.userTab = true; showTab(t.dataset.tab); }));
  // Người dùng có thể đã bấm tab trước khi app.js nạp xong (xử lý bằng script nhỏ trong index.html).
  S.userTab = !!window.storytoonTab;
  showTab(window.storytoonTab || 'script');

  // ------------------------------------------------------------------ project
  function renderProjects() {
    const badge = n => LANG_BADGE[projectLang(n)] ? `<span class="lang-badge">${LANG_BADGE[projectLang(n)]}</span>` : '';
    $('#project-name').innerHTML = S.project ? esc(S.project) + badge(S.project)
                                             : 'Chưa có project — tạo mới bên phải';
    $('#script-label').textContent = projectLang(S.project) === 'th' ? 'Kịch bản (tiếng Thái)' : 'Kịch bản (tiếng Việt)';
    const menu = $('#project-menu');
    if (!S.projects.length) { menu.innerHTML = '<li class="empty">Chưa có project nào.</li>'; return; }
    menu.innerHTML = S.projects.map(n => `<li role="option" data-name="${esc(n)}" aria-label="${esc(n)}" class="${n === S.project ? 'active' : ''}">
      <span>${esc(n)}${badge(n)}</span>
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
    changeProject(name);
  });

  // Hộp xác nhận dùng chung: xóa project, chuyển project khi kịch bản chưa lưu.
  let pendingConfirm = null;
  function askConfirm(text, yesLabel, onYes) {
    pendingConfirm = onYes;
    $('#confirm-text').innerHTML = md(text);
    $('#confirm-yes').textContent = yesLabel;
    $('#confirm').hidden = false;
    $('#confirm-no').focus();
  }
  function askDelete(name) {
    askConfirm(`**Xóa project “${name}” khỏi máy?** Toàn bộ kịch bản, âm thanh và video trong project sẽ bị xóa. Thao tác không thể hoàn tác.`,
      'Xóa vĩnh viễn project', async () => {
        const r = await api('DELETE', '/api/projects/' + encodeURIComponent(name));
        S.projects = r.projects;
        if (r.languages) S.languages = r.languages;
        toast(`Đã xóa project “${name}” khỏi máy.`);
        if (name === S.project) selectProject(S.projects[0] || null); else renderProjects();
      });
  }
  $('#confirm-no').addEventListener('click', () => { $('#confirm').hidden = true; pendingConfirm = null; });
  $('#confirm-yes').addEventListener('click', () => busy($('#confirm-yes'), async () => {
    const action = pendingConfirm;
    pendingConfirm = null;
    $('#confirm').hidden = true;
    if (action) await action();
  }));

  function scriptUnsaved() {
    return !!S.project && S.scriptSaved !== null && $('#script-text').value !== S.scriptSaved;
  }
  // Chuyển project: kịch bản đang sửa chưa lưu -> hỏi trước, vì nội dung chưa lưu sẽ mất.
  function changeProject(name, after) {
    const go = () => { selectProject(name); if (after) after(); };
    if ((name || null) === S.project || !scriptUnsaved()) { go(); return; }
    askConfirm(`**Kịch bản của project “${S.project}” chưa được lưu.** Chuyển sang project khác thì các thay đổi chưa lưu sẽ **mất**. Bấm Hủy rồi bấm 💾 Lưu kịch bản nếu muốn giữ lại.`,
      'Bỏ thay đổi và chuyển project', async () => go());
  }

  $('#new-project-form').addEventListener('submit', e => {
    e.preventDefault();
    const input = $('#new-project-name');
    busy($('#new-project-form button'), async () => {
      const language = $('#new-project-lang').value;
      const r = await api('POST', '/api/projects', { name: input.value, language });
      input.value = '';
      S.projects = r.projects;
      if (r.languages) S.languages = r.languages;
      toast(`Đã tạo project ${r.name}` + (language === 'th' ? ' (tiếng Thái).' : '.'));
      changeProject(r.name, () => showTab('script'));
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
    T.loaded = false;
    if (S.tab === 'thumb' && window.storytoonThumb) window.storytoonThumb();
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
  async function saveScript(btn) {
    if (!S.project) { toast('Chưa chọn project.', true); return; }
    if (Object.keys(S.jobs).length || S.starting) return;
    const text = $('#script-text').value;
    S.starting = true;
    try {
      await busy(btn, async () => {
        await api('PUT', P() + '/script', { text });
        S.scriptSaved = text;
        toast('Đã lưu kịch bản.');
      });
    } finally { S.starting = false; }
  }
  $('#script-save').addEventListener('click', e => saveScript(e.currentTarget));
  $('#script-break').addEventListener('click', e => startBreakdown(e.currentTarget));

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
    S.targets = r.targets; S.missingTargets = missing;
    try { S.voiceCast = await api('GET', P() + '/voices'); } catch (e) { S.voiceCast = null; }
    if (epoch !== S.epoch) return;
    renderTargets();
    await showCurrent();
  }
  // Nhân vật có giọng chọn riêng: thêm 🎙 cạnh tên trong danh sách
  function castOf(target) {
    if (!S.voiceCast || !target || !target.startsWith('c:')) return null;
    return S.voiceCast.characters.find(c => c.id === target.slice(2)) || null;
  }
  function renderTargets() {
    const ts = S.targets || [];
    $('#target-list').innerHTML = ts.length ? ts.map((x, i) => {
      const c = castOf(x.id);
      const mic = c && (c.voice || c.stale) ? ' <span class="mic" title="Giọng chọn riêng">🎙</span>' : '';
      return `<li data-id="${esc(x.id)}" class="${x.id === S.target ? 'on' : ''} ${S.missingTargets.has(i) ? 'missing' : ''}">${esc(x.label)}${mic}</li>`;
    }).join('') : '<li class="empty">Chưa có storyboard. Hãy tách kịch bản trước.</li>';
  }
  function showVoice() {
    const c = castOf(S.target), row = $('#voice-row');
    row.hidden = !c;
    if (!c) return;
    const vc = S.voiceCast;
    // giọng của ngôn ngữ project, gom nhóm CapCut / Edge
    $('#char-voice').innerHTML = `<option value="">Mặc định (AI chọn) — ${esc(c.auto)}</option>` + optionsHtml(vc.choices);
    $('#char-voice').value = c.voice || '';
    $('#char-voice').disabled = !!Object.keys(S.jobs).length;
    $('#char-voice-note').textContent = c.stale
      ? '⚠️ Giọng đã chọn không có trong bộ đọc / ngôn ngữ hiện tại — đang dùng mặc định. Hãy chọn lại.'
      : c.voice ? 'Giọng chọn riêng — luôn dùng giọng này khi lồng tiếng.'
        : 'Mặc định: AI chọn theo giới tính / tuổi của nhân vật và giọng nam / nữ trong Cài đặt.';
  }
  $('#char-voice').addEventListener('change', async e => {
    const c = castOf(S.target);
    if (!c) return;
    const sel = e.currentTarget;
    sel.disabled = true;
    try {
      const r = await api('POST', P() + '/voices', { character: c.id, voice: sel.value });
      S.voiceCast = r;
      toast(r.message);
    } catch (err) { toast(err.message, true); }
    sel.disabled = false;
    renderTargets(); showVoice();
  });
  $('#char-voice-play').addEventListener('click', e => busy(e.currentTarget, async () => {
    const c = castOf(S.target), vc = S.voiceCast;
    if (!c || !vc) return;
    let voice = $('#char-voice').value;
    if (!voice) {   // mặc định: phát giọng gốc AI đang chọn (không kèm lệch cao độ)
      const auto = vc.choices.find(o => c.auto.startsWith(o.label));
      voice = auto ? auto.value : '';
    }
    if (!voice) throw new Error('Không xác định được giọng để nghe thử.');
    const r = await api('POST', '/api/voice-preview', { engine: vc.engine, language: vc.language, rate: vc.rate,
                                                      role: 'male', male: voice });
    const a = $('#char-voice-audio');
    a.src = r.url;
    a.play().catch(() => {});
  }));
  async function showCurrent() {
    const img = $('#current-img');
    $('#change-asset').disabled = !S.target || !!Object.keys(S.jobs).length;
    showVoice();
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

  $('#final-export').addEventListener('click', e => busy(e.currentTarget, async () => {
    if (!S.project) throw new Error('Chưa chọn project.');
    const r = await api('POST', P() + '/final/export');
    toast(r.message);
  }));

  // ------------------------------------------------------------------ Thư mục lưu phim / thumbnail
  const OUTDIR_TITLE = { video: 'Chọn thư mục lưu phim', thumb: 'Chọn thư mục lưu thumbnail' };
  let folderSeq = 0;
  const folderWaits = new Map();
  if (window.chrome && window.chrome.webview) {
    window.chrome.webview.addEventListener('message', e => {
      const m = e.data;
      if (!m || m.type !== 'folder' || !folderWaits.has(m.id)) return;
      folderWaits.get(m.id)(m.path || null);
      folderWaits.delete(m.id);
    });
  }
  /** Hộp thoại chọn thư mục của Windows (qua cửa sổ desktop). Ngoài app desktop: nhập đường dẫn. */
  function pickFolder(title, initial) {
    if (window.storytoonHost && window.storytoonHost.pickFolder && window.chrome && window.chrome.webview) {
      const id = 'f' + (++folderSeq);
      return new Promise(ok => {
        folderWaits.set(id, ok);
        window.chrome.webview.postMessage(`storytoon:pick-folder|${id}|${title.replace(/\|/g, ' ')}|${initial || ''}`);
      });
    }
    const typed = window.prompt(title + ' (dán đường dẫn đầy đủ, ví dụ D:\\Video\\StoryToon):', initial || '');
    return Promise.resolve(typed && typed.trim() ? typed.trim() : null);
  }
  function showOutdirs(st) {
    $$('.outdir').forEach(card => {
      const v = st[card.dataset.kind] || '';
      $('.outdir-path', card).value = v;
      $('.outdir-path', card).title = v || 'Trong thư mục project';
      $('[data-act=default]', card).disabled = !v;
    });
    $('#final-export').hidden = !st.video;
  }
  async function loadOutdirs() { showOutdirs(await api('GET', '/api/output-folders')); }
  $$('.outdir').forEach(card => card.addEventListener('click', e => {
    const b = e.target.closest('button[data-act]');
    if (!b) return;
    const kind = card.dataset.kind;
    busy(b, async () => {
      if (b.dataset.act === 'open') {
        if (!S.project) throw new Error('Chưa chọn project.');
        await api('POST', P() + '/output-folders/open', { kind });
        return;
      }
      let path = '';
      if (b.dataset.act === 'pick') {
        path = await pickFolder(OUTDIR_TITLE[kind], $('.outdir-path', card).value);
        if (path === null) return;                     // bấm Huỷ
      }
      const r = await api('POST', '/api/output-folders', { kind, path });
      showOutdirs(r);
      toast(r.message);
    });
  }));

  // ------------------------------------------------------------------ Tài khoản & Cài đặt
  let gptTimer = null;
  function renderGptAccounts(rows) {
    const ul = $('#gpt-accounts');
    if (!ul) return;
    ul.innerHTML = (rows || []).map(a => {
      const state = a.logging_in ? '⏳ đang chờ đăng nhập…'
        : !a.connected ? '⚠️ chưa đăng nhập / cần đăng nhập lại'
        : a.limited ? '⏳ ' + a.limited_text
        : '✅ sẵn sàng';
      const who = a.label || (a.connected ? 'đã kết nối' : 'ô trống');
      return `<li class="${a.active ? 'on' : ''}" data-slot="${esc(a.id)}">
        <span class="who"><b>#${a.index}</b> ${esc(who)}${a.active ? ' · <b>đang dùng trước</b>' : ''}${a.duplicate ? ' · ⚠️ trùng' : ''}</span>
        <span class="state">${esc(state)}</span>
        <span class="acts">
          ${a.connected && !a.active ? '<button type="button" data-act="active">Dùng trước</button>' : ''}
          <button type="button" data-act="login">${a.connected ? 'Đăng nhập lại' : 'Đăng nhập'}</button>
          <button type="button" data-act="remove" class="danger">${a.id === '1' ? 'Đăng xuất' : 'Xoá'}</button>
        </span></li>`;
    }).join('');
  }
  async function refreshGpt() {
    const r = await api('GET', '/api/gpt');
    $('#gpt-status').innerHTML = md(r.status);
    $('#gpt-account').innerHTML = md(r.header);
    renderGptAccounts(r.accounts);
    setGptWarning(!!r.connected);
    return r;
  }
  // Banner "Cần cài đặt" bám theo trạng thái GPT mới nhất (lần kiểm tra lúc mở app có thể lỗi tạm thời)
  const GPT_TODO = 'Chưa kết nối ChatGPT — bấm Đăng nhập ChatGPT (OAuth).';
  function setGptWarning(ok) {
    const w = $('#setup-warning');
    if (!w) return;
    S.todo = (S.todo || []).filter(t => !/ChatGPT/.test(t));
    if (!ok) S.todo.push(GPT_TODO);
    S.setupOk = !S.todo.length;
    w.innerHTML = S.todo.length ? '<b>Cần cài đặt:</b> ' + esc(S.todo.join(' · ')) : '';
    w.hidden = !S.todo.length;
  }
  function stopGptPoll() { if (gptTimer) { clearInterval(gptTimer); gptTimer = null; } }
  function pollGptLogin() {
    stopGptPoll();
    const deadline = Date.now() + 600000;
    let inflight = false;
    gptTimer = setInterval(async () => {
      if (inflight) return;
      inflight = true;
      try {
        const s = await refreshGpt();
        if (!(s.accounts || []).some(a => a.logging_in) || Date.now() > deadline) stopGptPoll();
      } catch (err) { /* thử lại nhịp sau */ }
      finally { inflight = false; }
    }, 5000);
  }
  $('#gpt-add').addEventListener('click', e => busy(e.currentTarget, async () => {
    const r = await api('POST', '/api/gpt/add');
    $('#gpt-status').innerHTML = md(r.status);
    await refreshGpt().catch(() => {});
    pollGptLogin();
  }));
  $('#gpt-accounts').addEventListener('click', e => {
    const b = e.target.closest('button[data-act]');
    if (!b) return;
    const slot = b.closest('li').dataset.slot;
    const act = b.dataset.act;
    busy(b, async () => {
      if (act === 'remove' && !confirm('Đăng xuất tài khoản ChatGPT này khỏi app?')) return;
      const path = { active: '/api/gpt/active', login: '/api/gpt/login', remove: '/api/gpt/remove' }[act];
      const r = await api('POST', path, { slot });
      if (act === 'login') { $('#gpt-status').innerHTML = md(r.status); pollGptLogin(); }
      else toast(r.status);
      await refreshGpt();
    });
  });
  $('#gpt-login').addEventListener('click', e => busy(e.currentTarget, async () => {
    const r = await api('POST', '/api/gpt/login');
    $('#gpt-status').innerHTML = md(r.status);
    await refreshGpt().catch(() => {});
    pollGptLogin();
  }));
  $('#gpt-check').addEventListener('click', e => busy(e.currentTarget, refreshGpt));
  $('#gpt-logout').addEventListener('click', e => busy(e.currentTarget, async () => {   // tài khoản đang dùng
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
  async function loadSettings(language) {
    const s = await api('GET', '/api/settings' + (language ? '?language=' + encodeURIComponent(language) : ''));
    fillSelect($('#engine'), s.engines, s.engine);
    fillSelect($('#language'), s.languages, s.language);
    applyVoices(s);
    $('#rate').value = s.rate; $('#watermark').value = s.watermark;
  }
  // Đổi ngôn ngữ: nạp bộ giọng đã lưu của ngôn ngữ đó (mỗi ngôn ngữ một bộ giọng + tốc độ riêng)
  $('#language').addEventListener('change', async () => {
    try { await loadSettings($('#language').value); } catch (e) { toast(e.message, true); }
  });
  // Đổi bộ lọc nguồn: chỉ lọc danh sách, giữ giọng đang chọn nếu còn trong danh sách
  $('#engine').addEventListener('change', async () => {
    const b = voiceBody();
    const q = new URLSearchParams({ engine: b.engine, language: b.language, narrator: b.narrator, male: b.male, female: b.female });
    try { applyVoices(await api('GET', '/api/voices?' + q)); } catch (e) { toast(e.message, true); }
  });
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

  // ------------------------------------------------------------------ Thumbnail YouTube
  // Lớp: nền (bg) + các nhân vật (ảnh PNG nền trong suốt do backend vẽ). Toạ độ trên khung 1280×720:
  // x, y = tâm ảnh; s = px khung / px ảnh. Ảnh lưu = đúng những gì thấy trên canvas (trừ đường gợi ý).
  const TW = 1280, TH = 720;
  const ROLE_LABEL = { main: 'nhân vật chính', support: 'phụ', victim: 'nạn nhân' };
  const cv = $('#thumb-canvas'), ctx = cv.getContext('2d');
  Object.assign(T, { token: 0, sug: null, choices: null, bg: null, layers: [], sel: null, layout: 'hero',
                     ref: 1200, outlineCache: new Map(), alpha: new Map(), drag: null });

  function thumbOpts() {
    return { dark: +$('#thumb-dark').value, blur: +$('#thumb-blur').value, sat: +$('#thumb-sat').value,
             vig: $('#thumb-vig').checked, stroke: $('#thumb-stroke').value, strokeW: +$('#thumb-stroke-w').value,
             glow: $('#thumb-glow').checked };
  }
  function setThumbOpts(o) {
    if (!o) return;
    if (o.dark !== undefined) $('#thumb-dark').value = o.dark;
    if (o.blur !== undefined) $('#thumb-blur').value = o.blur;
    if (o.sat !== undefined) $('#thumb-sat').value = o.sat;
    if (o.vig !== undefined) $('#thumb-vig').checked = !!o.vig;
    if (o.stroke !== undefined) $('#thumb-stroke').value = o.stroke;
    if (o.strokeW !== undefined) $('#thumb-stroke-w').value = o.strokeW;
    if (o.glow !== undefined) $('#thumb-glow').checked = !!o.glow;
  }
  function setLayoutBtn(name) {
    T.layout = name;
    $$('#thumb-layout button').forEach(b => b.classList.toggle('on', b.dataset.v === name));
  }
  function loadImg(url) {
    return new Promise((ok, bad) => {
      const im = new Image();
      im.onload = () => ok(im);
      im.onerror = () => bad(new Error('Không tải được ảnh lớp thumbnail.'));
      im.src = url;
    });
  }

  // ---- danh sách nhân vật
  function renderThumbChars(chars) {
    const acts = T.choices.actions, exps = T.choices.expressions;
    const opt = (list, v) => list.map(o => `<option value="${esc(o.value)}" ${o.value === v ? 'selected' : ''}>${esc(o.label)}</option>`).join('');
    $('#thumb-chars').innerHTML = chars.map(c => `<div class="thumb-char ${c.on ? 'on' : ''}" data-id="${esc(c.id)}">
      <label class="who"><input type="checkbox" ${c.on ? 'checked' : ''}> ${esc(c.name)}
        <span class="role">${esc(ROLE_LABEL[c.role] || '')} · ${c.shots} shot</span></label>
      <div class="opts"><select data-k="action" title="Động tác">${opt(acts, c.action)}</select>
        <select data-k="expression" title="Biểu cảm">${opt(exps, c.expression)}</select></div></div>`).join('')
      || '<div class="muted">Chưa có nhân vật nào đã gán asset.</div>';
  }
  function thumbSelection() {
    return $$('#thumb-chars .thumb-char').map(el => ({
      id: el.dataset.id, on: $('input', el).checked,
      action: $('select[data-k=action]', el).value, expression: $('select[data-k=expression]', el).value }));
  }
  let rebuildTimer = null;
  $('#thumb-chars').addEventListener('change', e => {
    const row = e.target.closest('.thumb-char');
    if (row && e.target.type === 'checkbox') row.classList.toggle('on', e.target.checked);
    clearTimeout(rebuildTimer);
    rebuildTimer = setTimeout(() => buildThumb({ keep: true }).catch(err => toast(err.message, true)), 250);
  });
  $('#thumb-loc').addEventListener('change', () => buildThumb({ keep: true }).catch(err => toast(err.message, true)));
  $('#thumb-build').addEventListener('click', e => busy(e.currentTarget, () => buildThumb({ keep: false })));

  // ---- tải tab
  async function loadThumb() {
    if (!S.project) return;
    const token = ++T.token, epoch = S.epoch;
    T.loaded = true;
    $('#thumb-saved').textContent = '';
    let r;
    try { r = await api('GET', P() + '/thumbnail'); }
    catch (e) { T.loaded = false; toast(e.message, true); return; }
    if (token !== T.token || epoch !== S.epoch) return;
    $('#thumb-msg').textContent = r.ok ? '' : '⚠️ ' + r.message;
    T.layers = []; T.bg = null; T.sel = null;
    if (!r.ok) { $('#thumb-chars').innerHTML = ''; $('#thumb-loc').innerHTML = ''; drawThumb(); return; }
    T.sug = r.suggest; T.choices = r.choices;
    const st = r.state && r.state.version === 1 ? r.state : null;
    let chars = r.suggest.characters;
    if (st && Array.isArray(st.characters)) {     // khôi phục lựa chọn đã lưu (nhân vật còn trong truyện)
      const saved = new Map(st.characters.map(c => [c.id, c]));
      chars = chars.map(c => saved.has(c.id) ? { ...c, ...saved.get(c.id) } : { ...c, on: false });
    }
    fillSelect($('#thumb-loc'), r.suggest.locations.map((l, i) => ({ value: l.id, label: (i === 0 ? '⭐ ' : '') + l.name })),
               st && r.suggest.locations.some(l => l.id === st.location) ? st.location : r.suggest.location);
    renderThumbChars(chars);
    setThumbOpts(st ? st.opts : { dark: r.suggest.layout === 'mystery' ? 45 : 35 });
    setLayoutBtn(st ? st.layout || r.suggest.layout : r.suggest.layout);
    if (r.saved) $('#thumb-saved').textContent = 'Thumbnail đã lưu: ' + r.saved_path;
    await buildThumb({ restore: st }).catch(e => toast(e.message, true));
  }
  window.storytoonThumb = () => { loadThumb(); };

  async function buildThumb({ keep = false, restore = null } = {}) {
    if (!S.project || !T.sug) return;
    const token = ++T.token, epoch = S.epoch;
    const sel = thumbSelection().filter(c => c.on);
    $('#thumb-sel').textContent = 'Đang vẽ các lớp…';
    $('#thumb-build').disabled = true;
    let r;
    try { r = await api('POST', P() + '/thumbnail/layers', { location: $('#thumb-loc').value, characters: sel }); }
    finally { $('#thumb-build').disabled = false; }
    const [bgImg, ...charImgs] = await Promise.all([r.background.url, ...r.characters.map(c => c.url)].map(loadImg));
    if (token !== T.token || epoch !== S.epoch) return;
    T.ref = r.ref_height || 1200;
    const old = new Map(T.layers.map(l => [l.id, l]));
    const roles = new Map(T.sug.characters.map(c => [c.id, c.role]));
    const prevBg = T.bg;
    T.bg = { img: bgImg, w: bgImg.naturalWidth, h: bgImg.naturalHeight, x: TW / 2, y: TH / 2, s: 1 };
    T.layers = r.characters.map((c, i) => ({ id: c.id, name: c.name, img: charImgs[i], w: charImgs[i].naturalWidth,
      h: charImgs[i].naturalHeight, lying: c.lying, role: roles.get(c.id) || 'support', x: TW / 2, y: TH / 2, s: 1,
      flip: false, sil: false }));
    T.outlineCache.clear();
    if (restore && Array.isArray(restore.layers)) {
      const pos = new Map(restore.layers.map((l, i) => [l.id, { ...l, z: i }]));
      T.layers.forEach(l => { if (pos.has(l.id)) Object.assign(l, pick(pos.get(l.id))); });
      T.layers.sort((a, b) => (pos.get(a.id)?.z ?? 99) - (pos.get(b.id)?.z ?? 99));
      if (restore.bg) Object.assign(T.bg, pick(restore.bg));
      const fresh = T.layers.filter(l => !pos.has(l.id));
      if (fresh.length) applyLayout(T.layout, fresh);
    } else if (keep && old.size) {
      if (prevBg && prevBg.img.src === bgImg.src) Object.assign(T.bg, pick(prevBg));
      const fresh = [];
      T.layers.forEach(l => {
        const o = old.get(l.id);
        // giữ chỗ cũ; đổi động tác (đứng <-> nằm) thì kích thước ảnh khác -> giữ tỉ lệ so với chiều cao tham chiếu
        if (o && o.lying === l.lying) Object.assign(l, { x: o.x, y: o.y + (o.h - l.h) * o.s / 2, s: o.s, flip: o.flip, sil: o.sil });
        else if (o) Object.assign(l, { x: o.x, y: o.y, s: o.s, flip: o.flip, sil: o.sil });
        else fresh.push(l);
      });
      const order = [...old.keys()];
      T.layers.sort((a, b) => (order.indexOf(a.id) + 1 || 99) - (order.indexOf(b.id) + 1 || 99));
      if (fresh.length) applyLayout(T.layout, fresh);
    } else {
      applyLayout(T.layout);
    }
    clampBg();
    T.sel = T.layers.find(l => l.id === (T.sel && T.sel.id)) || null;
    updateSelUi();
    drawThumb();
    cv.dataset.built = String(token);
  }
  function pick(o) {
    const out = {};
    ['x', 'y', 's', 'flip', 'sil'].forEach(k => { if (o[k] !== undefined) out[k] = o[k]; });
    return out;
  }

  // ---- bố cục mẫu
  function coverBg() {
    if (!T.bg) return;
    T.bg.s = Math.max(TW / T.bg.w, TH / T.bg.h);
    T.bg.x = TW / 2; T.bg.y = TH / 2;
  }
  function clampBg() {
    const b = T.bg;
    if (!b) return;
    b.s = Math.max(b.s, TW / b.w, TH / b.h);
    const hw = b.w * b.s / 2, hh = b.h * b.s / 2;
    b.x = Math.min(hw, Math.max(TW - hw, b.x));
    b.y = Math.min(hh, Math.max(TH - hh, b.y));
  }
  /** Xếp các lớp theo bố cục mẫu. `only`: chỉ xếp những lớp này (nhân vật mới thêm). */
  function applyLayout(name, only = null) {
    const U = TH / T.ref;                     // tỉ lệ để người lớn cao đúng 1 khung
    const all = T.layers;
    const standing = all.filter(l => !l.lying), lying = all.filter(l => l.lying);
    standing.sort((a, b) => (a.role === 'main' ? -1 : 0) - (b.role === 'main' ? -1 : 0));
    const plan = new Map();                   // lớp -> {cx (phần khung), top hoặc bottom, hệ số f, tuỳ chọn}
    // P: người đứng, đặt theo đỉnh đầu; L: người nằm, đặt theo mép dưới
    const P = (l, cx, top, f, extra = {}) => plan.set(l, { cx, top, f, ...extra });   // eslint-disable-line no-shadow
    const L = (l, cx, bottom, f, extra = {}) => plan.set(l, { cx, bottom, f, ...extra });
    const z = [];                             // thứ tự vẽ: đầu = sau cùng
    if (name === 'duel') {
      if (standing[0]) P(standing[0], 0.24, 0.04, 1.4, { flip: false });
      if (standing[1]) P(standing[1], 0.76, 0.04, 1.4, { flip: true });
      standing.slice(2).forEach((l, i) => P(l, [0.5, 0.38, 0.62][i % 3], 0.2 + 0.03 * i, 0.88));
      lying.forEach((l, i) => L(l, 0.5 + 0.1 * i, 1.04, 1.0));
      z.push(...standing.slice(2), ...standing.slice(0, 2), ...lying);
    } else if (name === 'group') {
      const slots = [[0.5, 0.04, 1.25], [0.29, 0.12, 1.08], [0.71, 0.12, 1.08], [0.12, 0.2, 0.95], [0.88, 0.2, 0.95]];
      standing.forEach((l, i) => { const s = slots[i] || [0.5, 0.25, 0.8]; P(l, s[0], s[1], s[2]); });
      lying.forEach((l, i) => L(l, 0.5 + 0.12 * i, 1.05, 0.9));
      z.push(...standing.slice().reverse(), ...lying);
    } else if (name === 'mystery') {
      if (lying.length) {
        lying.forEach((l, i) => L(l, 0.55 - 0.08 * i, 1.03 + 0.04 * i, 1.15));
        if (standing[0]) P(standing[0], 0.2, 0.05, 1.3);
        if (standing[1]) P(standing[1], 0.82, 0.0, 1.5, { sil: true });
        standing.slice(2).forEach((l, i) => P(l, [0.62, 0.42][i % 2], 0.14, 0.95, { sil: true }));
        z.push(...standing.slice(2), standing[1], standing[0], ...lying.slice().reverse());
      } else {
        if (standing[0]) P(standing[0], 0.28, 0.04, 1.4);
        if (standing[1]) P(standing[1], 0.74, 0.0, 1.6, { sil: true });
        standing.slice(2).forEach((l, i) => P(l, [0.52, 0.9][i % 2], 0.16, 0.95, { sil: true }));
        z.push(...standing.slice(1), standing[0]);
      }
    } else {                                   // hero: nhân vật chính to bên trái, người khác lùi sau bên phải
      if (standing[0]) P(standing[0], 0.3, 0.03, 1.55);
      standing.slice(1).forEach((l, i) => P(l, [0.66, 0.84, 0.5][i % 3], [0.16, 0.2, 0.24][i % 3], [1.05, 0.95, 0.9][i % 3]));
      lying.forEach((l, i) => L(l, 0.64 - 0.1 * i, 1.03, 1.0));
      z.push(...standing.slice(1).reverse(), ...lying, standing[0]);
    }
    for (const [l, p] of plan) {
      if (only && !only.includes(l)) continue;
      l.s = p.f * U;
      l.x = p.cx * TW;
      l.y = p.bottom !== undefined ? p.bottom * TH - l.h * l.s / 2 : p.top * TH + l.h * l.s / 2;
      l.flip = p.flip !== undefined ? p.flip : (p.cx > 0.5);    // quay mặt vào giữa khung
      l.sil = !!p.sil;
    }
    if (!only) {
      const order = z.filter(Boolean);
      T.layers.sort((a, b) => order.indexOf(a) - order.indexOf(b));
      coverBg();
    }
  }
  $('#thumb-layout').addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b || !T.layers) return;
    setLayoutBtn(b.dataset.v);
    applyLayout(b.dataset.v);
    T.outlineCache.clear();
    drawThumb();
  });
  ['#thumb-dark', '#thumb-blur', '#thumb-sat', '#thumb-vig', '#thumb-stroke', '#thumb-stroke-w', '#thumb-glow']
    .forEach(id => $(id).addEventListener('input', () => drawThumb()));

  // ---- vẽ
  /** Ảnh nhân vật đã có viền màu (và tô đen nếu là bóng đen); viền tính theo px khung nên phụ thuộc tỉ lệ. */
  function outlined(l, o) {
    const pad = o.stroke ? Math.max(1, Math.round(o.strokeW / l.s * 2) / 2) : 0;
    const key = `${l.id}|${l.img.src}|${o.stroke}|${pad}|${l.sil}`;
    let c = T.outlineCache.get(key);
    if (c) return c;
    c = document.createElement('canvas');
    c.width = l.w + 2 * pad; c.height = l.h + 2 * pad;
    const g = c.getContext('2d');
    if (pad) {
      const n = 24;
      for (let i = 0; i < n; i++) {
        const a = i / n * Math.PI * 2;
        g.drawImage(l.img, pad + Math.cos(a) * pad, pad + Math.sin(a) * pad);
      }
      g.globalCompositeOperation = 'source-in';
      g.fillStyle = o.stroke;
      g.fillRect(0, 0, c.width, c.height);
      g.globalCompositeOperation = 'source-over';
    }
    if (l.sil) {
      const t = document.createElement('canvas');
      t.width = l.w; t.height = l.h;
      const tg = t.getContext('2d');
      tg.drawImage(l.img, 0, 0);
      tg.globalCompositeOperation = 'source-in';
      tg.fillStyle = '#0a0c11';
      tg.fillRect(0, 0, l.w, l.h);
      g.drawImage(t, pad, pad);
    } else {
      g.drawImage(l.img, pad, pad);
    }
    c.pad = pad;
    for (const k of T.outlineCache.keys()) if (k.startsWith(l.id + '|')) T.outlineCache.delete(k);
    T.outlineCache.set(key, c);
    return c;
  }
  /** Nền đã chỉnh (tối / mờ / màu / viền tối), nhớ lại tới khi nền hoặc tuỳ chọn nền đổi. */
  function bgPlate(o) {
    const b = T.bg;
    const key = b ? `${b.img.src}|${b.x}|${b.y}|${b.s}|${o.dark}|${o.blur}|${o.sat}|${o.vig}` : 'none';
    if (T.plate && T.plate.key === key) return T.plate;
    const c = T.plate && T.plate.width === TW ? T.plate : document.createElement('canvas');
    c.width = TW; c.height = TH;
    const g = c.getContext('2d');
    g.fillStyle = '#000';
    g.fillRect(0, 0, TW, TH);
    if (b) {
      g.filter = `blur(${o.blur}px) brightness(${(100 - o.dark) / 100}) saturate(${o.sat / 100})`;
      g.drawImage(b.img, b.x - b.w * b.s / 2, b.y - b.h * b.s / 2, b.w * b.s, b.h * b.s);
      g.filter = 'none';
    }
    if (o.vig) {
      const r = g.createRadialGradient(TW / 2, TH / 2, TH * 0.35, TW / 2, TH / 2, TW * 0.62);
      r.addColorStop(0, 'rgba(0,0,0,0)');
      r.addColorStop(1, 'rgba(0,0,0,0.72)');
      g.fillStyle = r;
      g.fillRect(0, 0, TW, TH);
    }
    c.key = key;
    T.plate = c;
    return c;
  }
  function composeThumb(g) {
    const o = thumbOpts();
    g.save();
    g.drawImage(bgPlate(o), 0, 0);
    for (const l of T.layers) {
      const im = outlined(l, o);
      g.save();
      g.translate(l.x, l.y);
      g.scale(l.flip ? -l.s : l.s, l.s);
      if (o.glow) {
        g.shadowColor = l.sil ? 'rgba(0,0,0,0.5)' : 'rgba(0,0,0,0.65)';
        g.shadowBlur = 28;
        g.shadowOffsetY = 10;
      }
      g.drawImage(im, -l.w / 2 - im.pad, -l.h / 2 - im.pad);
      g.restore();
    }
    g.restore();
  }
  /** Chỉ trên màn hình chỉnh sửa, không có trong ảnh lưu. */
  function drawGuides(g) {
    // vùng YouTube đè thời lượng video (góc dưới phải)
    g.save();
    g.strokeStyle = 'rgba(255,255,255,0.55)';
    g.setLineDash([6, 5]);
    g.lineWidth = 2;
    const zx = TW - 150, zy = TH - 62, zw = 140, zh = 52;
    g.strokeRect(zx, zy, zw, zh);
    g.beginPath();
    g.rect(zx, zy, zw, zh);
    g.clip();
    g.setLineDash([]);
    g.strokeStyle = 'rgba(255,255,255,0.22)';
    for (let x = zx - zh; x < zx + zw; x += 12) { g.moveTo(x, zy + zh); g.lineTo(x + zh, zy); }
    g.stroke();
    g.restore();
    if (T.sel) {
      const l = T.sel;
      g.save();
      g.strokeStyle = '#bbee8d';
      g.lineWidth = 2;
      g.setLineDash([8, 6]);
      g.strokeRect(l.x - l.w * l.s / 2, l.y - l.h * l.s / 2, l.w * l.s, l.h * l.s);
      g.restore();
    }
  }
  let drawQueued = false;
  function drawThumb() {
    if (drawQueued) return;
    drawQueued = true;
    requestAnimationFrame(() => {
      drawQueued = false;
      composeThumb(ctx);
      const m = $('#thumb-mini').getContext('2d');
      m.imageSmoothingQuality = 'high';
      m.drawImage(cv, 0, 0, 168, 94);        // bản nhỏ: trước khi vẽ đường gợi ý
      drawGuides(ctx);
    });
  }

  // ---- chọn, kéo thả, phóng to
  function toCanvas(e) {
    const r = cv.getBoundingClientRect();
    return [(e.clientX - r.left) * TW / r.width, (e.clientY - r.top) * TH / r.height];
  }
  function alphaAt(l, lx, ly) {
    let a = T.alpha.get(l.img.src);
    if (!a) {
      const c = document.createElement('canvas');
      c.width = l.w; c.height = l.h;
      const g = c.getContext('2d', { willReadFrequently: true });
      g.drawImage(l.img, 0, 0);
      a = g.getImageData(0, 0, l.w, l.h).data;
      T.alpha.set(l.img.src, a);
    }
    return a[(Math.floor(ly) * l.w + Math.floor(lx)) * 4 + 3];
  }
  function hit(px, py) {
    for (let i = T.layers.length - 1; i >= 0; i--) {
      const l = T.layers[i];
      let lx = (px - l.x) / l.s, ly = (py - l.y) / l.s;
      if (l.flip) lx = -lx;
      lx += l.w / 2; ly += l.h / 2;
      if (lx >= 0 && ly >= 0 && lx < l.w && ly < l.h && alphaAt(l, lx, ly) > 24) return l;
    }
    return null;
  }
  function updateSelUi() {
    const l = T.sel;
    $('#thumb-sel').textContent = l ? 'Đang chọn: ' + l.name : 'Bấm vào một nhân vật để chọn.';
    $$('.thumb-tools button').forEach(b => { b.disabled = !l; });
    $('.thumb-tools [data-act=flip]').classList.toggle('on', !!(l && l.flip));
    $('.thumb-tools [data-act=sil]').classList.toggle('on', !!(l && l.sil));
  }
  cv.addEventListener('pointerdown', e => {
    if (!T.bg) return;
    const [px, py] = toCanvas(e);
    const l = hit(px, py);
    T.sel = l;
    updateSelUi();
    const obj = l || T.bg;
    T.drag = { obj, dx: px - obj.x, dy: py - obj.y };
    cv.setPointerCapture(e.pointerId);
    cv.classList.add('dragging');
    drawThumb();
  });
  cv.addEventListener('pointermove', e => {
    if (!T.drag) return;
    const [px, py] = toCanvas(e);
    T.drag.obj.x = px - T.drag.dx;
    T.drag.obj.y = py - T.drag.dy;
    if (T.drag.obj === T.bg) clampBg();
    drawThumb();
  });
  const endDrag = () => { T.drag = null; cv.classList.remove('dragging'); };
  cv.addEventListener('pointerup', endDrag);
  cv.addEventListener('pointercancel', endDrag);
  cv.addEventListener('wheel', e => {
    if (!T.bg) return;
    e.preventDefault();
    const [px, py] = toCanvas(e);
    const obj = hit(px, py) || T.bg;
    const f = Math.exp(-e.deltaY * 0.0015);
    const ns = Math.min(Math.max(obj.s * f, obj === T.bg ? 0 : 0.05), 6);
    const k = ns / obj.s;
    obj.x = px + (obj.x - px) * k;
    obj.y = py + (obj.y - py) * k;
    obj.s = ns;
    if (obj === T.bg) clampBg();
    drawThumb();
  }, { passive: false });
  $('.thumb-tools').addEventListener('click', e => {
    const b = e.target.closest('button[data-act]');
    const l = T.sel;
    if (!b || !l) return;
    const i = T.layers.indexOf(l);
    if (b.dataset.act === 'flip') l.flip = !l.flip;
    else if (b.dataset.act === 'sil') l.sil = !l.sil;
    else if (b.dataset.act === 'up' && i < T.layers.length - 1) T.layers.splice(i + 1, 0, ...T.layers.splice(i, 1));
    else if (b.dataset.act === 'down' && i > 0) T.layers.splice(i - 1, 0, ...T.layers.splice(i, 1));
    else if (b.dataset.act === 'remove') {
      T.layers.splice(i, 1);
      const row = $(`#thumb-chars .thumb-char[data-id="${CSS.escape(l.id)}"]`);
      if (row) { $('input', row).checked = false; row.classList.remove('on'); }
      T.sel = null;
    }
    updateSelUi();
    drawThumb();
  });
  updateSelUi();

  // ---- lưu
  $('#thumb-save').addEventListener('click', e => busy(e.currentTarget, async () => {
    if (!S.project || !T.bg) throw new Error('Chưa có ảnh thumbnail để lưu.');
    const out = document.createElement('canvas');
    out.width = TW; out.height = TH;
    composeThumb(out.getContext('2d'));
    const state = { version: 1, location: $('#thumb-loc').value, layout: T.layout, opts: thumbOpts(),
                    characters: thumbSelection(), bg: pick(T.bg),
                    layers: T.layers.map(l => ({ id: l.id, ...pick(l) })) };
    const r = await api('POST', P() + '/thumbnail/save', { image: out.toDataURL('image/jpeg', 0.92), state });
    $('#thumb-saved').textContent = r.message;
    toast(r.message);
  }));

  // ------------------------------------------------------------------ khởi động
  async function init() {
    let st;
    try { st = await api('GET', '/api/state'); }
    catch (e) { toast(e.message, true); return; }
    S.projects = st.projects; S.steps = st.steps; S.setupOk = st.setup_ok; S.todo = [...(st.todo || [])];
    S.languages = st.languages || {};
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
    loadOutdirs().catch(e => toast(e.message, true));
    refreshGpt().catch(() => { $('#gpt-account').textContent = '🤖 Tài khoản GPT: không kiểm tra được'; });
  }
  init();
})();
