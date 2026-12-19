// Preferencias de apariencia de este navegador: tema e idioma de la interfaz.
const read = (k, d) => { try { return localStorage.getItem(k) || d; } catch { return d; } };
const write = (k, v) => { try { localStorage.setItem(k, v); } catch {} };

export const prefs = $state({ theme: read('reves.theme', 'dark'), lang: read('reves.lang', 'es') });
export const THEMES = [
  { id: 'dark', label: 'Oscuro', icon: 'moon' },
  { id: 'light', label: 'Claro', icon: 'sun' },
];
// El idioma de la interfaz llega en una próxima entrega; la preferencia ya se guarda.
export const LANGS = [
  { id: 'es', label: 'Español', ready: true },
  { id: 'en', label: 'English', ready: false },
  { id: 'pt', label: 'Português', ready: false },
  { id: 'fr', label: 'Français', ready: false },
];

export function applyTheme() {
  document.documentElement.dataset.theme = prefs.theme;
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = prefs.theme === 'light' ? '#f3f3f5' : '#0d0d10';
}
export function setTheme(t) { prefs.theme = t; write('reves.theme', t); applyTheme(); }
export function setLang(l) { prefs.lang = l; write('reves.lang', l); document.documentElement.lang = l; }
