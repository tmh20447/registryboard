// Light, dark or match the device. Runs before the page draws so it never flashes.
(() => {
  const root = document.documentElement, sys = matchMedia('(prefers-color-scheme: dark)');
  const get = () => { try { return localStorage.getItem('mode') || 'auto'; } catch { return 'auto'; } };
  const paint = m => { root.dataset.mode = m === 'auto' ? (sys.matches ? 'dark' : 'light') : m; };
  paint(get()); sys.addEventListener('change', () => paint(get()));
  window.mode = { get, set(m) { try { localStorage.setItem('mode', m); } catch { } paint(m); } };
})();
