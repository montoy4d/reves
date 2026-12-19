// Informe de pentest listo para el cliente: portada oscura con tu marca, páginas interiores
// blancas en A4, encabezado y pie de confidencialidad, y todas las secciones armadas con los
// datos del proyecto. Se usa igual para la vista previa y para el PDF.
import REVES_LOGO from '../../public/reves.svg?raw';
import { render } from './markdown.js';
import { fontFaces, MD_CSS } from './printDoc.js';

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const SEVS = ['critica', 'alta', 'media', 'baja', 'informativa'];
const SEV_COLOR = { critica: '#8f1d26', alta: '#c2410c', media: '#b7791f', baja: '#3f7d5a', informativa: '#6b7280' };

const T = {
  es: {
    locale: 'es', kicker: 'Informe de pruebas de penetración', kickerRetest: 'Informe de re-test', confidential: 'Confidencial',
    client: 'Cliente', period: 'Periodo de pruebas', date: 'Fecha del informe', version: 'Versión', by: 'Preparado por', service: 'Servicio',
    exclusive: (c) => `Confidencial · Para uso exclusivo de ${c}`, page: 'Página',
    control: 'Control del documento', changes: 'Cambios', firstVersion: 'Versión inicial del informe', retestVersion: 'Resultados del re-test',
    author: 'Autor', notice: 'Aviso de confidencialidad',
    noticeText: (c, b) => `Este documento contiene información confidencial sobre la seguridad de los sistemas de ${c}. Su contenido está destinado únicamente a las personas autorizadas por ${c} y no debe copiarse, distribuirse ni divulgarse a terceros sin autorización por escrito. ${b} no se hace responsable del uso indebido de la información aquí contenida.`,
    contents: 'Contenido', exec: 'Resumen ejecutivo', scope: 'Alcance', method: 'Metodología', findingsSum: 'Resumen de hallazgos',
    findingsDet: 'Detalle de hallazgos', remediation: 'Plan de remediación', conclusions: 'Conclusiones', annexLog: 'Anexo A · Bitácora de actividades',
    retestRes: 'Resultados del re-test',
    overall: 'Riesgo general', findingsN: 'hallazgos', bySeverity: 'Hallazgos por severidad', priority: 'Prioridades',
    sev: { critica: 'Crítica', alta: 'Alta', media: 'Media', baja: 'Baja', informativa: 'Informativa' },
    risk: { critica: 'Crítico', alta: 'Alto', media: 'Medio', baja: 'Bajo', informativa: 'Informativo', none: 'Sin hallazgos' },
    status: { abierto: 'Abierto', corregido: 'Corregido', verificado: 'Verificado', aceptado: 'Riesgo aceptado', falso_positivo: 'Falso positivo' },
    inScope: 'Activos en alcance', outScope: 'Fuera de alcance', asset: 'Activo', type: 'Tipo', env: 'Entorno', notes: 'Notas', rules: 'Condiciones y restricciones',
    sourceIps: 'IPs de origen de las pruebas', none: 'Ninguno',
    id: 'ID', title: 'Hallazgo', severity: 'Severidad', score: 'CVSS 4.0', state: 'Estado', affected: 'Activo afectado', weakness: 'Debilidad',
    description: 'Descripción', steps: 'Pasos para reproducir', impact: 'Impacto', recommendation: 'Recomendación', refs: 'Referencias', evidence: 'Evidencias',
    figure: 'Figura', retestBox: 'Re-test', verified: 'Verificado el', result: 'Resultado',
    action: 'Acción principal', deadline: 'Plazo sugerido',
    deadlines: { critica: 'Inmediato · hasta 7 días', alta: 'Hasta 30 días', media: 'Hasta 90 días', baja: 'Próximo ciclo de mantenimiento', informativa: 'Según criterio del equipo' },
    logCols: ['Fecha y hora', 'IP de origen', 'Objetivo', 'Herramienta', 'Actividad', 'Resultado'],
    noFindings: 'No se identificaron hallazgos durante las pruebas.',
    before: 'Antes', now: 'Ahora', pending: 'Pendiente de verificar',
    methodIntro: 'Las pruebas se realizaron de forma manual, apoyadas en herramientas automatizadas, siguiendo un enfoque por fases:',
    phases: [['Reconocimiento', 'Identificación de los activos en alcance, tecnologías, servicios expuestos y superficie de ataque.'],
      ['Análisis de vulnerabilidades', 'Revisión manual y automatizada de configuraciones, versiones y puntos de entrada.'],
      ['Explotación controlada', 'Validación de cada vulnerabilidad con pruebas de concepto que no afectan la disponibilidad ni los datos del cliente.'],
      ['Post-explotación', 'Evaluación del impacto real: acceso a información, movimiento lateral o escalada de privilegios, dentro de lo autorizado.'],
      ['Documentación', 'Registro de evidencias, calificación de severidad y recomendaciones de corrección.']],
    standards: 'Estándares de referencia', rating: 'Calificación de severidad',
    ratingIntro: 'Cada hallazgo se califica con CVSS 4.0 (FIRST). Cuando no aplica un vector, la severidad se asigna según el impacto y la probabilidad de explotación.',
    ranges: [['Crítica', '9.0 – 10.0'], ['Alta', '7.0 – 8.9'], ['Media', '4.0 – 6.9'], ['Baja', '0.1 – 3.9'], ['Informativa', '0.0']],
    execAuto: (x) => `Entre ${x.period}, ${x.by} realizó ${x.retest ? 'el re-test' : 'una prueba de penetración'}${x.service ? ` de ${x.service.replace(/^Pentesting\s*/i, '').toLowerCase() || 'seguridad'}` : ''} sobre ${x.assets} ${x.assets === 1 ? 'activo' : 'activos'} de ${x.client}. ${x.total ? `Se ${x.total === 1 ? 'identificó 1 hallazgo' : `identificaron ${x.total} hallazgos`}: ${x.breakdown}.` : 'No se identificaron hallazgos.'} ${x.total ? `El riesgo general se califica como **${x.risk.toLowerCase()}**.` : ''}${x.top ? ` Se recomienda atender de forma prioritaria ${x.top}.` : ''}`,
  },
  en: {
    locale: 'en', kicker: 'Penetration test report', kickerRetest: 'Retest report', confidential: 'Confidential',
    client: 'Client', period: 'Testing period', date: 'Report date', version: 'Version', by: 'Prepared by', service: 'Service',
    exclusive: (c) => `Confidential · For the exclusive use of ${c}`, page: 'Page',
    control: 'Document control', changes: 'Changes', firstVersion: 'Initial report', retestVersion: 'Retest results',
    author: 'Author', notice: 'Confidentiality notice',
    noticeText: (c, b) => `This document contains confidential information about the security of ${c}'s systems. It is intended solely for individuals authorized by ${c} and must not be copied, distributed or disclosed to third parties without written permission. ${b} is not responsible for any misuse of the information contained herein.`,
    contents: 'Contents', exec: 'Executive summary', scope: 'Scope', method: 'Methodology', findingsSum: 'Findings summary',
    findingsDet: 'Detailed findings', remediation: 'Remediation plan', conclusions: 'Conclusions', annexLog: 'Appendix A · Activity log',
    retestRes: 'Retest results',
    overall: 'Overall risk', findingsN: 'findings', bySeverity: 'Findings by severity', priority: 'Priorities',
    sev: { critica: 'Critical', alta: 'High', media: 'Medium', baja: 'Low', informativa: 'Informational' },
    risk: { critica: 'Critical', alta: 'High', media: 'Medium', baja: 'Low', informativa: 'Informational', none: 'No findings' },
    status: { abierto: 'Open', corregido: 'Fixed', verificado: 'Verified', aceptado: 'Risk accepted', falso_positivo: 'False positive' },
    inScope: 'In-scope assets', outScope: 'Out of scope', asset: 'Asset', type: 'Type', env: 'Environment', notes: 'Notes', rules: 'Conditions and restrictions',
    sourceIps: 'Testing source IPs', none: 'None',
    id: 'ID', title: 'Finding', severity: 'Severity', score: 'CVSS 4.0', state: 'Status', affected: 'Affected asset', weakness: 'Weakness',
    description: 'Description', steps: 'Steps to reproduce', impact: 'Impact', recommendation: 'Recommendation', refs: 'References', evidence: 'Evidence',
    figure: 'Figure', retestBox: 'Retest', verified: 'Verified on', result: 'Result',
    action: 'Main action', deadline: 'Suggested timeframe',
    deadlines: { critica: 'Immediate · within 7 days', alta: 'Within 30 days', media: 'Within 90 days', baja: 'Next maintenance cycle', informativa: 'At the team’s discretion' },
    logCols: ['Date and time', 'Source IP', 'Target', 'Tool', 'Activity', 'Result'],
    noFindings: 'No findings were identified during testing.',
    before: 'Before', now: 'Now', pending: 'Pending verification',
    methodIntro: 'Testing was performed manually, supported by automated tools, following a phased approach:',
    phases: [['Reconnaissance', 'Identification of in-scope assets, technologies, exposed services and attack surface.'],
      ['Vulnerability analysis', 'Manual and automated review of configurations, versions and entry points.'],
      ['Controlled exploitation', 'Validation of each vulnerability with proofs of concept that do not affect the client’s availability or data.'],
      ['Post-exploitation', 'Assessment of real impact: data access, lateral movement or privilege escalation, within the authorized scope.'],
      ['Documentation', 'Evidence collection, severity rating and remediation guidance.']],
    standards: 'Reference standards', rating: 'Severity rating',
    ratingIntro: 'Each finding is rated with CVSS 4.0 (FIRST). When a vector does not apply, severity is assigned based on impact and likelihood of exploitation.',
    ranges: [['Critical', '9.0 – 10.0'], ['High', '7.0 – 8.9'], ['Medium', '4.0 – 6.9'], ['Low', '0.1 – 3.9'], ['Informational', '0.0']],
    execAuto: (x) => `Between ${x.period}, ${x.by} performed ${x.retest ? 'a retest' : 'a penetration test'}${x.service ? ` (${x.service})` : ''} on ${x.assets} ${x.assets === 1 ? 'asset' : 'assets'} belonging to ${x.client}. ${x.total ? `${x.total} ${x.total === 1 ? 'finding was' : 'findings were'} identified: ${x.breakdown}.` : 'No findings were identified.'} ${x.total ? `The overall risk is rated **${x.risk.toLowerCase()}**.` : ''}${x.top ? ` Priority should be given to ${x.top}.` : ''}`,
  },
};

const STANDARDS = {
  web: { es: ['OWASP Web Security Testing Guide (WSTG) v4.2', 'OWASP Top 10:2021', 'PTES · Penetration Testing Execution Standard'], en: ['OWASP Web Security Testing Guide (WSTG) v4.2', 'OWASP Top 10:2021', 'PTES · Penetration Testing Execution Standard'] },
  api: { es: ['OWASP API Security Top 10:2023', 'OWASP Web Security Testing Guide (WSTG)', 'PTES'], en: ['OWASP API Security Top 10:2023', 'OWASP Web Security Testing Guide (WSTG)', 'PTES'] },
  movil: { es: ['OWASP Mobile Application Security Testing Guide (MASTG)', 'OWASP MASVS', 'OWASP Mobile Top 10'], en: ['OWASP Mobile Application Security Testing Guide (MASTG)', 'OWASP MASVS', 'OWASP Mobile Top 10'] },
  infra_ext: { es: ['NIST SP 800-115', 'PTES', 'CIS Benchmarks (configuración segura)'], en: ['NIST SP 800-115', 'PTES', 'CIS Benchmarks'] },
  infra_int: { es: ['NIST SP 800-115', 'PTES', 'MITRE ATT&CK'], en: ['NIST SP 800-115', 'PTES', 'MITRE ATT&CK'] },
  ad: { es: ['MITRE ATT&CK', 'NIST SP 800-115', 'Guías de endurecimiento de Microsoft para Active Directory'], en: ['MITRE ATT&CK', 'NIST SP 800-115', 'Microsoft Active Directory hardening guidance'] },
  cloud: { es: ['CIS Benchmarks del proveedor de nube', 'Cloud Security Alliance (CCM)', 'MITRE ATT&CK Cloud'], en: ['Cloud provider CIS Benchmarks', 'Cloud Security Alliance (CCM)', 'MITRE ATT&CK Cloud'] },
  wifi: { es: ['NIST SP 800-153', 'NIST SP 800-115', 'PTES'], en: ['NIST SP 800-153', 'NIST SP 800-115', 'PTES'] },
  general: { es: ['PTES · Penetration Testing Execution Standard', 'NIST SP 800-115', 'OWASP Testing Guides'], en: ['PTES · Penetration Testing Execution Standard', 'NIST SP 800-115', 'OWASP Testing Guides'] },
};

function longDate(iso, locale) {
  if (!iso) return '—';
  const d = new Date(iso.length === 10 ? iso + 'T00:00:00' : iso);
  return d.toLocaleDateString(locale, { day: 'numeric', month: 'long', year: 'numeric' });
}
function dt(iso, locale) {
  return new Date(iso).toLocaleString(locale, { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}
// Rango de fechas corto: «3 – 12 de diciembre de 2026» si comparten mes y año.
function range(a, b, locale) {
  if (!a) return '—';
  const A = new Date(a + 'T00:00:00');
  const B = new Date((b || a) + 'T00:00:00');
  if (+A === +B) return longDate(a, locale);
  if (A.getFullYear() === B.getFullYear()) {
    if (A.getMonth() === B.getMonth()) {
      const tail = B.toLocaleDateString(locale, { month: 'long', year: 'numeric' });
      return locale === 'es' ? `${A.getDate()} – ${B.getDate()} de ${tail}` : `${A.toLocaleDateString(locale, { month: 'long' })} ${A.getDate()} – ${B.getDate()}, ${B.getFullYear()}`;
    }
    const first = A.toLocaleDateString(locale, { day: 'numeric', month: 'long' });
    return `${first} – ${longDate(b, locale)}`;
  }
  return `${longDate(a, locale)} – ${longDate(b, locale)}`;
}
const md = (s) => (s && s.trim() ? render(s) : '');
const firstLine = (s) => (s || '').replace(/[#>*_`]/g, '').split('\n').map((l) => l.trim()).find(Boolean) || '—';

export function buildReport(d, opts = {}) {
  const cfg = d.cfg;
  const t = T[cfg.lang] || T.es;
  const L = t.locale;
  const p = d.project;
  const b = d.brand;
  const accent = b.color || '#b3262f';
  const brandName = b.company || b.name || 'Reves';
  const author = [b.name, b.role].filter(Boolean).join(' · ') || brandName;
  const client = p.company || p.contact_name || p.name;
  const retest = cfg.kind === 'retest';
  const on = (s) => cfg.sections.includes(s);
  const fs = d.findings.filter((f) => f.status !== 'falso_positivo');
  const counts = Object.fromEntries(SEVS.map((s) => [s, fs.filter((f) => f.severity === s).length]));
  const worst = SEVS.find((s) => counts[s]) || null;
  const period = range(p.start_date, p.end_date, L);
  const inScope = d.scope.filter((s) => s.in_scope);
  const outScope = d.scope.filter((s) => !s.in_scope);
  const reportDate = cfg.report_date || p.report_date || new Date().toISOString().slice(0, 10);
  // Sin logo propio: el nombre de tu marca; sin marca configurada, el logotipo de Reves.
  const logo = b.logo ? `<img class="logo" src="/api/files/${esc(b.logo)}" alt="">`
    : (b.company || b.name) ? `<span class="wm">${esc(brandName)}</span>` : `<span class="rv">${REVES_LOGO}</span>`;

  // Numeración de secciones según las que estén activas.
  const order = [];
  if (on('resumen')) order.push(['exec', t.exec]);
  if (retest) order.push(['retest', t.retestRes]);
  if (on('alcance')) order.push(['scope', t.scope]);
  if (on('metodologia')) order.push(['method', t.method]);
  if (on('hallazgos')) { order.push(['fsum', t.findingsSum]); order.push(['fdet', t.findingsDet]); }
  if (on('remediacion') && !retest) order.push(['remed', t.remediation]);
  if (on('conclusiones') && cfg.conclusions.trim()) order.push(['concl', t.conclusions]);
  const num = Object.fromEntries(order.map(([k], i) => [k, i + 1]));
  const H = (k) => `<h1 class="sec" id="${k}"><span class="n">${String(num[k]).padStart(2, '0')}</span>${esc(order.find((o) => o[0] === k)[1])}</h1>`;
  const sevPill = (s) => `<span class="sev" style="--c:${SEV_COLOR[s]}"><i></i>${esc(t.sev[s])}</span>`;

  let fig = 0;
  const parts = [];

  // --- portada ---
  parts.push(`<section class="cover">
  <div class="glow"></div>
  <header class="ctop">${logo}<span class="conf">${esc(t.confidential)}</span></header>
  <div class="cmid">
    <p class="kick">${esc(retest ? t.kickerRetest : t.kicker)}</p>
    <h1 class="ct">${esc(p.name)}</h1>
    ${p.service ? `<p class="csv">${esc(p.service)}</p>` : ''}
  </div>
  <dl class="cmeta">
    <div><dt>${esc(t.client)}</dt><dd>${esc(client)}</dd></div>
    <div><dt>${esc(t.period)}</dt><dd>${esc(period)}</dd></div>
    <div><dt>${esc(t.date)}</dt><dd>${esc(longDate(reportDate, L))}</dd></div>
    <div><dt>${esc(t.version)}</dt><dd>${esc(cfg.version)}</dd></div>
  </dl>
  <footer class="cfoot"><span>${esc(t.by)} <b>${esc(brandName)}</b></span><span>${esc([b.email, b.web].filter(Boolean).join(' · '))}</span></footer>
</section>`);

  // --- control del documento y contenido ---
  parts.push(`<section class="pg">
  <h2 class="mini">${esc(t.control)}</h2>
  <table class="kv"><tbody>
    <tr><th>${esc(t.client)}</th><td>${esc(client)}</td><th>${esc(t.version)}</th><td>${esc(cfg.version)}</td></tr>
    <tr><th>${esc(t.service)}</th><td>${esc(p.service || '—')}</td><th>${esc(t.date)}</th><td>${esc(longDate(reportDate, L))}</td></tr>
    <tr><th>${esc(t.author)}</th><td>${esc(author)}</td><th>${esc(t.changes)}</th><td>${esc(retest ? t.retestVersion : t.firstVersion)}</td></tr>
  </tbody></table>
  <h2 class="mini">${esc(t.notice)}</h2>
  <p class="notice">${esc(t.noticeText(client, brandName))}</p>
  <h2 class="mini">${esc(t.contents)}</h2>
  <ol class="toc">${order.map(([k, label]) => `<li><span class="n">${String(num[k]).padStart(2, '0')}</span>${esc(label)}</li>`).join('')}${on('bitacora') && d.log.items.length ? `<li><span class="n">A</span>${esc(t.annexLog.replace(/^.*?· /, ''))}</li>` : ''}</ol>
</section>`);

  // --- resumen ejecutivo ---
  if (on('resumen')) {
    const breakdown = SEVS.filter((s) => counts[s]).map((s) => `${counts[s]} ${t.sev[s].toLowerCase()}`).join(', ');
    const urgent = fs.filter((f) => ['critica', 'alta'].includes(f.severity) && f.status === 'abierto');
    const auto = t.execAuto({
      period, by: brandName, retest, service: p.service, assets: inScope.length, client, total: fs.length, breakdown,
      risk: worst ? t.risk[worst] : t.risk.none, top: urgent.slice(0, 3).map((f) => `${f.code} (${f.title})`).join(', '),
    });
    const max = Math.max(1, ...Object.values(counts));
    parts.push(`<section class="pg">${H('exec')}
  <div class="exec-top">
    <div class="riskbox" style="--c:${worst ? SEV_COLOR[worst] : '#6b7280'}"><span>${esc(t.overall)}</span><b><i></i>${esc(worst ? t.risk[worst] : t.risk.none)}</b><small>${fs.length} ${esc(t.findingsN)}</small></div>
    <div class="chart"><p class="cap">${esc(t.bySeverity)}</p>
      ${SEVS.map((s) => `<div class="bar"><span>${esc(t.sev[s])}</span><div class="track"><i style="width:${(counts[s] / max) * 100}%;background:${SEV_COLOR[s]}"></i></div><b>${counts[s]}</b></div>`).join('')}
    </div>
  </div>
  <div class="md">${md(cfg.exec_summary) || md(auto)}</div>
  ${urgent.length ? `<h3>${esc(t.priority)}</h3><table class="grid"><thead><tr><th>${esc(t.id)}</th><th>${esc(t.title)}</th><th>${esc(t.severity)}</th><th>${esc(t.affected)}</th></tr></thead><tbody>
    ${urgent.map((f) => `<tr><td class="mono">${esc(f.code)}</td><td>${esc(f.title)}</td><td>${sevPill(f.severity)}</td><td class="mono">${esc(f.asset || '—')}</td></tr>`).join('')}</tbody></table>` : ''}
</section>`);
  }

  // --- resultados del re-test ---
  if (retest) {
    parts.push(`<section class="pg">${H('retest')}
  <table class="grid"><thead><tr><th>${esc(t.id)}</th><th>${esc(t.title)}</th><th>${esc(t.severity)}</th><th>${esc(t.now)}</th><th>${esc(t.verified)}</th><th>${esc(t.result)}</th></tr></thead><tbody>
  ${fs.map((f) => `<tr><td class="mono">${esc(f.code)}</td><td>${esc(f.title)}</td><td>${sevPill(f.severity)}</td><td><span class="st st-${f.status}">${esc(t.status[f.status])}</span></td><td class="mono">${f.retest_at ? esc(longDate(f.retest_at, L)) : '—'}</td><td>${esc(f.retest_note || (f.retest_at ? '' : t.pending))}</td></tr>`).join('') || `<tr><td colspan="6">${esc(t.noFindings)}</td></tr>`}
  </tbody></table>
</section>`);
  }

  // --- alcance ---
  if (on('alcance')) {
    const ips = d.log.ips || [];
    parts.push(`<section class="pg">${H('scope')}
  <dl class="facts"><div><dt>${esc(t.period)}</dt><dd>${esc(period)}</dd></div><div><dt>${esc(t.client)}</dt><dd>${esc(client)}</dd></div>${p.service ? `<div><dt>${esc(t.service)}</dt><dd>${esc(p.service)}</dd></div>` : ''}</dl>
  <h3>${esc(t.inScope)}</h3>
  <table class="grid"><thead><tr><th>${esc(t.asset)}</th><th>${esc(t.type)}</th><th>${esc(t.env)}</th><th>${esc(t.notes)}</th></tr></thead><tbody>
  ${inScope.map((s) => `<tr><td class="mono">${esc(s.value)}</td><td>${esc(s.type)}</td><td>${esc(s.env || '—')}</td><td>${esc(s.notes || '')}</td></tr>`).join('') || `<tr><td colspan="4">${esc(t.none)}</td></tr>`}
  </tbody></table>
  ${outScope.length ? `<h3>${esc(t.outScope)}</h3><ul class="plain">${outScope.map((s) => `<li class="mono">${esc(s.value)}</li>`).join('')}</ul>` : ''}
  ${d.rules.length ? `<h3>${esc(t.rules)}</h3><ul class="plain">${d.rules.map((r) => `<li>${r.label ? `<b>${esc(r.label)}:</b> ` : ''}${esc(r.value)}</li>`).join('')}</ul>` : ''}
  ${ips.length ? `<h3>${esc(t.sourceIps)}</h3><ul class="plain">${ips.map((i) => `<li><span class="mono">${esc(i.ip)}</span>${i.label ? ` · ${esc(i.label)}` : ''}</li>`).join('')}</ul>` : ''}
</section>`);
  }

  // --- metodología ---
  if (on('metodologia')) {
    const std = (STANDARDS[p.profile] || STANDARDS.general)[cfg.lang] || STANDARDS.general.es;
    parts.push(`<section class="pg">${H('method')}
  <p>${esc(t.methodIntro)}</p>
  <ol class="phases">${t.phases.map(([a, c], i) => `<li><span class="n">${i + 1}</span><div><b>${esc(a)}</b><p>${esc(c)}</p></div></li>`).join('')}</ol>
  <h3>${esc(t.standards)}</h3><ul class="plain">${std.map((s) => `<li>${esc(s)}</li>`).join('')}</ul>
  <div class="keep"><h3>${esc(t.rating)}</h3><p>${esc(t.ratingIntro)}</p>
  <table class="grid narrow"><thead><tr><th>${esc(t.severity)}</th><th>${esc(t.score)}</th></tr></thead><tbody>
  ${t.ranges.map(([n, r], i) => `<tr><td>${sevPill(SEVS[i]).replace(esc(t.sev[SEVS[i]]), esc(n))}</td><td class="mono">${r}</td></tr>`).join('')}</tbody></table></div>
</section>`);
  }

  // --- hallazgos ---
  if (on('hallazgos')) {
    parts.push(`<section class="pg">${H('fsum')}
  ${fs.length ? `<table class="grid"><thead><tr><th>${esc(t.id)}</th><th>${esc(t.title)}</th><th>${esc(t.severity)}</th><th>${esc(t.score)}</th><th>${esc(t.state)}</th></tr></thead><tbody>
  ${fs.map((f) => `<tr><td class="mono">${esc(f.code)}</td><td>${esc(f.title)}</td><td>${sevPill(f.severity)}</td><td class="mono">${f.cvss_score != null ? f.cvss_score.toFixed(1) : '—'}</td><td><span class="st st-${f.status}">${esc(t.status[f.status])}</span></td></tr>`).join('')}
  </tbody></table>` : `<p>${esc(t.noFindings)}</p>`}
</section>`);
    fs.forEach((f, i) => {
      const ev = f.evidence.map((e) => {
        if (!/^image\//.test(e.mime)) return '';
        fig += 1;
        return `<figure><img src="/api/files/${esc(e.file_id)}" alt=""><figcaption><b>${esc(t.figure)} ${fig}.</b> ${esc(e.caption || e.name)}</figcaption></figure>`;
      }).join('');
      const blk = (label, body) => (body ? `<h4>${esc(label)}</h4><div class="md">${body}</div>` : '');
      parts.push(`<section class="finding${i === 0 ? ' first' : ''}">
  ${i === 0 ? H('fdet') : ''}
  <div class="fh" style="--c:${SEV_COLOR[f.severity]}"><span class="fcode mono">${esc(f.code)}</span><h2>${esc(f.title)}</h2></div>
  <table class="kv fk"><tbody>
    <tr><th>${esc(t.severity)}</th><td>${sevPill(f.severity)}${f.cvss_score != null ? ` <span class="mono score">${f.cvss_score.toFixed(1)}</span>` : ''}</td><th>${esc(t.state)}</th><td><span class="st st-${f.status}">${esc(t.status[f.status])}</span></td></tr>
    <tr><th>${esc(t.affected)}</th><td class="mono">${esc(f.asset || '—')}</td><th>${esc(t.weakness)}</th><td>${esc(f.cwe || '—')}</td></tr>
    ${f.cvss_vector ? `<tr><th>Vector</th><td colspan="3" class="mono vec">${esc(f.cvss_vector)}</td></tr>` : ''}
  </tbody></table>
  ${blk(t.description, md(f.description))}${blk(t.steps, md(f.steps))}${blk(t.impact, md(f.impact))}
  ${ev ? `<h4>${esc(t.evidence)}</h4><div class="figs">${ev}</div>` : ''}
  ${blk(t.recommendation, md(f.recommendation))}${blk(t.refs, md(f.refs))}
  ${retest || f.retest_at || f.retest_note ? `<div class="rtbox"><b>${esc(t.retestBox)}</b><span><span class="st st-${f.status}">${esc(t.status[f.status])}</span>${f.retest_at ? ` · ${esc(t.verified)} ${esc(longDate(f.retest_at, L))}` : ''}</span>${f.retest_note ? `<p>${esc(f.retest_note)}</p>` : ''}</div>` : ''}
</section>`);
    });
  }

  // --- plan de remediación ---
  if (on('remediacion') && !retest && fs.length) {
    const open = fs.filter((f) => !['verificado', 'aceptado'].includes(f.status));
    parts.push(`<section class="pg">${H('remed')}
  <table class="grid"><thead><tr><th>#</th><th>${esc(t.id)}</th><th>${esc(t.title)}</th><th>${esc(t.severity)}</th><th>${esc(t.deadline)}</th><th>${esc(t.action)}</th></tr></thead><tbody>
  ${open.map((f, i) => `<tr><td class="mono">${i + 1}</td><td class="mono">${esc(f.code)}</td><td>${esc(f.title)}</td><td>${sevPill(f.severity)}</td><td>${esc(t.deadlines[f.severity])}</td><td>${esc(firstLine(f.recommendation))}</td></tr>`).join('')}
  </tbody></table>
</section>`);
  }

  // --- conclusiones ---
  if (on('conclusiones') && cfg.conclusions.trim()) parts.push(`<section class="pg">${H('concl')}<div class="md">${md(cfg.conclusions)}</div></section>`);

  // --- anexo: bitácora ---
  if (on('bitacora') && d.log.items.length) {
    const rows = [...d.log.items].sort((a, c) => a.ts.localeCompare(c.ts));
    parts.push(`<section class="pg annex"><h1 class="sec"><span class="n">A</span>${esc(t.annexLog.replace(/^.*?· /, ''))}</h1>
  <table class="grid log"><thead><tr>${t.logCols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>
  ${rows.map((e) => `<tr><td class="mono">${esc(dt(e.ts, L))}</td><td class="mono">${esc(e.source_ip || '—')}</td><td class="mono">${esc(e.target || '—')}</td><td>${esc(e.tool || '')}</td><td>${esc(e.activity)}</td><td>${esc(e.result || '')}</td></tr>`).join('')}
  </tbody></table>
</section>`);
  }

  const head = String(t.exclusive(client)).replace(/["\\]/g, '');
  const right = `${p.name} · v${cfg.version}`.replace(/["\\]/g, '');
  const css = `
@page { size: A4; margin: 24mm 18mm 20mm 18mm;
  @top-left { content: "${head}"; font: 7.5pt 'JetBrains Mono', monospace; color: #8a8a93; }
  @top-right { content: "${right}"; font: 7.5pt 'JetBrains Mono', monospace; color: #8a8a93; }
  @bottom-left { content: "${brandName.replace(/["\\]/g, '')}"; font: 600 7.5pt Inter, sans-serif; color: #8a8a93; }
  @bottom-right { content: "${t.page} " counter(page) " / " counter(pages); font: 7.5pt 'JetBrains Mono', monospace; color: #8a8a93; } }
@page cover { margin: 0; @top-left { content: none; } @top-right { content: none; } @bottom-left { content: none; } @bottom-right { content: none; } }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font: 10pt/1.6 Inter, system-ui, sans-serif; color: #1d1d22; -webkit-print-color-adjust: exact; print-color-adjust: exact; orphans: 3; widows: 3; }
.mono { font-family: 'JetBrains Mono', monospace; font-size: .88em; }
.cover { page: cover; position: relative; width: 210mm; height: 297mm; overflow: hidden; background: #0c0c0f; color: #f2f2f4; display: flex; flex-direction: column; padding: 22mm 20mm 18mm; break-after: page; }
.cover .glow { position: absolute; right: -60mm; top: -40mm; width: 190mm; height: 150mm; background: radial-gradient(closest-side, ${accent}38, transparent); pointer-events: none; }
.cover::after { content: ''; position: absolute; left: 0; right: 0; bottom: 0; height: 90mm; background: linear-gradient(180deg, transparent, rgba(255,255,255,.02)); }
.ctop { position: relative; display: flex; justify-content: space-between; align-items: center; }
.logo { max-height: 15mm; max-width: 70mm; object-fit: contain; }
.wm { font: 800 15pt Inter, sans-serif; letter-spacing: -.3pt; }
.rv svg { display: block; height: 22pt; width: auto; }
.conf { font: 600 7.5pt 'JetBrains Mono', monospace; letter-spacing: 2pt; text-transform: uppercase; color: #a5a5ad; padding: 4pt 9pt; border: 1px solid #34343c; border-radius: 3pt; }
.cmid { position: relative; margin-top: auto; }
.kick { margin: 0 0 10pt; font: 600 8.5pt 'JetBrains Mono', monospace; letter-spacing: 2pt; text-transform: uppercase; color: #9a9aa3; }
.ct { margin: 0; font-size: 34pt; line-height: 1.08; font-weight: 800; letter-spacing: -1pt; color: #fff; }
.csv { margin: 10pt 0 0; font-size: 13pt; color: #c9c9cf; }
.cmeta { position: relative; margin: 30pt 0 0; display: grid; grid-template-columns: 1fr 1fr; gap: 14pt 24pt; padding-top: 16pt; border-top: 1px solid #26262c; }
.cmeta dt { font: 600 7pt 'JetBrains Mono', monospace; letter-spacing: 1.2pt; text-transform: uppercase; color: #7c7c85; margin-bottom: 3pt; }
.cmeta dd { margin: 0; font-size: 10.5pt; color: #ededf0; }
.cfoot { position: relative; margin-top: 30pt; display: flex; justify-content: space-between; font-size: 8.5pt; color: #8a8a93; }
.cfoot b { color: #e4e4e8; }
.pg, .finding { break-before: page; }
.finding.first { break-before: page; }
.finding:not(.first) { break-before: page; }
h1.sec { display: flex; align-items: baseline; gap: 12pt; margin: 0 0 16pt; padding-bottom: 10pt; border-bottom: 1px solid #e6e6ea; font-size: 21pt; font-weight: 800; letter-spacing: -.5pt; color: #111114; }
h1.sec .n { font: 600 11pt 'JetBrains Mono', monospace; color: ${accent}; }
h2.mini { margin: 0 0 8pt; font: 600 7.5pt 'JetBrains Mono', monospace; letter-spacing: 1.4pt; text-transform: uppercase; color: #8a8a93; }
h2.mini:not(:first-child) { margin-top: 22pt; }
h3 { margin: 18pt 0 7pt; font-size: 11.5pt; font-weight: 700; color: #16161a; break-after: avoid; }
h4 { margin: 14pt 0 5pt; font: 700 8pt 'JetBrains Mono', monospace; letter-spacing: 1pt; text-transform: uppercase; color: #6c6c75; break-after: avoid; }
p { margin: 0 0 8pt; }
.notice { font-size: 9pt; color: #4a4a52; text-align: justify; }
table { width: 100%; border-collapse: collapse; }
table.kv th { width: 17%; text-align: left; font-weight: 600; color: #6c6c75; font-size: 8.5pt; padding: 6pt 8pt; background: #f6f6f8; border: 1px solid #e6e6ea; vertical-align: top; }
table.kv td { padding: 6pt 8pt; border: 1px solid #e6e6ea; font-size: 9.2pt; vertical-align: top; }
table.grid { font-size: 8.8pt; margin: 4pt 0 12pt; }
table.grid th { text-align: left; font-weight: 700; color: #16161a; background: #f3f3f6; border-bottom: 1.2pt solid #d8d8de; padding: 6pt 7pt; }
table.grid td { padding: 6pt 7pt; border-bottom: 1px solid #ececf0; vertical-align: top; }
table.grid tr { break-inside: avoid; }
table.grid.narrow { width: 60%; }
.keep { break-inside: avoid; }
table.grid td.mono { white-space: nowrap; }
table.log { font-size: 7.6pt; }
.sev { display: inline-flex; align-items: center; gap: 5pt; font-weight: 600; white-space: nowrap; }
.sev i { width: 7pt; height: 7pt; border-radius: 2pt; background: var(--c); }
.st { font-size: .92em; white-space: nowrap; }
.st-abierto { color: #8f1d26; font-weight: 600; } .st-corregido { color: #9a6b12; font-weight: 600; } .st-verificado { color: #2f6b49; font-weight: 600; }
.st-aceptado { color: #5b4b8a; font-weight: 600; }
.score { margin-left: 6pt; color: #4a4a52; }
.toc { list-style: none; padding: 0; margin: 0; counter-reset: none; }
.toc li { display: flex; gap: 12pt; padding: 7pt 0; border-bottom: 1px dotted #d6d6dc; font-size: 10.5pt; }
.toc .n { font: 600 9pt 'JetBrains Mono', monospace; color: ${accent}; min-width: 18pt; }
.exec-top { display: grid; grid-template-columns: 52mm 1fr; gap: 14pt; margin-bottom: 16pt; break-inside: avoid; }
.riskbox { border-radius: 6pt; padding: 14pt; background: #111114; color: #fff; display: flex; flex-direction: column; gap: 4pt; }
.riskbox b i { display: inline-block; width: 9pt; height: 9pt; border-radius: 2.5pt; background: var(--c); margin-right: 8pt; vertical-align: 2pt; }
.riskbox span { font: 600 7pt 'JetBrains Mono', monospace; letter-spacing: 1.2pt; text-transform: uppercase; color: #a5a5ad; }
.riskbox b { font-size: 22pt; font-weight: 800; letter-spacing: -.5pt; }
.riskbox small { color: #a5a5ad; font-size: 8.5pt; }
.chart { border: 1px solid #e6e6ea; border-radius: 6pt; padding: 10pt 14pt; }
.chart .cap { margin: 0 0 6pt; font: 600 7pt 'JetBrains Mono', monospace; letter-spacing: 1.2pt; text-transform: uppercase; color: #8a8a93; }
.bar { display: grid; grid-template-columns: 62pt 1fr 18pt; align-items: center; gap: 8pt; font-size: 8.8pt; padding: 2.5pt 0; }
.bar .track { height: 7pt; background: #f0f0f3; border-radius: 3pt; overflow: hidden; } .bar .track i { display: block; height: 100%; border-radius: 3pt; }
.bar b { text-align: right; font-family: 'JetBrains Mono', monospace; font-size: 8.5pt; }
.facts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10pt; margin: 0 0 6pt; }
.facts div { border: 1px solid #e6e6ea; border-radius: 5pt; padding: 8pt 10pt; }
.facts dt { font: 600 7pt 'JetBrains Mono', monospace; letter-spacing: 1pt; text-transform: uppercase; color: #8a8a93; }
.facts dd { margin: 2pt 0 0; font-size: 9.5pt; }
ul.plain { margin: 0 0 8pt; padding-left: 14pt; } ul.plain li { margin: 2pt 0; } ul.plain li::marker { color: #a5a5ad; }
.phases { list-style: none; padding: 0; margin: 6pt 0 10pt; }
.phases li { display: flex; gap: 12pt; padding: 8pt 0; border-bottom: 1px solid #ececf0; break-inside: avoid; }
.phases .n { flex: none; width: 18pt; height: 18pt; border-radius: 50%; background: #111114; color: #fff; display: grid; place-items: center; font: 600 8pt 'JetBrains Mono', monospace; }
.phases p { margin: 2pt 0 0; color: #4a4a52; font-size: 9.2pt; }
.fh { display: flex; align-items: baseline; gap: 10pt; margin: 0 0 10pt; }
.fh h2 { margin: 0; font-size: 16pt; font-weight: 800; letter-spacing: -.3pt; color: #111114; }
.fcode { color: #6c6c75; font-weight: 600; }
.fk { margin-bottom: 4pt; } .vec { font-size: 7.8pt; color: #4a4a52; word-break: break-all; }
.figs { display: flex; flex-direction: column; gap: 10pt; }
figure { margin: 0; break-inside: avoid; }
figure img { display: block; max-width: 100%; max-height: 105mm; margin: 0 auto; border: 1px solid #e3e3e8; border-radius: 4pt; }
figcaption { margin-top: 5pt; font-size: 8.2pt; color: #5a5a62; text-align: center; }
.rtbox { margin-top: 14pt; padding: 10pt 12pt; border-radius: 5pt; background: #f6f6f8; border: 1px solid #e6e6ea; font-size: 9pt; break-inside: avoid; }
.rtbox b { font: 700 7.5pt 'JetBrains Mono', monospace; letter-spacing: 1pt; text-transform: uppercase; color: #6c6c75; margin-right: 10pt; }
.rtbox p { margin: 5pt 0 0; }
${MD_CSS}
`;
  return `<!doctype html><html lang="${cfg.lang}"><head><meta charset="utf-8"><title>${esc(p.name)}</title>
<style>${opts.fonts === false ? '' : fontFaces()}\n${css}${opts.preview ? PREVIEW_CSS : ''}</style></head><body>${parts.join('\n')}</body></html>`;
}

// En la vista previa las páginas se muestran como hojas separadas sobre fondo oscuro.
const PREVIEW_CSS = `
html { background: #1a1a1f; } body { padding: 18px 0 40px; background: #1a1a1f; }
.cover, .pg, .finding { width: 210mm; margin: 0 auto 18px; box-shadow: 0 10px 40px rgba(0,0,0,.5); }
.pg, .finding { background: #fff; padding: 24mm 18mm 20mm; min-height: 297mm; }
`;
