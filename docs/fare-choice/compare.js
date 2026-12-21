'use strict';

(() => {
  const el = id => document.getElementById(id);
  const money = new Intl.NumberFormat('en-US', {style: 'currency', currency: 'USD'});
  const usd = value => money.format(value);
  const form = el('quote');
  let current;
  const clock = id => {
    const [hour, minute] = el(id).value.split(':').map(Number);
    return hour * 60 + minute;
  };

  function summarize(key) {
    const at = clock('time' + key);
    const window = Math.floor(at / 360);
    const group = current.groups.find(g => g.origin === el('from').value && g.window === window);
    const fare = el('price' + key).valueAsNumber;
    const limit = clock('deadline') - at;
    const start = String(window * 6).padStart(2, '0');
    const end = String(window * 6 + 6).padStart(2, '0');
    const info = el('sample' + key);
    const value = el('share' + key);
    const bar = el('line' + key);
    bar.style.width = '0%';
    value.textContent = 'No rate';
    if (!group) {
      info.textContent = 'No scheduled flights from ' + start + ':00 to ' + end + ':00.';
      return null;
    }
    const {canceled, diverted, minutes} = group;
    let met = 0, n = 0;
    for (const [delay, count] of minutes) {
      n += count;
      if (delay <= limit) met += count;
    }
    const total = n + canceled + diverted;
    const allowance = limit < 0 ? (-limit) + ' min early required' : limit + ' min available';
    info.textContent = start + '–' + end + ' local · ' + allowance + '. ' +
      met + ' of ' + total + ' scheduled made it. ' + canceled + ' canceled, ' + diverted +
      ' diverted. ' + n + ' measured.';
    if (n < 30) return null;
    const rate = met / total;
    const cost = fare + (1 - rate) * el('miss').valueAsNumber;
    value.textContent = (100 * rate).toFixed(1) + '% · ' + usd(cost);
    bar.style.width = (100 * rate) + '%';
    return {met, total, fare, cost};
  }

  function message(title, text) {
    el('amount').textContent = title;
    el('explain').textContent = text;
    el('outcome').textContent = '';
  }

  function display() {
    el('cases').hidden = true;
    if (!current) return;
    if (!form.checkValidity()) {
      message('Check the fields', 'Fill in each time and use nonnegative dollar amounts up to $100,000, with at most two decimal places.');
      return;
    }
    const a = summarize('A'), b = summarize('B');
    el('cases').hidden = false;
    if (!a || !b) {
      message('Too little data', 'Both windows need at least 30 measured flights. Try a different arrival or origin.');
      return;
    }
    const cross = a.met * b.total - b.met * a.total;
    const premium = Math.round(a.fare * 100) - Math.round(b.fare * 100);
    const delta = cross / (a.total * b.total);
    const difference = a.cost - b.cost;
    if (cross === 0) {
      message('Same share', premium ? 'The lower fare stays ahead at every miss cost.' : 'Both fares and historical shares match.');
    } else if (premium === 0) {
      message('$0.00', 'The fares tie. At any positive miss cost, option ' + (cross > 0 ? 'A' : 'B') + ' has the lower modeled cost.');
    } else if (premium * cross < 0) {
      message('No crossover', 'Option ' + (premium < 0 ? 'A' : 'B') + ' costs less and had a larger share reaching the gate in time.');
    } else {
      const better = premium > 0 ? 'A' : 'B';
      const gap = Math.abs(delta * 100);
      message(usd(premium / 100 / delta), 'Option ' + better + ' costs ' + usd(Math.abs(premium) / 100) +
        ' more. Its historical share was ' + (gap < 0.05 ? 'under 0.05' : gap.toFixed(1)) +
        ' percentage points higher. Above the break-even amount, it has the lower modeled cost.');
    }
    el('outcome').textContent = 'With a ' + usd(el('miss').valueAsNumber) + ' miss cost, ' +
      (Math.abs(difference) < 0.005 ? 'the difference rounds to zero cents.' :
       'option ' + (difference < 0 ? 'A' : 'B') + ' is lower by ' + usd(Math.abs(difference)) + '.');
  }

  async function load() {
    const code = el('to').value;
    const from = el('from');
    const previous = from.value;
    current = null;
    from.disabled = true;
    el('cases').hidden = true;
    el('airportLink').href = '../' + code + '/';
    message('Loading ' + code, 'Reading the public counts for this airport.');
    try {
      const res = await fetch('../' + code + '/counts.json');
      if (!res.ok) throw Error('Counts unavailable');
      const data = await res.json();
      if (el('to').value !== code) return;
      current = data;
      from.replaceChildren(...Object.entries(data.origins).sort(([a],[b]) => a.localeCompare(b))
        .map(([origin,city]) => new Option(origin + ' · ' + city, origin)));
      if (Object.hasOwn(data.origins, previous)) from.value = previous;
      from.disabled = false;
      display();
    } catch {
      if (el('to').value === code) message('Counts unavailable', 'Try another destination or reset the example. The worked numbers below are available offline.');
    }
  }

  form.addEventListener('input', e => { if (e.target !== el('to')) display(); });
  el('to').addEventListener('change', load);
  form.addEventListener('submit', e => e.preventDefault());
  el('refresh').addEventListener('click', () => {
    form.reset();
    el('from').replaceChildren(new Option('JFK · New York, NY','JFK'));
    load();
  });
  load();
})();
