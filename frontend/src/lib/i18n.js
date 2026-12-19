// Traducción de la interfaz. Los textos se escriben en español; si el idioma elegido es otro,
// un observador traduce el texto visible y los atributos (placeholder, title, aria-label).
// El contenido del usuario (notas, Markdown, campos) no se toca.
import EN from './i18n-en.js';
import { prefs } from './prefs.svelte.js';

export const loc = () => (prefs.lang === 'en' ? 'en' : 'es');

const t = (s) => tr(s);
const plural = (n, one, many) => (+n === 1 ? one : many);
const UNITS = {
  activo: ['asset', 'assets'], activos: ['asset', 'assets'], proyecto: ['project', 'projects'], proyectos: ['project', 'projects'],
  reto: ['challenge', 'challenges'], retos: ['challenge', 'challenges'], hallazgo: ['finding', 'findings'], hallazgos: ['finding', 'findings'],
  entrada: ['entry', 'entries'], entradas: ['entry', 'entries'], sesión: ['session', 'sessions'], sesiones: ['session', 'sessions'],
  documento: ['document', 'documents'], documentos: ['document', 'documents'], nota: ['note', 'notes'], notas: ['note', 'notes'],
  comando: ['command', 'commands'], comandos: ['command', 'commands'], reporte: ['report', 'reports'], reportes: ['report', 'reports'],
  borrador: ['draft', 'drafts'], borradores: ['draft', 'drafts'], palabras: ['word', 'words'], intentos: ['attempt', 'attempts'],
  'write-up': ['write-up', 'write-ups'], 'write-ups': ['write-up', 'write-ups'], día: ['day', 'days'], días: ['day', 'days'],
  flag: ['flag', 'flags'], flags: ['flag', 'flags'], archivo: ['file', 'files'], archivos: ['file', 'files'], evidencias: ['evidence item', 'evidence items'],
  rechazados: ['rejected', 'rejected'], copias: ['copy', 'copies'], puntos: ['point', 'points'],
};
// Requisitos que llegan del servidor: «firmar NDA», «renovar Autorización (venció)».
const blk = (b) => b.replace(/^firmar (.+)$/, (m, x) => `sign ${t(x)}`).replace(/^renovar (.+) \(venció\)$/, (m, x) => `renew ${t(x)} (expired)`);
const DEL = (n) => `«${n}» will be deleted`;

const PATTERNS = [
  [/^(.+): (\d+)$/, (m, a, b) => (EN[a] ? `${EN[a]}: ${b}` : null)],
  [/^Pendiente: (.+?)(?: y (\d+) más)?$/, (m, a, n) => `Pending: ${blk(a)}${n ? ` and ${n} more` : ''}`],
  [/^Vence: (.+)$/, (m, a) => `Expires: ${t(a)}`],
  [/^Antes de pasar a esta etapa falta: (.+)\.$/, (m, a) => `Before moving to this stage, missing: ${a.split('; ').map(blk).join('; ')}.`],
  [/^Cuando (.+) esté firmado y tenga fecha de vencimiento, aquí verás los días que quedan\.$/, (m, a) => `When ${a.split(' o ').map(t).join(' or ')} is signed and has an expiration date, you'll see the days left here.`],
  [/^(\d+) ([\wáéíóúñ-]+)$/i, (m, n, u) => (UNITS[u.toLowerCase()] ? `${n} ${plural(n, ...UNITS[u.toLowerCase()])}` : null)],
  [/^hace (\d+) min$/, (m, n) => `${n} min ago`],
  [/^hace (\d+) h$/, (m, n) => `${n} h ago`],
  [/^hace (\d+) días$/, (m, n) => `${n} days ago`],
  [/^en (\d+) días$/, (m, n) => `in ${n} days`],
  [/^venció hace (\d+) días$/, (m, n) => `expired ${n} days ago`],
  [/^desde hoy$/, () => 'since today'],
  [/^desde ayer$/, () => 'since yesterday'],
  [/^En esta etapa (.+)$/, (m, a) => `In this stage ${t(a)}`],
  [/^Guardado (.+)$/, (m, a) => `Saved ${t(a)}`],
  [/^Creado (.+)$/, (m, a) => `Created ${a}`],
  [/^Terminado (.+)$/, (m, a) => `Finished ${a}`],
  [/^Informe previsto (.+)$/, (m, a) => `Report due ${a}`],
  [/^Pagado el (.+)$/, (m, a) => `Paid on ${a}`],
  [/^Posición (.+)$/, (m, a) => `Position ${a}`],
  [/^Página (\d+)$/, (m, a) => `Page ${a}`],
  [/^Las últimas (\d+) copias$/, (m, a) => `The last ${a} copies`],
  [/^Límite del re-test \((\d+) días\)$/, (m, a) => `Retest deadline (${a} days)`],
  [/^PIN a los (\d+) min$/, (m, a) => `PIN after ${a} min`],
  [/^PIN a los (\d+) min sin actividad$/, (m, a) => `PIN after ${a} min of inactivity`],
  [/^contraseña cada (\d+) h$/i, (m, a) => `Password every ${a} h`],
  [/^Pasar a (.+)$/, (m, a) => `Move to ${t(a)}`],
  [/^Etapa: (.+)\.$/, (m, a) => `Stage: ${t(a)}.`],
  [/^etapa (\d+(?:\/\d+)?)$/, (m, a) => `stage ${a}`],
  [/^· (.+)$/, (m, a) => `· ${t(a)}`],
  [/^(.+) ·$/, (m, a) => `${t(a)} ·`],
  [/^Desde las (.+)$/, (m, a) => `Since ${a}`],
  [/^las entradas se agrupan en esta sesión$/, () => 'entries are grouped in this session'],
  [/^Editar (.+)$/, (m, a) => `Edit ${t(a)}`],
  [/^Eliminar (.+)$/, (m, a) => `Delete ${t(a)}`],
  [/^Quitar (.+)$/, (m, a) => `Remove ${a}`],
  [/^Falta: (.+)$/, (m, a) => `Missing: ${a}`],
  [/^Falta (.+)\.$/, (m, a) => `Missing ${t(a)}.`],
  [/^Cifrando… (\d+) %$/, (m, a) => `Encrypting… ${a} %`],
  [/^por cobrar (.+)$/, (m, a) => `to collect ${a}`],
  [/^(\d+|—)% aceptación$/, (m, a) => `${a}% acceptance`],
  [/^Aplicar (.+)$/, (m, a) => `Apply ${a}`],
  [/^Espera (\d+) s$/, (m, a) => `Wait ${a} s`],
  [/^(.+), dígito (\d+)$/, (m, a, b) => `${t(a)}, digit ${b}`],
  [/^(\d+) de (\d+)$/, (m, a, b) => `${a} of ${b}`],
  [/^(\d+) de (\d+) retos$/, (m, a, b) => `${a} of ${b} challenges`],
  [/^usada (\d+) (vez|veces)$/, (m, a) => `used ${a} ${plural(a, 'time', 'times')}`],
  [/^(\d+) días restantes$/, (m, a) => `${a} days left`],
  [/^duplicado de (.+)$/, (m, a) => `duplicate of ${a}`],
  [/^Duplicado de (.+)$/, (m, a) => `Duplicate of ${a}`],
  [/^«(.+)» eliminado\.$/, (m, a) => `«${a}» deleted.`],
  [/^Vigencia: (.+)$/, (m, a) => `Validity: ${t(a)}`],
  [/^Sin vincular \((\d+)\)$/, (m, a) => `Unlinked (${a})`],
  [/^(.+) está fuera del alcance\.$/, (m, a) => `${a} is out of scope.`],
  [/^(.+) es demasiado largo\.$/, (m, a) => `${t(a)} is too long.`],
  [/^(.+) es obligatorio\.$/, (m, a) => `${t(a)} is required.`],
  [/^(.+) no encontrado\.$/, (m, a) => `${t(a)} not found.`],
  [/^La plantilla tiene un error: (.+)$/, (m, a) => `The template has an error: ${a}`],
  [/^Variable desconocida: (\{\w+\})\. Usa: (.+)$/, (m, a, b) => `Unknown variable: ${a}. Use: ${b}`],
  [/^La fecha y la hora se registran solas\.$/, () => 'The date and time are recorded automatically.'],
  [/^La fecha y la hora se registran solas · se suma a la sesión en curso\.$/, () => 'The date and time are recorded automatically · added to the current session.'],
  [/^Se eliminará «(.+)» de tus comandos\.$/, (m, a) => `${DEL(a)} from your commands.`],
  [/^Se eliminará «(.+)» y su archivo cifrado\. No se puede deshacer\.$/, (m, a) => `${DEL(a)} along with its encrypted file. This can't be undone.`],
  [/^Se eliminará «(.+)»\. No se puede deshacer\.$/, (m, a) => `${DEL(a)}. This can't be undone.`],
  [/^Se eliminará «(.+)»\. Los proyectos que la usaban vuelven al diseño de Reves\.$/, (m, a) => `${DEL(a)}. Projects that used it go back to the Reves design.`],
  [/^Se eliminará «(.+)» de tu biblioteca\. Los hallazgos que ya creaste con ella se quedan como están\.$/, (m, a) => `${DEL(a)} from your library. Findings you already created with it stay as they are.`],
  [/^Se eliminará «(.+)» y sus imágenes\. No se puede deshacer\.$/, (m, a) => `${DEL(a)} along with its images. This can't be undone.`],
  [/^Se eliminarán «(.+)», su nota y sus archivos cifrados\. Las rutas de tu equipo no se tocan\.$/, (m, a) => `«${a}», its note and its encrypted files will be deleted. Paths on your device are not touched.`],
  [/^Se eliminará (\S+) «(.+)»\. Sus evidencias no se borran: quedan sin vincular en la pestaña Evidencias\.$/, (m, a, b) => `${a} «${b}» will be deleted. Its evidence is not deleted: it stays unlinked in the Evidence tab.`],
  [/^Sin fecha de fin: se guarda sola al (completarlo|terminarlo)\.$/, (m, a) => `No end date: it is saved automatically when you ${a === 'completarlo' ? 'complete' : 'finish'} it.`],
  [/^Sin fecha de fin: se registra sola cuando lo marques como (.+)\.$/, (m, a) => `No end date: it is recorded automatically when you mark it as ${t(a).toLowerCase()}.`],
  [/^(\d+) hallazgos? · los marcados como falso positivo no se incluyen\. En el cuadro de impresión del PDF elige «Guardar como PDF» y desmarca «Encabezados y pies de página»\.$/,
    (m, n) => `${n} ${plural(n, 'finding', 'findings')} · those marked as false positive are not included. In the PDF print dialog choose «Save as PDF» and uncheck «Headers and footers».`],
  [/^(\d+) comandos? · se rellenan con los datos de cada proyecto en su pestaña Herramientas$/,
    (m, n) => `${n} ${plural(n, 'command', 'commands')} · filled with each project's data in its Tools tab`],
  [/^(.+) Sube tus plantillas en$/, (m, a) => `${t(a)} Upload your templates in`],
  [/^(\d+) (activos?|proyectos?|retos?)$/, (m, n, u) => `${n} ${plural(n, ...UNITS[u])}`],
];

const cache = new Map();
export function tr(s) {
  if (prefs.lang !== 'en' || !s) return s;
  const lead = s.match(/^\s*/)[0];
  const trail = s.match(/\s*$/)[0];
  const core = s.trim().replace(/\s+/g, ' ');
  if (!core || !/[a-záéíóúñ]/i.test(core)) return s;
  if (cache.has(core)) return lead + cache.get(core) + trail;
  const out = translate(core);
  cache.set(core, out);
  return lead + out + trail;
}

function translate(core) {
  if (EN[core] != null) return EN[core];
  for (const [re, fn] of PATTERNS) {
    const m = core.match(re);
    if (m) { const r = fn(...m); if (r != null) return r; }
  }
  // Textos compuestos: «Hallazgos · 4», «9.3 · Crítica · app.com»…
  if (core.includes(' · ')) {
    const parts = core.split(' · ');
    const tp = parts.map((p) => translate(p));
    if (tp.some((x, i) => x !== parts[i])) return tp.join(' · ');
  }
  // Etiquetas con dos puntos o puntos suspensivos al final.
  const end = core.match(/^(.*?)([:.…]+)$/);
  if (end && EN[end[1]] != null) return EN[end[1]] + end[2];
  return core;
}

const SKIP = 'textarea, script, style, pre, code, div.md, [contenteditable], [data-raw], iframe';
const ATTRS = ['placeholder', 'title', 'aria-label', 'alt'];

function textNode(n) {
  const p = n.parentElement;
  if (!p || (p.closest(SKIP) && !p.matches('.muted'))) return;
  const v = n.nodeValue;
  const out = tr(v);
  if (out !== v) n.nodeValue = out;
}
function element(el) {
  if (el.closest(SKIP) && !el.matches('textarea')) return;
  for (const a of ATTRS) {
    const v = el.getAttribute(a);
    if (v) { const out = tr(v); if (out !== v) el.setAttribute(a, out); }
  }
}
function walk(root) {
  if (root.nodeType === 3) return textNode(root);
  if (root.nodeType !== 1) return;
  element(root);
  const it = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
  let n;
  while ((n = it.nextNode())) (n.nodeType === 3 ? textNode(n) : element(n));
}

export function startI18n() {
  document.documentElement.lang = loc();
  if (prefs.lang !== 'en') return;
  walk(document.body);
  new MutationObserver((list) => {
    for (const m of list) {
      if (m.type === 'characterData') textNode(m.target);
      else if (m.type === 'attributes') element(m.target);
      else m.addedNodes.forEach(walk);
    }
  }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
}
