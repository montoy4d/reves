<script>
  import PageHead from '../lib/PageHead.svelte';
  import Empty from '../lib/Empty.svelte';
  import Icon from '../lib/Icon.svelte';
  import Upcoming from '../lib/Upcoming.svelte';
  import ProjectForm from './project/ProjectForm.svelte';
  import { KINDS, STAGES, tagStyle } from '../lib/labels.js';
  import { fdate } from '../lib/fmt.js';
  import { get } from '../lib/api.js';

  let data = $state(null);
  let filter = $state('todos');
  let q = $state('');
  let showArchived = $state(false);
  let creating = $state(false);

  function load() { get('/projects').then((d) => (data = d)).catch(() => {}); }
  $effect(load);

  let all = $derived(data?.items || []);
  let active = $derived(all.filter((p) => showArchived || !p.archived));
  let shown = $derived(active.filter((p) => (filter === 'todos' || p.kind === filter) &&
    (!q || [p.name, p.code, p.company, p.contact_name, ...p.targets].join(' ').toLowerCase().includes(q.toLowerCase()))));
  let counts = $derived(Object.fromEntries(['todos', ...Object.keys(KINDS)].map((k) => [k, active.filter((p) => k === 'todos' || p.kind === k).length])));

  function note(p) {
    if (p.archived) return { text: 'Archivado', warn: false };
    if (p.kind === 'cliente' && p.stages.indexOf(p.stage) < p.stages.indexOf('ejecucion') && p.blockers.length)
      return { text: `Pendiente: ${p.blockers[0]}${p.blockers.length > 1 ? ` y ${p.blockers.length - 1} más` : ''}`, warn: true };
    if (p.stage === 'cierre') return { text: 'Cerrado', warn: false };
    if (p.report_date && p.stages.indexOf(p.stage) <= p.stages.indexOf('informe')) return { text: `Informe previsto ${fdate(p.report_date, { year: false })}`, warn: false };
    if (p.end_date) return { text: `Termina ${fdate(p.end_date, { year: false })}`, warn: false };
    return { text: `Creado ${fdate(p.created_at, { year: false })}`, warn: false };
  }
  function saved(p) { creating = false; location.hash = `#/proyectos/${p.id}/resumen`; }
</script>

<PageHead cmd="ls ~/proyectos" title="Proyectos">
  {#if all.length}
    <label class="search"><Icon name="search" size={15} /><input bind:value={q} placeholder="Buscar proyecto, cliente o activo" /></label>
  {/if}
  <button class="btn sm" onclick={() => (creating = true)}><Icon name="plus" size={15} width={2.4} />Nuevo proyecto</button>
</PageHead>

{#if data && !all.length}
  <section class="card empty">
    <div class="ico"><Icon name="folder" size={22} stroke="#e0343f" /></div>
    <h2>Crea tu primer proyecto</h2>
    <p>Cada proyecto es un expediente: alcance, documentos y su avance por etapas, todo cifrado en este equipo.</p>
    <button class="btn sm" onclick={() => (creating = true)}><Icon name="plus" size={15} width={2.4} />Nuevo proyecto</button>
  </section>
{:else if data}
  <div class="bar">
    <div class="chips">
      <button class="chip" class:on={filter === 'todos'} onclick={() => (filter = 'todos')}>Todos <span class="n">{counts.todos}</span></button>
      {#each Object.entries(KINDS) as [k, v]}
        <button class="chip" class:on={filter === k} onclick={() => (filter = k)}>{v.label} <span class="n">{counts[k]}</span></button>
      {/each}
    </div>
    {#if all.some((p) => p.archived)}
      <label class="arch"><input class="check" type="checkbox" bind:checked={showArchived} />Mostrar archivados</label>
    {/if}
  </div>
  <div class="layout">
    <div class="grid">
      {#each shown as p (p.id)}
        {@const n = note(p)}
        {@const idx = p.stages.indexOf(p.stage)}
        <a class="card pc" class:arch={p.archived} href="#/proyectos/{p.id}/resumen">
          <div class="top">
            <div class="nm"><b>{p.name}</b><span class="mono">{p.targets.length ? p.targets.join(' · ') : p.code}</span></div>
            <span class="tag" style={tagStyle(KINDS[p.kind].color)}>{KINDS[p.kind].label}</span>
          </div>
          <div class="segs">
            {#each p.stages as s, i}<span class:done={i < idx} class:now={i === idx}></span>{/each}
          </div>
          <div class="ft">
            <span>Etapa: <b>{STAGES[p.stage]}</b></span>
            <span class="note" class:warn={n.warn}>{n.text}</span>
          </div>
        </a>
      {:else}
        <p class="none">Ningún proyecto coincide con el filtro.</p>
      {/each}
    </div>
    <Upcoming items={data.upcoming} empty="Sin fechas en los próximos 60 días." />
  </div>
{/if}

{#if creating}<ProjectForm onclose={() => (creating = false)} onsaved={saved} />{/if}

<style>
  .search { display: flex; align-items: center; gap: 8px; height: 38px; padding: 0 12px; width: 280px; background: var(--card); border: 1px solid #25252b;
    border-radius: 9px; color: var(--tx-3); }
  .search:focus-within { border-color: var(--red); }
  .search input { flex: 1; min-width: 0; background: none; border: 0; outline: none; font-size: 13.5px; color: var(--tx); }
  .bar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-top: -6px; }
  .arch { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--tx-3); cursor: pointer; }
  .arch input { accent-color: var(--red); }
  .layout { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 20px; align-items: start; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 16px; }
  .pc { display: flex; flex-direction: column; gap: 16px; padding: 20px; color: var(--tx); transition: border-color .15s, transform .15s; }
  .pc:hover { border-color: #3a3a42; color: var(--tx); }
  .pc.arch { opacity: .6; }
  .top { display: flex; justify-content: space-between; gap: 12px; align-items: flex-start; }
  .nm { min-width: 0; display: flex; flex-direction: column; gap: 4px; }
  .nm b { font-size: 16px; font-weight: 700; }
  .nm span { font-size: 12px; color: var(--tx-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .segs { display: flex; gap: 5px; }
  .segs span { flex: 1; height: 5px; border-radius: 3px; background: #26262c; }
  .segs .done { background: var(--red); }
  .segs .now { background: #ff6b74; box-shadow: 0 0 8px rgba(224, 52, 63, .6); }
  .ft { display: flex; justify-content: space-between; gap: 12px; font-size: 12.5px; color: var(--tx-3); }
  .ft b { color: var(--tx); font-weight: 600; }
  .note { text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .note.warn { color: #ff6b74; font-weight: 600; }
  .none { color: var(--tx-4); margin: 8px 0; }
  .empty { min-height: 380px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; text-align: center; padding: 48px 24px; position: relative; overflow: hidden; }
  .empty::before { content: ''; position: absolute; inset: 0; pointer-events: none; background: radial-gradient(ellipse 50% 60% at 50% 0%, rgba(224, 52, 63, .07), transparent 70%); }
  .empty .ico { width: 52px; height: 52px; display: grid; place-items: center; border-radius: 14px; background: #1a1215; border: 1px solid #3a2a2d; }
  .empty h2 { margin: 0; font-size: 18px; }
  .empty p { margin: 0 0 6px; max-width: 440px; color: var(--tx-3); }
  @media (max-width: 1100px) { .layout { grid-template-columns: 1fr; } }
</style>
