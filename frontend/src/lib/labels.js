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

export const DOC_STATUS = {
  borrador: { label: 'Borrador', color: '#a5a5ad', bg: '#1d1d22' },
  enviado: { label: 'Enviado', color: '#e8a33d', bg: 'rgba(232,163,61,.12)' },
  firmado: { label: 'Firmado', color: '#3fbf86', bg: 'rgba(63,191,134,.12)' },
  aceptado: { label: 'Aceptado', color: '#3fbf86', bg: 'rgba(63,191,134,.12)' },
  adjunto: { label: 'Adjunto', color: '#a5a5ad', bg: '#1d1d22' },
};

export function tagStyle(color) {
  return `color:${color};background:${color}1f;border:1px solid ${color}40`;
}
