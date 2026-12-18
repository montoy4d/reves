// Textos y colores compartidos.
export const KINDS = {
  cliente: { label: 'Cliente', color: '#e0343f', icon: 'briefcase', text: 'Servicio contratado por una empresa o una persona, con documentos, etapas comerciales e informe.' },
  bugbounty: { label: 'Bug bounty', color: '#e8a33d', icon: 'bug', text: 'Programas públicos o privados: alcance del programa, reportes enviados y recompensas.' },
  practica: { label: 'Práctica', color: '#6b8afd', icon: 'flask', text: 'Entrenamiento: laboratorios, CTF o tu propio entorno.' },
};

export const PRACTICE = {
  laboratorio: { label: 'Laboratorio', color: '#6b8afd', text: 'Máquinas de HTB, TryHackMe, PortSwigger…' },
  ctf: { label: 'CTF', color: '#b07cf0', text: 'Competencias y retos, solo o en equipo.' },
  entorno: { label: 'Entorno propio', color: '#3fa37a', text: 'Tu homelab, servidores, VMs o tu propio sitio.' },
};

// Etiqueta y color visibles de un proyecto (la práctica muestra su subtipo).
export function kindOf(p) {
  if (p.kind === 'practica') return PRACTICE[p.practice_type] || PRACTICE.entorno;
  return KINDS[p.kind] || KINDS.cliente;
}

const STAGE_LABELS = {
  contacto: 'Contacto', propuesta: 'Propuesta', documentos: 'Documentos', ejecucion: 'Ejecución', informe: 'Informe',
  retest: 'Re-test', reconocimiento: 'Reconocimiento', pruebas: 'Pruebas', reportes: 'Reportando', explotacion: 'Explotación',
  escalada: 'Escalada', preparacion: 'Preparación', competencia: 'En competencia', writeups: 'Write-ups', remediacion: 'Remediación',
};
const CLOSE = { cliente: 'Cierre', bugbounty: 'Cerrado', laboratorio: 'Completado', ctf: 'Terminado', entorno: 'Terminado' };

export function stageLabel(p, s) {
  if (s === 'cierre') return CLOSE[p.kind === 'practica' ? p.practice_type : p.kind] || 'Cierre';
  return STAGE_LABELS[s] || s;
}

export const DOC_STATUS = {
  borrador: { label: 'Borrador', color: '#a5a5ad', bg: '#1d1d22' },
  enviado: { label: 'Enviado', color: '#e8a33d', bg: 'rgba(232,163,61,.12)' },
  firmado: { label: 'Firmado', color: '#3fbf86', bg: 'rgba(63,191,134,.12)' },
  aceptado: { label: 'Aceptado', color: '#3fbf86', bg: 'rgba(63,191,134,.12)' },
  adjunto: { label: 'Adjunto', color: '#a5a5ad', bg: '#1d1d22' },
};

export const SEVERITY = {
  critica: { label: 'Crítica', color: '#ff5a64', solid: '#b31b26' },
  alta: { label: 'Alta', color: '#ff7a82', solid: '#e0343f' },
  media: { label: 'Media', color: '#f09a4f', solid: '#d9731f' },
  baja: { label: 'Baja', color: '#d9b45a', solid: '#c49a2c' },
  informativa: { label: 'Informativa', color: '#a5a5ad', solid: '#4a4a52' },
};

export const BB_STATUS = {
  borrador: { label: 'Borrador', color: '#a5a5ad', group: 'borrador' },
  enviado: { label: 'Enviado', color: '#9d8cf8', group: 'abierto' },
  mas_info: { label: 'Necesita más info', color: '#5aa9e6', group: 'abierto' },
  triaged: { label: 'Triaged', color: '#e8a33d', group: 'valido' },
  aceptado: { label: 'Aceptado', color: '#2fb3a0', group: 'valido' },
  resuelto: { label: 'Resuelto', color: '#3fbf86', group: 'valido' },
  duplicado: { label: 'Duplicado', color: '#b8906a', group: 'cerrado' },
  informativo: { label: 'Informativo', color: '#8b8b94', group: 'cerrado' },
  no_aplica: { label: 'No aplica', color: '#ff6b74', group: 'cerrado' },
  fuera_alcance: { label: 'Fuera de alcance', color: '#d0505a', group: 'cerrado' },
};

export const WEAKNESSES = [
  'IDOR / control de acceso roto', 'XSS reflejado', 'XSS almacenado', 'XSS basado en DOM', 'Inyección SQL', 'SSRF', 'RCE',
  'CSRF', 'Redirección abierta', 'Exposición de información', 'Bypass de autenticación', 'Lógica de negocio',
  'Toma de subdominio', 'XXE', 'Path traversal', 'Deserialización insegura', 'Condición de carrera', 'Configuración incorrecta de CORS',
];

export function tagStyle(color) {
  return `color:${color};background:${color}1f;border:1px solid ${color}40`;
}

export function money(map) {
  const parts = Object.entries(map || {}).map(([c, v]) =>
    new Intl.NumberFormat('es', { style: 'currency', currency: c, maximumFractionDigits: v % 1 ? 2 : 0 }).format(v));
  return parts.length ? parts.join(' · ') : '—';
}
