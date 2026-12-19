<script>
  // Informe del proyecto: ajustes a la izquierda y vista previa en vivo a la derecha.
  import Icon from '../../lib/Icon.svelte';
  import DatePicker from '../../lib/DatePicker.svelte';
  import Select from '../../lib/Select.svelte';
  import { get, put, download } from '../../lib/api.js';
  import { buildReport } from '../../lib/reportDoc.js';
  import { printHtml } from '../../lib/printDoc.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p } = $props();
  const base = `/projects/${p.id}/report`;
  let d = $state(null);
  let cfg = $state(null);
  let frame;
  let wrap;
  let scale = $state(0.6);
  let timer;
  const SECS = [
    ['resumen', 'Resumen ejecutivo', 'Riesgo general, gráfico y prioridades'],
    ['alcance', 'Alcance', 'Activos, exclusiones, condiciones e IPs'],
    ['metodologia', 'Metodología', 'Fases, estándares y CVSS 4.0'],
    ['hallazgos', 'Hallazgos', 'Resumen y detalle con evidencias'],
    ['remediacion', 'Plan de remediación', 'Qué corregir primero y en qué plazo'],
    ['conclusiones', 'Conclusiones', 'Solo si escribes algo abajo'],
    ['bitacora', 'Anexo de bitácora', 'Actividad registrada, respaldo legal'],
  ];

  let tpls = $state([]);
  let wordBusy = $state(false);
  async function load() {
    d = await get(`${base}/data`);
    cfg = { ...d.cfg, template_id: d.cfg.template_id || '' };
    tpls = (await get('/report-templates')).items;
  }
  let tplOpts = $derived([{ value: '', label: 'Diseño de Reves' }, ...tpls.map((t) => ({ value: t.id, label: t.name }))]);
  async function word() {
    wordBusy = true;
    try { await download(`${base}/docx${cfg.template_id ? '?template=' + cfg.template_id : ''}`, 'informe.docx'); }
    catch (e) { toast(e.message, 'err'); }
    finally { wordBusy = false; }
  }
  $effect(() => { load(); });

  function draw() {
    if (!d || !frame) return;
    const doc = frame.contentDocument;
    doc.open();
    doc.write(buildReport({ ...d, cfg }, { preview: true }));
    doc.close();
  }
  $effect(() => {
    if (!d || !cfg) return;
    JSON.stringify(cfg);
    clearTimeout(timer);
    timer = setTimeout(draw, 250);
  });
  let ww = $state(0);
  $effect(() => { if (ww) scale = Math.min(1, (ww - 24) / 820); });

  let saveT;
  function persist(patch) {
    Object.assign(cfg, patch);
    clearTimeout(saveT);
    saveT = setTimeout(async () => {
      try { await put(base, { lang: cfg.lang, kind: cfg.kind, version: cfg.version, report_date: cfg.report_date || null, sections: cfg.sections, exec_summary: cfg.exec_summary, conclusions: cfg.conclusions, template_id: cfg.template_id || null }); }
      catch (e) { toast(e.message, 'err'); }
    }, 500);
  }
  const toggle = (k) => persist({ sections: cfg.sections.includes(k) ? cfg.sections.filter((x) => x !== k) : [...cfg.sections, k] });
  function pdf() {
    const name = `${cfg.kind === 'retest' ? 'Re-test' : 'Informe'} ${p.code} ${p.name} v${cfg.version}`.replace(/[^\p{L}\p{N} ._-]/gu, '');
    printHtml(buildReport({ ...d, cfg }), name);
  }
  let missing = $derived(d && (!d.brand.company && !d.brand.name));
  let nf = $derived(d ? d.findings.filter((f) => f.status !== 'falso_positivo').length : 0);
</script>

{#if d && cfg}
  <div class="ly">
    <aside class="side">
      <section class="card box">
        <div class="row2">
          <div class="field"><span class="lb">Idioma</span>
            <div class="seg" role="radiogroup" aria-label="Idioma">
              <button class:on={cfg.lang === 'es'} onclick={() => persist({ lang: 'es' })}>Español</button>
              <button class:on={cfg.lang === 'en'} onclick={() => persist({ lang: 'en' })}>English</button>
            </div></div>
          <div class="field"><span class="lb">Tipo</span>
            <div class="seg" role="radiogroup" aria-label="Tipo de informe">
              <button class:on={cfg.kind === 'inicial'} onclick={() => persist({ kind: 'inicial' })}>Inicial</button>
              <button class:on={cfg.kind === 'retest'} onclick={() => persist({ kind: 'retest' })}>Re-test</button>
            </div></div>
        </div>
        <div class="row2">
          <div class="field"><label for="rv">Versión</label><input id="rv" class="input" value={cfg.version} oninput={(e) => e.target.value.trim() && persist({ version: e.target.value.trim() })} /></div>
          <div class="field"><label for="rdt">Fecha del informe</label><DatePicker id="rdt" bind:value={cfg.report_date} min={p.start_date || ''} onchange={(v) => persist({ report_date: v })} /></div>
        </div>
      </section>

      <section class="card box">
        <p class="cap">Secciones</p>
        {#each SECS as [k, label, sub]}
          <label class="tg">
            <span class="tx"><b>{label}</b><small>{sub}</small></span>
            <input type="checkbox" checked={cfg.sections.includes(k)} onchange={() => toggle(k)} />
            <span class="track"><span></span></span>
          </label>
        {/each}
      </section>

      <section class="card box">
        <div class="field"><label for="rex">Resumen ejecutivo <span class="opt">opcional</span></label>
          <textarea id="rex" class="input" rows="5" value={cfg.exec_summary} oninput={(e) => persist({ exec_summary: e.target.value })}
            placeholder="Déjalo vacío y Reves lo redacta con tus datos: periodo, activos, hallazgos por severidad y prioridades. Escribe aquí para usar tu propio texto (Markdown)."></textarea></div>
        <div class="field"><label for="rco">Conclusiones <span class="opt">opcional</span></label>
          <textarea id="rco" class="input" rows="4" value={cfg.conclusions} oninput={(e) => persist({ conclusions: e.target.value })}
            placeholder="Valoración final y próximos pasos recomendados."></textarea></div>
      </section>

      {#if missing}<a class="warn" href="#/ajustes/marca"><Icon name="info" size={15} />Agrega tu nombre, empresa y logo en Ajustes → Tu marca para la portada.</a>{/if}
      <section class="card box">
        <div class="field"><label for="rtp">Plantilla para Word</label>
          <Select id="rtp" bind:value={cfg.template_id} options={tplOpts} onchange={(v) => persist({ template_id: v })} /></div>
        <p class="hint">{cfg.template_id ? 'Se rellena tu plantilla con los datos del proyecto. La vista previa muestra el diseño de Reves.' : 'Mismo contenido que el PDF, editable en Word.'} Sube tus plantillas en <a href="#/plantillas/word">Plantillas → Word</a>.</p>
      </section>
      <div class="exps">
        <button class="btn exp" onclick={pdf}><Icon name="download" size={16} />Exportar PDF</button>
        <button class="btn ghost exp" onclick={word} disabled={wordBusy}><Icon name="word" size={16} />{wordBusy ? 'Generando…' : 'Exportar Word'}</button>
      </div>
      <p class="hint">{nf} hallazgo{nf === 1 ? '' : 's'} · los marcados como falso positivo no se incluyen. En el cuadro de impresión del PDF elige «Guardar como PDF» y desmarca «Encabezados y pies de página».</p>
    </aside>

    <div class="pv card" bind:this={wrap} bind:clientWidth={ww}>
      <div class="scaler" style="transform:scale({scale});width:820px;height:{Math.round(100 / scale)}%">
        <iframe bind:this={frame} title="Vista previa del informe" onload={() => {}}></iframe>
      </div>
    </div>
  </div>
{/if}

<style>
  .ly { display: grid; grid-template-columns: 360px minmax(0, 1fr); gap: 20px; align-items: start; }
  .side { display: flex; flex-direction: column; gap: 14px; position: sticky; top: 20px; }
  .box { padding: 16px 18px; display: flex; flex-direction: column; gap: 12px; }
  .row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .opt { font-weight: 400; color: var(--tx-4); font-size: 12px; margin-left: 4px; }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); height: 46px; }
  .seg button { flex: 1; border: 0; border-radius: 7px; background: none; color: var(--tx-3); font-size: 13px; cursor: pointer; }
  .seg button:hover { color: var(--hi); }
  .seg button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
  .cap { margin: 0; font-family: var(--mono); font-size: 10.5px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .tg { position: relative; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 6px 0; cursor: pointer; }
  .tg + .tg { border-top: 1px dashed var(--line); padding-top: 10px; }
  .tg .tx { display: flex; flex-direction: column; }
  .tg b { font-size: 13.5px; font-weight: 600; } .tg small { font-size: 11.5px; color: var(--tx-4); }
  .tg input { position: absolute; opacity: 0; pointer-events: none; }
  .track { flex: none; display: block; width: 36px; height: 20px; border-radius: 10px; background: var(--line-2); position: relative; transition: background .15s; }
  .track span { position: absolute; top: 3px; left: 3px; width: 14px; height: 14px; border-radius: 50%; background: var(--tx-1); transition: transform .15s; }
  .tg input:checked + .track { background: var(--red); }
  .tg input:checked + .track span { transform: translateX(16px); background: #fff; }
  .tg input:focus-visible + .track { box-shadow: 0 0 0 2px #fff; }
  textarea { resize: vertical; font-size: 13px; line-height: 1.55; }
  .warn { display: flex; gap: 10px; align-items: flex-start; padding: 12px 14px; border-radius: 10px; background: rgba(190, 162, 122, .08); border: 1px solid rgba(190, 162, 122, .3); color: #d9c39f; font-size: 12.5px; }
  .exps { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .exp { height: 46px; justify-content: center; font-size: 14px; }
  .hint a { color: var(--tx-1); text-decoration: underline; text-underline-offset: 2px; }
  .hint { margin: 0; font-size: 11.5px; color: var(--tx-4); line-height: 1.5; }
  .pv { padding: 12px; height: calc(100vh - 230px); min-height: 640px; overflow: hidden; background: var(--bg-2); display: flex; justify-content: center; }
  .scaler { transform-origin: top center; flex: none; }
  iframe { width: 820px; height: 100%; border: 0; border-radius: 8px; background: var(--raise); }
  @media (max-width: 1200px) { .ly { grid-template-columns: 1fr; } .side { position: static; } }
</style>
