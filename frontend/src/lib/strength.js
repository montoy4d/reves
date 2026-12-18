// Estimación sencilla de la fortaleza de una contraseña (0 a 4).
const COMMON = ['password', 'contraseña', 'qwerty', '123456', 'admin', 'reves', 'montoy4d', 'letmein'];

export function strength(pw) {
  if (!pw) return { score: 0, label: '' };
  let pool = 0;
  if (/[a-z]/.test(pw)) pool += 26;
  if (/[A-Z]/.test(pw)) pool += 26;
  if (/[0-9]/.test(pw)) pool += 10;
  if (/[^A-Za-z0-9]/.test(pw)) pool += 33;
  let bits = pw.length * Math.log2(Math.max(pool, 1));
  const lower = pw.toLowerCase();
  if (COMMON.some((w) => lower.includes(w))) bits -= 20;
  if (/(.)\1{2,}/.test(pw)) bits -= 10;
  const score = pw.length < 12 ? Math.min(1, bits > 30 ? 1 : 0) : bits < 60 ? 2 : bits < 80 ? 3 : 4;
  return { score, label: ['Muy débil', 'Débil', 'Aceptable', 'Fuerte', 'Muy fuerte'][score] };
}
