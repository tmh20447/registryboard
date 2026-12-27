// Fanfare: the pop-up, the falling/rising effects and the optional sound.
const B = document.body, D = B.dataset, pop = document.getElementById('popup');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const css = v => getComputedStyle(B).getPropertyValue(v).trim();

const seen = (() => {
  if (D.play !== 'auto' || !('once' in D)) return false;
  try { const k = 'party-' + D.key, was = localStorage.getItem(k); localStorage.setItem(k, '1'); return !!was; } catch { return false; }
})();

// ---- effects: each kind says where bits start, how they move and how they're drawn
const R = (a, b) => a + Math.random() * (b - a);
const heart = (x, s) => { x.beginPath(); x.moveTo(0, s * .35); x.bezierCurveTo(-s, -s * .3, -s * .45, -s, 0, -s * .45); x.bezierCurveTo(s * .45, -s, s, -s * .3, 0, s * .35); x.fill(); };
const star = (x, s) => { x.beginPath(); for (let i = 0; i < 10; i++) { const r = i % 2 ? s * .42 : s, a = i * Math.PI / 5 - Math.PI / 2; x.lineTo(Math.cos(a) * r, Math.sin(a) * r); } x.fill(); };
const FX = {
  confetti: { n: 140, make: (W, H) => ({ x: R(0, W), y: R(-H * .9, 0), vy: R(2, 5), s: R(6, 12) }), step: b => { b.x += Math.sin(b.a) * .9; b.a += .06; b.y += b.vy; }, draw: (x, b) => { x.rotate(b.a); x.fillRect(-b.s / 2, -b.s / 4, b.s, b.s / 2 * Math.abs(Math.cos(b.a * 1.3)) + 1); } },
  streamers: { n: 34, make: (W, H) => ({ x: R(0, W), y: R(-H * .8, -60), vy: R(2.2, 4), s: R(70, 130) }), step: b => { b.a += .05; b.y += b.vy; b.x += Math.sin(b.a * .5) * .6; }, draw: (x, b) => { x.strokeStyle = x.fillStyle; x.lineWidth = 6; x.lineCap = 'round'; x.beginPath(); for (let i = 0; i <= 14; i++) x.lineTo(Math.sin(i * .9 + b.a) * 11, i * b.s / 14); x.stroke(); } },
  balloons: { n: 26, make: (W, H) => ({ x: R(0, W), y: R(H + 60, H * 1.9), vy: -R(1.8, 3.4), s: R(24, 40) }), step: b => { b.a += .025; b.x += Math.sin(b.a) * .6; b.y += b.vy; }, draw: (x, b) => { const s = b.s; x.rotate(Math.sin(b.a) * .07); x.beginPath(); x.ellipse(0, 0, s * .82, s, 0, 0, 7); x.fill(); x.beginPath(); x.moveTo(-5, s + 6); x.lineTo(5, s + 6); x.lineTo(0, s - 3); x.fill(); x.strokeStyle = '#0003'; x.lineWidth = 1.2; x.beginPath(); x.moveTo(0, s + 6); x.quadraticCurveTo(10 * Math.sin(b.a), s + 34, 0, s + 64); x.stroke(); x.fillStyle = '#ffffff66'; x.beginPath(); x.ellipse(-s * .3, -s * .42, s * .14, s * .24, .5, 0, 7); x.fill(); } },
  hearts: { n: 46, make: (W, H) => ({ x: R(0, W), y: R(H + 20, H * 1.8), vy: -R(1.4, 3), s: R(9, 24) }), step: b => { b.a += .03; b.x += Math.sin(b.a) * .8; b.y += b.vy; }, draw: (x, b) => { x.rotate(Math.sin(b.a) * .25); heart(x, b.s); } },
  bubbles: { n: 50, make: (W, H) => ({ x: R(0, W), y: R(H + 20, H * 1.8), vy: -R(1, 2.8), s: R(7, 28) }), step: b => { b.a += .03; b.x += Math.sin(b.a) * .7; b.y += b.vy; }, draw: (x, b) => { x.strokeStyle = x.fillStyle; x.globalAlpha *= .3; x.beginPath(); x.arc(0, 0, b.s, 0, 7); x.fill(); x.globalAlpha /= .3; x.lineWidth = 2; x.stroke(); x.beginPath(); x.arc(-b.s * .1, -b.s * .1, b.s * .62, 3.5, 4.5); x.stroke(); } },
  stars: { n: 60, make: (W, H) => ({ x: R(0, W), y: R(-H, 0), vy: R(1.4, 3.4), s: R(5, 14) }), step: b => { b.a += .03; b.y += b.vy; }, draw: (x, b) => { x.rotate(b.a * .5); x.globalAlpha *= .6 + .4 * Math.sin(b.a * 3); star(x, b.s); } },
};
function effect(kind = D.effect) {
  if (calm || !kind || kind === 'none') return;
  document.getElementById('fx')?.remove();
  const box = Object.assign(document.createElement('div'), { id: 'fx' }), c = box.appendChild(document.createElement('canvas'));
  box.setAttribute('aria-hidden', 'true');
  (pop?.open ? pop : B).append(box);  // an open pop-up sits above everything else, so draw inside it
  if (pop?.open) { box.popover = 'manual'; B.append(box); try { box.showPopover(); } catch { } }
  const W = innerWidth, H = innerHeight, k = Math.min(devicePixelRatio || 1, 2), x = c.getContext('2d');
  c.width = W * k; c.height = H * k;
  const colors = [css('--party'), css('--party2'), css('--party'), css('--party2'), '#ffffff'], hue = () => colors[Math.random() * colors.length | 0];
  const much = { light: .45, normal: 1, big: 1.9 }[D.amount] || 1, wide = Math.min(1.4, Math.max(.5, W / 1200)), long = 7500, t0 = performance.now();
  const f = FX[kind]; let bits = f ? Array.from({ length: f.n * much * wide | 0 }, () => ({ a: R(0, 6), c: hue(), ...f.make(W, H) })) : [], next = 0, last = t0;
  requestAnimationFrame(function tick(now) {
    if (!box.isConnected) return;
    const t = now - t0, dt = Math.min(3, (now - last) / 16.7); last = now;
    x.setTransform(k, 0, 0, k, 0, 0); x.clearRect(0, 0, W, H);
    if (kind === 'fireworks' && t > next && t < long - 1800) {
      const cx = R(.12, .88) * W, cy = R(.12, .55) * H, col = hue(), n = 54;
      for (let i = 0; i < n; i++) { const a = i / n * 6.283, v = R(2.4, 5.6); bits.push({ x: cx, y: cy, vx: Math.cos(a) * v, vy: Math.sin(a) * v, c: i % 4 ? col : hue(), life: 1 }); }
      next = t + R(380, 800) / much;
    }
    for (const b of bits) {
      x.save(); x.fillStyle = b.c; x.globalAlpha = Math.max(0, Math.min(1, (long - t) / 1200));
      if (f) { for (let i = 0; i < dt; i++) f.step(b); x.translate(b.x, b.y); f.draw(x, b); }
      else { b.x += b.vx * dt; b.y += b.vy * dt; b.vy += .045 * dt; b.vx *= .985; b.vy *= .985; b.life -= .013 * dt; x.globalAlpha *= Math.max(0, b.life); x.beginPath(); x.arc(b.x, b.y, 3.2, 0, 7); x.fill(); }
      x.restore();
    }
    if (!f) bits = bits.filter(b => b.life > 0);
    t < long ? requestAnimationFrame(tick) : box.remove();
  });
}

// ---- sound: short tunes made in the browser. Browsers only allow sound after a tap.
const TUNES = {  // [note in semitones from middle C, start, length] in seconds
  fanfare: { wave: 'sawtooth', cut: 1900, vol: .11, notes: [[7, 0, .14], [7, .16, .14], [7, .32, .14], [12, .48, .42], [7, .94, .2], [12, 1.16, .2], [16, 1.38, .9], [12, 1.38, .9], [19, 1.38, .9]] },
  chime: { wave: 'sine', cut: 9000, vol: .16, notes: [[24, 0, 1.2], [19, .22, 1.2], [28, .44, 1.8]] },
  musicbox: { wave: 'triangle', cut: 7000, vol: .13, notes: [[24, 0, .7], [28, .24, .7], [31, .48, .7], [28, .72, .7], [33, .96, .7], [31, 1.2, .8], [28, 1.5, .8], [36, 1.86, 1.5]] },
};
let audio;
function sound() {
  const t = TUNES[D.sound]; if (!t || !window.AudioContext) return;
  audio ||= new AudioContext(); audio.resume();
  const out = audio.createBiquadFilter(); out.type = 'lowpass'; out.frequency.value = t.cut; out.connect(audio.destination);
  for (const [n, at, len] of t.notes) {
    const o = audio.createOscillator(), g = audio.createGain(), s = audio.currentTime + .04 + at;
    o.type = t.wave; o.frequency.value = 261.63 * 2 ** (n / 12);
    g.gain.setValueAtTime(.0001, s); g.gain.exponentialRampToValueAtTime(t.vol, s + .02);
    t.wave === 'sawtooth' ? g.gain.setValueAtTime(t.vol, s + len * .7) : 0; g.gain.exponentialRampToValueAtTime(.0001, s + len);
    o.connect(g).connect(out); o.start(s); o.stop(s + len + .05);
  }
}

// ---- put it together
function openPopup() {
  const tease = pop.querySelector('.tease'), news = pop.querySelector('.news');
  pop.showModal();
  // A picture with a clear background becomes a silhouette. A full photo would be a black square, so blur it.
  const pic = pop.querySelector('.mystery img');
  if (pic) pic.decode().then(() => {
    const c = Object.assign(document.createElement('canvas'), { width: 24, height: 24 }), x = c.getContext('2d');
    x.drawImage(pic, 0, 0, 24, 24); const d = x.getImageData(0, 0, 24, 24).data;
    let clear = 0; for (let i = 3; i < d.length; i += 4) clear += d[i] < 40;
    if (clear < 30) pic.parentElement.classList.add('photo');
  }).catch(() => {});
  if (!tease) { effect(); pop.querySelector('.done').focus(); }
  const reveal = () => {
    if (!B.classList.contains('unrevealed')) return;
    pop.querySelector('.box').classList.add('open'); sound(); effect();
    setTimeout(() => { B.classList.remove('unrevealed'); tease.hidden = true; news.hidden = false; pop.querySelector('h2[tabindex]').focus(); }, calm ? 0 : pic ? 1500 : 420);
  };
  pop.querySelector('.box')?.addEventListener('click', reveal, { once: true });
  pop.querySelector('.done').addEventListener('click', () => { if (!tease) sound(); pop.close(); });
  pop.addEventListener('close', () => B.classList.remove('unrevealed'));
}
if (D.play === 'auto' ? !seen : D.play) {
  if (pop && D.play !== 'effect') openPopup(); else { B.classList.remove('unrevealed'); effect(); }
} else B.classList.remove('unrevealed');
if (D.play === 'effect') sound();
