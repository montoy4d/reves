<script>
  import PageHead from '../lib/PageHead.svelte';
  import Icon from '../lib/Icon.svelte';
  import Empty from '../lib/Empty.svelte';
  import Upcoming from '../lib/Upcoming.svelte';
  import ProjectForm from './project/ProjectForm.svelte';
  import { PRACTICE, kindOf, stageLabel, money } from '../lib/labels.js';
  import Tag from '../lib/Tag.svelte';
  import { fdate } from '../lib/fmt.js';
  import { get } from '../lib/api.js';

  let data = $state(null);
  let filter = $state('todos');
  let subfilter = $state('todas');
  const TOP = [['todos', 'Todos'], ['cliente', 'Clientes'], ['bugbounty', 'Bug bounty'], ['practica', 'Práctica']];
  let q = $state('');
  let showArchived = $state(false);
  let creating = $state(false);

  function load() { get('/projects').then((d) => (data = d)).catch(() => {}); }
  $effect(load);

  let all = $derived(data?.items || []);
  let active = $derived(all.filter((p) => showArchived || !p.archived));
  const inTop = (p, k) => k === 'todos' || p.kind === k;
  let shown = $derived(active.filter((p) => inTop(p, filter) && (filter !== 'practica' || subfilter === 'todas' || p.practice_type === subfilter) &&
    (!q || [p.name, p.code, p.company, p.contact_name, p.platform, ...p.targets].join(' ').toLowerCase().includes(q.toLowerCase()))));
  let counts = $derived(Object.fromEntries(TOP.map(([k]) => [k, active.filter((p) => inTop(p, k)).length])));
  let subcounts = $derived(Object.fromEntries(['todas', ...Object.keys(PRACTICE)].map((k) => [k, active.filter((p) => p.kind === 'practica' && (k === 'todas' || p.practice_type === k)).length])));

  function note(p) {
    if (p.archived) return { text: 'Archivado', warn: false };
    if (p.kind === 'cliente') {
      if (p.stages.indexOf(p.stage) < p.stages.indexOf('ejecucion') && p.blockers.length)
        return { text: `Pendiente: ${p.blockers[0]}${p.blockers.length > 1 ? ` y ${p.blockers.length - 1} más` : ''}`, warn: true };
      if (p.stage === 'cierre') return { text: 'Cerrado', warn: false };
      if (p.report_date && p.stages.indexOf(p.stage) <= p.stages.indexOf('informe')) return { text: `Informe previsto ${fdate(p.report_date, { year: false })}`, warn: false };
    }
    if (p.kind === 'bugbounty') {
      const b = p.bounty;
      const earned = Object.keys(b.earned).length ? ` · ${money(b.earned)}` : '';
      return { text: b.total ? `${b.total} reporte${b.total > 1 ? 's' : ''} · ${b.valid} válido${b.valid === 1 ? '' : 's'}${earned}` : 'Sin reportes enviados', warn: false };
    }
    if (p.practice_type === 'laboratorio') return { text: p.flag_count ? `${p.flag_count} flag${p.flag_count > 1 ? 's' : ''}` : 'Sin flags todavía', warn: false };
    if (p.practice_type === 'ctf') return { text: p.ranking ? `Posición ${p.ranking}` : p.ctf.total ? `${p.ctf.solved} de ${p.ctf.total} retos · ${p.ctf.points} pts` : 'Sin retos todavía', warn: false };
    if (p.stage === 'cierre' && p.end_date) return { text: `Terminado ${fdate(p.end_date, { year: false })}`, warn: false };
    return { text: `Creado ${fdate(p.created_at, { year: false })}`, warn: false };
  }
  function sub(p) {
    if (p.targets.length) return p.targets.join(' · ');
    return [p.code, p.platform, p.kind === 'cliente' ? p.company || p.contact_name : ''].filter(Boolean).join(' · ');
  }
  function saved(p) { creating = false; location.hash = `#/proyectos/${p.id}/resumen`; }
</script>

<PageHead cmd="ls ~/proyectos" title="Proyectos">
  {#if all.length}
    <label class="search"><Icon name="search" size={15} /><input bind:value={q} placeholder="Buscar proyecto, cliente o activo" /></label>
  {/if}
  {#if all.length}<button class="btn sm" data-tour="new-project" onclick={() => (creating = true)}><Icon name="plus" size={15} width={2.4} />Nuevo proyecto</button>{/if}
</PageHead>

{#if data && !all.length}
  <Empty icon="folder" title="Crea tu primer proyecto"
    text="Cada proyecto es un expediente cifrado en este equipo: un cliente, un programa de bug bounty o tu práctica, con su alcance y su avance por etapas.">
    {#snippet action()}<button class="btn sm" data-tour="new-project" onclick={() => (creating = true)}><Icon name="plus" size={15} width={2.4} />Nuevo proyecto</button>{/snippet}
  </Empty>
{:else if data}
  <div class="bar">
    <div class="chips">
      {#each TOP as [k, label]}
        <button class="chip" class:on={filter === k} onclick={() => { filter = k; subfilter = 'todas'; }}>{label} <span class="n">{counts[k]}</span></button>
      {/each}
      {#if filter === 'practica'}
        <span class="sep"></span>
        <button class="chip sub" class:on={subfilter === 'todas'} onclick={() => (subfilter = 'todas')}>Todas <span class="n">{subcounts.todas}</span></button>
        {#each Object.entries(PRACTICE) as [k, v]}
          <button class="chip sub" class:on={subfilter === k} onclick={() => (subfilter = k)}><i style="background:{v.color}"></i>{v.label} <span class="n">{subcounts[k]}</span></button>
        {/each}
      {/if}
    </div>
    {#if all.some((p) => p.archived)}
      <label class="arch"><input class="check" type="checkbox" bind:checked={showArchived} />Mostrar archivados</label>
    {/if}
  </div>
  <div class="layout">
    <div class="grid">
      {#each shown as p (p.id)}
        {@const n = note(p)}
        {@const k = kindOf(p)}
        {@const idx = p.stages.indexOf(p.stage)}
        <a class="card pc" class:arch={p.archived} href="#/proyectos/{p.id}/resumen">
          <div class="top">
            <div class="nm"><b>{p.name}</b><span class="mono">{sub(p)}</span></div>
            <Tag icon={k.glyph} color={k.color} label={k.label} size="sm" />
          </div>
          <div class="segs">
            {#each p.stages as s, i}<span class:done={i < idx} class:now={i === idx}></span>{/each}
          </div>
          <div class="ft">
            <span>Etapa: <b>{stageLabel(p, p.stage)}</b></span>
            <span class="note" class:warn={n.warn} class:mono={n.mono}>{n.text}</span>
          </div>
        </a>
      {:else}
        <div class="nomatch"><div class="card nm2"><Icon name="search" size={18} stroke="#8b8b94" /><b>Sin resultados</b><span>Ningún proyecto coincide con este filtro o búsqueda.</span>
          <button class="btn ghost sm" onclick={() => { filter = 'todos'; subfilter = 'todas'; q = ''; }}>Ver todos</button></div></div>
      {/each}
    </div>
    <Upcoming items={data.upcoming} empty="Sin fechas en los próximos 60 días." />
  </div>
{/if}

{#if creating}<ProjectForm onclose={() => (creating = false)} onsaved={saved} />{/if}

<style>
  .search { display: flex; align-items: center; gap: 8px; height: 38px; padding: 0 12px; width: 280px; background: var(--card); border: 1px solid var(--on);
    border-radius: 9px; color: var(--tx-3); }
  .search:focus-within { border-color: var(--red); }
  .search input { flex: 1; min-width: 0; background: none; border: 0; outline: none; font-size: 13.5px; color: var(--tx); }
  .bar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-top: -6px; }
  .sep { width: 1px; height: 22px; background: var(--line-2); margin: 0 4px; align-self: center; }
  .chip.sub i { width: 8px; height: 8px; border-radius: 3px; }
  .arch { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--tx-3); cursor: pointer; }
  .arch input { accent-color: var(--red); }
  .layout { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 20px; align-items: start; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 16px; }
  .pc { display: flex; flex-direction: column; gap: 16px; padding: 20px; color: var(--tx); transition: border-color .15s, transform .15s; }
  .pc:hover { border-color: var(--line-3); color: var(--tx); }
  .pc.arch { opacity: .6; }
  .top { display: flex; justify-content: space-between; gap: 12px; align-items: flex-start; }
  .nm { min-width: 0; display: flex; flex-direction: column; gap: 4px; }
  .nm b { font-size: 16px; font-weight: 700; }
  .nm span { font-size: 12px; color: var(--tx-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .segs { display: flex; gap: 4px; }
  .segs span { flex: 1; height: 4px; border-radius: 3px; background: var(--raise); }
  .segs .done { background: var(--tx-5); }
  .segs .now { background: linear-gradient(90deg, #7a1d24, #c43a43); }
  .ft { display: flex; justify-content: space-between; gap: 12px; font-size: 12.5px; color: var(--tx-3); }
  .ft b { color: var(--tx); font-weight: 600; }
  .note { text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .note.warn { color: #ff6b74; font-weight: 600; }
  .nomatch { grid-column: 1 / -1; display: flex; justify-content: center; }
  .nm2 { max-width: 420px; width: 100%; padding: 28px; display: flex; flex-direction: column; align-items: center; gap: 8px; text-align: center; }
  .nm2 b { font-size: 15px; }
  .nm2 span { color: var(--tx-3); font-size: 13.5px; margin-bottom: 6px; }
  @media (max-width: 1100px) { .layout { grid-template-columns: 1fr; } }
</style>
