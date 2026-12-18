<script>
  import PageHead from '../lib/PageHead.svelte';
  import Empty from '../lib/Empty.svelte';
  import Icon from '../lib/Icon.svelte';
  import Upcoming from '../lib/Upcoming.svelte';
  import ProjectForm from './project/ProjectForm.svelte';
  import { PRACTICE, kindOf, stageLabel, tagStyle, money } from '../lib/labels.js';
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
    if (p.practice_type === 'laboratorio') return { text: `user ${p.flag_user ? '✓' : '·'}  root ${p.flag_root ? '✓' : '·'}`, warn: false, mono: true };
    if (p.practice_type === 'ctf' && p.ranking) return { text: `Posición ${p.ranking}`, warn: false };
    if (p.end_date) return { text: `Termina ${fdate(p.end_date, { year: false })}`, warn: false };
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
            <span class="tag" style={tagStyle(k.color)}>{p.kind === 'bugbounty' ? 'Bug bounty' : k.label}</span>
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
  .sep { width: 1px; height: 22px; background: #2c2c33; margin: 0 4px; align-self: center; }
  .chip.sub i { width: 8px; height: 8px; border-radius: 3px; }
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
