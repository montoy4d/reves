<script>
  // Redactar el cuerpo de un reporte de bug bounty en Markdown, listo para pegarlo en la plataforma.
  import Icon from '../../lib/Icon.svelte';
  import Modal from '../../lib/Modal.svelte';
  import { render } from '../../lib/markdown.js';
  import { api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';
  import { SEVERITY } from '../../lib/labels.js';

  let { project: p, report: r, onclose, onsaved = () => {} } = $props();
  let body = $state(r.body || '');
  let mode = $state('split');
  let state = $state('');
  let lang = $state('es');
  let timer;
  let html = $derived(render(body));
  const SEV_EN = { critica: 'Critical', alta: 'High', media: 'Medium', baja: 'Low', informativa: 'Informational' };

  function touch() {
    state = 'Sin guardar';
    clearTimeout(timer);
    timer = setTimeout(save, 700);
  }
  async function save() {
    clearTimeout(timer);
    state = 'Guardando…';
    try { const n = await api('PATCH', `/projects/${p.id}/reports/${r.id}`, { body }); state = 'Guardado'; onsaved(n); }
    catch (e) { state = 'Sin guardar'; toast(e.message, 'err'); }
  }
  function close() { if (state === 'Sin guardar') save(); onclose(); }

  const T = {
    es: (r) => `## Resumen
${r.weakness ? `${r.weakness} en` : 'Vulnerabilidad en'} \`${r.asset || 'activo'}\` que permite …

## Severidad
${SEVERITY[r.severity]?.label || ''}${r.cvss ? ` · \`${r.cvss}\`` : ''}

## Pasos para reproducir
1. Inicia sesión como el usuario A en \`${r.asset || 'https://tuapp.com'}\`.
2. Intercepta la petición …
3. Cambia …
4. Observa que …

## Prueba de concepto
\`\`\`http

\`\`\`

## Impacto
Un atacante podría …

## Recomendación

## Evidencia
Capturas adjuntas en la plataforma: [captura 1], [captura 2].
`,
    en: (r) => `## Summary
${r.weakness ? `${r.weakness} in` : 'Vulnerability in'} \`${r.asset || 'asset'}\` that allows …

## Severity
${SEV_EN[r.severity] || ''}${r.cvss ? ` · \`${r.cvss}\`` : ''}

## Steps to reproduce
1. Log in as user A at \`${r.asset || 'https://tuapp.com'}\`.
2. Intercept the request …
3. Change …
4. Observe that …

## Proof of concept
\`\`\`http

\`\`\`

## Impact
An attacker could …

## Remediation

## Evidence
Screenshots attached on the platform: [screenshot 1], [screenshot 2].
`,
  };
  function structure() {
    body = T[lang](r) + (body.trim() ? `\n---\n\n${body}` : '');
    touch();
  }
  async function copy(text, what) { try { await navigator.clipboard.writeText(text); toast(`${what} copiado.`); } catch {} }
</script>

<Modal cmd="reves report --write" title={r.title} onclose={close} width={1180}>
  <div class="wr">
    <div class="bar">
      <div class="seg" role="radiogroup" aria-label="Vista">
        <button class:on={mode === 'edit'} onclick={() => (mode = 'edit')} title="Solo editor" aria-label="Solo editor"><Icon name="edit" size={14} /></button>
        <button class:on={mode === 'split'} onclick={() => (mode = 'split')} title="Dividido" aria-label="Dividido"><Icon name="sidebar" size={14} /></button>
        <button class:on={mode === 'view'} onclick={() => (mode = 'view')} title="Vista previa" aria-label="Vista previa"><Icon name="eye" size={14} /></button>
      </div>
      <div class="seg lang" role="radiogroup" aria-label="Idioma de la estructura">
        <button class:on={lang === 'es'} onclick={() => (lang = 'es')}>ES</button>
        <button class:on={lang === 'en'} onclick={() => (lang = 'en')}>EN</button>
      </div>
      <button class="btn ghost sm" onclick={structure}><Icon name="template" size={14} />Usar estructura</button>
      <span class="st mono">{state}</span>
      <span class="sp"></span>
      <button class="btn ghost sm" onclick={() => copy(r.title, 'Título')}><Icon name="copy" size={14} />Título</button>
      <button class="btn sm" disabled={!body.trim()} onclick={() => copy(body, 'Reporte')}><Icon name="copy" size={14} />Copiar reporte</button>
    </div>
    <div class="panes {mode}">
      {#if mode !== 'view'}<textarea bind:value={body} oninput={touch} onkeydown={(e) => { if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); save(); } }} spellcheck="false" aria-label="Reporte en Markdown" placeholder="Escribe el reporte en Markdown o toca «Usar estructura». Se copia tal cual para pegarlo en HackerOne, Bugcrowd, Intigriti…"></textarea>{/if}
      {#if mode !== 'edit'}<div class="preview md">{#if body.trim()}{@html html}{:else}<p class="muted">La vista previa aparece aquí.</p>{/if}</div>{/if}
    </div>
    <p class="hint"><Icon name="info" size={13} />Las plataformas tienen campos propios para el título, el activo y la severidad: copia el título aparte y adjunta las capturas allá.</p>
  </div>
</Modal>

<style>
  .wr { display: flex; flex-direction: column; gap: 12px; }
  .bar { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .seg { display: inline-flex; gap: 2px; padding: 3px; border-radius: 9px; background: var(--sunk); border: 1px solid var(--line); }
  .seg button { min-width: 30px; height: 28px; padding: 0 8px; display: grid; place-items: center; border: 0; border-radius: 6px; background: none; color: var(--tx-3); cursor: pointer; font-size: 11.5px; font-family: var(--mono); }
  .seg button:hover { color: var(--hi); }
  .seg button.on { background: var(--on); color: var(--hi); box-shadow: inset 0 0 0 1px var(--line-3); }
  .st { font-size: 11px; color: var(--tx-4); }
  .sp { flex: 1; }
  .panes { display: grid; height: min(62vh, 640px); border: 1px solid var(--line); border-radius: 12px; overflow: hidden; background: var(--sunk); }
  .panes.split { grid-template-columns: 1fr 1fr; }
  textarea { resize: none; border: 0; outline: none; background: none; padding: 18px 20px; font-family: var(--mono); font-size: 13px; line-height: 1.7; color: var(--tx); }
  .split textarea { border-right: 1px solid var(--line); }
  .preview { overflow-y: auto; padding: 18px 22px; }
  .hint { display: flex; align-items: center; gap: 8px; margin: 0; font-size: 12px; color: var(--tx-4); }
  @media (max-width: 900px) { .panes.split { grid-template-columns: 1fr; } }
</style>
