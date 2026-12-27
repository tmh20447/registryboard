const boot = JSON.parse(document.getElementById('boot').textContent), csrf = document.querySelector('meta[name=csrf]').content;
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clone = o => JSON.parse(JSON.stringify(o));
let saved = clone(boot.cfg), cfg = clone(boot.cfg), items = boot.items, status = boot.status, running = boot.running, locked = boot.guest_locked, tab, timer;

// ---- tiny DOM helper: h('div', {class:'x', onclick}, ...children). Text is always set as text.
function h(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (v == null) continue;
    else if (k in e && k !== 'list' && typeof v !== 'string') e[k] = v;
    else if (v !== false && v != null) e.setAttribute(k, v);
    if (k === 'value') e.value = v;
  }
  e.append(...kids.flat(9).filter(x => x != null && x !== false));
  return e;
}
async function api(path, body, raw) {
  const r = await fetch('/api/' + path, body === undefined ? {} : { method: 'POST', headers: { 'X-CSRF': csrf, ...(raw ? {} : { 'Content-Type': 'application/json' }) }, body: raw ? body : JSON.stringify(body) });
  const d = await r.json().catch(() => ({ error: 'The server did not answer properly.' }));
  if (r.status === 401) location = '/login';
  if (!r.ok) throw new Error(d.error || 'Something went wrong.');
  return d;
}
function toast(t) { const e = $('#toast'); e.textContent = t; e.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => e.hidden = true, 4000); }

// ---- state
const get = p => p.split('.').reduce((o, k) => o[k], cfg);
function set(p, v) { const ks = p.split('.'), l = ks.pop(); ks.reduce((o, k) => o[k], cfg)[l] = v; changed(); }
function changed() {
  $('#savebar').hidden = JSON.stringify(cfg) === JSON.stringify(saved);
  clearTimeout(timer); timer = setTimeout(preview, 250);
}
let play = '';
async function preview() {
  if ($('#side').hidden) return;
  await api('preview', cfg);
  const f = $('iframe'), y = (() => { try { return f.contentWindow.scrollY } catch { return 0 } })();
  f.onload = () => f.contentWindow.scrollTo({ top: y, behavior: 'instant' });
  f.contentWindow.location.replace('/admin/preview' + (play ? '?play=' + play : '')); play = '';
}
function take(d) { ({ items, status, running } = d); locked = d.guest_locked; }
async function save() {
  const b = $('#save'); b.disabled = true;
  try { const d = await api('save', cfg); take(d); saved = clone(d.cfg); cfg = clone(d.cfg); toast('Saved'); render(); changed(); poll(); }
  catch (e) { toast(e.message); } finally { b.disabled = false; }
}
$('#save').onclick = save;
$('#undo').onclick = () => { cfg = clone(saved); render(); changed(); };
addEventListener('beforeunload', e => { if (!$('#savebar').hidden) e.preventDefault(); });
async function poll() {
  clearTimeout(poll.t);
  if (!running) return;
  poll.t = setTimeout(async () => { try { take(await api('state')); if ((tab === 'stores' || tab === 'gifts') && !$('#main').contains(document.activeElement)) render(); } catch { } poll(); }, 3000);
}

// ---- field builders
const text = (label, p, o = {}) => h('label', {}, label, h(o.rows ? 'textarea' : 'input', { value: get(p) ?? '', type: o.type, rows: o.rows, placeholder: o.ph, maxlength: o.max, class: o.cls, spellcheck: o.cls ? 'false' : null, oninput: e => set(p, e.target.value) }), o.hint && h('small', {}, o.hint));
const check = (label, p, hint) => h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: !!get(p), onchange: e => set(p, e.target.checked) }), h('span', {}, label, hint && h('small', {}, hint)));
const select = (label, val, opts, on, hint) => h('label', {}, label, h('select', { onchange: e => on(e.target.value) }, Object.entries(opts).map(([k, n]) => h('option', { value: k, selected: k === val }, n))), hint && h('small', {}, hint));
const choices = (legend, p, opts, body, cls = 'choices', after) => h('fieldset', { class: cls }, h('legend', {}, legend), Object.entries(opts).map(([k, o]) => h('label', {}, h('input', { type: 'radio', name: p, value: k, checked: get(p) === k, onchange: () => { set(p, k); after && after(k); } }), body(k, o))));
const upload = (label, p, hint) => {
  const cur = get(p), pick = h('input', { type: 'file', accept: 'image/*', hidden: true, onchange: async e => { const f = e.target.files[0]; if (!f) return; const fd = new FormData(); fd.append('file', f); try { const d = await api('upload', fd, true); set(p, d.name); render(); } catch (x) { toast(x.message); } } });
  return h('div', {}, h('strong', {}, label), h('div', { class: 'up' }, cur && h('img', { src: '/uploads/' + cur, alt: '' }), pick, h('button', { class: 'btn', type: 'button', onclick: () => pick.click() }, cur ? 'Replace' : 'Upload picture'), cur && h('button', { class: 'plain', type: 'button', onclick: () => { set(p, ''); render(); } }, 'Remove')), hint && h('small', {}, hint));
};
function party(k) {
  const x = boot.parties[k][1], n = x.celebrate, c = cfg.celebrate;
  Object.assign(c, { effect: n.effect, colors: n.colors, sound: n.sound }); Object.assign(c.ribbon, n.ribbon); Object.assign(c.popup, n.popup); cfg.badge = x.badge;
  if (x.theme) { cfg.look.theme = x.theme; cfg.look.colors = {}; }
  if (x.gradient) useGradient(x.gradient); else cfg.look.gradient.on = false;
}
const color = (label, p) => h('label', {}, h('input', { type: 'color', value: get(p), oninput: e => set(p, e.target.value) }), label);
function useGradient(k) { const g = boot.gradients[k]; Object.assign(cfg.look.gradient, { on: true, from: g[1], via: g[2], to: g[3], angle: g[4], shape: 'linear' }); }
const gradients = () => h('div', { class: 'grads' }, Object.entries(boot.gradients).map(([k, g]) => h('button', { type: 'button', style: `background:linear-gradient(${g[4]}deg,${g[1]},${g[2]},${g[3]});color:${['night', 'rosewood', 'navy'].includes(k) ? '#fff' : '#222'}`, onclick: () => { useGradient(k); changed(); render(); } }, g[0])));
const ago = t => { if (!t) return ''; const m = Math.round((Date.now() / 1000 - t) / 60); return m < 2 ? 'just now' : m < 90 ? m + ' minutes ago' : Math.round(m / 60) + ' hours ago'; };

// ---- tabs
const views = {
  stores() {
    const url = h('input', { type: 'url', placeholder: 'https://', 'aria-label': 'Registry link' }), out = h('div', { 'aria-live': 'polite' });
    const add = () => { if (!/^https?:\/\/\S+/.test(url.value.trim())) return toast('Paste a full link starting with https://'); cfg.sources.push({ url: url.value.trim(), name: '', kind: /pinterest\./.test(url.value) ? 'ideas' : 'registry', reader: 'auto', selectors: {} }); save(); };
    return [
      h('div', { class: 'head' }, h('h1', {}, 'Stores'), h('button', { class: 'btn', disabled: running, onclick: async () => { running = true; render(); await api('refresh', {}); poll(); } }, running ? 'Reading stores…' : 'Refresh now')),
      h('div', { class: 'panel' }, h('h2', {}, 'Add a registry'), h('p', { class: 'hint' }, 'Paste the public share link from any store: ' + boot.stores.slice(0, 6).join(', ') + ' or anywhere else. Pinterest boards are added as ideas.'), url,
        h('div', { class: 'row' }, h('button', { class: 'primary', onclick: add }, 'Add'), tester(() => ({ url: url.value.trim() }), out)), out),
      cfg.sources.map((s, n) => source(s, n)),
    ];
  },
  gifts() {
    const q = h('input', { type: 'search', placeholder: `Search ${items.length} gifts`, oninput: () => list() }), box = h('div');
    const list = () => box.replaceChildren(...items.filter(i => (i.title + i.store_name + i.group).toLowerCase().includes(q.value.toLowerCase())).slice(0, 400).map(gift));
    list();
    return [
      h('div', { class: 'head' }, h('h1', {}, 'Gifts')),
      h('div', { class: 'panel' }, h('h2', {}, 'Your own gifts'), h('p', { class: 'hint' }, "For shops with no registry, cash funds or handmade things. Stores can't report these as bought, so update the count here yourself."),
        cfg.manual.map((m, n) => h('details', { open: !m.title }, h('summary', {}, m.title || 'New gift'), h('div', {},
          text('Name', `manual.${n}.title`), text('Link', `manual.${n}.url`, { ph: 'https://' }),
          h('div', { class: 'two' }, text('Price', `manual.${n}.price`, { ph: '$40' }), text('Category', `manual.${n}.category`)),
          h('div', { class: 'two' }, text('How many', `manual.${n}.requested`, { type: 'number' }), text('Already bought', `manual.${n}.purchased`, { type: 'number' })),
          upload('Picture', `manual.${n}.image`), h('div', {}, h('button', { class: 'plain', onclick: () => { cfg.manual.splice(n, 1); changed(); render(); } }, 'Remove this gift'))))),
        h('div', {}, h('button', { class: 'btn', onclick: () => { cfg.manual.push({ title: '', url: '', image: '', price: '', category: '', requested: 1, purchased: 0 }); changed(); render(); } }, 'Add a gift'))),
      items.length ? h('div', { class: 'panel' }, h('h2', {}, 'On your page'), q, box) : h('p', { class: 'note' }, running ? 'Reading your stores…' : 'Gifts from your stores will show up here.'),
    ];
  },
  event() {
    const o = boot.occasions[cfg.occasion], sug = boot.starters[cfg.occasion], re = () => render();
    const start = () => {
      const m = (a, b) => { for (const [k, v] of Object.entries(b)) v && typeof v === 'object' ? m(a[k], v) : a[k] = v; };
      const keep = cfg.title && !Object.values(boot.occasions).some(x => x.title === cfg.title) ? cfg.title : ''; m(cfg, sug); if (keep) cfg.title = keep;
      cfg.look.colors = {}; cfg.date_label = ''; cfg.thanks = ''; cfg.look.gradient.on = false; if (o.party) party(o.party); changed(); render(); toast('Filled in. Nothing is saved until you press Save changes');
    };
    return [
      h('div', { class: 'head' }, h('h1', {}, 'Event')),
      h('div', { class: 'panel' }, choices('What is it for?', 'occasion', boot.occasions, (k, x) => h('span', {}, `${x.emoji} ${x.label}`), 'choices', re)),
      h('div', { class: 'panel' }, h('div', { class: 'about' }, h('span', { 'aria-hidden': 'true' }, o.emoji), h('div', {}, h('h2', {}, `Set up for: ${o.label}`), h('p', { class: 'hint' }, `Fills in the wording, the ${boot.themes[o.theme].name} theme, the ${boot.layouts[o.layout][0]} layout${o.party ? ' and a matching fanfare' : ''}. Your own title, stores, gifts and pictures stay.`), h('p', {}, h('button', { class: 'btn', onclick: start }, 'Use this setup'))))),
      h('div', { class: 'panel' }, h('h2', {}, 'Date'), h('div', { class: 'two' }, text('Date', 'event_date', { type: 'date' }), text('Words before the date', 'date_label', { ph: o.when, max: 40 })), check('Count down the days', 'countdown')),
      h('div', { class: 'panel' }, h('h2', {}, 'Good to know'), h('p', { class: 'hint' }, 'Shown to guests under the title. Leave any of them blank to hide it. Anyone who can open the page can read these, so think twice before adding a home address.'),
        o.fields.map(([k, label, ph]) => h('label', {}, label, h('input', { value: cfg.details[k] || '', placeholder: ph, maxlength: 300, oninput: e => { cfg.details[k] = e.target.value; if (!e.target.value) delete cfg.details[k]; changed(); } })))),
      h('div', { class: 'panel' }, h('h2', {}, 'Wording'), text('Message to guests', 'message', { rows: 3, ph: o.message }), text('Buy button', 'options.buy_label', { max: 40 }), text('When everything has been bought', 'thanks', { ph: o.thanks, max: 200 })),
    ];
  },
  look() {
    const t = boot.themes[cfg.look.theme], names = { bg: 'Background', surface: 'Cards', ink: 'Text', muted: 'Quiet text', accent: 'Buttons', accent_ink: 'Button text', accent2: 'Second accent', line: 'Lines' };
    const fonts = d => ({ '': `Theme font (${boot.fonts[d][0]})`, ...Object.fromEntries(Object.entries(boot.fonts).map(([k, f]) => [k, f[0]])) });
    return [
      h('div', { class: 'head' }, h('h1', {}, 'Look')),
      h('div', { class: 'panel' }, choices('Theme', 'look.theme', boot.themes, (k, o) => { const s = h('span', { style: `background:${o.bg};color:${o.ink};border-color:${o.line}` }, h('b', { style: `background:${o.accent}` }), h('b', { style: `background:${o.accent2}` }), o.name); return s; }, 'swatches', () => { cfg.look.colors = {}; changed(); render(); })),
      h('div', { class: 'panel' }, choices('Layout', 'look.layout', boot.layouts, (k, o) => h('span', {}, o[0], h('small', {}, o[1])))),
      h('div', { class: 'panel' }, choices('Header', 'look.header', boot.headers, (k, o) => h('span', {}, o[0], h('small', {}, o[1]))), upload('Header photo', 'look.photo', 'Used by the Split and Cover headers and in link previews.'), check('Show the background pattern', 'look.pattern')),
      h('div', { class: 'panel' }, h('h2', {}, 'Background gradient'), h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: cfg.look.gradient.on, onchange: e => { set('look.gradient.on', e.target.checked); render(); } }), h('span', {}, 'Use a gradient behind the page', h('small', {}, 'Text on it turns light or dark by itself so it stays readable.'))),
        cfg.look.gradient.on && [gradients(), h('div', { class: 'colors' }, [['from', 'Start'], ['via', 'Middle'], ['to', 'End']].map(([k, n]) => color(n, 'look.gradient.' + k))),
          h('div', { class: 'two' }, select('Shape', cfg.look.gradient.shape, { linear: 'Straight', radial: 'Glow from the top' }, v => { set('look.gradient.shape', v); render(); }), cfg.look.gradient.shape === 'linear' && h('label', {}, 'Direction', h('input', { type: 'range', min: 0, max: 360, step: 5, value: String(cfg.look.gradient.angle), oninput: e => set('look.gradient.angle', +e.target.value) })))]),
      h('div', { class: 'panel' }, h('h2', {}, 'Fonts'), h('div', { class: 'two' }, select('Headings', cfg.look.font_head, fonts(t.font_head), v => set('look.font_head', v)), select('Everything else', cfg.look.font_body, fonts(t.font_body), v => set('look.font_body', v)))),
      h('div', { class: 'panel' }, h('h2', {}, 'Colors'), h('div', { class: 'colors' }, Object.entries(names).map(([k, n]) => h('label', {}, h('input', { type: 'color', value: cfg.look.colors[k] || t[k], oninput: e => { cfg.look.colors[k] = e.target.value; changed(); } }), n))), h('div', {}, h('button', { class: 'btn', onclick: () => { cfg.look.colors = {}; changed(); render(); } }, 'Use the theme colors'))),
      h('div', { class: 'panel' }, h('h2', {}, 'Custom CSS'), text('Loaded last, so it wins over the theme', 'look.css', { rows: 12, cls: 'code', ph: '.item { border-radius: 30px }\n.buy  { background: var(--accent2) }\n:root { --font-head: Georgia, serif }' }),
        h('small', {}, 'Variables: --bg --surface --ink --muted --accent --accent-ink --accent2 --line --radius --font-head --font-body. Hooks: .top .mark .badge .stores .filters .group .items .item .pic .body .buy .tag .ideas')),
    ];
  },
  brand() {
    const b = cfg.brand, f = cfg.favicon, re = () => render();
    return [
      h('div', { class: 'head' }, h('h1', {}, 'Branding')),
      h('div', { class: 'panel' }, h('h2', {}, 'Words'), text('Title', 'title', { max: 120 }), text('Line under the title', 'subtitle', { max: 300 }), text('Badge', 'badge', { ph: "It's a girl!", max: 60 }), text('Footer', 'footer')),
      h('div', { class: 'panel' }, choices('Mark above the title', 'brand.mode', { monogram: ['Monogram', 'Drawn from your initials'], logo: ['Logo', 'Your own picture'], emoji: ['Emoji', 'One big emoji'], text: ['None', 'Title only'] }, (k, o) => h('span', {}, o[0], h('small', {}, o[1])), 'choices', re),
        b.mode === 'monogram' && [text('Initials', 'brand.initials', { max: 5, ph: 'J&M', hint: 'Up to 5 characters. Left blank, they come from the title.' }), choices('Style', 'brand.mark', boot.marks, (k, o) => h('span', {}, o))],
        b.mode === 'logo' && upload('Logo', 'brand.logo', 'A PNG or SVG with a clear background works best.'),
        b.mode === 'emoji' && text('Emoji', 'brand.emoji', { max: 8 }),
        b.mode !== 'text' && h('label', {}, 'Size', h('input', { type: 'range', min: 40, max: 320, value: String(b.logo_size), oninput: e => set('brand.logo_size', +e.target.value) })),
        check('Show the title as text too', 'brand.show_title', 'Turn off if your logo already says it.')),
      h('div', { class: 'panel' }, choices('Favicon (browser tab and phone icon)', 'favicon.mode', { auto: ['Match the mark', ''], monogram: ['Initials', 'On a solid tile'], emoji: ['Emoji', ''], upload: ['Upload', 'PNG, ICO or SVG'] }, (k, o) => h('span', {}, o[0], o[1] && h('small', {}, o[1])), 'choices', re),
        f.mode === 'emoji' && text('Emoji', 'favicon.emoji', { max: 8 }), f.mode === 'upload' && upload('Favicon', 'favicon.file', 'Square, at least 180 pixels.'),
        h('div', { class: 'row' }, h('img', { src: '/favicon.svg?t=' + Date.now(), width: 32, height: 32, alt: 'Your current favicon' }), h('small', {}, 'The one in use now. Save to update it.'))),
    ];
  },
  party() {
    const c = cfg.celebrate, p = c.popup, re = () => render(), show = w => { play = w; preview(); };
    const pick = k => { party(k); changed(); render(); show(p.kind === 'none' ? 'effect' : 'popup'); clearTimeout(timer); };
    const mine = boot.occasions[cfg.occasion].party, order = Object.entries(boot.parties).sort((a, b) => (b[0] === mine) - (a[0] === mine));
    const swatch = (k, o) => h('span', {}, h('b', { style: `background:${(o[1] || (k === 'custom' ? [c.color1] : [boot.themes[cfg.look.theme].accent]))[0]}` }), h('b', { style: `background:${(o[1] || (k === 'custom' ? [0, c.color2] : [0, boot.themes[cfg.look.theme].accent2]))[1]}` }), o[0]);
    return [
      h('div', { class: 'head' }, h('h1', {}, 'Fanfare')),
      h('div', { class: 'panel' }, h('h2', {}, 'Start from'), h('p', { class: 'hint' }, 'Fills in the ribbon, pop-up, colors and background. Change anything after.'), h('div', { class: 'row' }, order.map(([k, o]) => h('button', { class: 'btn', onclick: () => pick(k) }, o[0])))),
      h('div', { class: 'panel' }, choices('Colors for the ribbon, pop-up and effects', 'celebrate.colors', boot.partyColors, swatch, 'swatches', re), c.colors === 'custom' && h('div', { class: 'colors' }, color('Main', 'celebrate.color1'), color('Second', 'celebrate.color2'))),
      h('div', { class: 'panel' }, h('h2', {}, 'Effect'), h('div', { class: 'two' }, select('When the page opens', c.effect, boot.effects, v => { set('celebrate.effect', v); show('effect'); clearTimeout(timer); }), select('How much', c.amount, boot.amounts, v => set('celebrate.amount', v))),
        select('Sound', c.sound, boot.sounds, v => set('celebrate.sound', v), 'Browsers only allow sound after a tap, so guests hear it when they tap the pop-up.'),
        check('Only the first time each guest visits', 'celebrate.once', 'Off means every visit.'), h('div', {}, h('button', { class: 'btn', onclick: () => show('effect') }, 'Play it'))),
      h('div', { class: 'panel' }, choices('Ribbon', 'celebrate.ribbon.style', boot.ribbons, (k, o) => h('span', {}, o[0], o[1] && h('small', {}, o[1])), 'choices', re), c.ribbon.style !== 'none' && text('Ribbon text', 'celebrate.ribbon.text', { max: c.ribbon.style === 'corner' ? 20 : 40, ph: "It's a girl!" }), check('Tie a ribbon on every gift', 'celebrate.ribbon.cards')),
      h('div', { class: 'panel' }, choices('Pop-up', 'celebrate.popup.kind', boot.popups, (k, o) => h('span', {}, o[0], o[1] && h('small', {}, o[1])), 'choices', re),
        p.kind !== 'none' && [p.kind !== 'message' && text('Question before the reveal', 'celebrate.popup.tease', { ph: p.kind === 'guess' ? "Who's on the way?" : 'Boy or girl?', max: 60 }), p.kind === 'guess' && [text('Name that appears', 'celebrate.popup.name', { max: 40 }), choices('Mystery shape', 'celebrate.popup.critter', boot.critters, (k, n) => h('span', {}, h('img', { src: `/critter/${k}.svg`, alt: '', width: 74, height: 74, style: 'display:block;margin:0 auto 4px' }), n))], text(p.kind === 'reveal' ? 'The answer' : p.kind === 'guess' ? 'Line above the name' : 'Heading', 'celebrate.popup.heading', { ph: "It's a boy!", max: 80 }), text('Message', 'celebrate.popup.text', { rows: 3 }), h('div', { class: 'two' }, text('Button', 'celebrate.popup.button', { ph: 'See the registry', max: 40 }), p.kind !== 'guess' && text('Emoji', 'celebrate.popup.emoji', { max: 8 })), upload('Photo', 'celebrate.popup.photo', p.kind === 'guess' ? 'Your own picture in place of the shape. One with a clear background turns into a silhouette, and a regular photo starts out blurred.' : 'Shown in place of the emoji.'),
          p.kind !== 'message' && h('small', {}, 'The ribbon and badge stay hidden until the guest taps. Your title, message and theme do not, so keep the answer out of those.'),
          h('div', {}, h('button', { class: 'btn', onclick: () => show('popup') }, 'Show the pop-up'))]),
    ];
  },
  settings() {
    const o = 'options.', cur = h('input', { type: 'password', autocomplete: 'current-password' }), pw = h('input', { type: 'password', autocomplete: 'new-password' }), guest = h('input', { type: 'text', autocomplete: 'off' });
    const pass = async b => { try { const d = await api('password', b); locked = d.guest_locked; toast('Password updated'); render(); } catch (e) { toast(e.message); } };
    return [
      h('div', { class: 'head' }, h('h1', {}, 'Settings')),
      h('div', { class: 'panel' }, h('h2', {}, 'What guests see'), check('Prices', o + 'show_prices'), check('Store names', o + 'show_stores'), check('Search and filters', o + 'show_filters'), check('Sort gifts into categories', o + 'group'), check('Gifts already bought', o + 'show_purchased', 'In their own section at the bottom.'), text('Heading for ideas', o + 'ideas_title', { max: 60 })),
      h('div', { class: 'panel' }, h('h2', {}, 'Reading the stores'), text('Minutes between checks', o + 'refresh_minutes', { type: 'number', hint: 'From 15 to 1440. Checking too often can make a store block you.' }), check('Ask search engines not to list this page', o + 'hide_from_search')),
      h('div', { class: 'panel' }, h('h2', {}, 'Guest password'), h('p', { class: 'hint' }, locked ? 'Guests need a password to see the page.' : 'Anyone with the link can see the page.'), h('label', {}, 'New guest password', guest), h('div', { class: 'row' }, h('button', { class: 'btn', onclick: () => guest.value ? pass({ kind: 'guest', password: guest.value }) : toast('Type a password first') }, locked ? 'Change it' : 'Turn on'), locked && h('button', { class: 'plain', onclick: () => pass({ kind: 'guest', password: '' }) }, 'Turn off'))),
      h('div', { class: 'panel' }, h('h2', {}, 'Single sign-on'), boot.sso.on
        ? h('p', {}, `Admins can sign in with ${boot.sso.name}.` + (boot.sso.user ? ` You're signed in as ${boot.sso.user}.` : '') + (boot.sso.only ? ' The admin password is turned off.' : ''))
        : h('p', { class: 'hint' }, 'Sign in with Authentik or another OpenID Connect provider. Turn it on in the container settings with OIDC_ISSUER, OIDC_CLIENT_ID and OIDC_ADMINS. The README has the steps.')),
      !boot.sso.only && h('div', { class: 'panel' }, h('h2', {}, 'Admin password'), h('div', { class: 'two' }, !boot.sso.user && h('label', {}, 'Current', cur), h('label', {}, 'New', pw)), h('div', {}, h('button', { class: 'btn', onclick: () => pass({ kind: 'admin', current: cur.value, password: pw.value }) }, 'Change password'))),
    ];
  },
};

function tester(make, out) {
  const b = h('button', {
    class: 'btn', onclick: async () => {
      b.disabled = true; b.textContent = 'Reading the page…'; out.replaceChildren();
      try {
        const d = await api('test', make());
        out.append(h('div', { class: 'note' }, `${d.store}: found ${d.count} gifts. ` + (d.qty_known ? 'Bought gifts will drop off by themselves.' : "This store doesn't show what's been bought, so hide bought gifts yourself on the Gifts tab."),
          h('div', { class: 'sample' }, d.items.map(i => h('figure', {}, i.image && h('img', { src: i.image, alt: '', referrerpolicy: 'no-referrer' }), h('figcaption', {}, i.title))))));
      } catch (e) { out.append(h('p', { class: 'note bad' }, e.message + ' You can still add it: guests get a link to the store.')); }
      b.disabled = false; b.textContent = 'Test';
    }
  }, 'Test');
  return b;
}
function source(s, n) {
  const st = status[s.id] || {}, out = h('div', { 'aria-live': 'polite' }), p = `sources.${n}.`;
  const line = s.reader === 'link' ? 'Shown as a link only' : st.ok ? `${st.needed} of ${st.count} gifts still needed, read ${ago(st.ok)}` : running ? 'Reading…' : 'Not read yet';
  const sel = { item: 'Each gift (required)', title: 'Name', price: 'Price', image: 'Picture', link: 'Link', requested: 'Number wanted', purchased: 'Number bought' };
  return h('div', { class: 'panel src' }, h('div', {}, h('h2', {}, s.name || st.store || new URL(s.url).hostname), h('p', { class: 'url' }, s.url), h('p', {}, line)),
    h('button', { class: 'plain', onclick: () => { cfg.sources.splice(n, 1); changed(); render(); } }, 'Remove'),
    st.error && h('p', { class: 'note bad', style: 'grid-column:1/-1' }, st.error + (st.ok ? '. Showing the last good list.' : '')),
    st.ok && !st.qty_known && s.kind === 'registry' && s.reader !== 'link' && h('p', { class: 'note', style: 'grid-column:1/-1' }, "This store doesn't show what's been bought, so hide bought gifts yourself on the Gifts tab."),
    h('details', { open: !!s._open, ontoggle: e => Object.defineProperty(s, '_open', { value: e.target.open, writable: true, configurable: true, enumerable: false }) }, h('summary', {}, 'Options'), h('div', {},
      h('div', { class: 'two' }, text('Name shown to guests', p + 'name', { ph: st.store }), select('Show as', s.kind, { registry: 'Gifts to buy', ideas: 'Ideas' }, v => set(p + 'kind', v))),
      select('How to read it', s.reader, { auto: 'Automatic', selectors: 'With my own CSS selectors', link: "Don't read it, just link to it" }, v => { set(p + 'reader', v); render(); }),
      s.reader === 'selectors' && [h('small', {}, 'For stores the automatic reader gets wrong. Right-click a gift on the store page, choose Inspect, and copy the class names.'), h('div', { class: 'two' }, Object.entries(sel).map(([k, l]) => h('label', {}, l, h('input', { value: (s.selectors || {})[k] || '', placeholder: k === 'item' ? '.registry-item' : '', oninput: e => { (s.selectors ||= {})[k] = e.target.value; changed(); } }))))],
      h('div', {}, tester(() => s, out)), out)));
}
function gift(i) {
  const o = () => cfg.overrides[i.id] || {}, put = (k, v) => { const x = { ...o(), [k]: v }; if (!v) delete x[k]; Object.keys(x).length ? cfg.overrides[i.id] = x : delete cfg.overrides[i.id]; changed(); };
  const row = h('div', { class: 'gift' + (o().hidden ? ' off' : '') }, i.image ? h('img', { src: i.image, alt: '', loading: 'lazy', referrerpolicy: 'no-referrer' }) : h('i'),
    h('div', {}, h('b', {}, i.title), h('small', {}, [i.store_name, i.price, i.group, i.needed ? `${i.needed} needed` : 'bought'].filter(Boolean).join(', '))),
    h('div', { class: 'row' },
      h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: !!o().must, onchange: e => put('must', e.target.checked) }), 'Most wanted'),
      h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: !!o().hidden, onchange: e => { put('hidden', e.target.checked); row.classList.toggle('off', e.target.checked); } }), 'Hide'),
      h('button', { class: 'plain', onclick: () => { const x = $('.edit', row); if (x) return x.remove(); row.append(h('div', { class: 'edit two' }, h('label', {}, 'Name on your page', h('input', { value: o().title || '', placeholder: i.title, oninput: e => put('title', e.target.value) })), h('label', {}, 'Category', h('input', { value: o().category || '', placeholder: i.group, oninput: e => put('category', e.target.value) })))); } }, 'Edit')));
  return row;
}

const modeBox = $('#mode'); modeBox.value = mode.get(); modeBox.onchange = () => mode.set(modeBox.value);
function render() { $('#main').replaceChildren(...views[tab]().flat(9).filter(Boolean)); }
function open(t, push = true) {
  tab = views[t] ? t : 'stores';
  $$('[data-tab]').forEach(b => b.setAttribute('aria-selected', b.dataset.tab === tab));
  const live = ['event', 'look', 'brand', 'party'].includes(tab);
  $('#side').hidden = !live; $('.shell').classList.toggle('split', live);
  if (push) history.replaceState(null, '', '#' + tab);
  render(); if (live) { fit(); preview(); } scrollTo(0, 0);
}
let phone = false;
function fit() { const w = $('.frame').clientWidth, H = $('.frame').clientHeight, f = $('iframe'), base = phone ? 390 : 1280, k = Math.min(phone ? 1 : w / base, w / base); f.style.width = base + 'px'; f.style.height = H / k + 'px'; f.style.transform = `scale(${k})`; f.style.left = Math.max(0, (w - base * k) / 2) + 'px'; }
$$('.sizes button').forEach(b => b.onclick = () => { phone = b.dataset.w === 'phone'; $$('.sizes button').forEach(x => x.setAttribute('aria-pressed', x === b)); fit(); });
addEventListener('resize', fit);
$$('[data-tab]').forEach(b => b.onclick = () => open(b.dataset.tab));
open(location.hash.slice(1)); poll();
