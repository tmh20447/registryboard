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

if ('confetti' in document.body.dataset && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const c = document.body.appendChild(Object.assign(document.createElement('canvas'), { id: 'confetti' }));
  c.setAttribute('aria-hidden', 'true');
  const x = c.getContext('2d'), s = getComputedStyle(document.documentElement), W = c.width = innerWidth, H = c.height = innerHeight;
  const colors = ['--accent', '--accent2', '--ink'].map(v => s.getPropertyValue(v));
  const bits = Array.from({ length: 130 }, () => ({ x: Math.random() * W, y: -Math.random() * H * .8, v: 2 + Math.random() * 3, w: 6 + Math.random() * 6, a: Math.random() * 6, d: Math.random() * 2 - 1, c: colors[Math.random() * 3 | 0] }));
  const t0 = performance.now();
  requestAnimationFrame(function step(now) {
    x.clearRect(0, 0, W, H);
    x.globalAlpha = Math.max(0, Math.min(1, (6000 - now + t0) / 1200));
    for (const b of bits) {
      b.y += b.v; b.x += Math.sin(b.a) * .8 + b.d; b.a += .06;
      x.save(); x.translate(b.x, b.y); x.rotate(b.a); x.fillStyle = b.c; x.fillRect(-b.w / 2, -b.w / 4, b.w, b.w / 2 * Math.abs(Math.cos(b.a)) + 1); x.restore();
    }
    now - t0 < 6000 ? requestAnimationFrame(step) : c.remove();
  });
}
