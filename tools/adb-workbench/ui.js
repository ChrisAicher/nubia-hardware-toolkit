'use strict';

const $ = id => document.getElementById(id);
let packages = [];
let selected = new Set();
let busy = false;
let loading = false;
let packageRequest = 0;
let timer;

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body),
  };
  const response = await fetch('/api/' + path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
  return data;
}

function warning(message = '') {
  $('warning').textContent = message;
  $('warning').hidden = !message;
}

function controls() {
  $('capture').disabled = busy || loading || !$('device').value || !selected.size;
  $('collect').disabled = busy || !$('device').value || !$('groups').querySelector(':checked');
  $('capture').textContent = selected.size ? `Extract ${selected.size} selected` : 'Extract selected';
}

function checkbox(label, value, checked) {
  const row = document.createElement('label');
  row.className = 'row';
  const input = document.createElement('input');
  input.type = 'checkbox';
  input.value = value;
  input.checked = checked;
  const text = document.createElement('span');
  text.textContent = label;
  row.append(input, text);
  return {row, input};
}

function renderPackages() {
  const query = $('filter').value.trim().toLowerCase();
  const scope = $('scope').value;
  const matches = packages.filter(pkg => pkg.name.toLowerCase().includes(query) &&
    (scope === 'all' || pkg.system === (scope === 'system')));
  const rows = document.createDocumentFragment();
  for (const pkg of matches) {
    const {row, input} = checkbox(pkg.name, pkg.name, selected.has(pkg.name));
    const info = document.createElement('small');
    info.textContent = [pkg.system ? 'System' : 'User', pkg.version ? `v${pkg.version}` : ''].filter(Boolean).join(' · ');
    row.append(info);
    input.addEventListener('change', () => {
      if (input.checked) selected.add(pkg.name);
      else selected.delete(pkg.name);
      controls();
    });
    rows.append(row);
  }
  $('packages').replaceChildren(rows);
  $('count').textContent = loading ? 'Reading packages…' : $('device').value ?
    `${matches.length} of ${packages.length} packages` : 'Select a connected, authorised device.';
  controls();
}

async function loadPackages() {
  const serial = $('device').value;
  const request = ++packageRequest;
  packages = [];
  selected.clear();
  loading = Boolean(serial);
  renderPackages();
  if (!serial) return;
  try {
    const result = await api('packages?serial=' + encodeURIComponent(serial));
    if (request === packageRequest) packages = result;
  } catch (error) {
    if (request === packageRequest) warning(error.message);
  } finally {
    if (request === packageRequest) {
      loading = false;
      renderPackages();
    }
  }
}

async function devices() {
  warning();
  const device = $('device');
  const previous = device.value;
  $('refresh').disabled = true;
  try {
    const result = await api('devices');
    const available = result.filter(item => item.state === 'device');
    device.replaceChildren(new Option(available.length ? 'Select a device' : 'No authorised devices', ''));
    for (const item of result) {
      const option = new Option(`${item.model} · ${item.serial}${item.state === 'device' ? '' : ` · ${item.state}`}`, item.serial);
      option.disabled = item.state !== 'device';
      device.add(option);
    }
    if (available.some(item => item.serial === previous)) device.value = previous;
    else if (available.length === 1) device.value = available[0].serial;
    await loadPackages();
  } catch (error) {
    device.replaceChildren(new Option('ADB unavailable', ''));
    await loadPackages();
    warning(error.message);
  } finally {
    $('refresh').disabled = false;
  }
}

async function configuration() {
  const config = await api('config');
  $('output').textContent = `Output folder · ${config.output}`;
  const modes = $('mode').options;
  for (const mode of modes) {
    if (mode.value !== 'none') mode.disabled = !config[mode.value];
  }
  for (const name of config.diagnostics) $('groups').append(checkbox(name, name, false).row);
  if (!config.vps) {
    $('tools-info').textContent = 'Start with --vps and your Network Lab dashboard URL to load these tools.';
    return;
  }
  $('decompiler').href = config.apk_decompiler;
  $('launcher').href = new URL('./', config.apk_decompiler).href.replace(/\/$/, '');
  $('vps-links').hidden = false;
  try {
    const data = await api('tools');
    $('launcher').href = data.dashboard;
    $('tools-info').textContent = data.warning;
    $('tools-info').hidden = !data.warning;
    for (const tool of data.tools) {
      const item = document.createElement('li');
      const link = document.createElement('a');
      link.href = tool.url;
      link.rel = 'noopener noreferrer';
      link.target = '_blank';
      link.textContent = tool.name;
      item.append(link);
      $('vps-tools').append(item);
    }
  } catch (error) {
    $('tools-info').textContent = error.message;
  }
}

function showJob(job) {
  busy = job?.state === 'running';
  controls();
  if (!job) return;
  $('job').hidden = false;
  $('job-title').textContent = {running: 'Capture in progress', completed: 'Capture complete', partial: 'Capture saved with warnings', failed: 'Capture failed'}[job.state];
  $('job-message').textContent = job.message;
  $('job-title').classList.toggle('job-warning', ['failed', 'partial'].includes(job.state));
  $('archive').hidden = busy;
  if (!busy) $('download').href = '/api/job/archive?id=' + encodeURIComponent(job.id);
  $('report').hidden = busy;
  if (!busy) $('job-report').textContent = JSON.stringify({items: job.items, warnings: job.warnings}, null, 2);
}

async function poll() {
  clearTimeout(timer);
  try {
    showJob(await api('job'));
  } catch (error) {
    warning(error.message);
  }
  if (busy) timer = setTimeout(poll, 1200);
}

async function submit(kind, items, mode = 'none') {
  warning();
  busy = true;
  controls();
  try {
    showJob(await api('job', {kind, items, mode, serial: $('device').value}));
    await poll();
  } catch (error) {
    warning(error.message);
    busy = false;
    controls();
  }
}

$('refresh').addEventListener('click', devices);
$('device').addEventListener('change', () => { warning(); loadPackages(); });
$('filter').addEventListener('input', renderPackages);
$('scope').addEventListener('change', renderPackages);
$('groups').addEventListener('change', controls);
$('extract').addEventListener('submit', event => { event.preventDefault(); submit('capture', [...selected], $('mode').value); });
$('diagnostics').addEventListener('submit', event => {
  event.preventDefault();
  submit('diagnostics', [...$('groups').querySelectorAll(':checked')].map(input => input.value));
});
configuration().catch(error => warning(error.message));
devices();
poll();
