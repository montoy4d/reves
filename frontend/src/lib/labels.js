import { loc } from './i18n.js';
// Textos y colores compartidos.
export const KINDS = {
  cliente: { label: 'Cliente', color: '#c0767c', icon: 'briefcase', glyph: 'briefcase', text: 'Servicio contratado por una empresa o una persona, con documentos, etapas comerciales e informe.' },
  bugbounty: { label: 'Bug bounty', color: '#bea27a', icon: 'bug', glyph: 'bug', text: 'Programas públicos o privados: alcance del programa, reportes enviados y recompensas.' },
  practica: { label: 'Práctica', color: '#8794c4', icon: 'flask', glyph: 'beaker', text: 'Entrenamiento: laboratorios, CTF o tu propio entorno.' },
};

export const PRACTICE = {
  laboratorio: { label: 'Laboratorio', color: '#8794c4', glyph: 'beaker', text: 'Máquinas de HTB, TryHackMe, PortSwigger…' },
  ctf: { label: 'CTF', color: '#9b8fbf', glyph: 'flag', text: 'Competencias y retos, solo o en equipo.' },
  entorno: { label: 'Entorno propio', color: '#77a88d', glyph: 'server', text: 'Tu homelab, servidores, VMs o tu propio sitio.' },
};

// Etiqueta, color y glifo visibles de un proyecto (la práctica muestra su subtipo).
export function kindOf(p) {
  if (p.kind === 'practica') return PRACTICE[p.practice_type] || PRACTICE.entorno;
  return KINDS[p.kind] || KINDS.cliente;
}

// Perfiles de servicio: ejemplos del alcance, tipo de activo sugerido, herramientas y datos propios.
export const PROFILES = {
  web: { label: 'Web', asset: 'web', scope: 'app.tuempresa.com, https://tuapp.com/admin…',
    tools: ['Burp Suite', 'ffuf', 'feroxbuster', 'nuclei', 'sqlmap', 'nikto', 'wpscan', 'Navegador', 'curl', 'httpx', 'testssl.sh'],
    fields: [['test_roles', 'Cuentas o roles de prueba', 'admin, usuario estándar, invitado'], ['auth', 'Autenticación', 'Usuario y contraseña con MFA']] },
  api: { label: 'API', asset: 'api', scope: 'https://api.tuempresa.com/v2…',
    tools: ['Burp Suite', 'Postman', 'curl', 'ffuf', 'kiterunner', 'nuclei', 'sqlmap', 'jwt_tool', 'Arjun'],
    fields: [['api_docs', 'Documentación', 'Swagger, OpenAPI o colección de Postman'], ['auth', 'Autenticación', 'OAuth 2.0, JWT, API key…'], ['test_roles', 'Cuentas o roles de prueba', 'cliente, administrador']] },
  movil: { label: 'Móvil', asset: 'movil', scope: 'com.tuempresa.app, API del backend…',
    tools: ['MobSF', 'Frida', 'objection', 'jadx', 'apktool', 'Burp Suite', 'adb', 'Drozer'],
    fields: [['app_platform', 'Plataforma', 'Android, iOS o ambas'], ['app_id', 'Paquete o bundle ID', 'com.tuempresa.app'], ['app_version', 'Versión', '3.4.1']] },
  infra_ext: { label: 'Infraestructura externa', asset: 'rango', scope: '203.0.113.0/24, vpn.tuempresa.com…',
    tools: ['nmap', 'masscan', 'naabu', 'nuclei', 'testssl.sh', 'subfinder', 'amass', 'httpx', 'Metasploit', 'hydra'],
    fields: [['segments', 'Rangos públicos', '203.0.113.0/24'], ['site', 'Ventana de pruebas', 'Lunes a viernes, 22:00 a 06:00']] },
  infra_int: { label: 'Infraestructura interna', asset: 'rango', scope: '10.10.0.0/16, srv-archivos…',
    tools: ['nmap', 'masscan', 'NetExec', 'Responder', 'Metasploit', 'enum4linux-ng', 'smbclient', 'nuclei', 'hydra'],
    fields: [['segments', 'Segmentos', '10.10.0.0/16, VLAN de servidores'], ['vpn', 'Acceso', 'VPN, equipo en sitio o VM entregada']] },
  ad: { label: 'Active Directory', asset: 'dominio', scope: 'corp.local, dc01.corp.local…',
    tools: ['BloodHound', 'NetExec', 'Impacket', 'Rubeus', 'Certipy', 'Kerbrute', 'Responder', 'mimikatz', 'ldapsearch'],
    fields: [['ad_domain', 'Dominio', 'corp.local'], ['dc', 'Controladores de dominio', 'dc01, dc02'], ['test_roles', 'Usuario de partida', 'Usuario de dominio sin privilegios']] },
  cloud: { label: 'Cloud', asset: 'otro', scope: 'Cuenta de producción, bucket de respaldos…',
    tools: ['ScoutSuite', 'Prowler', 'Pacu', 'CloudFox', 'aws cli', 'az cli', 'gcloud', 'trivy'],
    fields: [['cloud_provider', 'Proveedor', 'AWS, Azure o Google Cloud'], ['cloud_accounts', 'Cuentas o suscripciones', 'Producción y pruebas']] },
  wifi: { label: 'Inalámbrico', asset: 'otro', scope: 'Red corporativa, red de invitados…',
    tools: ['aircrack-ng', 'airodump-ng', 'hcxdumptool', 'hashcat', 'bettercap', 'Kismet', 'eaphammer', 'wifite'],
    fields: [['ssids', 'Redes (SSID)', 'Corporativa, Invitados'], ['site', 'Sede', 'Oficina principal, piso 3']] },
  general: { label: 'General', asset: 'otro', scope: 'app.tuempresa.com, 203.0.113.10…',
    tools: ['nmap', 'Burp Suite', 'ffuf', 'nuclei', 'curl', 'Navegador', 'Metasploit', 'Manual'],
    fields: [] },
};
export const profileOf = (p) => PROFILES[p?.profile] || PROFILES.general;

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
  borrador: { label: 'Borrador', color: '#8d8d96', bg: '#1d1d22' },
  enviado: { label: 'Enviado', color: '#bea27a', bg: 'rgba(232,163,61,.12)' },
  firmado: { label: 'Firmado', color: '#77a88d', bg: 'rgba(63,191,134,.12)' },
  aceptado: { label: 'Aceptado', color: '#77a88d', bg: 'rgba(63,191,134,.12)' },
  adjunto: { label: 'Adjunto', color: '#8d8d96', bg: '#1d1d22' },
};

export const SEVERITY = {
  critica: { label: 'Crítica', color: '#d9737a', solid: '#9e3a42' },
  alta: { label: 'Alta', color: '#c98a8e', solid: '#b8545b' },
  media: { label: 'Media', color: '#c9a07a', solid: '#b7793f' },
  baja: { label: 'Baja', color: '#c9b47e', solid: '#b39a52' },
  informativa: { label: 'Informativa', color: '#9a9aa3', solid: '#4a4a52' },
};

export const BB_STATUS = {
  borrador: { label: 'Borrador', color: '#8d8d96', group: 'borrador' },
  enviado: { label: 'Enviado', color: '#9b8fbf', group: 'abierto' },
  mas_info: { label: 'Necesita más info', color: '#7d9fbb', group: 'abierto' },
  triaged: { label: 'Triaged', color: '#bea27a', group: 'valido' },
  aceptado: { label: 'Aceptado', color: '#6ea3a8', group: 'valido' },
  resuelto: { label: 'Resuelto', color: '#77a88d', group: 'valido' },
  duplicado: { label: 'Duplicado', color: '#b39a7e', group: 'cerrado' },
  informativo: { label: 'Informativo', color: '#8b8b94', group: 'cerrado' },
  no_aplica: { label: 'No aplica', color: '#c0767c', group: 'cerrado' },
  fuera_alcance: { label: 'Fuera de alcance', color: '#bd8070', group: 'cerrado' },
};

export const WEAKNESSES = [
  'IDOR / control de acceso roto', 'XSS reflejado', 'XSS almacenado', 'XSS basado en DOM', 'Inyección SQL', 'SSRF', 'RCE',
  'CSRF', 'Redirección abierta', 'Exposición de información', 'Bypass de autenticación', 'Lógica de negocio',
  'Toma de subdominio', 'XXE', 'Path traversal', 'Deserialización insegura', 'Condición de carrera', 'Configuración incorrecta de CORS',
];


export function money(map) {
  const parts = Object.entries(map || {}).map(([c, v]) =>
    new Intl.NumberFormat(loc(), { style: 'currency', currency: c, maximumFractionDigits: v % 1 ? 2 : 0 }).format(v));
  return parts.length ? parts.join(' · ') : '—';
}

export const FINDING_STATUS = {
  abierto: { label: 'Abierto', color: '#c0767c' },
  corregido: { label: 'Corregido', color: '#bea27a' },
  verificado: { label: 'Verificado', color: '#77a88d' },
  aceptado: { label: 'Riesgo aceptado', color: '#9b8fbf' },
  falso_positivo: { label: 'Falso positivo', color: '#8d8d96' },
};

// Comandos reutilizables (Plantillas → Comandos y la pestaña Herramientas).
export const CMD_CATEGORIES = {
  reconocimiento: 'Reconocimiento',
  web: 'Web',
  infraestructura: 'Infraestructura',
  active_directory: 'Active Directory',
  explotacion: 'Explotación',
  general: 'General',
};
export const CMD_VARS = {
  objetivo: 'IP o host del objetivo',
  url: 'URL base, con https://',
  dominio: 'Dominio sin protocolo',
  puerto: 'Puerto o lista de puertos',
  lhost: 'Tu IP de origen o de escucha',
  wordlist: 'Ruta de tu diccionario',
  usuario: 'Usuario de prueba',
};
// Parte un comando en texto y variables para resaltarlas o rellenarlas.
export function cmdParts(cmd) {
  const out = [];
  let last = 0;
  for (const m of cmd.matchAll(/\{(\w+)\}/g)) {
    if (m.index > last) out.push({ t: cmd.slice(last, m.index) });
    out.push({ v: m[1] });
    last = m.index + m[0].length;
  }
  if (last < cmd.length) out.push({ t: cmd.slice(last) });
  return out;
}
