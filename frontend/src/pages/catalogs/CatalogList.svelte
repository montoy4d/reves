<script>
  // Lista de un catálogo: los de fábrica quedan fijos; los tuyos se renombran, colorean y eliminan.
  import Icon from '../../lib/Icon.svelte';
  import Select from '../../lib/Select.svelte';
  import CatIcon from '../../lib/CatIcon.svelte';
  import IconPicker from '../../lib/IconPicker.svelte';
  import { cat, loadCatalog } from '../../lib/catalog.svelte.js';
  import { post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { kind, title, placeholder, noun = 'uso', groups = null, groupLabel = 'Grupo', defaults = ['cube', '#9a9aa3'], pickIcon = true } = $props();
  let groupOpts = $derived(groups ? Object.entries(groups).map(([k, v]) => ({ value: k, label: typeof v === 'string' ? v : v.label })) : []);
  let group = $state('');
  $effect(() => { if (groups && !group) group = Object.keys(groups).at(groups.general ? -1 : 0); });
  let items = $derived(cat[kind]);
  let fixed = $derived(items.filter((x) => x.builtin));
  let mine = $derived(items.filter((x) => !x.builtin));
  let name = $state('');
  let icon = $state(defaults[0]);
  let color = $state(defaults[1]);

  async function patch(it, body, msg = '') {
    try { await api('PATCH', `/catalog/${kind}/${it.id}`, body); await loadCatalog(); if (msg) toast(msg); }
    catch (ex) { toast(ex.message, 'err'); await loadCatalog(); }
  }
  async function add(e) {
    e.preventDefault();
    if (!name.trim()) return;
    try {
      await post(`/catalog/${kind}`, { name, ...(pickIcon ? { icon, color } : {}), ...(groups ? { grp: group } : {}) });
      name = ''; await loadCatalog();
    } catch (ex) { toast(ex.message, 'err'); }
  }
  async function move(list, i, d) {
    const ids = list.map((x) => x.id);
    [ids[i], ids[i + d]] = [ids[i + d], ids[i]];
    const rest = items.filter((x) => !ids.includes(x.id)).map((x) => x.id);
    await api('PUT', `/catalog/${kind}/order`, { ids: list === fixed ? [...ids, ...rest] : [...rest, ...ids] });
    await loadCatalog();
  }
  async function del(it) {
    try { await api('DELETE', `/catalog/${kind}/${it.id}`); await loadCatalog(); toast(`«${it.name}» eliminado.`); }
    catch (ex) { toast(ex.message, 'err'); }
  }
  const usesText = (n) => (n ? `${n} ${noun}${n > 1 ? 's' : ''}` : 'sin uso');
  const grpName = (g) => { const v = groups?.[g]; return typeof v === 'string' ? v : v?.label || ''; };
</script>

<section class="card box">
  <div class="sec-title"><h2>{title} <small>· {items.length}</small></h2></div>

  <p class="cap"><Icon name="lock" size={12} />De fábrica</p>
  <ul>
    {#each fixed as it, i (it.id)}
      <li>
        <CatIcon icon={it.icon} color={it.color} size={34} />
        <span class="fx">{it.name}</span>
        {#if groups}<span class="gtxt">{grpName(it.grp)}</span>{/if}
        <span class="use mono" class:zero={!it.uses}>{usesText(it.uses)}</span>
        <span class="acts">
          <button class="icon-btn" disabled={i === 0} onclick={() => move(fixed, i, -1)} aria-label="Subir"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 15l6-6 6 6" /></svg></button>
          <button class="icon-btn" disabled={i === fixed.length - 1} onclick={() => move(fixed, i, 1)} aria-label="Bajar"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 9l6 6 6-6" /></svg></button>
          <span class="icon-btn ghostb"></span>
        </span>
      </li>
    {/each}
  </ul>

  <p class="cap">Tuyos</p>
  <ul>
    {#each mine as it, i (it.id)}
      <li>
        {#if pickIcon}<IconPicker icon={it.icon} color={it.color} onpick={(ic, co) => patch(it, { icon: ic, color: co })} />
        {:else}<CatIcon icon={it.icon} color={it.color} size={34} />{/if}
        <input class="nm" value={it.name} aria-label="Nombre" onblur={(e) => e.target.value.trim() && e.target.value.trim() !== it.name && patch(it, { name: e.target.value }, 'Guardado.')} onkeydown={(e) => e.key === 'Enter' && e.target.blur()} />
        {#if groups}<span class="grp"><Select size="sm" value={it.grp} options={groupOpts} label={groupLabel} onchange={(g) => patch(it, { grp: g })} /></span>{/if}
        <span class="use mono" class:zero={!it.uses}>{usesText(it.uses)}</span>
        <span class="acts">
          <button class="icon-btn" disabled={i === 0} onclick={() => move(mine, i, -1)} aria-label="Subir"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 15l6-6 6 6" /></svg></button>
          <button class="icon-btn" disabled={i === mine.length - 1} onclick={() => move(mine, i, 1)} aria-label="Bajar"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 9l6 6 6-6" /></svg></button>
          <button class="icon-btn danger" onclick={() => del(it)} aria-label="Eliminar"><Icon name="trash" size={14} /></button>
        </span>
      </li>
    {:else}
      <li class="empty">Aún no agregas ninguno. Usa la barra de abajo.</li>
    {/each}
  </ul>

  <form class="add" onsubmit={add}>
    {#if pickIcon}<IconPicker {icon} {color} onpick={(ic, co) => { icon = ic; color = co; }} />{/if}
    <input class="input sm" bind:value={name} {placeholder} aria-label="Nuevo elemento" />
    {#if groups}<span class="grp"><Select size="sm" bind:value={group} options={groupOpts} label={groupLabel} /></span>{/if}
    <button class="btn sm" disabled={!name.trim()}><Icon name="plus" size={14} width={2.4} />Agregar</button>
  </form>
</section>

<style>
  .box { padding: 22px 24px; display: flex; flex-direction: column; gap: 8px; height: 100%; }
  .cap { display: flex; align-items: center; gap: 6px; margin: 6px 0 0; font-family: var(--mono); font-size: 10.5px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; }
  ul:last-of-type { flex: 1; }
  li { display: flex; align-items: center; gap: 12px; padding: 7px 0; border-top: 1px dashed var(--line); min-height: 50px; }
  li:first-child { border-top: 0; }
  li.empty { color: var(--tx-4); font-size: 13px; }
  .fx { flex: 1; min-width: 0; padding: 0 10px; font-size: 14px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .gtxt { width: 170px; flex: none; padding-left: 12px; font-size: 12.5px; color: var(--tx-3); }
  .grp { width: 170px; flex: none; }
  .use { flex: none; width: 92px; text-align: center; font-size: 11.5px; color: var(--tx-3); padding: 3px 8px; border-radius: 6px; background: var(--raise); }
  .use.zero { color: var(--tx-4); background: none; }
  .nm { flex: 1; min-width: 0; height: 34px; padding: 0 10px; border-radius: 8px; border: 1px solid transparent; background: none; font-size: 14px; font-weight: 500; color: var(--tx); }
  .nm:hover { border-color: var(--line); }
  .nm:focus { outline: none; border-color: var(--red); background: var(--bg); }
  .acts { display: flex; gap: 2px; opacity: .55; transition: opacity .15s; }
  li:hover .acts, li:focus-within .acts { opacity: 1; }
  .ghostb { visibility: hidden; }
  .icon-btn:disabled { opacity: .3; cursor: default; }
  .add { display: flex; gap: 10px; align-items: center; padding-top: 12px; border-top: 1px solid var(--line); }
  .add .input { flex: 1; }
</style>
