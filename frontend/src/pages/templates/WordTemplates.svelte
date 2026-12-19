<script>
  import { loc } from '../../lib/i18n.js';
  // Plantillas propias de Word: el pentester sube su .docx con marcadores y Reves lo rellena.
  import Icon from '../../lib/Icon.svelte';
  import Modal from '../../lib/Modal.svelte';
  import { get, api, upload, download } from '../../lib/api.js';
  import { size as fmtBytes } from '../../lib/fmt.js';
  import { toast } from '../../lib/toast.svelte.js';

  let items = $state(null);
  let busy = $state(false);
  let confirmDel = $state(null);
  let picker;
  async function load() { items = (await get('/report-templates')).items; }
  $effect(() => { load(); });

  async function add(file) {
    if (!file) return;
    busy = true;
    try { await upload('/report-templates', file); await load(); toast('Plantilla agregada. Elígela en la pestaña Informe de un proyecto.'); }
    catch (e) { toast(e.message, 'err'); }
    finally { busy = false; }
  }
  async function remove() {
    await api('DELETE', `/report-templates/${confirmDel.id}`); confirmDel = null; await load();
  }
  const date = (iso) => new Date(iso).toLocaleDateString(loc(), { day: 'numeric', month: 'short', year: 'numeric' });

  const VARS = [
    ['Proyecto', [['proyecto', 'Nombre del proyecto'], ['codigo', 'Código, p. ej. P-012'], ['servicio', 'Servicio'], ['cliente', 'Empresa del cliente'], ['contacto', 'Persona de contacto'], ['periodo', 'Periodo de pruebas'], ['fecha_informe', 'Fecha del informe'], ['version', 'Versión del informe'], ['tipo', 'inicial o retest']]],
    ['Tu marca', [['autor', 'Tu nombre'], ['cargo', 'Tu cargo'], ['empresa', 'Tu empresa'], ['correo', 'Correo'], ['web', 'Sitio web'], ['logo', 'Tu logo (imagen)']]],
    ['Resumen', [['riesgo_general', 'Crítico, Alto…'], ['total_hallazgos', 'Número de hallazgos'], ['criticos · altos · medios · bajos · informativos', 'Conteo por severidad'], ['resumen_ejecutivo', 'Tu resumen'], ['conclusiones', 'Tus conclusiones']]],
    ['Listas', [['alcance', 'a.activo · a.tipo · a.entorno · a.notas'], ['hallazgos', 'h.id · h.titulo · h.severidad · h.cvss · h.vector · h.activo · h.cwe · h.estado · h.descripcion · h.pasos · h.impacto · h.recomendacion · h.referencias · h.plazo'], ['h.evidencias', 'e.imagen · e.descripcion'], ['bitacora', 'b.fecha · b.ip · b.objetivo · b.herramienta · b.actividad · b.resultado']]],
  ];
</script>

{#if items}
  <div class="main">
    <div class="top">
      <section class="card box">
        <div class="sec-title"><h2>Tus plantillas <small>· {items.length}</small></h2>
          <button class="btn sm" onclick={() => picker.click()} disabled={busy}><Icon name="upload" size={14} />{busy ? 'Subiendo…' : 'Subir .docx'}</button>
          <input type="file" accept=".docx" hidden bind:this={picker} onchange={(e) => { add(e.target.files[0]); e.target.value = ''; }} />
        </div>
        {#each items as t (t.id)}
          <div class="row">
            <span class="fi"><Icon name="word" size={18} /></span>
            <span class="tx"><b>{t.name}</b><small class="mono">{fmtBytes(t.size)} · {date(t.created_at)}</small></span>
            <button class="icon-btn danger" onclick={() => (confirmDel = t)} aria-label="Eliminar {t.name}"><Icon name="trash" size={15} /></button>
          </div>
        {:else}
          <div class="empty">
            <span class="ei"><Icon name="word" size={20} stroke="#e0343f" /></span>
            <b>Sin plantillas propias</b>
            <p>Sin plantilla, el Word sale con el diseño de Reves. Si tu empresa tiene su formato, descarga el ejemplo, dale tu estilo y súbelo.</p>
          </div>
        {/each}
      </section>

      <section class="card box">
        <div class="sec-title"><h2>Cómo armar una plantilla</h2>
          <button class="btn ghost sm" onclick={() => download('/report-templates/sample', 'plantilla-ejemplo-reves.docx')}><Icon name="download" size={14} />Descargar ejemplo</button>
        </div>
        <ol class="steps">
          <li><span class="n mono">1</span><span>Escribe tu documento en Word con tus colores, logo y estilos.</span></li>
          <li><span class="n mono">2</span><span>Donde va un dato, escribe su marcador: <code>{'{{ cliente }}'}</code>, <code>{'{{ fecha_informe }}'}</code>…</span></li>
          <li><span class="n mono">3</span><span>Para repetir un bloque por cada hallazgo, enciérralo entre <code>{'{%p for h in hallazgos %}'}</code> y <code>{'{%p endfor %}'}</code>, cada uno en su propio párrafo.</span></li>
          <li><span class="n mono">4</span><span>Súbela aquí y elígela en la pestaña Informe del proyecto.</span></li>
        </ol>
        <p class="note"><Icon name="shield" size={14} />Las plantillas se rellenan en un entorno aislado: una plantilla compartida por otra persona no puede ejecutar código en tu equipo.</p>
      </section>
    </div>

    <section class="card box marks">
      <div class="sec-title"><h2>Marcadores <small>· escríbelos entre dobles llaves; dentro de una lista, usa la letra del bucle</small></h2></div>
      <div class="mg">
        {#each VARS as [g, list]}
          <div class="col">
            <p class="gh">{g}</p>
            <ul>{#each list as [v, txt]}<li><code class="mono">{v}</code><span>{txt}</span></li>{/each}</ul>
          </div>
        {/each}
      </div>
    </section>
  </div>
{/if}

{#if confirmDel}
  <Modal cmd="reves rm --plantilla-word" title="Eliminar plantilla" onclose={() => (confirmDel = null)} width={460}>
    <p class="warnp">Se eliminará «{confirmDel.name}». Los proyectos que la usaban vuelven al diseño de Reves.</p>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = null)}>Cancelar</button><button class="btn sm" onclick={remove}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}

<style>
  .main { display: flex; flex-direction: column; gap: 20px; min-width: 0; }
  .top { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 20px; align-items: stretch; }
  .box { padding: 20px 22px; display: flex; flex-direction: column; gap: 12px; }
  .sec-title { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
  .sec-title h2 { margin: 0; font-size: 16px; } .sec-title small { color: var(--tx-4); font-weight: 400; }
  .row { display: flex; align-items: center; gap: 14px; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--line); background: var(--sunk); }
  .fi { width: 38px; height: 38px; display: grid; place-items: center; border-radius: 9px; background: var(--hover); border: 1px solid var(--line-2); color: #8794c4; flex: none; }
  .tx { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .tx b { font-size: 14px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tx small { font-size: 11px; color: var(--tx-4); }
  .empty { flex: 1; justify-content: center; display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 26px 20px; text-align: center; border-radius: 12px; border: 1px dashed var(--line-2); background: var(--sunk); }
  .ei { width: 44px; height: 44px; display: grid; place-items: center; border-radius: 12px; background: var(--tint); border: 1px solid var(--tint-line); margin-bottom: 2px; }
  .empty b { font-size: 15px; }
  .empty p { margin: 0; max-width: 440px; font-size: 13px; color: var(--tx-3); }
  .steps { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 12px; }
  .steps li { display: flex; gap: 12px; align-items: flex-start; font-size: 13.5px; color: var(--tx-1); line-height: 1.55; }
  .n { flex: none; width: 24px; height: 24px; display: grid; place-items: center; border-radius: 7px; background: var(--raise); border: 1px solid var(--line-2); font-size: 11.5px; color: var(--tx-1); }
  .steps code, .marks code { font-family: var(--mono); font-size: 12px; color: #c0767c; }
  .note { margin: 4px 0 0; display: flex; gap: 8px; align-items: flex-start; padding-top: 14px; border-top: 1px solid var(--line); font-size: 12.5px; color: var(--tx-4); }
  .note :global(svg) { flex: none; margin-top: 2px; }
  .mg { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0; }
  .col { padding: 4px 18px 4px 0; }
  .col + .col { padding-left: 18px; border-left: 1px solid var(--line); }
  .gh { margin: 0 0 10px; font-family: var(--mono); font-size: 10.5px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .marks ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
  .marks li { display: flex; flex-direction: column; gap: 1px; font-size: 12px; color: var(--tx-3); }
  .marks li code { font-size: 11.5px; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  .warnp { margin: -6px 0 0; color: #d9b48f; font-size: 13.5px; }
  @media (max-width: 1100px) { .top, .mg { grid-template-columns: 1fr; } .col + .col { padding-left: 0; border-left: 0; padding-top: 14px; } }
</style>
