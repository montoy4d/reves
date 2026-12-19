// Recorridos guiados de Reves. Cada paso puede llevar a una ruta y resaltar un elemento
// (data-tour). Si el elemento no existe, por ejemplo porque aún no hay un proyecto de ese
// tipo, el paso se muestra centrado con la misma explicación.

export const TOURS = [
  { id: 'todo', icon: 'flag', label: 'Recorrido completo', text: 'Todo Reves: lo básico, clientes, bug bounty y práctica.' },
  { id: 'basico', icon: 'folder', label: 'Lo básico', text: 'Proyectos, notas, plantillas, catálogos y ajustes.' },
  { id: 'cliente', icon: 'briefcase', label: 'Pentest a clientes', text: 'Etapas, documentos, bitácora, hallazgos e informe.' },
  { id: 'bugbounty', icon: 'bug', label: 'Bug bounty', text: 'Alcance del programa, reportes y recompensas.' },
  { id: 'practica', icon: 'flask', label: 'Práctica', text: 'Laboratorios, CTF y tu propio entorno.' },
];

const tab = (id, t, create) => (id ? { route: `/proyectos/${id}/${t}`, target: `[data-tour="tab-${t}"]` } : { route: '/proyectos', target: `[data-tour="tab-${t}"]`, create });
const sec = (name, steps) => steps.map((s) => ({ sec: name, ...s }));

function basico() {
  return sec('basico', [
    { route: '/proyectos', target: '[data-tour="nav-proyectos"]', title: 'Tus proyectos', text: 'Cada proyecto es un expediente cifrado: un cliente, un programa de bug bounty o tu práctica. Todo lo de ese trabajo vive dentro.' },
    { route: '/proyectos', target: '[data-tour="new-project"]', title: 'Crea un proyecto', text: 'Elige el tipo y el servicio. Según lo que elijas, Reves arma las etapas y las pestañas que necesitas.' },
    { route: '/proyectos', target: '[data-tour="upcoming"]', title: 'Próximas fechas', text: 'Inicio y fin de pruebas, entrega de informes, documentos por vencer y límites de re-test, en un solo lugar.' },
    { route: '/notas', target: '[data-tour="nav-notas"]', title: 'Notas generales', text: 'Tu cuaderno fuera de los proyectos: cheatsheets, metodología y payloads en Markdown, con capturas y GIFs.' },
    { route: '/plantillas/hallazgos', target: '[data-tour="nav-plantillas"]', title: 'Plantillas', text: 'Tu biblioteca de hallazgos reutilizables, tus comandos con variables y tus plantillas de Word para el informe.' },
    { route: '/catalogos/servicios', target: '[data-tour="nav-catalogos"]', title: 'Catálogos', text: 'Servicios, tipos de documento, activos, entornos, plataformas y categorías de CTF. Agrega los tuyos con su ícono y color.' },
    { route: '/ajustes/marca', target: '[data-tour="nav-ajustes"]', title: 'Tu marca y tu seguridad', text: 'Configura tu nombre, empresa, logo y color para los informes. Aquí también están el bloqueo, el PIN y los respaldos.' },
    { target: '[data-tour="acts"]', title: 'Siempre a mano', text: 'Bloquea Reves cuando te levantes, cambia entre tema oscuro y claro, y elige el idioma de la interfaz.' },
  ]);
}

function cliente(id) {
  const c = { kind: 'cliente' };
  return sec('cliente', [
    { title: 'Pentest a clientes', text: id ? 'Vamos a recorrer uno de tus proyectos de cliente, pestaña por pestaña.' : 'Aún no tienes un proyecto de cliente. Crea uno ahora y el recorrido seguirá dentro de él, o continúa con la explicación.', center: true, ...(id ? {} : { create: c }) },
    { ...(id ? { route: `/proyectos/${id}/resumen`, target: '[data-tour="stages"]' } : { route: '/proyectos', target: '[data-tour="stages"]', create: c }), title: 'Etapas', text: 'De contacto a cierre. Reves no te deja pasar a Ejecución sin los documentos obligatorios firmados, y registra la fecha de cada etapa.' },
    { ...tab(id, 'alcance', c), title: 'Alcance', text: 'Activos dentro y fuera del alcance, con su tipo y entorno, más las condiciones de la prueba: ventanas horarias y lo que no está permitido.' },
    { ...tab(id, 'documentos', c), title: 'Documentos', text: 'NDA, propuesta, alcance y autorización, cifrados y con su vigencia. Reves te avisa antes de que venzan.' },
    { ...tab(id, 'bitacora', c), title: 'Bitácora', text: 'Fecha, hora, IP de origen, objetivo y actividad de cada prueba. Es tu respaldo ante el cliente y te avisa si un objetivo está fuera del alcance.' },
    { ...tab(id, 'hallazgos', c), title: 'Hallazgos', text: 'Cada vulnerabilidad con su CVSS 4.0, CWE, pasos, impacto y recomendación. Empieza en blanco o desde tu biblioteca.' },
    { ...tab(id, 'evidencias', c), title: 'Evidencias', text: 'Capturas y archivos cifrados, vinculados al hallazgo y a la entrada de la bitácora donde los obtuviste. Pega con Ctrl+V.' },
    { ...tab(id, 'informe', c), title: 'Informe', text: 'Elige idioma, secciones y versión, mira la vista previa y exporta en PDF o Word con tu marca, o con tu propia plantilla.' },
    { ...tab(id, 'herramientas', c), title: 'Herramientas', text: 'Tus comandos rellenados con el objetivo y tu IP, listos para copiar y registrar en la bitácora.' },
  ]);
}

function bugbounty(id) {
  const c = { kind: 'bugbounty' };
  return sec('bugbounty', [
    { title: 'Bug bounty', text: id ? 'Recorramos uno de tus programas de bug bounty.' : 'Aún no tienes un programa de bug bounty. Créalo ahora y el recorrido seguirá dentro de él, o continúa con la explicación.', center: true, ...(id ? {} : { create: c }) },
    { ...(id ? { route: `/proyectos/${id}/resumen`, target: '[data-tour="stages"]' } : { route: '/proyectos', target: '[data-tour="stages"]', create: c }), title: 'Avance del programa', text: 'Reconocimiento, pruebas, reportes y cierre, con la plataforma, el tipo de programa y tus resultados.' },
    { ...tab(id, 'alcance', c), title: 'Alcance del programa', text: 'Lo que el programa permite probar y lo que excluye. Te sirve para no salirte del alcance.' },
    { ...tab(id, 'reportes', c), title: 'Reportes', text: 'Cada reporte enviado con su severidad, su estado en la plataforma y su recompensa. Redáctalo en Markdown y cópialo a HackerOne, Bugcrowd o Intigriti.' },
    { ...tab(id, 'evidencias', c), title: 'Evidencias', text: 'Capturas, videos y archivos de prueba, cifrados y vinculados a cada reporte.' },
    { ...tab(id, 'bitacora', c), title: 'Bitácora', text: 'Registra lo que pruebas y desde qué IP: útil si el programa pide demostrar tu actividad.' },
  ]);
}

function practica(ids) {
  const ctf = ids.ctf;
  const lab = ids.laboratorio;
  const cc = { kind: 'practica', ptype: 'ctf' };
  const cl = { kind: 'practica', ptype: 'laboratorio' };
  return sec('practica', [
    { title: 'Práctica', text: ctf ? 'Laboratorios, CTF y tu propio entorno. Cada uno tiene su propio flujo para que practiques con orden.' : 'Laboratorios, CTF y tu propio entorno. Crea ahora un CTF de práctica y el recorrido seguirá dentro de él, o continúa con la explicación.', center: true, ...(ctf ? {} : { create: cc }) },
    { ...tab(ctf, 'retos', cc), title: 'Retos de CTF', text: 'Cada reto con su categoría, puntos, conexión, flag y archivos. Tu marcador se actualiza al resolverlos.' },
    { ...tab(ctf, 'writeups', cc), title: 'Write-ups del CTF', text: 'Un write-up por reto, con estructura lista. Exporta todos en un .zip o en un solo documento.' },
    { ...tab(lab, 'alcance', cl), title: 'Laboratorios', text: 'Registra la máquina, tus flags y su write-up: reconocimiento, acceso, escalada y lo aprendido.' },
    { title: 'Tu propio entorno', text: 'Prueba tu homelab o tus servidores como si fueran de un cliente: alcance, hallazgos, evidencias e informe.', center: true },
  ]);
}

export function buildTour(kind, ids) {
  const end = { title: 'Listo para empezar', text: 'Vuelve a este recorrido cuando quieras con el botón de ayuda, arriba en el panel.', center: true, final: true };
  const intro = { title: 'Bienvenido a Reves', text: 'El expediente completo de cada pentest, local y cifrado. Te muestro cómo funciona en unos pasos.', center: true };
  const parts = {
    basico: () => basico(),
    cliente: () => cliente(ids.cliente),
    bugbounty: () => bugbounty(ids.bugbounty),
    practica: () => practica(ids),
    todo: () => [...basico(), ...cliente(ids.cliente), ...bugbounty(ids.bugbounty), ...practica(ids)],
  };
  return [intro, ...parts[kind](), end];
}
