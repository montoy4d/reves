<script>
  import Icon from '../../lib/Icon.svelte';
  import DatePicker from '../../lib/DatePicker.svelte';
  import Modal from '../../lib/Modal.svelte';
  import Upcoming from '../../lib/Upcoming.svelte';
  import Select from '../../lib/Select.svelte';
  import { DOC_STATUS } from '../../lib/labels.js';
  import { cat, docType, GROUPS } from '../../lib/catalog.svelte.js';
  import { fdate, size, ext } from '../../lib/fmt.js';
  import { get, post, api, upload, download } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p, onchange } = $props();
  let docs = $state([]);
  let filter = $state('Todos');
  let drag = $state(false);
  let modal = $state(null); // { mode: 'new'|'edit', file?, doc? }
  let f = $state({});
  let progress = $state(0);
  let busy = $state(false);
  let err = $state('');
  let confirmDel = $state(null);
  let picker;

  function load() { get(`/projects/${p.id}/documents`).then((d) => (docs = d.items)).catch(() => {}); }
  $effect(load);

  const grp = (d) => GROUPS[docType(d.kind).grp] || 'Otros';
  let shown = $derived(docs.filter((d) => filter === 'Todos' || grp(d) === filter));
  let counts = $derived(Object.fromEntries(['Todos', 'Legales', 'Anexos', 'Otros'].map((g) => [g, docs.filter((d) => g === 'Todos' || grp(d) === g).length])));
  const signedOf = (k) => docs.some((d) => d.kind === k && ['firmado', 'aceptado'].includes(d.status));
  let reqs = $derived(cat.doc_type.filter((t) => t.required).map((t) => ({ l: t.name, ok: signedOf(t.id) })));
  let expTypes = $derived(cat.doc_type.filter((t) => t.expires));
  let auth = $derived(docs.filter((d) => expTypes.some((t) => t.id === d.kind) && ['firmado', 'aceptado'].includes(d.status) && d.valid_until).sort((a, b) => a.valid_until.localeCompare(b.valid_until))[0]);
  let typeOpts = $derived(cat.doc_type.map((t) => ({ value: t.id, label: t.name, hint: t.required ? 'Obligatorio para ejecutar' : '' })));
  const statusOpts = Object.entries(DOC_STATUS).map(([k, v]) => ({ value: k, label: v.label, color: v.color, bg: v.bg }));
  let authDays = $derived(auth ? Math.round((new Date(auth.valid_until + 'T00:00:00') - new Date(new Date().toDateString())) / 86400000) : null);
  let authTotal = $derived(auth && auth.doc_date ? Math.max(1, Math.round((new Date(auth.valid_until) - new Date(auth.doc_date)) / 86400000)) : null);

  function guessKind(name) {
    // Si el nombre del archivo contiene el nombre de un tipo, se propone ese tipo.
    const n = name.toLowerCase();
    const hit = cat.doc_type.find((t) => t.name.length > 2 && n.includes(t.name.toLowerCase()));
    return (hit || cat.doc_type.find((t) => t.grp === 'anexo') || cat.doc_type[0] || { id: 'anexo' }).id;
  }
  function openNew(file = null) {
    err = ''; progress = 0;
    const kind = file ? guessKind(file.name) : 'otro';
    f = { title: file ? file.name.replace(/\.[^.]+$/, '') : '', kind, status: file ? (docType(kind).grp === 'legal' ? 'firmado' : 'adjunto') : 'borrador', doc_date: '', valid_until: '' };
    modal = { mode: 'new', file };
  }
  function openEdit(d) {
    err = '';
    f = { title: d.title, kind: d.kind, status: d.status, doc_date: d.doc_date || '', valid_until: d.valid_until || '' };
    modal = { mode: 'edit', doc: d };
  }
  function onDrop(e) {
    e.preventDefault(); drag = false;
    const file = e.dataTransfer?.files?.[0];
    if (file) openNew(file);
  }
  async function submit(e) {
    e.preventDefault();
    busy = true; err = '';
    const extra = { doc_date: f.doc_date || null, valid_until: f.valid_until || null };
    try {
      if (modal.mode === 'edit') {
        await api('PATCH', `/projects/${p.id}/documents/${modal.doc.id}`, { ...f, ...extra });
      } else if (modal.file) {
        const d = await upload(`/projects/${p.id}/documents/upload`, modal.file, { kind: f.kind, title: f.title, status: f.status }, (x) => (progress = x));
        if (extra.doc_date || extra.valid_until) await api('PATCH', `/projects/${p.id}/documents/${d.id}`, extra);
      } else {
        await post(`/projects/${p.id}/documents`, { ...f, ...extra });
      }
      modal = null; load(); onchange();
      toast('Documento guardado.');
    } catch (ex) { err = ex.message; } finally { busy = false; }
  }
  async function setStatus(d, status) {
    await api('PATCH', `/projects/${p.id}/documents/${d.id}`, { status });
    load(); onchange();
  }
  async function del() {
    await api('DELETE', `/projects/${p.id}/documents/${confirmDel.id}`);
    confirmDel = null; load(); onchange();
    toast('Documento eliminado.');
  }
</script>

<div class="layout">
  <section class="card main" class:drag ondragover={(e) => { e.preventDefault(); drag = true; }} ondragleave={() => (drag = false)} ondrop={onDrop} role="region" aria-label="Documentos">
    <div class="sec-title">
      <h2>Documentos del proyecto <small>· {docs.length}</small></h2>
      <div class="acts">
        <button class="btn ghost sm" onclick={() => openNew(null)}><Icon name="file" size={15} />Registrar sin archivo</button>
        <button class="btn sm" onclick={() => picker.click()}><Icon name="upload" size={15} />Subir documento</button>
        <input bind:this={picker} type="file" hidden onchange={(e) => { const file = e.target.files[0]; e.target.value = ''; if (file) openNew(file); }} />
      </div>
    </div>
    <div class="chips">
      {#each Object.keys(counts) as g}<button class="chip" class:on={filter === g} onclick={() => (filter = g)}>{g} <span class="n">{counts[g]}</span></button>{/each}
    </div>
    {#if shown.length}
      <div class="head"><span>Documento</span><span>Tipo</span><span>Estado</span><span>Fecha</span><span></span></div>
      {#each shown as d (d.id)}
        <div class="r">
          <span class="doc">
            <span class="ext mono">{d.file_name ? ext(d.file_name) : '—'}</span>
            <span class="tt"><b>{d.title}</b><small class="mono" title={d.file_sha256 ? 'sha256 ' + d.file_sha256 : ''}>{d.file_name ? `${size(d.file_size)} · sha256 ${d.file_sha256.slice(0, 10)}…` : 'sin archivo'}</small></span>
          </span>
          <span class="muted">{docType(d.kind).name}</span>
          <span><Select variant="pill" value={d.status} options={statusOpts} label="Estado" onchange={(v) => setStatus(d, v)} /></span>
          <span class="mono dt">{fdate(d.doc_date)}</span>
          <span class="ra">
            {#if d.file_id}<button class="icon-btn" onclick={() => download(`/projects/${p.id}/documents/${d.id}/file`, d.file_name)} aria-label="Descargar"><Icon name="download" size={15} /></button>{/if}
            <button class="icon-btn" onclick={() => openEdit(d)} aria-label="Editar"><Icon name="edit" size={15} /></button>
            <button class="icon-btn danger" onclick={() => (confirmDel = d)} aria-label="Eliminar"><Icon name="trash" size={15} /></button>
          </span>
        </div>
      {/each}
    {:else}
      <p class="none">{docs.length ? 'No hay documentos en este grupo.' : 'Todavía no hay documentos en este proyecto.'}</p>
    {/if}
    <button class="drop" onclick={() => picker.click()}>
      <Icon name="upload" size={18} stroke={drag ? '#ff5a64' : '#6f6f78'} />
      <span>Arrastra aquí cualquier documento o anexo · se guarda cifrado</span>
    </button>
  </section>

  <aside class="side">
    <section class="card box">
      <div class="sec-title"><h2>Requisitos para ejecutar</h2></div>
      <ul class="reqs">{#each reqs as r}<li class:ok={r.ok}><span class="ck">{r.ok ? '✓' : ''}</span>{r.l}</li>{/each}</ul>
      {#if !reqs.length}<p class="muted sm">No hay documentos obligatorios. Puedes marcarlos en <a href="#/catalogos/documentos">Catálogos</a>.</p>
      {:else}<p class="muted sm">Sin estos documentos firmados, Reves no permite pasar a Ejecución. Se definen en <a href="#/catalogos/documentos">Catálogos</a>.</p>{/if}
    </section>
    <section class="card box">
      <div class="sec-title"><h2>{auth ? `Vigencia: ${docType(auth.kind).name}` : 'Vigencia'}</h2></div>
      {#if auth}
        <div class="vig"><b class="mono" class:bad={authDays < 0} class:soon={authDays >= 0 && authDays <= 3}>{Math.abs(authDays)}</b><span>{authDays < 0 ? 'días vencida' : authDays === 1 ? 'día restante' : 'días restantes'}</span></div>
        {#if authTotal}<div class="bar"><span style="width:{Math.max(0, Math.min(100, (authDays / authTotal) * 100))}%"></span></div>{/if}
        <div class="vd mono"><span>{fdate(auth.doc_date)}</span><span>{fdate(auth.valid_until)}</span></div>
      {:else}
        <p class="muted sm">{expTypes.length ? `Cuando ${expTypes.map((t) => t.name).join(' o ')} esté firmado y tenga fecha de vencimiento, aquí verás los días que quedan.` : 'Ningún tipo de documento tiene vencimiento. Puedes activarlo en Catálogos.'}</p>
      {/if}
    </section>
    <Upcoming items={p.upcoming} showProject={false} empty="Sin fechas próximas." />
  </aside>
</div>

{#if modal}
  <Modal cmd={modal.mode === 'edit' ? 'reves edit --documento' : 'reves add --documento'} title={modal.mode === 'edit' ? 'Editar documento' : modal.file ? 'Subir documento' : 'Registrar documento'} onclose={() => !busy && (modal = null)}>
    <form class="f" onsubmit={submit}>
      {#if modal.file}<div class="fileinfo"><span class="ext mono">{ext(modal.file.name)}</span><span><b>{modal.file.name}</b><small>{size(modal.file.size)} · se cifra al guardarse</small></span></div>{/if}
      <div class="field"><label for="dtit">Título</label><input id="dtit" class="input" bind:value={f.title} required /></div>
      <div class="grid2">
        <div class="field"><label for="dk">Tipo</label><Select id="dk" bind:value={f.kind} options={typeOpts}>
          {#snippet footer(close)}<a class="manage" href="#/catalogos/documentos" onclick={() => { close(); modal = null; }}><Icon name="gear" size={13} />Administrar tipos de documento</a>{/snippet}
        </Select></div>
        <div class="field"><label for="ds">Estado</label><Select id="ds" bind:value={f.status} options={statusOpts} /></div>
        <div class="field"><label for="dd">Fecha del documento</label><DatePicker id="dd" bind:value={f.doc_date} onchange={(v) => { if (f.valid_until && f.valid_until < v) f.valid_until = ""; }} /></div>
        {#if docType(f.kind).expires}<div class="field"><label for="dv">Vence el</label><DatePicker id="dv" bind:value={f.valid_until} min={f.doc_date} /></div>{/if}
      </div>
      {#if busy && modal.file}<div class="prog"><span style="width:{progress * 100}%"></span></div>{/if}
      {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>{/if}
      <div class="btns"><button type="button" class="btn ghost sm" disabled={busy} onclick={() => (modal = null)}>Cancelar</button>
        <button class="btn sm" disabled={busy || !f.title.trim()}>{busy ? (modal.file ? `Cifrando… ${Math.round(progress * 100)} %` : 'Guardando…') : 'Guardar'}</button></div>
    </form>
  </Modal>
{/if}
{#if confirmDel}
  <Modal cmd="reves rm --documento" title="Eliminar documento" onclose={() => (confirmDel = null)} width={440}>
    <p class="muted">Se eliminará «{confirmDel.title}»{confirmDel.file_id ? ' y su archivo cifrado' : ''}. No se puede deshacer.</p>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = null)}>Cancelar</button><button class="btn sm" onclick={del}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}

<style>
  .layout { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 20px; align-items: start; }
  .side { display: flex; flex-direction: column; gap: 20px; }
  .main { padding: 20px 22px; display: flex; flex-direction: column; gap: 14px; transition: border-color .15s; }
  .main.drag { border-color: var(--red); }
  .acts { display: flex; gap: 10px; flex-wrap: wrap; }
  .head, .r { display: grid; grid-template-columns: minmax(0, 1fr) 120px 120px 92px 108px; gap: 12px; align-items: center; }
  .head { padding: 4px 4px 0; font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .r { padding: 10px 4px; border-top: 1px dashed var(--line); font-size: 13.5px; }
  .doc { display: flex; align-items: center; gap: 12px; min-width: 0; }
  .ext { flex: none; width: 40px; height: 40px; border-radius: 8px; display: grid; place-items: center; font-size: 10.5px; font-weight: 700; color: #ff5a64;
    background: rgba(224, 52, 63, .1); border: 1px solid rgba(224, 52, 63, .2); }
  .tt { min-width: 0; display: flex; flex-direction: column; }
  .tt b { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tt small { font-size: 11px; color: var(--tx-4); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .manage { display: flex; align-items: center; gap: 8px; padding: 8px 10px; border-radius: 8px; font-size: 12.5px; color: var(--tx-3); }
  .manage:hover { background: var(--line); color: var(--hi); }
  .dt { font-size: 12.5px; color: var(--tx-3); }
  .ra { display: flex; justify-content: flex-end; gap: 2px; }
  .none { margin: 4px 0; color: var(--tx-4); font-size: 13px; }
  .drop { display: flex; align-items: center; justify-content: center; gap: 10px; height: 64px; border-radius: 12px; border: 1px dashed var(--line-2); background: var(--sunk);
    color: var(--tx-4); font-size: 13px; cursor: pointer; transition: all .15s; }
  .drop:hover, .drag .drop { border-color: #5a2a30; color: var(--tx-1); background: #15111a; }
  .box { padding: 20px 22px; display: flex; flex-direction: column; gap: 12px; }
  .reqs { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 10px; font-size: 13.5px; color: var(--tx-3); }
  .reqs li { display: flex; align-items: center; gap: 10px; }
  .reqs .ck { width: 20px; height: 20px; border-radius: 6px; display: grid; place-items: center; font-size: 12px; border: 1px solid var(--line-2); background: var(--sunk); color: transparent; }
  .reqs li.ok { color: var(--tx); }
  .reqs li.ok .ck { background: rgba(63, 191, 134, .15); border-color: rgba(63, 191, 134, .4); color: #3fbf86; }
  .sm { font-size: 12.5px; margin: 0; }
  .vig { display: flex; align-items: baseline; gap: 10px; }
  .vig b { font-size: 40px; font-weight: 600; line-height: 1; }
  .vig b.soon { color: #e8a33d; } .vig b.bad { color: #ff6b74; }
  .vig span { color: var(--tx-3); font-size: 13px; }
  .bar { height: 6px; border-radius: 3px; background: var(--on); overflow: hidden; }
  .bar span { display: block; height: 100%; border-radius: 3px; background: linear-gradient(90deg, #e0343f, #ff6b74); }
  .vd { display: flex; justify-content: space-between; font-size: 11.5px; color: var(--tx-4); }
  .f { display: flex; flex-direction: column; gap: 14px; }
  .fileinfo { display: flex; align-items: center; gap: 12px; padding: 12px; border-radius: 12px; background: var(--sunk); border: 1px solid var(--line); }
  .fileinfo span:last-child { display: flex; flex-direction: column; min-width: 0; }
  .fileinfo b { font-size: 13.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .fileinfo small { font-size: 12px; color: var(--tx-4); }
  .prog { height: 6px; border-radius: 3px; background: var(--on); overflow: hidden; }
  .prog span { display: block; height: 100%; background: var(--red); transition: width .1s; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  @media (max-width: 1200px) { .layout { grid-template-columns: 1fr; } }
  @media (max-width: 860px) { .head { display: none; } .head, .r { grid-template-columns: 1fr auto; } .r > span:nth-child(2), .r > span:nth-child(4) { display: none; } }
</style>
