const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];

const form = $('.filters');
if (form) {
  form.hidden = false;
  const groups = $$('.group:not(.done)');
  const order = new Map($$('.group:not(.done) .item').map((e, n) => [e, n]));
  const apply = () => {
    const f = Object.fromEntries(new FormData(form)), words = (f.q || '').toLowerCase().split(/\s+/).filter(Boolean);
    const [lo, hi] = (f.price || '0-1e9').split('-').map(Number);
    let shown = 0;
    for (const g of groups) {
      const box = $('.items', g), cards = $$('.item', g);
      for (const c of cards) {
        const p = +c.dataset.price;
        c.hidden = !(words.every(w => c.dataset.text.includes(w)) && (!f.group || c.dataset.group === f.group) &&
          (!f.store || c.dataset.store === f.store) && (!f.price || (p > 0 && p >= lo && p < hi)));
      }
      cards.sort((a, b) => f.sort ? (f.sort === 'low' ? 1 : -1) * (a.dataset.price - b.dataset.price) : order.get(a) - order.get(b));
      box.append(...cards);
      const n = cards.filter(c => !c.hidden).length;
      g.hidden = !n; shown += n;
    }
    $('.none').hidden = shown > 0;
  };
  form.addEventListener('input', apply);
  form.addEventListener('submit', e => { e.preventDefault(); document.activeElement.blur(); });
  $('.clear').addEventListener('click', () => { form.reset(); apply(); });
}

const t = $('time[data-t]');
if (t) {
  const m = Math.max(0, Math.round((Date.now() / 1000 - t.dataset.t) / 60));
  t.textContent = m < 2 ? 'just now' : m < 90 ? `${m} minutes ago` : m < 2880 ? `${Math.round(m / 60)} hours ago` : `${Math.round(m / 1440)} days ago`;
}

for (const img of $$('.pic img')) {  // a store photo that fails to load leaves a clean tile
  const bad = () => { img.style.visibility = 'hidden'; };
  img.complete && !img.naturalWidth && img.loading !== 'lazy' ? bad() : img.addEventListener('error', bad);
}
