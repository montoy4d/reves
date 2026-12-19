<script>
  import Icon from '../../lib/Icon.svelte';
  import Select from '../../lib/Select.svelte';
  import Combobox from '../../lib/Combobox.svelte';
  import { profileOf } from '../../lib/labels.js';
  import Tag from '../../lib/Tag.svelte';
  import { cat, assetType } from '../../lib/catalog.svelte.js';
  import { get, post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p, onchange } = $props();
  let data = $state({ items: [], rules: [] });
  const prof = profileOf(p);
  let form = $state({ value: '', kind: p.practice_type === 'laboratorio' ? 'ip' : prof.asset, env: '', notes: '' });
  let editId = $state(null);
  let edit = $state({});
  let outVal = $state('');
  let conds = $state([]);
  let deny = $state([]);
  let dirty = $state(false);
  let emergency = $state(p.emergency || '');
  let err = $state('');

  function load() {
    get(`/projects/${p.id}/scope`).then((d) => {
      data = d;
      conds = d.rules.filter((r) => r.kind === 'condicion').map((r) => ({ label: r.label, value: r.value }));
      deny = d.rules.filter((r) => r.kind === 'prohibido').map((r) => r.value);
      dirty = false;
    }).catch(() => {});
  }
  $effect(load);

  let inScope = $derived(data.items.filter((i) => i.in_scope));
  let outScope = $derived(data.items.filter((i) => !i.in_scope));
  const isClient = p.kind === 'cliente';
  // En un laboratorio no hay contrato: solo el objetivo (IP o host de la máquina).
  const lab = p.practice_type === 'laboratorio';
  let typeOpts = $derived(cat.asset_type.map((t) => ({ value: t.id, label: t.name, color: t.color, icon: t.icon })));
  let envOpts = $derived(cat.env.map((e) => e.name));

  async function add(e) {
    e.preventDefault();
    err = '';
    try {
      await post(`/projects/${p.id}/scope`, { ...form, in_scope: true });
      form = { value: '', kind: form.kind, env: form.env, notes: '' };
      load(); onchange();
    } catch (ex) { err = ex.message; }
  }
  async function addOut(e) {
    e.preventDefault();
    if (!outVal.trim()) return;
    await post(`/projects/${p.id}/scope`, { value: outVal, kind: 'otro', in_scope: false });
    outVal = ''; load();
  }
  async function saveEdit() {
    try { await api('PUT', `/projects/${p.id}/scope/${editId}`, edit); editId = null; load(); onchange(); }
    catch (ex) { toast(ex.message, 'err'); }
  }
  async function del(id) { await api('DELETE', `/projects/${p.id}/scope/${id}`); load(); onchange(); }

  async function saveRules() {
    const rules = [...conds.map((c) => ({ kind: 'condicion', ...c })), ...deny.map((v) => ({ kind: 'prohibido', value: v }))];
    try {
      await api('PUT', `/projects/${p.id}/rules`, { rules });
      if (isClient && emergency !== (p.emergency || '')) await api('PATCH', `/projects/${p.id}`, { emergency });
      toast('Condiciones guardadas.'); load(); onchange();
    } catch (ex) { toast(ex.message, 'err'); }
  }
  const touch = () => (dirty = true);
</script>

<div class="layout" class:solo={lab}>
  <div class="main">
    <section class="card tbl">
      <div class="sec-title"><h2>{lab ? 'Objetivo' : 'Activos en alcance'} <small>· {inScope.length}</small></h2></div>
      <form class="addrow" onsubmit={add}>
        <input class="input sm mono" bind:value={form.value} placeholder={lab ? '10.10.11.42, maquina.htb…' : prof.scope} aria-label="Activo" />
        <Select size="sm" bind:value={form.kind} options={typeOpts} label="Tipo" />
        {#if !lab}<Combobox size="sm" bind:value={form.env} options={envOpts} placeholder="Entorno" label="Entorno" />{/if}
        <input class="input sm" bind:value={form.notes} placeholder="Notas" aria-label="Notas" />
        <button class="btn sm" disabled={!form.value.trim()}><Icon name="plus" size={15} width={2.4} />Agregar</button>
      </form>
      {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>{/if}
      {#if inScope.length}
        <div class="head"><span>{lab ? 'Objetivo' : 'Activo'}</span><span>Tipo</span>{#if !lab}<span>Entorno</span>{/if}<span>Notas</span><span></span></div>
        {#each inScope as a (a.id)}
          {#if editId === a.id}
            <div class="r editing">
              <input class="input sm mono" bind:value={edit.value} />
              <Select size="sm" bind:value={edit.kind} options={typeOpts} label="Tipo" />
              {#if !lab}<Combobox size="sm" bind:value={edit.env} options={envOpts} label="Entorno" />{/if}
              <input class="input sm" bind:value={edit.notes} />
              <span class="ra"><button class="icon-btn" onclick={saveEdit} aria-label="Guardar"><Icon name="check" size={15} /></button>
                <button class="icon-btn" onclick={() => (editId = null)} aria-label="Cancelar"><Icon name="back" size={15} /></button></span>
            </div>
          {:else}
            <div class="r">
              <span class="v mono">{a.value}</span>
              <span>{#if assetType(a.kind)}{@const t = assetType(a.kind)}<Tag icon={t.icon} color={t.color} label={t.name} size="sm" />{/if}</span>
              {#if !lab}<span class="muted">{a.env || '—'}</span>{/if}
              <span class="muted nt">{a.notes || '—'}</span>
              <span class="ra"><button class="icon-btn" onclick={() => { editId = a.id; edit = { value: a.value, kind: a.kind, env: a.env, notes: a.notes, in_scope: true }; }} aria-label="Editar"><Icon name="edit" size={15} /></button>
                <button class="icon-btn danger" onclick={() => del(a.id)} aria-label="Eliminar"><Icon name="trash" size={15} /></button></span>
            </div>
          {/if}
        {/each}
      {:else}
        <p class="none">{lab ? 'Agrega la IP o el host de la máquina. Se sugiere en tus notas y write-up.' : 'Agrega los dominios, URLs, IPs o rangos autorizados para la prueba.'}</p>
      {/if}
    </section>

    {#if !lab}
    <section class="card out">
      <div class="sec-title"><h2>Fuera de alcance <small>· {outScope.length}</small></h2><Icon name="ban" size={16} stroke="#8b8b94" /></div>
      <div class="pills">
        {#each outScope as o (o.id)}<span class="pill mono">{o.value}<button onclick={() => del(o.id)} aria-label="Quitar {o.value}">×</button></span>{/each}
        <form onsubmit={addOut} class="pf"><input class="input sm mono" bind:value={outVal} placeholder="pagos.tuempresa.com, red interna…" aria-label="Fuera de alcance" /></form>
      </div>
    </section>
    {/if}
  </div>

  {#if !lab}
  <aside class="side">
    <section class="card box">
      <div class="sec-title"><h2>Condiciones</h2></div>
      {#each conds as c, i}
        <div class="cond">
          <div class="cv"><input class="lbl" bind:value={c.label} oninput={touch} placeholder="Ventana horaria" aria-label="Condición" />
            <input class="input sm" bind:value={c.value} oninput={touch} placeholder="Lun a vie · 08:00–20:00" aria-label="Valor" /></div>
          <button class="icon-btn danger" onclick={() => { conds.splice(i, 1); touch(); }} aria-label="Quitar"><Icon name="trash" size={14} /></button></div>
      {/each}
      <button class="addln" onclick={() => { conds.push({ label: '', value: '' }); touch(); }}><Icon name="plus" size={14} />Agregar condición</button>
    </section>
    <section class="card box">
      <div class="sec-title"><h2>No permitido</h2></div>
      {#each deny as d, i}
        <div class="kv one"><input class="input sm" bind:value={deny[i]} oninput={touch} placeholder="Denegación de servicio" aria-label="No permitido" />
          <button class="icon-btn danger" onclick={() => { deny.splice(i, 1); touch(); }} aria-label="Quitar"><Icon name="trash" size={14} /></button></div>
      {/each}
      <button class="addln" onclick={() => { deny.push(''); touch(); }}><Icon name="plus" size={14} />Agregar restricción</button>
    </section>
    {#if isClient}
      <section class="card box">
        <div class="sec-title"><h2>Contacto de emergencia</h2><Icon name="phone" size={16} stroke="#8b8b94" /></div>
        <input class="input sm" bind:value={emergency} oninput={touch} placeholder="Nombre y teléfono del responsable" aria-label="Contacto de emergencia" />
      </section>
    {/if}
    <button class="btn sm save" disabled={!dirty} onclick={saveRules}>Guardar condiciones</button>
  </aside>
  {/if}
</div>

<style>
  .layout { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 20px; align-items: start; }
  .layout.solo { grid-template-columns: minmax(0, 1fr); }
  .solo .addrow, .solo .head, .solo .r { grid-template-columns: minmax(0, 2fr) 150px minmax(0, 1.6fr) 84px; }
  .main, .side { display: flex; flex-direction: column; gap: 20px; min-width: 0; }
  .tbl, .out, .box { padding: 20px 22px; display: flex; flex-direction: column; gap: 14px; }
  .addrow, .head, .r { display: grid; grid-template-columns: minmax(0, 2fr) 130px minmax(0, 1fr) minmax(0, 1.6fr) 84px; gap: 10px; align-items: center; }
  .addrow { padding: 12px; border-radius: 12px; background: var(--sunk); border: 1px dashed var(--line-2); }
  .addrow .btn { width: 100%; padding: 0 8px; }
  .head { padding: 0 4px; font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .r { padding: 10px 4px; border-top: 1px dashed var(--line); font-size: 13.5px; }
  .r .v { font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .nt { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ra { display: flex; justify-content: flex-end; gap: 4px; }
  .none { margin: 0; color: var(--tx-4); font-size: 13px; }
  .pills { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .pill { display: inline-flex; align-items: center; gap: 8px; height: 32px; padding: 0 6px 0 12px; border-radius: 8px; background: var(--tint); border: 1px solid var(--tint-line); font-size: 12.5px; color: #ffb3b8; }
  .pill button { width: 22px; height: 22px; border-radius: 6px; border: 0; background: none; color: #ff8a91; cursor: pointer; font-size: 16px; line-height: 1; }
  .pill button:hover { background: #2a1a1d; color: var(--hi); }
  .pf { flex: 1; min-width: 220px; }
  .cond { display: grid; grid-template-columns: 1fr 32px; gap: 8px; align-items: end; }
  .cv { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
  .lbl { background: none; border: 0; padding: 0 2px; font-family: var(--mono); font-size: 11px; letter-spacing: .5px; text-transform: uppercase; color: var(--tx-3); outline: none; }
  .lbl:focus { color: var(--hi); }
  .lbl::placeholder { color: var(--tx-5); }
  .cond .icon-btn { margin-bottom: 3px; }
  .kv { display: grid; grid-template-columns: 1fr 32px; gap: 8px; align-items: center; }
  .kv.one { grid-template-columns: 1fr 32px; }
  .addln { display: inline-flex; align-items: center; gap: 8px; align-self: flex-start; padding: 6px 2px; background: none; border: 0; color: var(--tx-3); font-size: 13px; cursor: pointer; }
  .addln:hover { color: var(--hi); }
  .save { width: 100%; }
  @media (max-width: 1200px) { .layout { grid-template-columns: 1fr; } }
  @media (max-width: 860px) { .addrow, .head, .r { grid-template-columns: 1fr 1fr; } .head { display: none; } }
</style>
