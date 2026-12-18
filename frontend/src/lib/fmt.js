export function fdate(iso, { year = true } = {}) {
  if (!iso) return '—';
  const [y, m, d] = iso.slice(0, 10).split('-');
  return year ? `${d}/${m}/${y}` : `${d}/${m}`;
}
export function size(b) {
  if (b == null) return '—';
  if (b >= 1048576) return (b / 1048576).toFixed(1).replace('.', ',') + ' MB';
  return Math.max(1, Math.round(b / 1024)) + ' KB';
}
export function ext(name) {
  const m = /\.([a-z0-9]{1,5})$/i.exec(name || '');
  return m ? m[1].toUpperCase() : '—';
}
export function inDays(n) {
  if (n < 0) return n === -1 ? 'venció ayer' : `venció hace ${-n} días`;
  if (n === 0) return 'hoy';
  if (n === 1) return 'mañana';
  return `en ${n} días`;
}
