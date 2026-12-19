<script>
  // Lista de notas a la izquierda y editor a la derecha. Sirve para un proyecto o para notas generales.
  import Icon from './Icon.svelte';
  import Empty from './Empty.svelte';
  import NoteEditor from './NoteEditor.svelte';
  import { get, post, api } from './api.js';
  import { ago } from './time.js';

  let { pid = null, emptyTitle = 'Sin notas todavía', emptyText = '' } = $props();
  let items = $state(null);
  let current = $state(null);
  let q = $state('');
  const base = pid ? `/projects/${pid}/notes` : '/notes';

  async function load(selectId = null) {
    items = (await get(base)).items;
    const id = selectId || current?.id || items[0]?.id;
    if (id && items.some((n) => n.id === id)) current = await get(`/notes/${id}`);
    else current = null;
  }
  $effect(() => { load(); });

  async function create() {
    const n = await post(base, { title: 'Nueva nota', body: '' });
    await load(n.id);
  }
  async function open(n) { if (current?.id !== n.id) current = await get(`/notes/${n.id}`); }
  function saved(n) {
    const i = items.findIndex((x) => x.id === n.id);
    if (i >= 0) items[i] = { ...items[i], title: n.title, pinned: n.pinned, updated_at: n.updated_at, excerpt: n.body.slice(0, 240) };
    items = [...items].sort((a, b) => (b.pinned - a.pinned) || b.updated_at.localeCompare(a.updated_at));
  }
  async function deleted() { current = null; await load(); }
  // Colores sutiles y limitados para reconocer notas de un vistazo ("" = sin color).
  const COLORS = { '': '#5a5a63', rojo: '#c0767c', ambar: '#bea27a', verde: '#77a88d', azul: '#8794c4', violeta: '#9b8fbf' };
  let palFor = $state(null);
  async function recolor(n, c) {
    palFor = null;
    const r = await api('PATCH', `/notes/${n.id}`, { color: c });
    const i = items.findIndex((x) => x.id === n.id);
    items[i] = { ...items[i], color: r.color };
  }
  let shown = $derived((items || []).filter((n) => !q || (n.title + ' ' + n.excerpt).toLowerCase().includes(q.toLowerCase())));
  const plain = (s) => s.replace(/```[\s\S]*?(```|$)/g, ' ').replace(/\[[ x]\]/g, '').replace(/!\[[^\]]*\]\([^)]*\)/g, '[imagen]').replace(/[#*_`>|-]+/g, ' ').replace(/\s+/g, ' ').trim();
</script>

<svelte:window onpointerdown={(e) => palFor && !e.target.closest('.itw') && (palFor = null)} />

{#if items && !items.length}
  <Empty icon="note" title={emptyTitle} text={emptyText}>
    {#snippet action()}<button class="btn sm" onclick={create}><Icon name="plus" size={15} width={2.4} />Nueva nota</button>{/snippet}
  </Empty>
{:else if items}
  <div class="np">
    <aside class="card list">
      <div class="lh">
        <label class="search"><Icon name="search" size={14} /><input bind:value={q} placeholder="Buscar en notas" /></label>
        <button class="btn sm sq" onclick={create} aria-label="Nueva nota" title="Nueva nota"><Icon name="plus" size={15} width={2.4} /></button>
      </div>
      <div class="items">
        {#each shown as n (n.id)}
          <div class="itw" style="--nc:{COLORS[n.color || '']}" class:tinted={n.color}>
            <button class="it" class:on={current?.id === n.id} onclick={() => open(n)}>
              <span class="t">{#if n.pinned}<Icon name="pin2" size={12} stroke="#ff5a64" />{/if}<b>{n.title}</b></span>
              <span class="ex">{plain(n.excerpt) || 'Nota vacía'}</span>
              <span class="dt mono">{ago(n.updated_at)}</span>
            </button>
            <button class="cbtn" onclick={() => (palFor = palFor === n.id ? null : n.id)} aria-label="Color de la nota" title="Color de la nota"><i></i></button>
            {#if palFor === n.id}
              <div class="pal" role="dialog" aria-label="Color">
                {#each Object.entries(COLORS) as [k, c]}<button class:on={(n.color || '') === k} style="--c:{c}" class:none={!k} onclick={() => recolor(n, k)} aria-label={k || 'Sin color'} title={k ? k[0].toUpperCase() + k.slice(1).replace('ambar', 'ámbar') : 'Sin color'}></button>{/each}
              </div>
            {/if}
          </div>
        {:else}
          <p class="none">Sin coincidencias.</p>
        {/each}
      </div>
    </aside>
    <div class="edw">
      {#if current}{#key current.id}<NoteEditor note={current} onsaved={saved} ondeleted={deleted} />{/key}{/if}
    </div>
  </div>
{/if}

<style>
  .np { display: grid; grid-template-columns: 290px minmax(0, 1fr); gap: 20px; align-items: stretch; flex: 1; min-height: 0; }
  .list { display: flex; flex-direction: column; min-height: 640px; overflow: hidden; }
  .lh { display: flex; gap: 8px; padding: 12px; border-bottom: 1px solid var(--line); }
  .search { flex: 1; min-width: 0; display: flex; align-items: center; gap: 8px; height: 38px; padding: 0 10px; background: var(--bg); border: 1px solid var(--line-2); border-radius: 9px; color: var(--tx-4); }
  .search:focus-within { border-color: var(--red); }
  .search input { flex: 1; min-width: 0; background: none; border: 0; outline: none; font-size: 13px; color: var(--tx); }
  .sq { flex: none; width: 38px; padding: 0; justify-content: center; }
  .items { flex: 1; overflow-y: auto; padding: 6px; display: flex; flex-direction: column; gap: 2px; }
  .itw { position: relative; border-radius: 10px; }
  .itw.tinted { background: linear-gradient(100deg, color-mix(in srgb, var(--nc) 13%, transparent), transparent 75%); }
  .itw.tinted .t b { color: color-mix(in srgb, var(--nc) 35%, #fff); }
  .cbtn { position: absolute; top: 10px; right: 8px; width: 22px; height: 22px; display: grid; place-items: center; border: 0; border-radius: 6px; background: none; cursor: pointer; opacity: 0; transition: opacity .15s; }
  .itw:hover .cbtn, .itw.tinted .cbtn, .itw:has(.pal) .cbtn { opacity: 1; }
  .cbtn:hover { background: var(--on); }
  .cbtn i { width: 10px; height: 10px; border-radius: 50%; background: var(--nc); box-shadow: 0 0 0 2px var(--card); }
  .itw:not(.tinted) .cbtn i { background: none; border: 1.5px solid var(--tx-5); box-shadow: none; }
  .pal { position: absolute; top: 36px; right: 6px; z-index: 20; display: flex; gap: 8px; padding: 9px 10px; border-radius: 10px; background: var(--hover); border: 1px solid var(--line-2); box-shadow: 0 18px 40px -16px var(--shade); }
  .pal button { width: 18px; height: 18px; border-radius: 50%; border: 0; background: var(--c); cursor: pointer; box-shadow: 0 0 0 2px var(--hover); }
  .pal button.none { background: none; border: 1.5px dashed var(--tx-5); }
  .pal button.on, .pal button:hover { box-shadow: 0 0 0 2px var(--hover), 0 0 0 3.5px #fff; }
  .it { position: relative; width: 100%; padding-right: 34px !important; display: flex; flex-direction: column; gap: 3px; padding: 11px 12px; border-radius: 10px; border: 1px solid transparent; background: none; text-align: left; cursor: pointer; color: var(--tx-3); }
  .it:hover { background: var(--card-2); }
  .it.on { background: var(--raise); border-color: var(--line-2); }
  .itw.tinted .it:hover, .itw.tinted .it.on { background: rgba(255, 255, 255, .035); }
  .t { display: flex; align-items: center; gap: 6px; min-width: 0; }
  .t b { font-size: 13.5px; color: var(--tx); font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ex { font-size: 12.5px; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; }
  .dt { font-size: 10.5px; color: var(--tx-4); }
  .none { margin: 10px; font-size: 13px; color: var(--tx-4); }
  .edw { min-width: 0; display: flex; flex-direction: column; }
  @media (max-width: 1000px) { .np { grid-template-columns: 1fr; } .list { min-height: 0; max-height: 300px; } }
</style>
