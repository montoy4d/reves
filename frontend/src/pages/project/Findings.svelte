<script>
  import { loc } from '../../lib/i18n.js';
  // Hallazgos del pentest: severidad con CVSS 4.0, activo, CWE, estado, textos del informe y evidencias.
  import Icon from '../../lib/Icon.svelte';
  import Empty from '../../lib/Empty.svelte';
  import Select from '../../lib/Select.svelte';
  import Combobox from '../../lib/Combobox.svelte';
  import DatePicker from '../../lib/DatePicker.svelte';
  import Modal from '../../lib/Modal.svelte';
  import MdField from '../../lib/MdField.svelte';
  import CvssPicker from '../../lib/CvssPicker.svelte';
  import EvidenceThumb from '../../lib/EvidenceThumb.svelte';
  import { SEVERITY, FINDING_STATUS } from '../../lib/labels.js';
  import { CWES } from '../../lib/cwe.js';
  import { get, post, api, upload } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p } = $props();
  const base = `/projects/${p.id}/findings`;
  let data = $state(null);
  let sel = $state(null);
  let d = $state(null);
  let assets = $state([]);
  let adding = $state(false);
  let nf = $state({ title: '', severity: 'media' });
  let cvssOpen = $state(false);
  let confirmDel = $state(false);
  let lightbox = $state(null);
  let busy = $state(0);
  let picker;
  // Nuevo hallazgo: en blanco o desde la biblioteca de plantillas.
  let mode = $state('blank');
  let lib = $state([]);
  let q = $state('');
  let tplSel = $state(null);
  let tplAsset = $state('');
  let shown = $derived(lib.filter((t) => !q.trim() || (t.title + ' ' + t.cwe).toLowerCase().includes(q.trim().toLowerCase())));
  function openNew() {
    adding = true; mode = 'blank'; q = ''; tplSel = null; tplAsset = assets[0] || '';
    get(`/library/findings?lang=${loc()}`).then((r) => (lib = r.items)).catch(() => {});
  }
  async function fromLibrary(e) {
    e.preventDefault();
    try {
      const f = await post(`${base}/from-library`, { template_id: tplSel, asset: tplAsset });
      adding = false; await load(f.id); toast('Hallazgo creado desde la biblioteca. Ajusta los pasos y agrega tus evidencias.');
    } catch (ex) { toast(ex.message, 'err'); }
  }
  async function toLibrary() {
    try {
      const t = await post(`${base}/${d.id}/to-library`);
      toast(t.updated ? 'Plantilla actualizada en tu biblioteca.' : 'Guardado en tu biblioteca de hallazgos (Plantillas).');
    }
    catch (ex) { toast(ex.message, 'err'); }
  }

  const STATUS = FINDING_STATUS;
  const sevOpts = Object.entries(SEVERITY).map(([k, v]) => ({ value: k, label: v.label, color: v.solid }));
  const statusOpts = Object.entries(STATUS).map(([k, v]) => ({ value: k, label: v.label, color: v.color }));

  async function load(keep = sel) {
    data = await get(base);
    const id = keep && data.items.some((f) => f.id === keep) ? keep : data.items[0]?.id || null;
    pick(id);
  }
  function pick(id) {
    sel = id;
    const f = data.items.find((x) => x.id === id);
    d = f ? { ...f } : null;
  }
  $effect(() => {
    load();
    get(`/projects/${p.id}/scope`).then((s) => (assets = s.items.filter((i) => i.in_scope).map((i) => i.value))).catch(() => {});
  });

  async function save(fields) {
    try {
      const f = await api('PATCH', `${base}/${d.id}`, fields);
      // Solo se actualiza lo guardado: lo que estés escribiendo en otro campo no se pisa.
      if (d?.id === f.id) for (const k of [...Object.keys(fields), 'severity', 'cvss_score', 'updated_at']) d[k] = f[k];
      data = await get(base);
      return f;
    } catch (e) { toast(e.message, 'err'); }
  }
  async function create(e) {
    e.preventDefault();
    try { const f = await post(base, nf); adding = false; nf = { title: '', severity: 'media' }; await load(f.id); }
    catch (ex) { toast(ex.message, 'err'); }
  }
  async function remove() { await api('DELETE', `${base}/${d.id}`); confirmDel = false; await load(null); toast('Hallazgo eliminado. Sus evidencias siguen en Evidencias.'); }
  async function addFiles(list) {
    for (const f of list) {
      busy++;
      try { await upload(`/projects/${p.id}/evidence`, f, { finding_id: d.id }); } catch (ex) { toast(ex.message, 'err'); } finally { busy--; }
    }
    data = await get(base);
    d.evidence = data.items.find((x) => x.id === d.id)?.evidence || [];
  }
  function paste(e) {
    const fl = [...(e.clipboardData?.files || [])];
    if (fl.length) { e.preventDefault(); addFiles(fl); }
  }
  const changed = (k) => d && d[k] !== data.items.find((x) => x.id === d.id)?.[k];
  let total = $derived(data ? data.items.length : 0);
  let open_ = $derived(data ? data.stats.status.abierto : 0);
  // El re-test aparece cuando ya tiene sentido: el hallazgo se corrigió o el proyecto llegó al informe.
  let retest = $derived(p.kind === 'cliente' && p.retest_enabled && ['informe', 'retest', 'cierre'].includes(p.stage));
</script>

<svelte:window onpaste={(e) => d && !['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName) && paste(e)} />

{#if data && !data.items.length}
  <Empty icon="alert" title="Sin hallazgos todavía"
    text="Registra cada vulnerabilidad con su severidad (puedes calcular el CVSS 4.0), el activo afectado y sus evidencias. De aquí sale el informe.">
    {#snippet action()}<button class="btn sm" onclick={openNew}><Icon name="plus" size={15} width={2.4} />Nuevo hallazgo</button>{/snippet}
  </Empty>
{:else if data}
  <div class="card top">
    <div class="dist">
      <div class="sv">
        {#each Object.entries(data.stats.severity) as [k, n]}
          {#if n}<i style="flex:{n};background:{SEVERITY[k].solid}" title="{SEVERITY[k].label}: {n}"></i>{/if}
        {/each}
      </div>
      <div class="lg">
        {#each Object.entries(data.stats.severity) as [k, n]}
          <span class:zero={!n}><i style="background:{SEVERITY[k].solid}"></i>{SEVERITY[k].label}<b class="mono">{n}</b></span>
        {/each}
      </div>
    </div>
    <div class="st2"><b class="mono">{open_}<small>/{total}</small></b><span>abiertos</span></div>
    <button class="btn sm" onclick={openNew}><Icon name="plus" size={15} width={2.4} />Nuevo hallazgo</button>
  </div>

  <div class="ly">
    <aside class="card side">
      {#each data.items as f (f.id)}
        <button class="it" class:on={sel === f.id} onclick={() => pick(f.id)}>
          <span class="sevb" style="background:{SEVERITY[f.severity].solid}"></span>
          <span class="tx">
            <span class="l1"><span class="cd mono">{f.code}</span><b>{f.title}</b></span>
            <span class="l2 mono">{f.cvss_score != null ? f.cvss_score.toFixed(1) + ' · ' : ''}{SEVERITY[f.severity].label}{f.asset ? ' · ' + f.asset : ''}</span>
          </span>
          <i class="stt" style="background:{STATUS[f.status].color}" title={STATUS[f.status].label}></i>
        </button>
      {/each}
    </aside>

    {#if d}
      <section class="card det">
        <div class="dh">
          <span class="code mono">{d.code}</span>
          <input class="title" bind:value={d.title} onblur={() => changed('title') && d.title.trim() && save({ title: d.title })} aria-label="Título del hallazgo" />
          <button class="icon-btn" onclick={toLibrary} title="Guardar en la biblioteca" aria-label="Guardar en la biblioteca"><Icon name="book" size={15} /></button>
          <button class="icon-btn danger" onclick={() => (confirmDel = true)} aria-label="Eliminar hallazgo"><Icon name="trash" size={15} /></button>
        </div>

        <div class="g4">
          <div class="field"><span class="lb">Severidad</span>
            {#if d.cvss_vector}<div class="ro"><i style="background:{SEVERITY[d.severity].solid}"></i>{SEVERITY[d.severity].label}<small>según CVSS</small></div>
            {:else}<Select bind:value={d.severity} options={sevOpts} onchange={(v) => save({ severity: v })} />{/if}</div>
          <div class="field"><span class="lb">CVSS 4.0</span>
            <button class="cvb" onclick={() => (cvssOpen = true)}>
              {#if d.cvss_vector}<b class="mono">{d.cvss_score.toFixed(1)}</b><span class="mono">{d.cvss_vector.replace(/^CVSS:4\.0\//, '')}</span>
              {:else}<span class="ph">Calcular</span>{/if}<Icon name="sliders" size={14} />
            </button></div>
          <div class="field"><label for="fs">Estado</label><Select id="fs" bind:value={d.status} options={statusOpts} onchange={(v) => save({ status: v })} /></div>
        </div>
        <div class="g2">
          <div class="field"><label for="fa">Activo afectado</label>
            <Combobox id="fa" bind:value={d.asset} options={assets} placeholder="api.tuempresa.com/v2/facturas" mono oncommit={(v) => save({ asset: v })} /></div>
          <div class="field"><label for="fc">Debilidad (CWE) <span class="opt">opcional</span></label>
            <Combobox id="fc" bind:value={d.cwe} options={CWES} placeholder="CWE-639 · IDOR" oncommit={(v) => save({ cwe: v })} /></div>
        </div>

        <MdField label="Descripción" bind:value={d.description} placeholder="Qué es la vulnerabilidad y dónde está." onsave={(v) => save({ description: v })} />
        <MdField label="Pasos para reproducir" bind:value={d.steps} rows={6} placeholder={'1. Inicia sesión como el usuario A.\n2. Intercepta GET /api/facturas/1043.\n3. Cambia el ID por 1044.'} onsave={(v) => save({ steps: v })} />
        <div class="g2">
          <MdField label="Impacto" bind:value={d.impact} rows={4} placeholder="Qué puede lograr un atacante y a quién afecta." onsave={(v) => save({ impact: v })} />
          <MdField label="Recomendación" bind:value={d.recommendation} rows={4} placeholder="Cómo corregirlo." onsave={(v) => save({ recommendation: v })} />
        </div>
        <MdField label="Referencias" hint="opcional" bind:value={d.refs} rows={2} placeholder="OWASP, CWE, avisos del fabricante…" onsave={(v) => save({ refs: v })} />

        <div class="evs">
          <div class="eh"><span class="lb">Evidencias <span class="opt">{d.evidence.length || 'ninguna'}</span></span>
            <button class="btn ghost sm" onclick={() => picker.click()} disabled={busy > 0}><Icon name="upload" size={14} />{busy ? 'Subiendo…' : 'Agregar'}</button>
            <input type="file" multiple hidden bind:this={picker} onchange={(e) => { addFiles([...e.target.files]); e.target.value = ''; }} />
          </div>
          <div class="strip" role="region" aria-label="Evidencias del hallazgo" ondragover={(e) => e.preventDefault()} ondrop={(e) => { e.preventDefault(); addFiles([...e.dataTransfer.files]); }}>
            {#each d.evidence as ev (ev.id)}<EvidenceThumb {ev} size="sm" onclick={() => (lightbox = ev)} />{/each}
            <span class="drop">Arrastra o pega capturas aquí (Ctrl+V). Se guardan cifradas y aparecen también en Evidencias.</span>
          </div>
        </div>

        {#if retest || ['corregido', 'verificado'].includes(d.status)}
          <div class="rt">
            <p class="group">Re-test</p>
            <div class="g2">
              <div class="field"><label for="ra">Verificado el</label><DatePicker id="ra" bind:value={d.retest_at} onchange={(v) => save({ retest_at: v || null })} /></div>
              <div class="field"><label for="rn">Resultado</label><input id="rn" class="input" bind:value={d.retest_note} placeholder="Corregido: el servidor valida el dueño de la factura" onblur={() => changed('retest_note') && save({ retest_note: d.retest_note })} /></div>
            </div>
          </div>
        {/if}
      </section>
    {/if}
  </div>
{/if}

{#if adding}
  <Modal cmd="reves add --hallazgo" title="Nuevo hallazgo" onclose={() => (adding = false)} width={mode === 'lib' ? 680 : 560}>
    <div class="seg mseg" role="radiogroup" aria-label="Cómo empezar">
      <button type="button" class:on={mode === 'blank'} onclick={() => (mode = 'blank')}><Icon name="edit" size={14} />En blanco</button>
      <button type="button" class:on={mode === 'lib'} onclick={() => (mode = 'lib')}><Icon name="book" size={14} />Desde la biblioteca<span class="mono cnt">{lib.length}</span></button>
    </div>
    {#if mode === 'blank'}
      <form class="nf" onsubmit={create}>
        <div class="field"><label for="nt">Título</label><input id="nt" class="input" bind:value={nf.title} placeholder="IDOR permite ver facturas de otros clientes" required /></div>
        <div class="field"><label for="ns">Severidad inicial</label><Select id="ns" bind:value={nf.severity} options={sevOpts} /></div>
        <p class="muted sm">Después puedes calcular el CVSS 4.0: la severidad se ajusta sola al puntaje.</p>
        <div class="btns"><button type="button" class="btn ghost sm" onclick={() => (adding = false)}>Cancelar</button><button class="btn sm" disabled={!nf.title.trim()}>Crear hallazgo</button></div>
      </form>
    {:else}
      <form class="nf" onsubmit={fromLibrary}>
        <div class="srch"><Icon name="search" size={15} /><input class="input" bind:value={q} placeholder="Buscar por nombre o CWE" aria-label="Buscar en la biblioteca" /></div>
        <div class="tl" role="listbox" aria-label="Plantillas de hallazgos">
          {#each shown as t (t.id)}
            <button type="button" role="option" aria-selected={tplSel === t.id} class="ti" class:on={tplSel === t.id} onclick={() => (tplSel = t.id)}>
              <i style="background:{SEVERITY[t.severity].solid}"></i>
              <span class="tt"><b>{t.title}</b><small class="mono">{t.cvss_score != null ? t.cvss_score.toFixed(1) + ' · ' : ''}{SEVERITY[t.severity].label}{t.cwe ? ' · ' + t.cwe.split(' · ')[0] : ''}</small></span>
              {#if tplSel === t.id}<Icon name="check" size={15} stroke="#e0343f" />{/if}
            </button>
          {:else}
            <p class="none">{lib.length ? 'Nada coincide con la búsqueda.' : 'Tu biblioteca está vacía. Guarda hallazgos desde su detalle o créalos en Plantillas.'}</p>
          {/each}
        </div>
        <div class="field"><label for="ta">Activo afectado</label><Combobox id="ta" bind:value={tplAsset} options={assets} placeholder="api.tuempresa.com/v2/facturas" mono /></div>
        <p class="muted sm">Se copian los textos y el CVSS. Ajusta los pasos a este objetivo y agrega tus evidencias.</p>
        <div class="btns"><button type="button" class="btn ghost sm" onclick={() => (adding = false)}>Cancelar</button><button class="btn sm" disabled={!tplSel}>Crear hallazgo</button></div>
      </form>
    {/if}
  </Modal>
{/if}
{#if cvssOpen && d}<CvssPicker value={d.cvss_vector} onclose={() => (cvssOpen = false)} onapply={(v) => { cvssOpen = false; save({ cvss_vector: v }); }} />{/if}
{#if confirmDel && d}
  <Modal cmd="reves rm --hallazgo" title="Eliminar hallazgo" onclose={() => (confirmDel = false)} width={460}>
    <p class="warnp">Se eliminará {d.code} «{d.title}». Sus evidencias no se borran: quedan sin vincular en la pestaña Evidencias.</p>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = false)}>Cancelar</button><button class="btn sm" onclick={remove}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}
{#if lightbox}
  <div class="lbx" role="presentation" onclick={() => (lightbox = null)}>
    {#if /^image\//.test(lightbox.mime)}<img src="/api/files/{lightbox.file_id}" alt={lightbox.caption || lightbox.name} />{/if}
    <span class="cap">{lightbox.caption || lightbox.name}</span>
  </div>
{/if}

<style>
  .top { display: grid; grid-template-columns: minmax(0, 1fr) auto auto; align-items: center; gap: 28px; padding: 16px 18px 16px 22px; }
  .dist { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
  .sv { display: flex; gap: 3px; height: 6px; border-radius: 4px; overflow: hidden; background: var(--raise); }
  .sv i { display: block; height: 100%; }
  .lg { display: flex; flex-wrap: wrap; gap: 6px 18px; }
  .lg span { display: inline-flex; align-items: center; gap: 7px; font-size: 12.5px; color: var(--tx-1); }
  .lg span.zero { color: var(--tx-4); }
  .lg i { width: 8px; height: 8px; border-radius: 2px; }
  .lg .zero i { opacity: .35; }
  .lg b { font-size: 12px; color: var(--tx); }
  .lg .zero b { color: var(--tx-4); }
  .st2 { display: flex; flex-direction: column; align-items: flex-end; }
  .st2 b { font-size: 20px; font-weight: 600; line-height: 1.2; }
  .st2 b small { font-size: 12px; color: var(--tx-4); font-weight: 400; }
  .st2 span { font-size: 11.5px; color: var(--tx-4); }
  .ly { display: grid; grid-template-columns: 340px minmax(0, 1fr); gap: 20px; align-items: stretch; }
  .side { padding: 8px; display: flex; flex-direction: column; gap: 2px; min-height: 600px; align-self: stretch; }
  .it { display: flex; align-items: center; gap: 12px; padding: 10px 12px 10px 10px; border-radius: 10px; border: 1px solid transparent; background: none; text-align: left; cursor: pointer; color: var(--tx); }
  .it:hover { background: var(--card-2); }
  .it.on { background: var(--raise); border-color: var(--line-2); }
  .sevb { width: 4px; align-self: stretch; border-radius: 3px; flex: none; }
  .tx { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .l1 { display: flex; gap: 8px; align-items: baseline; min-width: 0; }
  .cd { font-size: 11px; color: var(--tx-4); flex: none; }
  .l1 b { font-size: 13.5px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .l2 { font-size: 11px; color: var(--tx-4); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .stt { width: 7px; height: 7px; border-radius: 50%; flex: none; }
  .det { padding: 22px 24px; display: flex; flex-direction: column; gap: 18px; }
  .dh { display: flex; align-items: center; gap: 12px; }
  .code { font-size: 12px; padding: 4px 8px; border-radius: 6px; background: var(--raise); border: 1px solid var(--line-2); color: var(--tx-1); flex: none; }
  .title { flex: 1; min-width: 0; background: none; border: 0; border-bottom: 1px solid transparent; outline: none; font-size: 21px; font-weight: 800; letter-spacing: -.4px; color: var(--tx); padding: 4px 0; }
  .title:focus { border-bottom-color: var(--line-2); }
  .g4 { display: grid; grid-template-columns: 1fr 1.6fr 1fr; gap: 14px; }
  .g2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .opt { font-weight: 400; color: var(--tx-4); font-size: 12px; margin-left: 4px; }
  .ro { display: flex; align-items: center; gap: 8px; height: 46px; padding: 0 14px; border-radius: 10px; border: 1px solid var(--line); background: var(--sunk); font-size: 14px; }
  .ro i { width: 9px; height: 9px; border-radius: 3px; }
  .ro small { margin-left: auto; font-size: 11px; color: var(--tx-4); }
  .cvb { display: flex; align-items: center; gap: 10px; width: 100%; height: 46px; padding: 0 14px; border-radius: 10px; border: 1px solid var(--line-2); background: var(--bg); color: var(--tx); cursor: pointer; text-align: left; }
  .cvb:hover { border-color: var(--line-3); }
  .cvb b { font-size: 16px; }
  .cvb span { flex: 1; min-width: 0; font-size: 11px; color: var(--tx-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .cvb .ph { font-family: var(--sans); font-size: 14px; color: var(--tx-4); }
  .cvb :global(svg) { flex: none; color: var(--tx-4); }
  .evs { display: flex; flex-direction: column; gap: 10px; padding-top: 16px; border-top: 1px solid var(--line); }
  .eh { display: flex; align-items: center; justify-content: space-between; }
  .strip { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; padding: 10px; border-radius: 12px; border: 1px dashed var(--line-2); background: var(--sunk); min-height: 86px; }
  .drop { flex: 1; min-width: 220px; font-size: 12.5px; color: var(--tx-4); padding: 0 6px; }
  .rt { padding-top: 14px; border-top: 1px solid var(--line); display: flex; flex-direction: column; gap: 10px; }
  .group { margin: 0; font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .nf { display: flex; flex-direction: column; gap: 14px; }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); height: 42px; }
  .seg button { flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: 7px; border-radius: 7px; border: 0; background: none; font-size: 12.5px; color: var(--tx-3); cursor: pointer; }
  .seg button:hover { color: var(--hi); }
  .seg button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
  .mseg { margin: -6px 0 2px; }
  .cnt { font-size: 11px; color: var(--tx-4); font-weight: 400; }
  .srch { position: relative; }
  .srch :global(svg) { position: absolute; left: 14px; top: 50%; transform: translateY(-50%); color: var(--tx-4); pointer-events: none; }
  .srch .input { padding-left: 40px; }
  .tl { display: flex; flex-direction: column; gap: 2px; max-height: 300px; overflow-y: auto; padding: 4px; border-radius: 12px; border: 1px solid var(--line); background: var(--sunk); }
  .ti { display: flex; align-items: center; gap: 12px; padding: 9px 12px; border-radius: 9px; border: 1px solid transparent; background: none; color: var(--tx); text-align: left; cursor: pointer; }
  .ti:hover { background: var(--card-2); }
  .ti.on { background: var(--raise); border-color: var(--line-2); }
  .ti > i { width: 8px; height: 8px; border-radius: 2px; flex: none; }
  .tt { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .tt b { font-size: 13.5px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tt small { font-size: 11px; color: var(--tx-4); }
  .none { margin: 0; padding: 22px; text-align: center; font-size: 13px; color: var(--tx-4); }
  .sm { font-size: 12.5px; margin: -4px 0 0; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  .warnp { margin: -6px 0 0; color: #d9b48f; font-size: 13.5px; }
  .lbx { position: fixed; inset: 0; z-index: 60; background: rgba(5, 5, 7, .9); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 14px; padding: 40px; cursor: zoom-out; }
  .lbx img { max-width: 100%; max-height: calc(100vh - 140px); border-radius: 10px; border: 1px solid var(--line-2); }
  .lbx .cap { font-size: 13px; color: var(--tx-1); }
  @media (max-width: 1100px) { .ly, .g4, .g2 { grid-template-columns: 1fr; } .side { min-height: 0; } }
</style>
