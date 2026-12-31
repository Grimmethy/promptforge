/* PromptForge Studio — SPA */
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const el = (t, a = {}, kids = []) => {
  const n = document.createElement(t);
  for (const [k, v] of Object.entries(a)) {
    if (k === 'class') n.className = v;
    else if (k === 'html') n.innerHTML = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v);
  }
  for (const c of [].concat(kids)) n.append(c);
  return n;
};
const toast = m => { const t = $('#toast'); t.textContent = m; t.classList.add('on'); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('on'), 2200); };

let PRESETS = null;
let editor = null;
let lastLibFrame = null;   // last library pose loaded, for seeding the editor

// ---- sampler fields follow the model family (SDXL numbers would ruin Krea 2 Turbo): the logic lives in model-defaults.js ----
const _SAMPLER_IDS = ['cfg', 'steps', 'sampler', 'scheduler'];
let _prevModel = '', _famStash = {};
const currentSampler = () => Object.fromEntries(_SAMPLER_IDS.map(k => [k, $('#' + k).value]));
const setSampler = v => { for (const k of _SAMPLER_IDS) $('#' + k).value = v[k]; };
function onModelChange() {
  const r = PFModelDefaults.swap(_prevModel, $('#model').value, currentSampler(), _famStash);
  _famStash = r.stash; _prevModel = $('#model').value;
  if (r.values) { setSampler(r.values); persist(); schedulePreview(); }
}

// ------------------------------------------------------------------ boot
async function boot() {
  PRESETS = await fetch('/api/presets').then(r => r.json());
  fillSelect('#theme', PRESETS.themes.map(t => t.name));
  fillSelect('#setting', ['none', ...PRESETS.backgrounds.filter(x => x !== 'none')]);
  fillSelect('#style', ['none', ...PRESETS.styles.filter(x => x !== 'none')]);
  fillSelect('#tone', ['none', ...(PRESETS.tones || []).filter(x => x !== 'none')]);
  fillSelect('#model', PRESETS.checkpoints.length ? PRESETS.checkpoints : ['ComfyUI is not running: picking a model and Generate are off; model import still works']);
  decorateModels();
  refreshPoseLib();

  editor = new PoseEditor($('#poseCanvas'), () => {
    const o = editor.exportYawPitch();
    state.yaw = o.yaw; state.pitch = o.pitch;
    state._rigs = editor.getRigs();   // keep the live pose in memory, not just localStorage
    updateOrientLbl(); persist(); schedulePreview();
  });

  $('#addChar').onclick = () => { if (state.chars.length < 2) { state.chars.push(blankChar()); renderChars(); } };
  $('#poseLoad').onclick = loadPose;
  $('#poseSave').onclick = savePose;
  $('#poseReset').onclick = () => {
    if (lastLibFrame && (lastLibFrame.rigs || lastLibFrame.rig)) editor.loadRig(lastLibFrame);
    else { editor.rigs = []; state._rigs = null; syncEditor(true); }   // no base -> default rig
    state._rigs = editor.getRigs(); persist(); schedulePreview();
    toast('pose reset');
  };
  $('#orientReset').onclick = () => editor.resetView();
  // Phone layout: the Create / Gallery bar shows one panel at a time (style.css, body.view-gallery). A choice survives a reload.
  const showView = v => { document.body.classList.toggle('view-gallery', v === 'gallery'); document.body.classList.toggle('view-library', v === 'library'); $$('#areaSwitch button').forEach(b => b.classList.toggle('on', (b.dataset.area === 'library') === (v === 'library'))); if (v === 'library') loadLibrary(); $$('#viewBar button').forEach(b => b.classList.toggle('on', b.dataset.view === v)); try { localStorage.setItem('pfView', v); } catch (e) { /* private mode: not remembered */ } };
  $$('#viewBar button').forEach(b => { b.onclick = () => showView(b.dataset.view); });
  $$('#areaSwitch button').forEach(b => { b.onclick = () => showView(b.dataset.area === 'library' ? 'library' : 'gallery'); });
  showView((() => { try { const v = localStorage.getItem('pfView'); return v === 'gallery' || v === 'library' ? v : 'create'; } catch (e) { return 'create'; } })());
  $('#generate').onclick = generate;
  $('#reroll').onclick = () => { $('#seed').value = -1; generate(); };
  $$('#inputs select, #inputs input, #inputs textarea').forEach(n => n.addEventListener('change', () => { persist(); schedulePreview(); }));
  $('#model').addEventListener('change', onModelChange);
  $('#model').addEventListener('change', renderLoras);
  initModelsPanel();
  $('#theme').addEventListener('change', applyThemeHints);
  $('#nsfw').addEventListener('change', onNsfwToggle);
  installAddBoxes();   // after the blanket change-listener so add-box inputs are excluded

  restore();
  _prevModel = $('#model').value;
  if (PFModelDefaults.needsKreaFix(_prevModel, currentSampler())) { setSampler(PFModelDefaults.DEFAULTS.krea2); persist(); }   // saved Krea 2 + SDXL numbers
  $('#nsfw').checked = !!PRESETS.nsfw;   // server flag is the source of truth, not localStorage
  renderChars();
  await comfyStatus();
  await loadGallery();
  connectEvents();
  schedulePreview();
  setInterval(comfyStatus, 15000);
}

function fillSelect(sel, opts, keep) {
  const n = $(sel), cur = keep ?? n.value;
  n.innerHTML = '';
  opts.forEach(o => n.append(el('option', {}, o)));
  if (opts.includes(cur)) n.value = cur;
}

// Put the licence badge on every model option (value stays the bare model name) and the licence text in the tooltip.
function decorateModels() {
  const lic = PRESETS?.checkpoint_licenses || {};
  for (const o of $('#model').options) {
    const name = o.value;
    if (name.startsWith('(')) continue;
    const rec = lic[name];
    o.value = name; o.textContent = PFLicences.optionText(name, rec); o.title = PFLicences.tooltip(rec);
    o.style.color = PFLicences.badge(rec?.commercial_use).color;
  }
}

// --------------------------------------------------- inline add / edit / delete
// Every picker gets a small box to add a new entry, or pick an existing one and
// edit / delete its value — written straight into the backing YAML
// (POST /api/entry, comments preserved). On success we re-pull /api/presets.
async function reloadPresets() {
  PRESETS = await fetch('/api/presets').then(r => r.json());
  fillSelect('#theme', PRESETS.themes.map(t => t.name));
  fillSelect('#setting', ['none', ...PRESETS.backgrounds.filter(x => x !== 'none')]);
  fillSelect('#style', ['none', ...PRESETS.styles.filter(x => x !== 'none')]);
  fillSelect('#tone', ['none', ...(PRESETS.tones || []).filter(x => x !== 'none')]);
  if ($('#nsfw')) $('#nsfw').checked = !!PRESETS.nsfw;
  refreshPoseLib();
  renderChars();
  schedulePreview();
}

// NSFW toggle: flip the process-global server flag, then re-pull /api/presets so
// every dropdown + character card + inline edit-box list gains / loses the
// explicit entries at once. The prompt preview is server-rendered so it follows.
async function onNsfwToggle(e) {
  const enabled = e.target.checked;
  const r = await fetch('/api/nsfw', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ enabled }),
  }).then(r => r.json()).catch(() => ({ enabled: !enabled }));
  $('#nsfw').checked = !!r.enabled;
  toast('NSFW content ' + (r.enabled ? 'shown' : 'hidden'));
  await reloadPresets();
  await loadGallery();
}


async function _entryFetch(body) {
  return fetch('/api/entry', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }).then(r => r.json()).catch(() => ({ error: 'request failed' }));
}

// Mirrors the main picker: whatever entry is selected there loads straight into
// the tag editor below it (no extra dropdown). "＋ new" is only for creating a
// brand-new entry.
// opts: { target, path?, getValue?, current, branchOnly?, nameIsValue?, onDone? }
//   current()   -> the key currently selected in the main picker ('' -> nothing)
//   getValue(k) -> sync value getter (outfit tree / colours); else lazy {action:"get"}
//   branchOnly  -> the current level has no tag value (outfit gender/genre/subgenre):
//                  add-name-only, no edit/delete of a value
function addEntryRow(opts) {
  let adding = false;
  const lbl = el('label', {});
  const nameI = el('input', { type: 'text', placeholder: 'new name' });
  const valI = opts.branchOnly ? null : el('textarea', { class: 'tagbox', rows: 3, placeholder: 'prompt tags (⌃/⌘-Enter to save)' });
  const saveBtn = el('button', { class: 'small' }, 'Save');
  const delBtn = el('button', { class: 'small del', title: 'delete entry' }, '🗑');
  const newBtn = el('button', { class: 'small', title: 'create a new entry' }, '＋ new');

  const curKey = () => {
    const k = (opts.current && opts.current()) || '';
    return (k && k !== 'none' && k !== '—') ? k : '';
  };

  const render = async () => {
    const sel = curKey();
    const editing = !adding && !!sel;
    lbl.textContent = editing ? ('editing: ' + sel) : 'new entry';
    nameI.style.display = editing ? 'none' : '';   // add mode types a name; edit shows the label
    if (valI && editing) valI.value = opts.getValue ? (opts.getValue(sel) || '')
      : ((await _entryFetch({ action: 'get', target: opts.target, key: sel })).value || '');
    saveBtn.textContent = editing ? 'Save' : 'Add';
    delBtn.style.display = editing ? '' : 'none';
    newBtn.style.display = editing ? '' : 'none';   // add mode is already "new"
  };
  const resync = () => { adding = false; nameI.value = ''; if (valI) valI.value = ''; render(); };

  const save = async () => {
    const editing = !adding && !!curKey();
    const key = editing ? curKey() : nameI.value.trim();
    if (!key) return;
    const body = { action: editing ? 'update' : 'add', target: opts.target, path: opts.path || [], key };
    if (valI) body.value = valI.value.trim() || (opts.nameIsValue ? key : '');
    else if (opts.nameIsValue) body.value = key;
    saveBtn.disabled = true;
    const r = await _entryFetch(body);
    saveBtn.disabled = false;
    if (r.error) return toast(r.error);
    toast((editing ? 'saved → ' : 'added → ') + key);
    adding = false; nameI.value = '';
    if (opts.onDone) opts.onDone(key);
    await reloadPresets();
    render();
  };
  const del = async () => {
    const key = curKey();
    if (!key || !confirm(`delete "${key}" from ${opts.target}?`)) return;
    delBtn.disabled = true;
    const r = await _entryFetch({ action: 'delete', target: opts.target, path: opts.path || [], key });
    delBtn.disabled = false;
    if (r.error) return toast(r.error);
    toast('deleted ' + key);
    if (opts.onDone) opts.onDone('');
    await reloadPresets();
    render();
  };
  saveBtn.onclick = save; delBtn.onclick = del;
  newBtn.onclick = () => { adding = true; nameI.value = ''; if (valI) valI.value = ''; render(); nameI.focus(); };
  nameI.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); save(); } });
  if (valI) valI.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); save(); } });

  render();
  const kids = valI ? [lbl, nameI, valI, saveBtn, delBtn, newBtn] : [lbl, nameI, saveBtn, newBtn];
  const row = el('div', { class: 'addrow' }, kids);
  row._resync = resync;   // top-level boxes call this when their main picker changes
  return row;
}

function themeEditBox() {
  const F = ['style', 'setting_bias', 'palette', 'lighting', 'negative_add'];
  let adding = false;
  const lbl = el('label', {});
  const nameI = el('input', { type: 'text', placeholder: 'new theme name' });
  const fin = {}; F.forEach(k => fin[k] = el('textarea', { class: 'tagbox', rows: 2, placeholder: k }));
  const saveBtn = el('button', { class: 'small' }, 'Save');
  const delBtn = el('button', { class: 'small del' }, '🗑 delete');
  const newBtn = el('button', { class: 'small' }, '＋ new');

  const curKey = () => { const k = $('#theme').value; return (k && k !== 'none') ? k : ''; };
  const render = () => {
    const sel = curKey(), editing = !adding && !!sel;
    lbl.textContent = editing ? ('editing theme: ' + sel) : 'new theme';
    nameI.style.display = editing ? 'none' : '';
    const t = editing ? ((PRESETS.themes || []).find(x => x.name === sel) || {}) : {};
    if (editing) F.forEach(x => fin[x].value = t[x] || '');
    saveBtn.textContent = editing ? 'Save' : 'Add';
    delBtn.style.display = editing ? '' : 'none';
    newBtn.style.display = editing ? '' : 'none';
  };
  const resync = () => { adding = false; nameI.value = ''; F.forEach(x => fin[x].value = ''); render(); };

  saveBtn.onclick = async () => {
    const editing = !adding && !!curKey();
    const key = editing ? curKey() : nameI.value.trim();
    if (!key) return;
    const fields = {}; F.forEach(k => fields[k] = fin[k].value.trim());
    saveBtn.disabled = true;
    const r = await _entryFetch({ action: editing ? 'update' : 'add', target: 'themes', key, fields });
    saveBtn.disabled = false;
    if (r.error) return toast(r.error);
    toast((editing ? 'saved theme → ' : 'added theme → ') + key);
    adding = false; nameI.value = '';
    await reloadPresets();
    $('#theme').value = key; persist(); schedulePreview();
    render();
  };
  delBtn.onclick = async () => {
    const key = curKey();
    if (!key || !confirm(`delete theme "${key}"?`)) return;
    delBtn.disabled = true;
    const r = await _entryFetch({ action: 'delete', target: 'themes', key });
    delBtn.disabled = false;
    if (r.error) return toast(r.error);
    toast('deleted theme ' + key);
    await reloadPresets();
    render();
  };
  newBtn.onclick = () => { adding = true; nameI.value = ''; F.forEach(x => fin[x].value = ''); render(); nameI.focus(); };
  const box = el('details', { class: 'presetEd' }, [
    el('summary', {}, '✎ theme'), lbl, nameI,
    ...F.flatMap(k => [el('label', {}, k.replace(/_/g, ' ')), fin[k]]),
    el('div', { class: 'row' }, [saveBtn, delBtn, newBtn]),
  ]);
  box._resync = resync;
  return box;
}

async function newPresetCharacter() {
  const name = (prompt('New character name (saved as <name>.yaml):', '') || '').trim();
  if (!name) return;
  const tpl = await fetch('/api/character-template').then(r => r.json()).catch(() => ({}));
  let body = tpl.yaml || 'name: New Character\nweight: 1.0\nbase: >\n  1girl\nnegative_add: ""\n';
  body = body.replace(/^name:.*$/m, 'name: ' + name);
  const r = await fetch('/api/save-character', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ filename: name, spec_yaml: body }),
  }).then(r => r.json()).catch(() => ({ error: 'request failed' }));
  if (r.error) return toast(r.error);
  const created = r.saved.split('/').pop().replace(/\.ya?ml$/, '');
  toast('created → ' + created + ' (open “✎ edit preset” to flesh it out)');
  await reloadPresets();
  if (state.chars.length < 2) {
    const c = blankChar(); c.source = 'preset'; c.name = created;
    const p = PRESETS.characters.preset.find(x => x.name === created);
    c.outfit = outfitFromPointer(p && p.default_outfit);
    state.chars.push(c); renderChars(); schedulePreview();
  }
}

function installAddBoxes() {
  const themeBox = themeEditBox();
  $('#theme').insertAdjacentElement('afterend', themeBox);
  $('#theme').addEventListener('change', () => themeBox._resync && themeBox._resync());

  const settingBox = addEntryRow({ target: 'backgrounds', current: () => $('#setting').value });
  $('#settingText').insertAdjacentElement('afterend', settingBox);
  $('#setting').addEventListener('change', () => settingBox._resync());

  const styleBox = addEntryRow({ target: 'styles', current: () => $('#style').value });
  $('#styleText').insertAdjacentElement('afterend', styleBox);
  $('#style').addEventListener('change', () => styleBox._resync());

  $('#addChar').insertAdjacentElement('afterend',
    el('button', { class: 'small', style: 'margin-left:6px', onclick: newPresetCharacter }, '＋ new preset'));
}

async function comfyStatus() {
  try {
    const s = await fetch('/api/comfy/status').then(r => r.json());
    $('#comfyDot').className = 'dot ' + (s.up ? 'up' : 'down');
    // Check for pipeline GPU guard stop event (SUBTASK 2 contract)
    if (s.last_guard_event && s.last_guard_event.action === 'stop') {
      const ev = s.last_guard_event;
      const at = new Date(ev.at * 1000);
      const timeStr = at.toTimeString().slice(0, 5); // HH:MM
      const msg = `stopped by pipeline GPU guard at ${timeStr}: ${ev.reason}`;
      $('#comfyMsg').textContent = msg;
      toast(msg);
    } else {
      $('#comfyMsg').textContent = s.up
        ? `ComfyUI ok · ${(s.vram_free / 1e9).toFixed(1)}/${(s.vram_total / 1e9).toFixed(0)} GB free`
        + (s.lease_held ? ' · holding GPU lease' : '')
        : 'ComfyUI unreachable';
    }
    if (s.up && s.checkpoints?.length && $('#model').options.length && $('#model').value.startsWith('('))
      { PRESETS.checkpoint_licenses = (await fetch('/api/presets').then(r => r.json()).catch(() => PRESETS)).checkpoint_licenses || {};
        fillSelect('#model', s.checkpoints); decorateModels(); _prevModel = $('#model').value; }
    renderComfyBtn(s);
  } catch { $('#comfyMsg').textContent = '?'; }
  queueStatus(); // poll-ok: rides comfyStatus's existing 15 s setInterval; adds no timer, only three GETs per tick.
  const runBtn = $('#runQueueBtn');
  if (runBtn && !runBtn.onclick) runBtn.onclick = startRun;
  if (awaitingRun) runOutcomeTick(); // poll-ok: only while a Start is awaiting its outcome; rides the same tick.
}

// Start -> outcome. The spawn response only means the process was launched, so 'window started' is toasted from the run state, never from here.
let awaitingRun = false;
let runBaseline = null;      // the GET /api/jobs/run payload as it was before the Start click
let runInFlight = false;

async function fetchRunState() {
  try { return await fetch('/api/jobs/run').then(r => r.json()); } catch { return null; }
}

// True when the payload is the run this Start created, not one that predates the click.
function isFreshRun(st) {
  if (!st || typeof st !== 'object' || typeof st.phase !== 'string') return false;
  const b = runBaseline;
  if (!b || typeof b !== 'object') return true;
  if (st.run_id != null || b.run_id != null) return st.run_id !== b.run_id;
  if (st.started_at != null || b.started_at != null) return st.started_at !== b.started_at;
  return !(st.phase === b.phase && st.reason === b.reason && st.exit === b.exit
    && JSON.stringify(st.reasons || null) === JSON.stringify(b.reasons || null));
}

function handleRunPayload(st) {
  if (!awaitingRun || !isFreshRun(st)) return;
  const o = PFQueue.runOutcome(st);
  const sum = $('#queueSummary');
  if (o.failed) {
    awaitingRun = false;
    const text = PFQueue.summaryText(st);
    sum.textContent = text; sum.style.display = text ? '' : 'none';
    toast('Window did not start: ' + (o.reason || o.phase));
  } else if (PFQueue.startedToastAllowed(st)) {
    awaitingRun = false;
    const text = PFQueue.summaryText(st);
    sum.textContent = text; sum.style.display = text ? '' : 'none';
    toast('window started');
  }
}

async function runOutcomeTick() {
  if (runInFlight) return;
  runInFlight = true;
  try { handleRunPayload(await fetchRunState()); } finally { runInFlight = false; }
}

async function startRun() {
  if (awaitingRun) return;
  if (!confirm(PFQueue.confirmText(null, 2))) return;
  runBaseline = await fetchRunState();
  const r = await fetch('/api/jobs/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ hours: 2 }) })
    .then(r => r.json()).catch(() => ({ error: 'the server did not answer' }));
  if (r.error) { toast(r.error); return; }
  const sum = $('#queueSummary');
  sum.textContent = 'starting...'; sum.style.display = '';
  awaitingRun = true;
  runOutcomeTick();
}

// The render job queue in the header: a one-line summary (and a panel behind it) fed by /api/jobs/estimate and /api/jobs. Called from comfyStatus's
// existing poll and after every panel action; web/queue.js holds the pure formatting.
async function queueStatus() {
  const sum = $('#queueSummary'), panel = $('#queuePanel');
  try {
    const est = await fetch('/api/jobs/estimate').then(r => r.json());
    const jobsNow = ((await fetch('/api/jobs?state=queued').then(r => r.json())).jobs || [])
      .concat((await fetch('/api/jobs?state=held').then(r => r.json())).jobs || []);
    const text = PFQueue.summaryText(est);
    sum.textContent = text;
    sum.style.display = text ? '' : 'none';
    if (!sum.textContent) panel.style.display = 'none';
    sum.onclick = (e) => { e.preventDefault(); panel.style.display = panel.style.display === 'none' ? '' : 'none'; queueStatus(); };
    if (panel.style.display !== 'none') renderQueuePanel(panel, jobsNow, est.per_job || {});
  } catch { sum.style.display = 'none'; }
}

function renderQueuePanel(panel, jobs, perJob) {
  panel.replaceChildren();
  const act = async (id, what, body) => {
    const r = await fetch('/api/jobs/' + id + '/' + what, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) })
      .then(r => r.json()).catch(() => ({ error: 'the server did not answer' }));
    if (r.error) toast(r.error);
    queueStatus();
  };
  for (const g of PFQueue.groupByRequester(jobs)) {
    panel.append(el('h3', {}, g.requester + ' · ' + g.jobs.length + ' jobs · ' + g.pictures + ' pictures'));
    for (const j of g.jobs) {
      const row = PFQueue.jobRow(j, perJob);
      const line = el('div', { class: 'qrow' });
      line.append(el('span', { class: 'qtext', title: row.id }, (row.purpose || row.id) + ' · ' + row.model + ' · ' + row.seeds + ' seeds'
        + (row.seconds != null ? ' · ~' + PFQueue.formatDuration(row.seconds) : '') + (row.state === 'held' ? ' · held' : '')));
      if (row.canHold) {
        const sel = el('select', { title: 'priority' });
        for (const p of ['urgent', 'normal', 'bulk']) sel.append(el('option', { value: p }, p));
        sel.value = row.priority;
        sel.onchange = () => act(row.id, 'edit', { priority: sel.value });
        line.append(sel);
        line.append(el('button', { class: 'small', onclick: () => act(row.id, 'hold') }, 'Hold'));
      }
      if (row.canRelease) line.append(el('button', { class: 'small', onclick: () => act(row.id, 'release') }, 'Release'));
      if (row.canRemove) line.append(el('button', { class: 'small', onclick: () => act(row.id, 'remove') }, 'Remove'));
      panel.append(line);
    }
  }
}

function renderComfyBtn(s) {
  let b = $('#comfyBtn');
  if (!b) {
    b = el('button', { id: 'comfyBtn', class: 'small', style: 'margin-left:8px' });
    $('#comfyMsg').insertAdjacentElement('afterend', b);
  }
  if (s.autostarting) { b.textContent = 'starting…'; b.disabled = true; return; }
  b.disabled = false;
  if (!s.up) {
    b.textContent = 'Start ComfyUI';
    b.onclick = async () => {
      b.disabled = true; b.textContent = 'starting…';
      let r;
      try {
        const resp = await fetch('/api/comfy/start', { method: 'POST' });
        const text = await resp.text();
        try { r = JSON.parse(text); } catch { r = { error: 'Non-JSON response: ' + text.slice(0, 200) }; }
      } catch (e) {
        r = { error: e.message || 'Start failed' };
      }
      if (!r.ok) {
        const reason = r.reason || r.error || 'Unknown error';
        let logTail = '';
        if (r.log_tail && Array.isArray(r.log_tail)) {
          logTail = r.log_tail.slice(-5).join("\n");
        }
        const message = logTail ? `${reason}\n\n${logTail}` : reason;
        toast(message);
      } else if (r.error) {
        toast(r.error);
      }
      comfyStatus();
    };
  } else if (s.managed) {
    b.textContent = 'Stop ComfyUI';
    b.onclick = async () => {
      b.disabled = true;
      await fetch('/api/comfy/stop', { method: 'POST' }).catch(() => {});
      comfyStatus();
    };
  } else {
    b.remove();  // running but not ours -- nothing to offer
  }
}

// ------------------------------------------------------------- characters
const state = { chars: [], yaw: 0, pitch: 0 };

// must match server/core/data.orientation_tags(): yaw>0 => subject faces left
function yawWord(y) {
  const a = Math.abs(y);
  if (a <= 0.12) return 'front';
  if (a >= 0.82) return 'from behind';
  return (a <= 0.4 ? '¾ ' : 'profile, ') + (y > 0 ? 'facing left' : 'facing right');
}
function pitchWord(p) {
  if (p >= 0.7) return 'overhead';
  if (p >= 0.3) return 'high angle';
  if (p <= -0.7) return "worm's-eye";
  if (p <= -0.3) return 'low angle';
  return 'eye level';
}
function updateOrientLbl() {
  const yl = $('#yawLbl'), pl = $('#pitchLbl');
  if (yl) yl.textContent = yawWord(state.yaw);
  if (pl) pl.textContent = pitchWord(state.pitch);
}
const EMPTY_OUTFIT = () => ({ gender: '', genre: '', subgenre: '', key: '' });
const EMPTY_COLORS = () => ({ base: '', contrast: '', detail: '' });
const outfitFromPointer = d => (Array.isArray(d) && d.length === 4)
  ? { gender: d[0], genre: d[1], subgenre: d[2], key: d[3] } : EMPTY_OUTFIT();

const blankChar = () => ({
  source: 'preset', name: (PRESETS.characters.preset[0] || {}).name || '',
  outfit: outfitFromPointer((PRESETS.characters.preset[0] || {}).default_outfit),
  colors: EMPTY_COLORS(), expression: 'flat', weight: 1, text: '', condition: '',
});

// Coerce a possibly-legacy char (string `outfit`, missing `colors`) to the
// current shape. A pre-cascade outfit string can't be mapped into the tree, so
// it's dropped — the character comes up undressed until re-picked.
function normalizeChar(c) {
  c.outfit = (c.outfit && typeof c.outfit === 'object')
    ? { ...EMPTY_OUTFIT(), ...c.outfit } : EMPTY_OUTFIT();
  c.colors = (c.colors && typeof c.colors === 'object')
    ? { ...EMPTY_COLORS(), ...c.colors } : EMPTY_COLORS();
  return c;
}

function renderChars() {
  const wrap = $('#charCards'); wrap.innerHTML = '';
  state.chars.forEach((c, i) => wrap.append(charCard(c, i)));
  $('#addChar').disabled = state.chars.length >= 2;
  $('#charHint').textContent = state.chars.length === 0 ? '(none → scene only)' : '';
  syncEditor();
  persist();
}

// One <select> with a leading "—" (value "") sentinel. `opts` are label strings;
// option value === label (matches the rest of the app), the sentinel is value "".
function dashSelect(opts, val, on) {
  const s = el('select', { onchange: e => on(e.target.value) },
    [el('option', { value: '' }, '—'), ...opts.map(x => el('option', {}, x))]);
  s.value = opts.includes(val) ? val : '';
  return s;
}

function charCard(c, i) {
  normalizeChar(c);
  // Send-to-chat: the destination is injected via state.chatSender (null until one is wired).
  const chatMsg = el('span', { class: 'muted', style: 'font-size:10px' }, '');
  const chatBtn = el('button', { class: 'small', title: 'Send this character to chat', onclick: () => {
    let r;
    try { r = sendCharacterToChat(c, state.chatSender || null); }
    catch (err) { r = { ok: false, reason: 'send failed: ' + err.message }; }
    chatMsg.textContent = r.ok ? 'sent to chat' : r.reason;
  } }, 'Send to chat');
  const setSrc = s => { c.source = s; renderChars(); schedulePreview(); };
  const hd = el('div', { class: 'hd' }, [
    el('span', { class: 'tag ' + (i === 0 ? 'A' : 'B') }, i === 0 ? 'A · left' : 'B · right'),
    el('div', { class: 'seg' }, ['preset', 'secondbrain', 'custom'].map(s =>
      el('button', { class: c.source === s ? 'on' : '', onclick: () => setSrc(s) }, s === 'secondbrain' ? 'SB' : s))),
    chatBtn,
    chatMsg,
    el('span', { style: 'flex:1' }),
    el('button', { class: 'x', onclick: () => { state.chars.splice(i, 1); renderChars(); schedulePreview(); } }, '✕'),
  ]);

  // Expressions are a universal pool (data/expressions.yaml) — same list on
  // every card type, still chosen per character.
  const exprList = PRESETS.expressions || ['flat'];
  if (!exprList.includes(c.expression)) c.expression = exprList[0] || 'flat';
  const exprAdd = addEntryRow({ target: 'expressions', current: () => c.expression, onDone: k => { if (k) c.expression = k; } });
  const expSel = el('select', { onchange: e => { c.expression = e.target.value; exprAdd._resync(); schedulePreview(); } }, exprList.map(o => el('option', {}, o)));
  expSel.value = c.expression;
  const exprRow = () => el('div', {}, [el('label', {}, 'Expression'), expSel, exprAdd]);

  // Outfits are a universal 4-level pool (data/outfits.yaml): gender -> genre ->
  // subgenre -> outfit. Changing an upper level clears the levels below it and
  // rebuilds the card so the dependent option lists recompute. Editing the YAML
  // on disk needs a page reload (PRESETS is only re-fetched after a save).
  const dressControls = () => {
    const T = PRESETS.outfits || {};
    const o = c.outfit;
    const L1 = Object.keys(T);
    if (o.gender && !L1.includes(o.gender)) { o.gender = o.genre = o.subgenre = o.key = ''; }
    const L2 = o.gender ? Object.keys(T[o.gender] || {}) : [];
    if (o.genre && !L2.includes(o.genre)) { o.genre = o.subgenre = o.key = ''; }
    const L3 = o.genre ? Object.keys((T[o.gender] || {})[o.genre] || {}) : [];
    if (o.subgenre && !L3.includes(o.subgenre)) { o.subgenre = o.key = ''; }
    const L4 = o.subgenre ? Object.keys(((T[o.gender] || {})[o.genre] || {})[o.subgenre] || {}) : [];
    if (o.key && !L4.includes(o.key)) { o.key = ''; }

    // The tag editor mirrors the cascade: a full path (gender>genre>subgenre>key)
    // loads that outfit's tags to edit; a partial path is "add a child here".
    const oPath = [];
    if (o.gender) oPath.push(o.gender);
    if (o.gender && o.genre) oPath.push(o.genre);
    if (o.gender && o.genre && o.subgenre) oPath.push(o.subgenre);
    const lvl = oPath.length;   // 0..3 -> gender / genre / subgenre / outfit
    const leafMap = () => (((T[o.gender] || {})[o.genre] || {})[o.subgenre]) || {};
    const outfitAdd = addEntryRow({
      target: 'outfits', path: oPath,
      branchOnly: lvl < 3,
      getValue: lvl === 3 ? (k => leafMap()[k] || '') : undefined,
      current: lvl === 3 ? (() => o.key) : (() => ''),
      onDone: k => { [() => o.gender = k, () => o.genre = k, () => o.subgenre = k, () => o.key = k][lvl](); },
    });

    const gSel = dashSelect(L1, o.gender, v => { o.gender = v; o.genre = o.subgenre = o.key = ''; renderChars(); schedulePreview(); });
    const geSel = dashSelect(L2, o.genre, v => { o.genre = v; o.subgenre = o.key = ''; renderChars(); schedulePreview(); });
    const sgSel = dashSelect(L3, o.subgenre, v => { o.subgenre = v; o.key = ''; renderChars(); schedulePreview(); });
    // leaf pick doesn't rebuild the card — just re-point the tag editor at it
    const kSel = dashSelect(L4, o.key, v => { o.key = v; outfitAdd._resync(); schedulePreview(); });

    const colorOpts = PRESETS.colors || [];
    const colorAdd = addEntryRow({ target: 'colors', getValue: k => k, nameIsValue: true,
      current: () => (PRESETS.colors || []).includes(c.colors.base) ? c.colors.base : '' });
    const colorCell = slot => {
      const eff = c.colors[slot] || '';
      const hit = colorOpts.includes(eff);
      const sel = el('select', {}, [el('option', { value: '' }, '—'), ...colorOpts.map(x => el('option', {}, x))]);
      sel.value = hit ? eff : '';
      const txt = el('input', { type: 'text', placeholder: 'override', value: hit ? '' : eff });
      const apply = () => { c.colors[slot] = (txt.value.trim() || sel.value || ''); if (slot === 'base') colorAdd._resync(); schedulePreview(); };
      sel.onchange = apply; txt.onchange = apply;
      return el('div', {}, [el('label', {}, slot), sel, txt]);
    };

    return [
      el('label', {}, 'Outfit'),
      el('div', { class: 'grid4' }, [gSel, geSel, sgSel, kSel]),
      outfitAdd,
      el('label', {}, 'Clothing colour'),
      el('div', { class: 'grid3' }, ['base', 'contrast', 'detail'].map(colorCell)),
      colorAdd,
    ];
  };

  const body = [];
  if (c.source === 'preset') {
    const names = PRESETS.characters.preset.map(p => p.name);
    const nameSel = el('select', {
      onchange: e => {
        c.name = e.target.value;
        const p = PRESETS.characters.preset.find(x => x.name === c.name);
        c.outfit = outfitFromPointer(p && p.default_outfit);
        c.condition = '';   // each character has its own ladder
        renderChars(); schedulePreview();
      },
    }, names.map(n => el('option', {}, n)));
    nameSel.value = c.name;
    // Condition ladder from CharacterForge (e.g. fed -> tired -> bruised -> gaunt); only
    // characters that define one get the dropdown. "(none)" renders the base look.
    const ladder = (PRESETS.characters.preset.find(x => x.name === c.name) || {}).conditions || [];
    if (!ladder.some(r => r.id === c.condition)) c.condition = '';
    const condRow = ladder.length ? [el('label', {}, 'Condition'), (() => {
      const s = el('select', { onchange: e => { c.condition = e.target.value; schedulePreview(); } },
        [el('option', { value: '' }, '(none)'), ...ladder.map(r => el('option', { value: r.id }, r.name))]);
      s.value = c.condition; return s;
    })()] : [];
    body.push(nameSel, ...condRow, ...dressControls(), exprRow(), presetEditor(c.name));
  } else if (c.source === 'secondbrain') {
    const names = PRESETS.characters.secondbrain.map(p => p.name);
    if (!names.length) body.push(el('div', { class: 'muted' }, 'No SECOND_BRAIN_DIR/Characters/*.md found.'));
    else {
      const s = el('select', { onchange: e => { c.name = e.target.value; schedulePreview(); } }, names.map(n => el('option', {}, n)));
      s.value = names.includes(c.name) ? c.name : names[0]; c.name = s.value;
      body.push(s, ...dressControls(), exprRow());
    }
  } else {
    const ta = el('textarea', { placeholder: '1girl, describe the character in danbooru tags…', onchange: e => { c.text = e.target.value; schedulePreview(); } });
    ta.value = c.text; body.push(ta, ...dressControls(), exprRow());
  }

  // the exact text this character injects into the prompt (filled by preview())
  body.push(el('label', {}, 'injected prompt'),
            el('div', { class: 'inject', id: 'inj' + i }, state._segs?.[i]?.segment || '…'));

  const w = el('input', { type: 'range', min: 0.5, max: 1.6, step: 0.05, value: c.weight, oninput: e => { c.weight = +e.target.value; wl.textContent = 'weight ' + c.weight.toFixed(2); }, onchange: schedulePreview });
  const wl = el('label', {}, 'weight ' + (+c.weight).toFixed(2));
  body.push(wl, w);

  return el('div', { class: 'card' }, [hd, ...body]);
}

// collapsible raw-YAML editor for a preset character; saves back to data/characters/
function presetEditor(name) {
  const ta = el('textarea', { class: 'yaml', rows: 14, spellcheck: 'false', placeholder: 'loading…' });
  const load = async () => {
    const d = await fetch(`/api/character/preset/${encodeURIComponent(name)}?raw=1`).then(r => r.json());
    ta.value = d.yaml ?? ('# ' + (d.error || 'not found'));
  };
  const save = async () => {
    const r = await fetch('/api/save-character', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: name, spec_yaml: ta.value }),
    }).then(r => r.json());
    if (r.error) return toast(r.error);
    toast('preset saved → ' + r.saved.split('/').pop());
    PRESETS = await fetch('/api/presets').then(r => r.json());
    renderChars(); schedulePreview();
  };
  const det = el('details', { class: 'presetEd' }, [
    el('summary', {}, '✎ edit preset'),
    ta,
    el('div', { class: 'row' }, [
      el('button', { class: 'small', onclick: save }, 'Save'),
      el('button', { class: 'small', onclick: load }, 'Reload'),
    ]),
  ]);
  det.addEventListener('toggle', () => { if (det.open && !ta.value) load(); });
  return det;
}

// ------------------------------------------------------------- skeleton
// `state._rigs` is the durable in-memory copy of the working pose (kept fresh by the
// editor onChange callback). Ordinary re-renders must NOT re-seed from `lastLibFrame` —
// that discarded manual tweaks on every outfit/name change. `lastLibFrame` is only used
// for an explicit "Reset pose" (fromLib) or a genuinely empty editor.
function syncEditor(fromLib = false) {
  const n = state.chars.length;
  $('#editorSection').style.display = n ? '' : 'none';
  if (!n || !editor) return;
  const havLib = lastLibFrame && (lastLibFrame.rigs || lastLibFrame.rig);
  if (fromLib && havLib) {
    editor.setCount(n, lastLibFrame);
  } else if (state._rigs && state._rigs.length === n) {
    editor.setCount(n, { rigs: state._rigs });          // carry the live pose (normal path)
  } else if (state._rigs && state._rigs.length) {
    editor.setCount(n, null);                           // count changed: keep figure A…
    editor.loadRig({ rigs: state._rigs });              // …then re-apply the saved figures
  } else if (editor.rigs.length === 0 && havLib) {
    editor.setCount(n, lastLibFrame);
  } else {
    editor.setCount(n, null);                           // keep whatever the editor holds
  }
  state._rigs = editor.getRigs();                       // keep it populated, never null
  editor.setCam(state.yaw * Math.PI, state.pitch * 1.15);   // inverse of exportYawPitch
  updateOrientLbl();
  buildEditorTools();
  refreshPoseLib();
}

function buildEditorTools() {
  const wrap = $('#editorTools'); wrap.innerHTML = '';
  wrap.append(el('div', { class: 'undoredo' }, [
    el('button', { class: 'small', onclick: () => editor.undo() }, '↶ undo'),
    el('button', { class: 'small', onclick: () => editor.redo() }, '↷ redo'),
    el('span', { class: 'muted', style: 'font-size:10px;align-self:center' }, 'drag a joint to pose · hands/feet use IK · scroll a joint = depth · drag empty space to orbit'),
  ]));
  editor.rigs.forEach((r, fi) => {
    const head = el('div', { class: 'row' }, [
      el('span', { class: 'muted', style: 'font-size:10px;flex:1' }, editor.rigs.length > 1 ? (fi === 0 ? 'Figure A' : 'Figure B') : 'Figure'),
      el('button', { class: 'small', onclick: () => editor.scaleRig(fi, 1.06) }, 'grow'),
      el('button', { class: 'small', onclick: () => editor.scaleRig(fi, 0.94) }, 'shrink'),
      el('button', { class: 'small', onclick: () => editor.mirror(fi) }, '⇋ mirror'),
    ]);
    const lenRows = RIG.lengthKeys.map(key => {
      const [lo, hi] = RIG.range[key];
      return el('div', { class: 'lenrow' }, [
        el('label', {}, RIG.bonePretty[key]),
        el('input', {
          type: 'range', min: lo, max: hi, step: 0.005, value: r.lengths[key],
          oninput: e => editor.setLength(fi, key, +e.target.value),
        }),
      ]);
    });
    const lens = el('details', { class: 'lens' }, [
      el('summary', {}, 'bone lengths'), ...lenRows,
    ]);
    wrap.append(el('div', { class: 'fig' }, [head, lens]));
  });
}

function refreshPoseLib() {
  const n = state.chars.length || 1;
  const opts = PRESETS.cn_positions.filter(p => p.people === n);
  const sel = $('#poseLib'); sel.innerHTML = '';
  opts.forEach(p => sel.append(el('option', { value: p.name }, p.name)));
  if (!opts.length) sel.append(el('option', {}, '(no library poses for ' + n + ')'));
  // Drop a remembered pose that no longer fits the current character count.
  if (state.poseName && [...sel.options].some(o => o.value === state.poseName)) sel.value = state.poseName;
  else state.poseName = null;
}

async function loadPose() {
  const pos = $('#poseLib').value || '';
  if (!pos) return;
  const d = await fetch(`/api/pose/${encodeURIComponent(pos)}`).then(r => r.json());
  if (d.error) return toast(d.error);
  lastLibFrame = d;                 // {rig} | {rigs} — the base for "Reset pose"
  state.poseName = pos;
  editor.loadRig(d);
  if ($('#poseKeywords')) $('#poseKeywords').value = d.tags || '';   // pose's saved keywords
  state._rigs = editor.getRigs(); persist();
  buildEditorTools();
}

async function savePose() {
  const name = prompt('Save pose as (name — the pose only, no camera angle):',
    state.poseName || 'my_pose');
  if (!name) return;
  const tags = ($('#poseKeywords')?.value || '').trim();   // stored as the pose's keywords
  const rigs = editor.getRigs();
  const body = { position: name, position_tags: tags, people: rigs.length, overwrite: true };
  if (rigs.length > 1) body.rigs = rigs; else body.rig = rigs[0];
  const r = await fetch('/api/save-pose', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }).then(r => r.json());
  if (r.error) return toast(r.error);
  toast('saved → ' + r.saved.split('/').pop());
  PRESETS = await fetch('/api/presets').then(r => r.json());
  refreshPoseLib();
}

// ------------------------------------------------------------- spec + preview
// ---- LoRA picker and model import (web/models.js; server /api/loras and /api/models/*). Dynamic text is set with textContent, never HTML. ----
let LORAS = { loras: [], checkpoints: {} };
let loraRows = [];          // the chosen LoRAs: PFModels.newRow entries
let _impPlan = null;        // the last checked import plan
const isKreaModel = () => ($('#model').value || '').startsWith('krea2:');
const currentBase = () => PFModels.baseOf(LORAS.checkpoints, $('#model').value);
async function loadLoras() {
  try { LORAS = await (await fetch('/api/loras')).json(); } catch (e) { LORAS = { loras: [], checkpoints: {} }; }
  renderLoras();
}
function licBadge(l) { return PFModels.notForSale(l) ? el('span', { class: 'badge', title: 'Its licence does not clear selling images made with it' }, 'not for sale') : ''; }
function renderLoras() {
  const box = $('#loraRows'); if (!box) return;
  box.textContent = '';
  const krea = isKreaModel(), base = currentBase();
  $('#loraPicker').hidden = false;
  $('#loraAdd').hidden = $('#loraAddBtn').hidden = krea;
  if (krea) { box.append(el('div', { class: 'muted' }, 'LoRAs here apply to Illustrious / SDXL models, not Krea 2.')); $('#loraWarn').textContent = ''; renderInstalled(); return; }
  loraRows.forEach((r, i) => {
    const w = el('input', { type: 'number', step: '0.05', min: '-2', max: '2', value: r.weight, title: 'weight (-2 to 2)' });
    w.addEventListener('input', () => { r.weight = w.value; });
    box.append(el('div', { class: 'lrow' }, [el('span', {}, r.name || r.id), w, el('span', { class: 'muted' }, (r.triggers || []).join(', ')), licBadge(r),
      el('button', { type: 'button', class: 'small', onclick: () => { loraRows.splice(i, 1); renderLoras(); } }, 'Remove')]));
  });
  const sel = $('#loraAdd'); sel.textContent = '';
  const opts = PFModels.available(LORAS.loras, base, loraRows.map(r => r.id));
  sel.append(el('option', { value: '' }, opts.length ? 'choose a LoRA...' : 'no more LoRAs fit this model'));
  opts.forEach(l => sel.append(el('option', { value: l.id }, l.name || l.id)));
  const wrong = loraRows.filter(r => !PFModels.fits(r, base)).map(r => r.name || r.id);
  $('#loraWarn').textContent = [wrong.length ? 'Made for another base model: ' + wrong.join(', ') : '', PFModels.sellWarning(loraRows)].filter(Boolean).join('  |  ');
  renderInstalled();
}
function renderInstalled() {
  const box = $('#installedLoras'); box.textContent = '';
  box.append(el('div', { class: 'muted' }, 'Installed LoRAs'));
  LORAS.loras.forEach(l => box.append(el('div', {}, [`${l.name || l.id} . ${l.base || '?'} . ${l.present ? 'installed' : 'file missing'}${(l.triggers || []).length ? ' . ' + l.triggers.join(', ') : ''} . ${(l.licence || {}).commercial_use || 'unverified'} `, licBadge(l)])));
}
function initModelsPanel() {
  $('#loraAddBtn').onclick = () => {
    const l = LORAS.loras.find(x => x.id === $('#loraAdd').value);
    if (l) { loraRows.push(PFModels.newRow(l)); renderLoras(); }
  };
  $('#impCheck').onclick = async () => {
    const out = $('#impPlan'); out.textContent = ''; $('#impGo').disabled = true; _impPlan = null;
    $('#impProg').textContent = 'Checking the link... (the site can take a minute to answer)'; $('#impCheck').disabled = true;
    try {
      const r = await fetch('/api/models/plan', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ url: $('#impUrl').value.trim(), type: $('#impType').value || undefined }) });
      const plan = await r.json();
      if (!r.ok) {
        if (plan && typeof plan === 'object') { PFModels.planRows(plan).forEach(row => out.append(el('tr', { class: row.warn ? 'warn' : '' }, [el('td', {}, row.label), el('td', {}, row.text)]))); }
        $('#impProg').textContent = 'Could not check it: ' + ((plan && plan.error) || r.status); $('#impGo').disabled = true; return;
      }
      _impPlan = plan; $('#impProg').textContent = '';
      PFModels.planRows(plan).forEach(row => out.append(el('tr', { class: row.warn ? 'warn' : '' }, [el('td', {}, row.label), el('td', {}, row.text)])));
      $('#impGo').disabled = !PFModels.canImport(plan);
    } catch (e) { $('#impProg').textContent = 'Could not check it: ' + e.message; }
    finally { $('#impCheck').disabled = false; }
  };
  $('#impGo').onclick = async () => {
    if (!_impPlan) return;
    $('#impGo').disabled = true;
    try {
      const r = await fetch('/api/models/import', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ url: $('#impUrl').value.trim(), type: $('#impType').value || undefined, confirm: true }) });
      const j = await r.json();
      if (!r.ok) { $('#impProg').textContent = 'Not started: ' + (j.error || r.status); return; }
      for (;;) {
        const job = await (await fetch('/api/models/import/' + j.job)).json();
        $('#impProg').textContent = PFModels.progressText(job);
        if (job.status === 'done' || job.status === 'error') {
          if (job.status === 'done') { _impPlan = null; await loadLoras(); }
          if (job.needs_signin) { $('#impGo').disabled = false; refreshSession(true); }
          break;
        }
        await new Promise(res => setTimeout(res, 1000));
      }
    } catch (e) { $('#impProg').textContent = 'Failed: ' + e.message; }
  };
  $('#impSignIn').onclick = async () => {
    try {
      const r = await fetch('/api/models/session/login', { method: 'POST' });
      const j = await r.json();
      $('#impProg').textContent = r.ok ? 'A Brave window opened: sign in to Civitai, then close it.' : 'Could not open the sign-in window: ' + (j.error || r.status);
    } catch (e) { $('#impProg').textContent = 'Could not open the sign-in window: ' + e.message; }
  };
  $('#modelsBox').addEventListener('toggle', () => { if ($('#modelsBox').open && !_sessSeen) { _sessSeen = true; refreshSession(false); } });
  loadLoras();
}
let _sessSeen = false;
async function refreshSession(fresh) {
  try {
    const s = PFModels.sessionLine(await (await fetch('/api/models/session' + (fresh ? '?refresh=1' : ''))).json());
    $('#impSessText').textContent = s.text; $('#impSignIn').disabled = !s.canSignIn;
  } catch (e) { $('#impSessText').textContent = 'Civitai sign-in: unknown'; }
}
function buildSpec() {
  const chars = state.chars.map(c => ({
    source: c.source, name: c.name,
    outfit: { ...c.outfit }, colors: { ...c.colors },
    expression: c.expression, weight: c.weight, text: c.text, condition: c.condition || '',
  }));
  const spec = {
    characters: chars,
    theme: $('#theme').value,
    setting: [$('#setting').value === 'none' ? '' : $('#setting').value, $('#settingText').value].filter(Boolean).join(', '),
    style: [$('#style').value === 'none' ? '' : $('#style').value, $('#styleText').value].filter(Boolean).join(', '),
    tone: $('#tone').value === 'none' ? undefined : $('#tone').value,
    negative: $('#negative').value,
    model: $('#model').value.startsWith('(') ? undefined : $('#model').value,
    cfg: +$('#cfg').value, steps: +$('#steps').value,
    sampler: $('#sampler').value, scheduler: $('#scheduler').value,
    seed: +$('#seed').value, batch: +$('#batch').value,
    width: +$('#width').value, height: +$('#height').value,
    cn_strength: +$('#cn_strength').value, cn_end: +$('#cn_end').value,
    layout: $('#layout').value,
  };
  if (loraRows.length && !isKreaModel()) spec.loras = PFModels.toSpec(loraRows);   // validated server-side against the registry and the LoRAs folder
  if (state.chars.length && editor) {
    // the editor already projected its 3-D rig through the orbit camera
    spec.skeleton = { people: editor.getFrame(spec.width, spec.height).people };
    spec.pose_rigs = editor.getRigs();   // so a re-used image restores the rig
  }
  // carry the pose name so a re-used image / API caller can resolve the stored
  // rig; its tags are no longer injected into the prompt
  if (state.poseName) spec.pose_position = state.poseName;
  const pk = ($('#poseKeywords')?.value || '').trim();
  if (pk) spec.pose_keywords = pk;   // the only pose text that reaches the prompt
  // orbit camera -> exported facing (skeleton is pre-oriented; these drive tags)
  if (state.yaw) spec.yaw = state.yaw;
  if (state.pitch) spec.pitch = state.pitch;
  return spec;
}

let _pt;
function schedulePreview() { clearTimeout(_pt); _pt = setTimeout(preview, 350); }
async function preview() {
  try {
    const r = await fetch('/api/preview', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(buildSpec()),
    }).then(r => r.json());
    if (r.error) { $('#preview').textContent = 'error: ' + r.error; return; }
    state._segs = r.char_segments || [];
    state._segs.forEach((s, i) => { const n = $('#inj' + i); if (n) n.textContent = s.segment || '(empty)'; });
    const p = r.prompt_used;
    const pose = r.pose_tags ? `POSE TAGS\n${r.pose_tags}\n\n` : '';
    $('#preview').textContent = pose + (p.positive
      ? `POSITIVE\n${p.positive}\n\nNEGATIVE\n${p.negative}`
      : `A (${r.n_chars} chars)\n${p.region_a}\n\nB\n${p.region_b}\n\nBASE\n${p.base}\n\nNEGATIVE\n${p.negative}`);
  } catch { }
}

function applyThemeHints() {
  const t = PRESETS.themes.find(x => x.name === $('#theme').value);
  if (!t) return;
  // only fill the free-text boxes as hints; the explicit dropdowns still win
  if (t.style && $('#style').value === 'none' && !$('#styleText').value) $('#styleText').value = t.style;
  if (t.setting_bias && $('#setting').value === 'none' && !$('#settingText').value) $('#settingText').value = t.setting_bias;
  schedulePreview();
}

// ------------------------------------------------------------- generate
async function generate() {
  const btn = $('#generate'); btn.disabled = true; btn.textContent = 'Queued…';
  try {
    const r = await fetch('/api/generate', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(buildSpec()),
    }).then(r => r.json());
    if (r.error) { toast(r.error); return; }
    const tile = runningTile(r.job_id);
    $('#gallery').prepend(tile);
    pollJob(r.job_id, tile, r);
  } finally { btn.disabled = false; btn.textContent = 'Generate'; }
}

function runningTile(jid) {
  const t = el('div', { class: 'tile', 'data-job': jid },
    [el('div', { class: 'spin' }, 'generating…'), el('div', { class: 'bar', style: 'width:5%' })]);
  return t;
}

async function pollJob(jid, tile, meta) {
  for (let i = 0; i < 400; i++) {
    await new Promise(r => setTimeout(r, 2000));
    const j = await fetch('/api/job/' + jid).then(r => r.json());
    const bar = tile.querySelector('.bar');
    if (j.status === 'running' && bar) bar.style.width = Math.min(90, 10 + i * 4) + '%';
    if (j.status === 'starting-comfyui') {
      tile.querySelector('.spin').textContent = j.comfy_step || 'starting ComfyUI…';
      continue;
    }
    if (j.status === 'error') { tile.querySelector('.spin').textContent = '⚠ ' + (j.error || 'error'); return; }
    if (j.status === 'done') {
      // The gallery-new push usually lands before this poll sees 'done' and has already put a tile (and counted it) on the page:
      // only files without a tile get one here, and if there are none the running placeholder just goes away.
      const fresh = PFTileDedupe.freshFiles(_shown, j.images);
      if (fresh.length) {
        // a regenerate job has no form spec to carry: let the tile fetch the real sidecar lazily instead
        tile.replaceWith(...fresh.map(f => imgTile(f, meta.lazy ? null : { ...meta, seed: j.seed, spec: buildSpec(), prompt_used: j.prompt_used })));
        _galOffset += fresh.length; _galTotal += fresh.length;   // same counting addNewTiles does, so infinite scroll stays in step
      } else tile.remove();
      return;
    }
  }
  tile.querySelector('.spin').textContent = 'timed out';
}

// `meta` may be pre-supplied (fresh generation); otherwise it's fetched from
// /api/gallery-meta only when a menu action or the lightbox actually needs it.
const _shown = new Set();   // gallery files that have a tile on the page (so a pushed event never doubles one)
function imgTile(file, meta = null, commercial = null, link = null) {
  _shown.add(file);
  let _m = meta;
  const getMeta = async () => _m || (_m = await fetch('/api/gallery-meta/' + file).then(r => r.json()).catch(() => ({})));
  const menu = el('div', { class: 'menu row' }, [
    mBtn('♻', 'reuse settings', async () => { const m = await getMeta(); if (m.spec) applySpec(m.spec); }),
    mBtn('🎨', 'regenerate from this image', async () => openRegen(file, await getMeta())),
    mBtn('⧉', 'copy prompt', async () => { const m = await getMeta(); navigator.clipboard.writeText(JSON.stringify(m.prompt_used || {}, null, 1)); toast('prompt copied'); }),
    mBtn('🦴', 'send pose to editor', async () => {
      const rigs = (await getMeta()).spec?.pose_rigs;
      if (rigs?.length && editor) { editor.loadRig({ rigs }); toast('pose loaded'); }
      else toast('no rig saved for this image');
    }),
    mBtn('⬇', 'download', () => { const a = el('a', { href: '/api/image/' + file, download: file.split('/').pop() }); a.click(); }),
    mBtn('🗑', 'delete', async () => { await fetch('/api/image/' + file, { method: 'DELETE' }); dropTiles(file); }),
  ]);
  const img = el('img', { src: '/api/thumb/' + file, loading: 'lazy', onclick: async () => openLB(file, await getMeta()) });
  const done = () => tile.classList.remove('loading');
  img.addEventListener('load', done); img.addEventListener('error', done);
  const cu = commercial ?? PRESETS?.checkpoint_licenses?.[meta?.model || meta?.spec?.model]?.commercial_use ?? null;
  const lic = cu ? el('span', { class: 'lic', title: PFLicences.badge(cu).label, style: `background:${PFLicences.badge(cu).color}` }, PFLicences.badge(cu).short) : '';
  const badge = el('span', { class: 'lnk', title: 'Linked to a character entry (see the lightbox)' }, link ? PFAssign.badgeText(link) : '');
  badge.hidden = !link;
  const tile = el('div', { class: 'tile loading', 'data-file': file }, [img, menu, lic, badge]);
  return tile;
}
const mBtn = (t, title, fn) => el('button', { class: 'x', title, onclick: fn }, t);

// the lightbox 'Recipe' section: loaded when opened, built with textContent only (a recipe is text from a file, never HTML)
function recipeBox(file) {
  const box = el('details', { class: 'recipe' }, [el('summary', {}, 'Recipe (checkpoint and LoRAs)')]);
  let loaded = false;
  box.addEventListener('toggle', async () => {
    if (!box.open || loaded) return;
    loaded = true;
    try {
      const rec = await (await fetch('/api/gallery-recipe/' + file)).json();
      const rows = PFRecipe.summary(rec);
      if (!rows.length) { box.append(el('div', { class: 'muted' }, 'This image carries no generation metadata.')); return; }
      rows.forEach(r => box.append(el('div', {}, r.label + ': ' + r.text)));
      box.append(el('button', { class: 'x', onclick: () => copyRecipeSpec(rec) }, 'Copy as spec'));
    } catch (err) { box.append(el('div', { class: 'muted' }, 'Could not read the recipe.')); }
  });
  return box;
}
// fills the generate form's model when ComfyUI lists it and puts the whole spec (with the LoRA stack) on the clipboard
function copyRecipeSpec(rec) {
  const spec = PFRecipe.spec(rec);
  if (!spec) return;
  const sel = $('#model');
  if (sel && spec.model && [...sel.options].some(o => o.value === spec.model)) { sel.value = spec.model; sel.dispatchEvent(new Event('change')); }
  window.PFRecipeLoras = spec.loras || [];
  if (navigator.clipboard) navigator.clipboard.writeText(JSON.stringify(spec, null, 2)).catch(() => {});
}
function openLB(file, meta) {
  $('#lbImg').src = '/api/image/' + file;               // full-res in the lightbox
  $('#lbInfo').innerHTML = '';
  const p = (meta || {}).prompt_used || {};
  $('#lbInfo').append(
    el('div', {}, `seed ${meta?.seed ?? '?'} · ${meta?.model || ''}`),
    meta?.commercial_use ? el('div', { class: 'who', title: meta.licence || '' }, 'Model licence: ' + PFLicences.badge(meta.commercial_use).label + (meta.licence ? ' · ' + meta.licence : '')) : '',
    (meta?.characters || []).length ? el('div', { class: 'who' }, 'Character: ' + meta.characters.map(c => c.name + (c.guessed ? ' (guessed)' : '')).join(', ')) : '',
    (meta?.links || []).length ? el('div', { class: 'who' }, 'Linked to: ' + meta.links.map(l => (l.name || l.slug) + ' . ' + l.role).join(', ')) : '',
    el('button', { class: 'x', onclick: () => { $('#lightbox').classList.remove('on'); openRegen(file, meta); } }, '🎨 Regenerate from this image'),
    el('button', { class: 'x', onclick: () => openAssign(file, meta) }, '➕ Assign to…'),
    saveToLibraryButton(file),
    el('a', { class: 'x', href: '/api/gallery-clean/' + file, download: '', title: 'A copy with no embedded checkpoint, LoRAs, prompt or seed. The original keeps its recipe.' }, '🧼 Download clean copy'),
    recipeBox(file),
    el('pre', { html: (p.positive || [p.region_a, p.region_b, p.base].filter(Boolean).join('\n\nBREAK\n')) || '' }),
    el('pre', { html: p.negative || '' }));
  $('#lightbox').classList.add('on');
  $('#lightbox').scrollTop = 0;                         // the phone layout scrolls: land on the picture
}
// one way to close the expanded picture: the corner X, a tap on the dark backdrop and Escape all come here
function closeLB() { $('#lightbox').classList.remove('on'); }
$('#lightbox').onclick = e => { if (e.target.id === 'lightbox') closeLB(); };
$('#lbClose').onclick = closeLB;

// ---- assign a gallery image to entries in another forge (CharacterForge): the server COPIES it, the gallery keeps its file (assign-model.js) ----
let _asg = null;   // the open panel's state: {file, target, sel:Set, counts:{slug:{role:n}}, query, results}
const setTileBadge = (file, links) => {
  const t = $$('#gallery .tile').find(n => n.dataset.file === file), b = t && t.querySelector('.lnk');
  if (b) { b.hidden = !links.length; b.textContent = links.length ? PFAssign.badgeText({ name: links[0].name || links[0].slug, role: links[0].role, more: links.length - 1 }) : ''; }
};
async function openAssign(file, meta) {
  $('#lightbox').classList.remove('on');
  _asg = { file, meta, sel: new Set(), counts: {}, query: '', results: null, replaceFor: {} };
  $('#assignPanel').classList.add('on');
  $('#assignCard').replaceChildren(el('p', { class: 'hint' }, 'Loading characters…'));
  let list;
  try { list = (await fetch('/api/link-targets?file=' + encodeURIComponent(file)).then(r => r.json())).targets || []; } catch (e) { list = []; }
  const t = list.find(x => x.reachable);
  if (!t) {
    const msg = list.length ? list.map(x => x.error).join(' ') : 'No link target is configured (PROMPTFORGE_LINK_TARGETS). The image was not touched.';
    $('#assignCard').replaceChildren(el('h3', {}, 'Assign to…'), el('p', {}, msg), el('div', { class: 'row' }, [el('button', { class: 'x', onclick: closeAssign }, 'Close')]));
    return;
  }
  Object.assign(_asg, { target: t, role: (t.roles || [])[0] });
  (t.entries || []).forEach(e => { if (e.counts) _asg.counts[e.slug] = e.counts; });   // counts ride on the one link-targets GET
  (t.preselect || []).forEach(s => _asg.sel.add(s));
  await refreshCounts(); drawAssign();
}
const closeAssign = () => { $('#assignPanel').classList.remove('on'); _asg = null; };
async function refreshCounts() {
  await Promise.all([..._asg.sel].filter(s => !_asg.counts[s]).map(async s => {
    try { _asg.counts[s] = (await fetch(`/api/link-targets/${_asg.target.name}/counts/${encodeURIComponent(s)}`).then(r => r.json())).counts || {}; } catch (e) { _asg.counts[s] = {}; }
  }));
}
function drawAssign() {
  const a = _asg, t = a.target, secs = PFAssign.groupEntries(t.entries, { preselected: [...a.sel], query: a.query });
  const row = e => el('label', { class: 'asgrow' }, [
    el('input', { type: 'checkbox', ...(a.sel.has(e.slug) ? { checked: '' } : {}), onchange: async ev => { ev.target.checked ? a.sel.add(e.slug) : a.sel.delete(e.slug); await refreshCounts(); drawAssign(); } }),
    e.thumb ? el('img', { src: e.thumb, loading: 'lazy' }) : el('span', { class: 'nothumb' }),
    el('span', {}, e.name), e.noImage ? el('span', { class: 'noimg' }, 'no image') : '']);
  const section = s => el('div', { class: 'asgsec' }, [el('h4', {}, `${s.title} (${s.count})`),
    ...s.groups.map(g => { const d = el('details', { class: 'asggrp' }, [el('summary', {}, `${g.label} (${g.entries.length})`), ...g.entries.map(row)]); d.open = g.open; return d; }),
    s.count ? '' : el('p', { class: 'hint' }, 'none')]);
  const opts = PFAssign.roleOptions(t.categories, t.roles, a.counts, [...a.sel], t.max_per_role);
  const roleSel = el('select', { onchange: ev => { a.role = ev.target.value; } }, opts.map(o => el('option', { value: o.id, ...(o.id === a.role ? { selected: '' } : {}) }, o.text + (o.full ? ' - full' : ''))));
  const tag = el('input', { placeholder: 'tag (optional)', value: a.tag || '', oninput: ev => { a.tag = ev.target.value; } });
  const note = el('input', { placeholder: 'note (optional)', value: a.note || '', oninput: ev => { a.note = ev.target.value; } });
  const search = el('input', { type: 'search', placeholder: 'Search…', value: a.query, oninput: ev => { a.query = ev.target.value; clearTimeout(search._t); search._t = setTimeout(() => { drawAssign(); const s = $('#assignCard input[type=search]'); s.focus(); s.setSelectionRange(s.value.length, s.value.length); }, 200); } });
  const results = a.results ? el('div', { class: 'asgres' }, a.results.map(r => el('div', { class: r.ok ? 'ok' : 'bad' }, [PFAssign.describeResult(r),
    ...(r.status === 409 ? [el('div', { class: 'asgrepl' }, (r.entries || []).map(en => el('button', { class: 'x', title: 'Swap this one for the new image; the old file goes to history, nothing is deleted',
      onclick: () => submitAssign({ replace: { [r.slug]: en.id }, only: r.slug }) }, 'Replace ' + (en.file || en.id))))] : [])]))) : '';
  $('#assignCard').replaceChildren(el('h3', {}, 'Assign to ' + t.label), el('img', { src: '/api/thumb/' + a.file }),
    el('p', { class: 'hint' }, 'Copies this image onto each chosen entry; the gallery keeps its file.'), search,
    el('div', { class: 'asglist' }, secs.map(section)), el('label', { class: 'hint' }, 'Role'), roleSel, tag, note, results,
    el('div', { class: 'row' }, [el('button', { class: 'x primary', ...(a.sel.size ? {} : { disabled: '' }), onclick: () => submitAssign({}) }, `Assign to ${a.sel.size || 'none'}`), el('button', { class: 'x', onclick: closeAssign }, 'Close')]));
}
async function submitAssign({ replace, only }) {
  const a = _asg, names = Object.fromEntries(a.target.entries.map(e => [e.slug, e.name]));
  const body = { target: a.target.name, ...PFAssign.buildTargets(only ? [only] : [...a.sel], a.role, names), tag: a.tag || '', note: a.note || '', ...(replace ? { replace } : {}) };
  let r, j;
  try { r = await fetch('/api/gallery/' + a.file + '/assign', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }); j = await r.json(); } catch (e) { j = { error: String(e) }; r = { ok: false }; }
  const fresh = r.ok ? j.results : [{ slug: '', role: a.role, ok: false, error: j.error }];
  a.results = [...(a.results || []).filter(x => !only || x.slug !== only), ...fresh];
  a.counts = {}; await refreshCounts();
  drawAssign();
  const meta = await fetch('/api/gallery-meta/' + a.file).then(x => x.json()).catch(() => ({}));
  setTileBadge(a.file, meta.links || []);
}

// ---- regenerate from a gallery image (image-to-image through /api/regenerate, the picture is read on the server) ----
let _regenFile = null, _regenHandoff = null;   // the picture comes from a gallery path, or from a hand-off (a library picture sent over)
function openRegen(file, meta) {
  _regenFile = file;
  const m = meta || {};
  const p = m.prompt_used || {};
  if (file) $('#regenImg').src = '/api/image/' + file;
  $('#regenPrompt').value = p.positive || [p.region_a, p.region_b, p.base].filter(Boolean).join('\n') || '';
  const sel = $('#regenModel');
  sel.innerHTML = '';
  for (const o of $('#model').options) sel.append(el('option', { value: o.value }, o.textContent));
  const wanted = m.model || m.spec?.model;
  const mainModel = $('#model').value;
  sel.value = [...sel.options].some(o => o.value === wanted) ? wanted : (mainModel.startsWith('(') ? '' : mainModel);
  $('#regenDenoise').value = '0.65'; $('#regenDenoiseVal').textContent = '0.65';
  $('#regenBg').value = ''; $('#regenSeed').value = '-1';
  $('#regenPanel').classList.add('on');
  $('#regenPrompt').focus();
}
function closeRegen() { $('#regenPanel').classList.remove('on'); _regenFile = null; _regenHandoff = null; }
async function runRegen() {
  const prompt = $('#regenPrompt').value.trim();
  if (!_regenFile && !_regenHandoff) return;
  if (!prompt) { toast('write a prompt first'); return; }
  const fd = new FormData();
  if (_regenHandoff) fd.append('image', await fetch('/api/handoff/' + _regenHandoff + '/image').then(r => r.blob()), 'handoff.png');   // a picture sent over from a library
  else fd.append('from_gallery', _regenFile);
  fd.append('prompt', prompt);
  fd.append('denoise', $('#regenDenoise').value);
  fd.append('seed', $('#regenSeed').value || '-1');
  if ($('#regenModel').value) fd.append('model', $('#regenModel').value);
  if ($('#regenBg').value.trim()) fd.append('background', $('#regenBg').value.trim());
  const btn = $('#regenRun'); btn.disabled = true;
  try {
    const r = await fetch('/api/regenerate', { method: 'POST', body: fd }).then(r => r.json());
    if (r.error) { toast(r.error); return; }
    const tile = runningTile(r.job_id);
    $('#gallery').prepend(tile);
    pollJob(r.job_id, tile, { ...r, lazy: true });
    closeRegen();
    toast('regenerating…');
  } catch (e) { toast('regenerate failed: ' + e); }
  finally { btn.disabled = false; }
}
$('#regenRun').onclick = runRegen;
$('#regenCancel').onclick = closeRegen;
$('#regenDenoise').oninput = e => { $('#regenDenoiseVal').textContent = Number(e.target.value).toFixed(2); };
$('#regenPanel').onclick = e => { if (e.target.id === 'regenPanel') closeRegen(); };
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  if ($('#regenPanel').classList.contains('on')) closeRegen();                                    // the regenerate panel keeps its own Escape
  else if ($('#lightbox').classList.contains('on') && !$('#assignPanel').classList.contains('on')) closeLB();
});

// ---- the Library: pictures worth keeping (server/core/library.py); the gallery is swept, the Library is not ----
let _libItems = [], _libSaved = new Set();
async function refreshLibrarySet() {
  try { _libItems = (await fetch('/api/library').then(r => r.json())).items || []; _libSaved = PFLibrary.savedSet(_libItems); } catch (e) { /* the Library is optional: no badge then */ }
}
function renderLibrary() {
  const grid = $('#libGrid'), q = $('#libSearch').value, tag = $('#libTag').value;
  const tags = PFLibrary.tagCounts(_libItems), sel = $('#libTag');
  if ([...sel.options].map(o => o.value).join('|') !== ['', ...tags.map(t => t.tag)].join('|')) {
    sel.replaceChildren(el('option', { value: '' }, 'all tags'), ...tags.map(t => el('option', { value: t.tag }, `${t.tag} (${t.count})`)));
    sel.value = tags.some(t => t.tag === tag) ? tag : '';
  }
  const shown = PFLibrary.sortNewest(PFLibrary.filterItems(_libItems, q, sel.value));
  $('#libCount').textContent = `${shown.length} of ${_libItems.length}`;
  grid.replaceChildren(...(shown.length ? shown.map(libTile) : [el('div', { class: 'libempty' }, _libItems.length ? 'Nothing matches.' : 'Nothing saved yet: open a picture in the Gallery and press Save to Library.')]));
}
function libTile(it) {
  const cap = el('div', { class: 'cap' });
  cap.append(el('div', {}, it.note || ''), el('div', { class: 'tags' }, (it.tags || []).join(' · ')));
  return el('div', { class: 'libitem', onclick: () => openLibraryItem(it.id) }, [el('img', { src: `/api/library/${it.id}/image`, loading: 'lazy', alt: '' }), cap]);
}
async function loadLibrary() { await refreshLibrarySet(); renderLibrary(); }
function openLibraryItem(id) {
  const it = _libItems.find(x => x.id === id);
  if (!it) return;
  $('#lbImg').src = `/api/library/${id}/image`;
  const note = el('input', { type: 'text', value: it.note || '', placeholder: 'note' }), tags = el('input', { type: 'text', value: (it.tags || []).join(', '), placeholder: 'tags, separated by commas' });
  const save = el('button', { class: 'x', onclick: async () => {
    const r = await fetch(`/api/library/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ note: note.value, tags: PFLibrary.parseTags(tags.value) }) });
    if (r.ok) { toast('Saved'); await loadLibrary(); } else toast('could not save');
  } }, 'Save note and tags');
  const remove = el('button', { class: 'x', onclick: async () => {
    if (!confirm('Remove this picture from the Library? It is deleted after 1 day. The gallery copy (if it is still there) is not touched.')) return;
    const r = await fetch(`/api/library/${id}`, { method: 'DELETE' });
    if (r.ok) { closeLB(); toast('Removed'); await loadLibrary(); } else toast('could not remove');
  } }, 'Remove from the Library');
  $('#lbInfo').replaceChildren(el('div', {}, `from the gallery: ${it.file}`), el('div', { class: 'libedit' }, [note, tags, save, remove]));
  $('#lightbox').classList.add('on'); $('#lightbox').scrollTop = 0;
}
function saveToLibraryButton(file) {
  const saved = _libSaved.has(file);
  const b = el('button', { class: 'x' }, saved ? '📚 In the Library' : '📚 Save to Library');
  if (saved) { b.disabled = true; return b; }
  b.onclick = async () => {
    const note = prompt('Note for the Library (optional):'); if (note === null) return;            // Cancel (or Escape) saves nothing
    const tags = prompt('Tags, separated by commas (optional):'); if (tags === null) return;
    const r = await fetch('/api/library', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ file, note, tags: PFLibrary.parseTags(tags) }) });
    if (r.ok) { toast('Saved to the Library'); b.textContent = '📚 In the Library'; b.disabled = true; await refreshLibrarySet(); markLibraryBadges(); } else toast('could not save to the Library');
  };
  return b;
}
function markLibraryBadges() {
  $$('#gallery .tile').forEach(t => {
    const saved = _libSaved.has(t.dataset.file), badge = t.querySelector('.libbadge');
    if (saved && !badge) t.append(el('span', { class: 'libbadge', title: 'Saved in the Library' }, '📚'));
    else if (!saved && badge) badge.remove();
  });
}
$('#libSearch').oninput = renderLibrary;
$('#libTag').onchange = renderLibrary;
refreshLibrarySet().then(markLibraryBadges);
new MutationObserver(() => markLibraryBadges()).observe($('#gallery'), { childList: true });   // tiles arrive page by page: badge each new one

// ---- paged gallery with a shimmering skeleton loader ----
let _galOffset = 0, _galTotal = 0, _galLoading = false;
const _GAL_PAGE = 48;
let _galObserver = null;
let _galFilter = { character: '', unassigned: false, commercial: false };   // the toolbar's filter; sent with every page request
const _galQuery = () => (_galFilter.character ? `&character=${encodeURIComponent(_galFilter.character)}` : '') + (_galFilter.unassigned ? '&linked=none' : '') + (_galFilter.commercial ? '&commercial=1' : '');
// The filter bar is the first row of the grid; loadGallery clears the grid, so the same element is put back each time.
const galBar = el('div', { id: 'galBar' }, [
  el('select', { id: 'galChar', title: 'Show only the images of one character', onchange: e => { _galFilter.character = e.target.value; loadGallery(); } }, [el('option', { value: '' }, 'All characters')]),
  el('label', { title: 'Hide images already linked to a character entry' }, [el('input', { type: 'checkbox', id: 'galUnassigned', onchange: e => { _galFilter.unassigned = e.target.checked; loadGallery(); } }), ' unassigned only']),
  el('label', { title: 'Only images whose model licence says they may be sold' }, [el('input', { type: 'checkbox', id: 'galCommercial', onchange: e => { _galFilter.commercial = e.target.checked; loadGallery(); } }), ' commercial-safe only']),
  el('span', { id: 'galCount' }, '')]);
async function refreshGalleryCharacters() {   // counts for the dropdown: who is in the gallery and how many images each has
  const r = await fetch('/api/gallery-characters').then(r => r.json()).catch(() => null);
  const sel = $('#galChar');
  if (!r || !sel) return;
  const opts = [['', `All characters (${r.total})`], ['none', `No character (${r.none})`]]
    .concat((r.characters || []).map(c => [c.name, `${c.name} (${c.count}${c.guessed ? `, ${c.guessed} guessed` : ''})`]));
  sel.innerHTML = '';
  opts.forEach(([v, t]) => sel.append(el('option', { value: v }, t)));
  sel.value = _galFilter.character;
}

function _skelTiles(n) {
  return Array.from({ length: n }, () => el('div', { class: 'tile skel' }));
}

async function loadGallery(reset = true) {
  if (_galLoading) return;
  const g = $('#gallery');
  if (reset) {
    _galOffset = 0; _galTotal = 0;
    g.innerHTML = '';
    g.append(galBar, ..._skelTiles(12));   // placeholders while page 1 loads
    refreshGalleryCharacters();
  }
  if (_galOffset && _galOffset >= _galTotal) return;
  _galLoading = true;
  try {
    const r = await fetch(`/api/gallery?offset=${_galOffset}&limit=${_GAL_PAGE}${_galQuery()}`)
      .then(r => r.json()).catch(err => { console.error('loadGallery fetch failed:', err); return { items: [], total: 0 }; });
    if (reset) { g.innerHTML = ''; g.append(galBar); }
    $('#galCount').textContent = _galFilter.character || _galFilter.unassigned ? `${r.total || 0} shown` : '';
    const old = $('#gallerySentinel'); if (old) old.remove();
    (r.items || []).forEach(it => g.append(imgTile(it.file, null, it.commercial_use, it.link)));
    _galOffset += (r.items || []).length;
    _galTotal = r.total || _galOffset;
    if (_galOffset < _galTotal) {
      const s = el('div', { id: 'gallerySentinel', style: 'grid-column:1/-1;height:1px' });
      g.append(s);
      (_galObserver || (_galObserver = new IntersectionObserver(
        es => { if (es.some(e => e.isIntersecting)) loadGallery(false); },
        { root: g, rootMargin: '800px' }))).observe(s);
    }
  } finally { _galLoading = false; }
}

// ---- live gallery: the server pushes finished and deleted images, so no refresh and no polling ----
function addNewTiles(files) {
  if (_galFilter.character || _galFilter.unassigned) return;   // a filtered view is not told about every new image; it refreshes on the next filter change
  const g = $('#gallery');
  const fresh = PFTileDedupe.freshFiles(_shown, files);
  if (!fresh.length) return;
  for (const f of fresh.slice().reverse()) g.prepend(imgTile(f));   // keep the batch's own order, newest group first
  _galOffset += fresh.length; _galTotal += fresh.length;
}

// Takes a deleted file off the page and keeps the paging counters in step. The delete button and the gallery-removed push both call it
// (the server publishes the event before it answers the DELETE, so the push usually lands first): only tiles that are really removed are
// counted, so the second call for the same file finds nothing and changes nothing.
function dropTiles(file) {
  _shown.delete(file);
  const gone = $$('#gallery .tile').filter(n => n.dataset.file === file);
  gone.forEach(n => n.remove());
  _galOffset = Math.max(0, _galOffset - gone.length); _galTotal = Math.max(0, _galTotal - gone.length);
}

async function reconcileGallery() {   // once after a dropped stream comes back: pick up anything missed meanwhile
  const r = await fetch(`/api/gallery?offset=0&limit=${_GAL_PAGE}`).then(r => r.json()).catch(() => null);
  if (r && r.items) addNewTiles(r.items.map(it => it.file));
}

function connectEvents() {
  if (!window.EventSource) return;
  const es = new EventSource('/api/events');
  let dropped = false;
  es.addEventListener('gallery-new', e => {
    const d = JSON.parse(e.data);
    if (d.nsfw && !$('#nsfw').checked) return;
    addNewTiles(d.images || []);
  });
  es.addEventListener('gallery-removed', e => dropTiles(JSON.parse(e.data).file));
  es.onerror = () => { dropped = true; };      // EventSource reconnects by itself (server sends retry: 3000)
  es.onopen = () => { if (dropped) { dropped = false; reconcileGallery(); } };
}

// ------------------------------------------------------------- persistence
function applySpec(spec) {
  state.chars = (spec.characters || []).map(c => normalizeChar({ ...blankChar(), ...c }));
  for (const k of ['theme', 'model', 'sampler', 'scheduler', 'tone'])
    if (spec[k] != null && $('#' + k)) $('#' + k).value = spec[k];
  for (const k of ['cfg', 'steps', 'seed', 'batch', 'width', 'height', 'cn_strength', 'cn_end'])
    if (spec[k] != null && $('#' + k)) $('#' + k).value = spec[k];
  if (spec.style) $('#styleText').value = spec.style;
  if (spec.setting) $('#settingText').value = spec.setting;
  if (spec.negative) $('#negative').value = spec.negative;
  _prevModel = $('#model').value;   // the model was set without a change event: keep the family tracker in step (the spec carries its own numbers, so no swap)
  if (spec.layout) $('#layout').value = spec.layout;
  if ($('#poseKeywords')) $('#poseKeywords').value = spec.pose_keywords || '';
  state.poseName = spec.pose_position || null;
  state.yaw = spec.yaw || 0;
  state.pitch = spec.pitch || 0;
  state._rigs = (spec.pose_rigs && spec.pose_rigs.length) ? spec.pose_rigs : null;
  renderChars();   // syncEditor() picks up state._rigs + camera
  toast('settings restored'); schedulePreview();
}

function persist() {
  try {
    localStorage.pf_state = JSON.stringify({
      chars: state.chars, form: formValues(),
      poseName: state.poseName, yaw: state.yaw, pitch: state.pitch,
      rigs: editor ? editor.getRigs() : null,
      libFrame: lastLibFrame,
    });
  } catch { }
}
function formValues() {
  const o = {};
  $$('#inputs select, #inputs input, #inputs textarea').forEach(n => {
    if (n.id && n.id !== 'nsfw') o[n.id] = n.type === 'checkbox' ? n.checked : n.value;   // #nsfw lives on the server
  });
  return o;
}
function restore() {
  try {
    const s = JSON.parse(localStorage.pf_state || '{}');
    if (s.form) for (const [k, v] of Object.entries(s.form)) { const n = $('#' + k); if (n) n.value = v; }
    state.chars = (s.chars || []).map(normalizeChar);
    state.poseName = s.poseName || null;
    state.yaw = s.yaw || 0;
    state.pitch = s.pitch || 0;
    state._rigs = (s.rigs && s.rigs.length) ? s.rigs : null;
    lastLibFrame = s.libFrame || null;
  } catch { state.chars = []; }
}

// ---- hand-offs from the library forges: a picture to tweak (opens the regenerate panel with it) or an empty slot to fill (fills the Create form) ----
let bootDone = null;   // the promise of boot(): a hand-off waits for the whole boot (it ends by restoring the saved form state and re-rendering, which would overwrite a hand-off applied earlier)
async function applyHandoff(hid) {
  let h;
  try { h = await fetch('/api/handoff/' + hid).then(r => r.ok ? r.json() : Promise.reject(r.status)); } catch (e) { toast('that hand-off is gone (they last an hour)'); return; }
  const p = h.payload || {};
  for (let i = 0; i < 100 && !bootDone; i++) await new Promise(r => setTimeout(r, 50));   // boot() is called right after this script's top level has run
  if (bootDone) { try { await bootDone; } catch (e) { /* a failed boot: apply on what there is */ } }
  if (p.warning) toast(p.warning);
  else applySpec(PFHandoff.specFromPayload(p));
  if (p.kind === 'image' && p.image_url) { openRegen('', { prompt_used: { positive: p.prompt || '' }, model: p.model }); _regenFile = null; _regenHandoff = hid; $('#regenImg').src = p.image_url; if (typeof p.seed === 'number') $('#regenSeed').value = p.seed; }
  toast(PFHandoff.describe(p));
}
window.addEventListener('message', (e) => {
  let same = false;
  try { same = new URL(e.origin).hostname === location.hostname; } catch (err) { same = false; }
  const hid = same ? PFHandoff.idFromMessage(e.data) : null;
  if (hid) applyHandoff(hid);
});
{
  const hid = PFHandoff.idFromSearch(location.search);
  if (hid) { history.replaceState(null, '', location.pathname); applyHandoff(hid); }       // the id is used once: a reload does not apply it again
}

bootDone = boot();

// ---- the gallery sweep box (server/core/gallery_sweep.py): a read-only plan and the owner's on/off switch; text only ----
async function loadSweepPlan() {
  try {
    const p = await fetch('/api/sweep/plan').then(r => r.json());
    $('#sweepState').textContent = p.enabled ? '(ON)' : '(off)';
    $('#sweepText').textContent = `${p.candidates} pictures (${(p.bytes / 1e9).toFixed(2)} GB) are older than ${p.age_days} days and would be moved to the trash; ${p.protected_referenced} are protected because other forges use them (they are saved to the Library instead); ${p.already_in_library} are already in the Library; ${p.younger_than_7_days} are newer. ` + (p.enabled ? 'The sweep is ON: it runs at server start and when asked.' : 'The sweep is OFF: this is only a preview.');
    $('#sweepEnable').disabled = !!p.enabled; $('#sweepDisable').disabled = !p.enabled;
  } catch (e) { $('#sweepText').textContent = 'Could not read the sweep plan.'; }
}
$('#sweepBox').addEventListener('toggle', () => { if ($('#sweepBox').open) loadSweepPlan(); });
$('#sweepEnable').onclick = async () => { if (!confirm('Switch the 7-day gallery sweep ON? Pictures older than 7 days that are not in the Library go to the trash (deleted after 1 day).')) return; await fetch('/api/sweep/enable', { method: 'POST' }); loadSweepPlan(); };
$('#sweepDisable').onclick = async () => { await fetch('/api/sweep/disable', { method: 'POST' }); loadSweepPlan(); };
