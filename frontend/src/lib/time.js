import { loc } from './i18n.js';
// Fechas relativas en español: "hace 5 min", "ayer", "hace 3 días".
export function ago(iso) {
  if (!iso) return '—';
  const d = new Date(iso.endsWith('Z') ? iso : iso + 'Z');
  const s = Math.max(0, (Date.now() - d.getTime()) / 1000);
  if (s < 60) return 'hace un momento';
  if (s < 3600) return `hace ${Math.floor(s / 60)} min`;
  if (s < 86400) return `hace ${Math.floor(s / 3600)} h`;
  const days = Math.floor(s / 86400);
  if (days === 1) return 'ayer';
  if (days < 30) return `hace ${days} días`;
  return d.toLocaleDateString(loc(), { day: 'numeric', month: 'short', year: 'numeric' });
}
