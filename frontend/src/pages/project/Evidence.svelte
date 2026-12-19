<script>
  import { loc } from '../../lib/i18n.js';
  // Evidencias del proyecto: capturas y archivos cifrados, ligados a un hallazgo (o a un reporte
  // en bug bounty) y, si quieres, a la entrada de la bitácora donde se obtuvieron.
  import Icon from '../../lib/Icon.svelte';
  import Empty from '../../lib/Empty.svelte';
  import Select from '../../lib/Select.svelte';
  import Modal from '../../lib/Modal.svelte';
  import EvidenceThumb from '../../lib/EvidenceThumb.svelte';
  import { SEVERITY } from '../../lib/labels.js';
  import { get, api, upload, download } from '../../lib/api.js';
  import { size as fsize } from '../../lib/fmt.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p } = $props();
  const base = `/projects/${p.id}/evidence`;
  const bb = p.kind === 'bugbounty';
  const hasLog = p.kind !== 'practica';
  let items = $state(null);
  let targets = $state([]);
  let logs = $state([]);
  let filter = $state('todas');
  let busy = $state(0);
  let over = $state(false);
  let lightbox = $state(null);
  let confirmDel = $state(null);
  let picker;

  async function load() {
    items = (await get(base)).items;
    if (bb) targets = (await get(`/projects/${p.id}/reports`)).items.map((r) => ({ id: r.id, label: r.title, sev: r.severity }));
    else targets = (await get(`/projects/${p.id}/findings`)).items.map((f) => ({ id: f.id, label: `${f.code} · ${f.title}`, sev: f.severity }));
    if (hasLog) logs = (await get(`/projects/${p.id}/log`)).items;
  }
  $effect(() => { load(); });

  const linkKey = bb ? 'report_id' : 'finding_id';
  let targetOpts = $derived([{ value: '', label: bb ? 'Sin reporte' : 'Sin hallazgo' }, ...targets.map((t) => ({ value: t.id, label: t.label, color: SEVERITY[t.sev]?.solid }))]);
  const t2 = (iso) => new Date(iso).toLocaleString(loc(), { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
  let logOpts = $derived([{ value: '', label: 'Sin entrada' }, ...logs.map((e) => ({ value: e.id, label: `${t2(e.ts)} · ${e.activity}`, hint: e.target }))]);
  let shown = $derived((items || []).filter((e) => filter === 'todas' || (filter === 'sueltas' ? !e[linkKey] : e[linkKey] === filter)));
  let loose = $derived((items || []).filter((e) => !e[linkKey]).length);
  let filterOpts = $derived([{ value: 'todas', label: `Todas (${items?.length || 0})` }, { value: 'sueltas', label: `Sin vincular (${loose})` },
    ...targets.map((t) => ({ value: t.id, label: t.label, color: SEVERITY[t.sev]?.solid }))]);

  async function addFiles(list) {
    for (const f of list) {
      busy++;
      try { await upload(base, f, filter !== 'todas' && filter !== 'sueltas' ? { [linkKey]: filter } : {}); } catch (ex) { toast(ex.message, 'err'); } finally { busy--; }
    }
    await load();
  }
  async function patch(e, body) {
    try { const n = await api('PATCH', `${base}/${e.id}`, body); const i = items.findIndex((x) => x.id === e.id); items[i] = n; }
    catch (ex) { toast(ex.message, 'err'); }
  }
  async function del() { await api('DELETE', `${base}/${confirmDel.id}`); confirmDel = null; await load(); toast('Evidencia eliminada.'); }
  function paste(e) {
    if (['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName)) return;
    const fl = [...(e.clipboardData?.files || [])];
    if (fl.length) { e.preventDefault(); addFiles(fl); }
  }
</script>

<svelte:window onpaste={paste} />

{#if items && !items.length}
  <Empty icon="image" title="Sin evidencias todavía"
    text={bb ? 'Sube capturas, videos o archivos de prueba y vincúlalos a cada reporte. Todo se guarda cifrado.'
      : 'Sube capturas y archivos de prueba, vincúlalos a cada hallazgo y a la entrada de la bitácora donde los obtuviste. Todo se guarda cifrado.'}>
    {#snippet action()}
      <button class="btn sm" onclick={() => picker.click()}><Icon name="upload" size={15} />Subir evidencias</button>
      <p class="tip">O pega una captura con Ctrl+V en esta pestaña.</p>
    {/snippet}
  </Empty>
{:else if items}
  <div class="card bar" class:over role="region" aria-label="Subir evidencias"
    ondragover={(e) => { e.preventDefault(); over = true; }} ondragleave={() => (over = false)} ondrop={(e) => { e.preventDefault(); over = false; addFiles([...e.dataTransfer.files]); }}>
    <div class="fl"><Select size="sm" bind:value={filter} options={filterOpts} label="Filtrar" /></div>
    <span class="hint"><Icon name="upload" size={14} />{busy ? 'Subiendo…' : 'Arrastra archivos aquí o pega una captura con Ctrl+V'}</span>
    <button class="btn sm" onclick={() => picker.click()} disabled={busy > 0}><Icon name="upload" size={15} />Subir</button>
  </div>

  <div class="grid">
    {#each shown as e (e.id)}
      <article class="card ev">
        <EvidenceThumb ev={e} onclick={() => (/^image\//.test(e.mime) ? (lightbox = e) : download(`${base}/${e.id}/file`, e.name))} />
        <div class="meta">
          <input class="cap" value={e.caption} placeholder="Describe qué muestra" aria-label="Descripción"
            onblur={(x) => x.target.value !== e.caption && patch(e, { caption: x.target.value })} onkeydown={(x) => x.key === 'Enter' && x.target.blur()} />
          <span class="fn mono" title={e.name}>{e.name} · {fsize(e.size)}</span>
          <Select size="sm" value={e[linkKey] || ''} options={targetOpts} label={bb ? 'Reporte' : 'Hallazgo'} onchange={(v) => patch(e, { [linkKey]: v || null })} />
          {#if hasLog && logs.length}<Select size="sm" value={e.log_entry_id || ''} options={logOpts} label="Entrada de bitácora" onchange={(v) => patch(e, { log_entry_id: v || null })} />{/if}
        </div>
        <div class="acts">
          <button class="icon-btn" onclick={() => download(`${base}/${e.id}/file`, e.name)} aria-label="Descargar"><Icon name="download" size={14} /></button>
          <button class="icon-btn danger" onclick={() => (confirmDel = e)} aria-label="Eliminar"><Icon name="trash" size={14} /></button>
        </div>
      </article>
    {:else}
      <p class="none">Ninguna evidencia en este filtro.</p>
    {/each}
  </div>
{/if}
<input type="file" multiple hidden bind:this={picker} onchange={(e) => { addFiles([...e.target.files]); e.target.value = ''; }} />

{#if lightbox}
  <div class="lbx" role="presentation" onclick={() => (lightbox = null)}>
    <img src="/api/files/{lightbox.file_id}" alt={lightbox.caption || lightbox.name} />
    <span class="lcap">{lightbox.caption || lightbox.name}</span>
  </div>
{/if}
{#if confirmDel}
  <Modal cmd="reves rm --evidencia" title="Eliminar evidencia" onclose={() => (confirmDel = null)} width={440}>
    <p class="muted">Se eliminará «{confirmDel.name}» y su archivo cifrado. No se puede deshacer.</p>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = null)}>Cancelar</button><button class="btn sm" onclick={del}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}

<style>
  .tip { margin: 10px 0 0; font-size: 12px; color: var(--tx-4); }
  .bar { display: grid; grid-template-columns: 320px minmax(0, 1fr) auto; align-items: center; gap: 16px; padding: 12px 14px; border-style: dashed; }
  .bar.over { border-color: var(--red); background: var(--tint); }
  .hint { display: flex; align-items: center; gap: 8px; justify-content: center; font-size: 12.5px; color: var(--tx-4); }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 16px; }
  .ev { padding: 12px; display: flex; flex-direction: column; gap: 10px; position: relative; }
  .meta { display: flex; flex-direction: column; gap: 8px; }
  .cap { width: 100%; height: 32px; padding: 0 8px; border-radius: 7px; border: 1px solid transparent; background: none; font-size: 13.5px; font-weight: 600; color: var(--tx); }
  .cap:hover { border-color: var(--line); }
  .cap:focus { outline: none; border-color: var(--red); background: var(--bg); }
  .cap::placeholder { color: var(--tx-4); font-weight: 400; }
  .fn { font-size: 11px; color: var(--tx-4); padding: 0 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .acts { position: absolute; top: 18px; right: 18px; display: flex; gap: 4px; opacity: 0; transition: opacity .15s; }
  .acts .icon-btn { background: rgba(13, 13, 16, .85); border-color: var(--line-2); }
  .ev:hover .acts, .ev:focus-within .acts { opacity: 1; }
  .none { color: var(--tx-4); font-size: 13px; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  .lbx { position: fixed; inset: 0; z-index: 60; background: rgba(5, 5, 7, .9); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 14px; padding: 40px; cursor: zoom-out; }
  .lbx img { max-width: 100%; max-height: calc(100vh - 140px); border-radius: 10px; border: 1px solid var(--line-2); }
  .lcap { font-size: 13px; color: var(--tx-1); }
  @media (max-width: 900px) { .bar { grid-template-columns: 1fr; } }
</style>
