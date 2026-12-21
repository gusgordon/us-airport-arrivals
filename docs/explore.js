'use strict';

const byId = id => document.getElementById(id);
const format = value => value.toLocaleString('en-US');
const pct = value => (value * 100).toFixed(1) + '%';

function tableControls() {
  const filter = byId('filter');
  const sort = byId('sort');
  const controls = filter.closest('.tools');
  const body = controls.nextElementSibling.querySelector('tbody');
  const rows = Array.from(body.rows);
  const labels = new Map(rows.map(row => [row, row.cells[0].innerText.toLowerCase()]));
  function search() {
    const words = filter.value.trim().toLowerCase().split(/\s+/);
    let count = 0;
    for (const row of rows) {
      const label = labels.get(row);
      row.hidden = !words.every(word => label.includes(word));
      if (!row.hidden) count++;
    }
    byId('total').textContent = count ? count + ' of ' + rows.length : 'No matching airports';
  }
  function order() {
    const key = sort.value;
    rows.sort((left, right) => {
      const a = left.dataset;
      const b = right.dataset;
      const name = a.name.localeCompare(b.name, 'en');
      if (key === 'name') return name;
      if (a[key] === undefined || b[key] === undefined)
        return Number(a[key] === undefined) - Number(b[key] === undefined) || name;
      const diff = Number(a[key]) - Number(b[key]);
      return (key === 'p90' ? diff : -diff) || name;
    });
    body.append(...rows);
  }
  filter.addEventListener('input', search);
  sort.addEventListener('change', order);
  controls.hidden = false;
  order();
  search();
}

function summarize(groups, minutes) {
  let n = 0, within = 0, canceled = 0, diverted = 0;
  for (const group of groups) {
    canceled += group.canceled;
    diverted += group.diverted;
    for (const [delay, count] of group.minutes) {
      n += count;
      if (delay <= minutes) within += count;
    }
  }
  return { n, within, canceled, diverted };
}

async function explore() {
  const response = await fetch('counts.json');
  if (!response.ok) throw new Error('Unavailable minute counts');
  const { groups, destination } = await response.json();
  const from = byId('origin'), slot = byId('window'), limit = byId('limit');
  const buttons = document.querySelectorAll('[data-min]');
  function calculate() {
    const cutoff = Number(limit.value);
    const selected = groups.filter(g => (!from.value || from.value === g.origin)
        && (!slot.value || Number(slot.value) === g.window));
    const { n, within, canceled, diverted } = summarize(selected, cutoff);
    const all = summarize(groups, cutoff);
    const base = all.within / all.n;
    byId('minutes').textContent = limit.value;
    limit.setAttribute('aria-valuetext', cutoff + (cutoff === 1 ? ' minute' : ' minutes'));
    for (const button of buttons)
      button.setAttribute('aria-pressed', String(Number(button.dataset.min) === cutoff));
    const display = n >= 30;
    const scheduled = n + canceled + diverted;
    byId('rate').textContent = display ? pct(within / n) : '—';
    byId('result').textContent = display
      ? format(within) + ' of ' + format(n) + ' measured flights arrived by ' +
        (cutoff === 0 ? 'schedule.' : 'schedule + ' + cutoff + (cutoff === 1 ? ' minute.' : ' minutes.'))
      : scheduled ? format(n) + ' measured arrivals. Shares need at least 30.' :
        'No scheduled flights in this selection.';
    byId('bar').style.width = display ? pct(within / n) : '0%';
    byId('compare').textContent = from.value || slot.value
      ? 'All arrivals at ' + destination + ' at this cutoff · ' + pct(base)
      : format(n - within) + ' measured flights arrived later.';
    byId('disruptions').textContent = format(scheduled) + ' scheduled · ' +
      format(canceled) + ' canceled · ' + format(diverted) + ' diverted';
    const state = new URLSearchParams();
    if (from.value) state.set('from', from.value);
    if (slot.value) state.set('time', slot.value);
    state.set('minutes', limit.value);
    byId('permalink').href = '#explore?' + state;
  }
  function load(state) {
    from.value = state.get('from') || '';
    slot.value = state.get('time') || '';
    if (from.selectedIndex < 0) from.selectedIndex = 0;
    if (slot.selectedIndex < 0) slot.selectedIndex = 0;
    const requested = state.get('minutes');
    limit.value = /^\d{1,3}$/.test(requested) && Number(requested) <= 180 ? requested : '30';
    calculate();
  }
  function readLink() {
    if (location.hash.startsWith('#explore?')) {
      load(new URLSearchParams(location.hash.slice(9)));
      byId('explore').scrollIntoView();
    }
  }
  for (const element of [from, slot, limit]) element.addEventListener('input', calculate);
  for (const button of buttons) {
    button.addEventListener('click', () => {
      limit.value = button.dataset.min;
      calculate();
    });
  }
  byId('reset').addEventListener('click', () => {
    if (location.hash.startsWith('#explore?'))
      history.replaceState(null, '', location.pathname + location.search);
    load(new URLSearchParams());
  });
  byId('explore').hidden = false;
  byId('fallback').hidden = true;
  window.addEventListener('hashchange', readLink);
  calculate();
  readLink();
}

if (byId('filter')) tableControls();
if (byId('explore')) explore().catch(() => {
  byId('explore').hidden = true;
  byId('fallback').hidden = false;
});
