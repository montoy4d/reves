<script>
  // Flags de un laboratorio: las que vayas encontrando, con una descripción opcional.
  import Icon from '../../lib/Icon.svelte';
  import { get, post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p } = $props();
  let items = $state([]);
  let f = $state({ name: '', value: '', description: '' });
  let edit = $state(null);
  let shown = $state({});
  const base = `/projects/${p.id}/flags`;
  async function load() { items = (await get(base)).items; }
  $effect(() => { load(); });

  async function add(e) {
    e.preventDefault();
    try { await post(base, f); f = { name: '', value: '', description: '' }; await load(); } catch (ex) { toast(ex.message, 'err'); }
  }
  async function save(e) {
    e.preventDefault();
    try { await api('PATCH', `${base}/${edit.id}`, { name: edit.name, value: edit.value, description: edit.description }); edit = null; await load(); }
    catch (ex) { toast(ex.message, 'err'); }
  }
  async function del(x) { await api('DELETE', `${base}/${x.id}`); await load(); }
  async function copy(v) { try { await navigator.clipboard.writeText(v); toast('Flag copiada.'); } catch {} }
  const mask = (v) => (v.length > 6 ? v.slice(0, 4) + '•'.repeat(Math.min(14, v.length - 4)) : '•'.repeat(v.length));
</script>

<section class="card box">
  <div class="sec-title"><h2>Flags <small class="mono">· {items.length}</small></h2><Icon name="flag" size={16} stroke="#8b8b94" /></div>
  {#if items.length}
    <div class="list">
      {#each items as x (x.id)}
        {#if edit?.id === x.id}
          <form class="row form" onsubmit={save}>
            <input class="input sm mono" bind:value={edit.name} aria-label="Nombre" />
            <input class="input sm mono" bind:value={edit.value} placeholder="La flag" aria-label="Flag" />
            <input class="input sm" bind:value={edit.description} placeholder="Descripción" aria-label="Descripción" />
            <div class="ra"><button type="button" class="btn ghost sm" onclick={() => (edit = null)}>Cancelar</button><button class="btn sm">Guardar</button></div>
          </form>
        {:else}
          <div class="row">
            <span class="nm mono"><Icon name="flag" size={14} stroke="#77a88d" />{x.name}</span>
            <span class="val mono">{#if x.value}<button class="reveal" onclick={() => (shown[x.id] = !shown[x.id])}>{shown[x.id] ? x.value : mask(x.value)}</button>{:else}<span class="muted">sin valor</span>{/if}</span>
            <span class="ds">{x.description || ''}</span>
            <span class="ra">
              {#if x.value}<button class="icon-btn" onclick={() => copy(x.value)} aria-label="Copiar"><Icon name="copy" size={14} /></button>{/if}
              <button class="icon-btn" onclick={() => (edit = { ...x })} aria-label="Editar"><Icon name="edit" size={14} /></button>
              <button class="icon-btn danger" onclick={() => del(x)} aria-label="Eliminar"><Icon name="trash" size={14} /></button>
            </span>
          </div>
        {/if}
      {/each}
    </div>
  {/if}
  <form class="row form add" onsubmit={add}>
    <input class="input sm mono" bind:value={f.name} placeholder="user, root, flag 1…" aria-label="Nombre de la flag" />
    <input class="input sm mono" bind:value={f.value} placeholder="HTB{'{'}…{'}'} (opcional)" aria-label="Flag" />
    <input class="input sm" bind:value={f.description} placeholder="Cómo la obtuviste (opcional)" aria-label="Descripción" />
    <div class="ra"><button class="btn sm" disabled={!f.name.trim()}><Icon name="plus" size={14} width={2.4} />Agregar flag</button></div>
  </form>
</section>

<style>
  .box { padding: 20px 22px; display: flex; flex-direction: column; gap: 12px; }
  h2 small { color: var(--tx-4); font-weight: 400; font-size: 13px; }
  .list { display: flex; flex-direction: column; }
  .row { display: grid; grid-template-columns: 180px minmax(0, 1.2fr) minmax(0, 1.6fr) 150px; gap: 12px; align-items: center; }
  .list .row { padding: 10px 0; border-bottom: 1px dashed var(--line); font-size: 13.5px; }
  .list .row.form { padding: 8px 0; }
  .nm { display: flex; align-items: center; gap: 8px; font-weight: 600; }
  .val { min-width: 0; }
  .reveal { max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; background: var(--sunk); border: 1px solid var(--line); border-radius: 7px; padding: 4px 9px; font: inherit; font-size: 12.5px; color: var(--tx-1); cursor: pointer; }
  .reveal:hover { border-color: var(--line-3); color: var(--hi); }
  .ds { color: var(--tx-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ra { display: flex; justify-content: flex-end; gap: 4px; }
  .add { padding-top: 4px; }
  .muted { color: var(--tx-4); font-size: 12.5px; }
  @media (max-width: 1000px) { .row { grid-template-columns: 1fr 1fr; } }
</style>
