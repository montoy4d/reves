<script>
  // Lista editable de un catálogo: renombrar, reordenar, colorear y eliminar.
  import Icon from '../../lib/Icon.svelte';
  import Select from '../../lib/Select.svelte';
  import { cat, loadCatalog, PALETTE } from '../../lib/catalog.svelte.js';
  import { post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { kind, title, placeholder, emptyText, colors = false, noun = 'uso', groups = null } = $props();
  let group = $state(groups ? Object.keys(groups)[0] : '');
  let groupOpts = $derived(groups ? Object.entries(groups).map(([k, v]) => ({ value: k, label: v })) : []);
  let items = $derived(cat[kind]);
  let name = $state('');
  let color = $state(PALETTE[0]);
  let paletteFor = $state(null);

  async function add(e) {
    e.preventDefault();
    if (!name.trim()) return;
    try { await post(`/catalog/${kind}`, { name, ...(colors ? { color } : {}), ...(groups ? { grp: group } : {}) }); name = ''; await loadCatalog(); }
    catch (ex) { toast(ex.message, 'err'); }
  }
  async function rename(it, value) {
    if (!value.trim() || value.trim() === it.name) return;
    try { await api('PATCH', `/catalog/${kind}/${it.id}`, { name: value }); await loadCatalog(); toast('Guardado.'); }
    catch (ex) { toast(ex.message, 'err'); await loadCatalog(); }
  }
  async function recolor(it, c) {
    paletteFor = null;
    try { await api('PATCH', `/catalog/${kind}/${it.id}`, { color: c }); await loadCatalog(); } catch (ex) { toast(ex.message, 'err'); }
  }
  async function move(i, d) {
    const ids = items.map((x) => x.id);
    [ids[i], ids[i + d]] = [ids[i + d], ids[i]];
    await api('PUT', `/catalog/${kind}/order`, { ids });
    await loadCatalog();
  }
  async function del(it) {
    try { await api('DELETE', `/catalog/${kind}/${it.id}`); await loadCatalog(); toast(`«${it.name}» eliminado.`); }
    catch (ex) { toast(ex.message, 'err'); }
  }
</script>

<svelte:window onpointerdown={(e) => paletteFor && !e.target.closest('.swwrap') && (paletteFor = null)} />

<section class="card box">
  <div class="sec-title"><h2>{title} <small>· {items.length}</small></h2></div>
  <ul>
    {#each items as it, i (it.id)}
      <li>
        {#if colors}
          <span class="swwrap">
            <button class="swb" style="background:{it.color}" aria-label="Cambiar color" onclick={() => (paletteFor = paletteFor === it.id ? null : it.id)}></button>
            {#if paletteFor === it.id}
              <span class="pal">{#each PALETTE as c}<button class="pc" class:on={c === it.color} style="background:{c}" aria-label="Color {c}" onclick={() => recolor(it, c)}></button>{/each}</span>
            {/if}
          </span>
        {/if}
        <input class="nm" value={it.name} aria-label="Nombre" onblur={(e) => rename(it, e.target.value)} onkeydown={(e) => e.key === 'Enter' && e.target.blur()} />
        {#if groups}<span class="grp"><Select size="sm" value={it.grp} options={groupOpts} label="Grupo" onchange={async (g) => { await api('PATCH', `/catalog/${kind}/${it.id}`, { grp: g }); await loadCatalog(); }} /></span>{/if}
        <span class="use mono" class:zero={!it.uses}>{it.uses ? `${it.uses} ${noun}${it.uses > 1 ? 's' : ''}` : 'sin uso'}</span>
        <span class="acts">
          <button class="icon-btn" disabled={i === 0} onclick={() => move(i, -1)} aria-label="Subir"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 15l6-6 6 6" /></svg></button>
          <button class="icon-btn" disabled={i === items.length - 1} onclick={() => move(i, 1)} aria-label="Bajar"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 9l6 6 6-6" /></svg></button>
          <button class="icon-btn danger" onclick={() => del(it)} aria-label="Eliminar"><Icon name="trash" size={14} /></button>
        </span>
      </li>
    {:else}
      <li class="empty">{emptyText}</li>
    {/each}
  </ul>
  <form class="add" onsubmit={add}>
    {#if colors}
      <span class="swwrap">
        <button type="button" class="swb" style="background:{color}" aria-label="Color" onclick={() => (paletteFor = paletteFor === 'new' ? null : 'new')}></button>
        {#if paletteFor === 'new'}<span class="pal">{#each PALETTE as c}<button type="button" class="pc" class:on={c === color} style="background:{c}" aria-label="Color {c}" onclick={() => { color = c; paletteFor = null; }}></button>{/each}</span>{/if}
      </span>
    {/if}
    <input class="input sm" bind:value={name} {placeholder} aria-label="Nuevo elemento" />
    {#if groups}<span class="grp"><Select size="sm" bind:value={group} options={groupOpts} label="Grupo" /></span>{/if}
    <button class="btn sm" disabled={!name.trim()}><Icon name="plus" size={14} width={2.4} />Agregar</button>
  </form>
</section>

<style>
  .box { padding: 22px 24px; display: flex; flex-direction: column; gap: 14px; height: 100%; }
  .grp { width: 150px; flex: none; }
  .use { flex: none; width: 92px; text-align: center; font-size: 11.5px; color: var(--tx-3); padding: 3px 8px; border-radius: 6px; background: #1a1a20; }
  .use.zero { color: var(--tx-4); background: none; }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; flex: 1; }
  li { display: flex; align-items: center; gap: 10px; padding: 6px 0; border-top: 1px dashed #24242a; }
  li:first-child { border-top: 0; }
  li.empty { color: var(--tx-4); font-size: 13px; padding: 10px 0; }
  .nm { flex: 1; min-width: 0; height: 34px; padding: 0 10px; border-radius: 8px; border: 1px solid transparent; background: none; font-size: 14px; color: var(--tx); }
  .nm:hover { border-color: var(--line); }
  .nm:focus { outline: none; border-color: var(--red); background: var(--bg); }
  .acts { display: flex; gap: 2px; opacity: .55; transition: opacity .15s; }
  li:hover .acts, li:focus-within .acts { opacity: 1; }
  .icon-btn:disabled { opacity: .3; cursor: default; }
  .add { display: flex; gap: 8px; align-items: center; padding-top: 12px; border-top: 1px solid var(--line); }
  .add .input { flex: 1; }
  .swwrap { position: relative; flex: none; }
  .swb { width: 22px; height: 22px; border-radius: 7px; border: 2px solid #0d0d10; box-shadow: 0 0 0 1px #3a3a42; cursor: pointer; display: block; }
  .pal { position: absolute; top: 30px; left: -6px; z-index: 20; display: grid; grid-template-columns: repeat(5, 22px); gap: 8px; padding: 10px; border-radius: 12px;
    background: #17171c; border: 1px solid #2c2c33; box-shadow: 0 20px 50px -18px rgba(0,0,0,.9); }
  .pc { width: 22px; height: 22px; border-radius: 7px; border: 2px solid #17171c; cursor: pointer; }
  .pc.on, .pc:hover { box-shadow: 0 0 0 2px #fff; }
</style>
