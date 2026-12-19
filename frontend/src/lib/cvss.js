// CVSS 3.1 (puntaje base), la misma fórmula que valida el servidor.
export const METRICS = [
  { k: 'AV', label: 'Vector de ataque', opts: [['N', 'Red'], ['A', 'Adyacente'], ['L', 'Local'], ['P', 'Físico']] },
  { k: 'AC', label: 'Complejidad', opts: [['L', 'Baja'], ['H', 'Alta']] },
  { k: 'PR', label: 'Privilegios requeridos', opts: [['N', 'Ninguno'], ['L', 'Bajos'], ['H', 'Altos']] },
  { k: 'UI', label: 'Interacción del usuario', opts: [['N', 'Ninguna'], ['R', 'Requerida']] },
  { k: 'S', label: 'Alcance', opts: [['U', 'Sin cambio'], ['C', 'Cambia']] },
  { k: 'C', label: 'Confidencialidad', opts: [['H', 'Alta'], ['L', 'Baja'], ['N', 'Ninguna']] },
  { k: 'I', label: 'Integridad', opts: [['H', 'Alta'], ['L', 'Baja'], ['N', 'Ninguna']] },
  { k: 'A', label: 'Disponibilidad', opts: [['H', 'Alta'], ['L', 'Baja'], ['N', 'Ninguna']] },
];
const W = {
  AV: { N: 0.85, A: 0.62, L: 0.55, P: 0.2 }, AC: { L: 0.77, H: 0.44 }, UI: { N: 0.85, R: 0.62 },
  CIA: { H: 0.56, L: 0.22, N: 0 },
};
export const RE = /^CVSS:3\.1\/AV:[NALP]\/AC:[LH]\/PR:[NLH]\/UI:[NR]\/S:[UC]\/C:[HLN]\/I:[HLN]\/A:[HLN]$/;

export function parse(v) {
  if (!RE.test(v || '')) return null;
  return Object.fromEntries(v.split('/').slice(1).map((p) => p.split(':')));
}
export const vector = (m) => 'CVSS:3.1/' + METRICS.map(({ k }) => `${k}:${m[k]}`).join('/');

function roundup(x) {
  const i = Math.round(x * 100000);
  return i % 10000 === 0 ? i / 100000 : (Math.floor(i / 10000) + 1) / 10;
}
export function score(m) {
  const ch = m.S === 'C';
  const pr = { N: 0.85, L: ch ? 0.68 : 0.62, H: ch ? 0.5 : 0.27 }[m.PR];
  const iss = 1 - (1 - W.CIA[m.C]) * (1 - W.CIA[m.I]) * (1 - W.CIA[m.A]);
  const impact = ch ? 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15 : 6.42 * iss;
  const expl = 8.22 * W.AV[m.AV] * W.AC[m.AC] * pr * W.UI[m.UI];
  if (impact <= 0) return 0;
  return roundup(Math.min(ch ? 1.08 * (impact + expl) : impact + expl, 10));
}
export function severityOf(s) {
  if (s >= 9) return 'critica';
  if (s >= 7) return 'alta';
  if (s >= 4) return 'media';
  if (s > 0) return 'baja';
  return 'informativa';
}

// Debilidades comunes (CWE) para sugerir; se puede escribir cualquier otra.
export const CWES = [
  'CWE-639 · IDOR (clave controlada por el usuario)', 'CWE-862 · Falta de autorización', 'CWE-284 · Control de acceso inadecuado',
  'CWE-287 · Autenticación inadecuada', 'CWE-307 · Sin límite de intentos', 'CWE-521 · Contraseñas débiles', 'CWE-613 · Sesión sin expiración',
  'CWE-798 · Credenciales embebidas', 'CWE-79 · Cross-site scripting (XSS)', 'CWE-89 · Inyección SQL', 'CWE-78 · Inyección de comandos',
  'CWE-94 · Inyección de código', 'CWE-1336 · Inyección de plantillas (SSTI)', 'CWE-918 · SSRF', 'CWE-22 · Path traversal', 'CWE-611 · XXE',
  'CWE-502 · Deserialización insegura', 'CWE-434 · Subida de archivos sin restricción', 'CWE-352 · CSRF', 'CWE-601 · Redirección abierta',
  'CWE-942 · CORS permisivo', 'CWE-1021 · Clickjacking', 'CWE-200 · Exposición de información', 'CWE-209 · Mensajes de error detallados',
  'CWE-319 · Transmisión en texto claro', 'CWE-326 · Cifrado débil', 'CWE-16 · Configuración insegura', 'CWE-1104 · Componentes desactualizados',
];
