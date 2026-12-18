// Textos y colores compartidos de proyectos, alcance y documentos.
export const KINDS = {
  cliente: { label: 'Cliente', color: '#e0343f', text: 'Pentest para una empresa, con documentos y etapas comerciales.' },
  laboratorio: { label: 'Laboratorio', color: '#6b8afd', text: 'Máquinas de práctica: HTB, TryHackMe, tu propio lab.' },
  ctf: { label: 'CTF', color: '#b07cf0', text: 'Competencias y retos, solo o en equipo.' },
  propio: { label: 'Sitio propio', color: '#3fa37a', text: 'Tus propios sistemas, con tu autorización.' },
};

export const STAGES = {
  contacto: 'Contacto',
  propuesta: 'Propuesta',
  documentos: 'Documentos',
  ejecucion: 'Ejecución',
  informe: 'Informe',
  retest: 'Re-test',
  cierre: 'Cierre',
};

export const SCOPE_KINDS = {
  web: { label: 'Web', color: '#6b8afd' },
  api: { label: 'API', color: '#b07cf0' },
  dominio: { label: 'Dominio', color: '#4fb3d9' },
  ip: { label: 'IP', color: '#3fbf86' },
  rango: { label: 'Rango', color: '#3fa37a' },
  movil: { label: 'Móvil', color: '#e8a33d' },
  otro: { label: 'Otro', color: '#a5a5ad' },
};

export const DOC_KINDS = {
  nda: { label: 'NDA', group: 'Legales' },
  propuesta: { label: 'Propuesta', group: 'Legales' },
  alcance: { label: 'Alcance', group: 'Legales' },
  autorizacion: { label: 'Autorización', group: 'Legales' },
  anexo: { label: 'Anexo', group: 'Anexos' },
  otro: { label: 'Otro', group: 'Otros' },
};

export const DOC_STATUS = {
  borrador: { label: 'Borrador', color: '#a5a5ad', bg: '#1d1d22' },
  enviado: { label: 'Enviado', color: '#e8a33d', bg: 'rgba(232,163,61,.12)' },
  firmado: { label: 'Firmado', color: '#3fbf86', bg: 'rgba(63,191,134,.12)' },
  aceptado: { label: 'Aceptado', color: '#3fbf86', bg: 'rgba(63,191,134,.12)' },
  adjunto: { label: 'Adjunto', color: '#a5a5ad', bg: '#1d1d22' },
};

export const SERVICES = [
  'Pentesting Web y API',
  'Pentesting de infraestructura',
  'Pentesting móvil',
  'Mapeo de exposición',
  'Automatización ofensiva',
  'Re-test',
];

export function tagStyle(color) {
  return `color:${color};background:${color}1f;border:1px solid ${color}40`;
}
