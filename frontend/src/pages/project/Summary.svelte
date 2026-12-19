<script>
  import Icon from '../../lib/Icon.svelte';
  import Upcoming from '../../lib/Upcoming.svelte';
  import CatIcon from '../../lib/CatIcon.svelte';
  import Flags from './Flags.svelte';
  import { cat } from '../../lib/catalog.svelte.js';
  import { stageLabel, money, PROFILES } from '../../lib/labels.js';
  import { fdate } from '../../lib/fmt.js';
  import { post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p, onchange } = $props();
  let err = $state('');
  let busy = $state(false);
  let idx = $derived(p.stages.indexOf(p.stage));
  let next = $derived(p.stages[idx + 1]);
  let prev = $derived(p.stages[idx - 1]);
  let isClient = $derived(p.kind === 'cliente');
  // Cuánto lleva en la etapa actual, en palabras.
  let since = $derived.by(() => {
    const ts = p.stage_dates[p.stage];
    if (!ts) return '';
    const d = Math.floor((Date.now() - new Date(ts)) / 86400000);
    const when = d <= 0 ? 'desde hoy' : d === 1 ? 'desde ayer' : `hace ${d} días`;
    return `En esta etapa ${when} · ${fdate(ts)}`;
  });
  let needsDocs = $derived(isClient && next && p.stages.indexOf(next) >= p.stages.indexOf('ejecucion') && idx < p.stages.indexOf('ejecucion'));

  async function go(stage) {
    busy = true; err = '';
    try {
      const np = await post(`/projects/${p.id}/stage`, { stage });
      onchange(np);
      toast(`Etapa: ${stageLabel(p, stage)}.`);
    } catch (e) { err = e.message; } finally { busy = false; }
  }

  let retestLimit = $derived.by(() => {
    if (!p.retest_enabled || !p.report_date) return null;
    const d = new Date(p.report_date + 'T00:00:00');
    d.setDate(d.getDate() + p.retest_days);
    return d.toISOString().slice(0, 10);
  });
  let person = $derived(p.client_type === 'persona');
  let info = $derived(!isClient ? [] : person ? [
    ['Nombre', p.contact_name], ['Ubicación', p.location],
    ['Correo', p.contact_email], ['Teléfono', p.contact_phone], ['Emergencia', p.emergency],
  ] : [
    ['Empresa', p.company], ['Contacto', [p.contact_name, p.contact_role].filter(Boolean).join(' · ')],
    ['Correo', p.contact_email], ['Teléfono', p.contact_phone], ['Emergencia', p.emergency],
  ]);
  let svc = $derived(isClient ? cat.service.find((s) => s.name === p.service) : null);
  let svcFields = $derived((PROFILES[p.profile]?.fields || []).map(([k, label]) => [label, p.extra?.[k]]));
  function days(a, b) {
    if (!a) return null;
    const ms = new Date((b || new Date().toISOString().slice(0, 10)) + 'T00:00:00') - new Date(a + 'T00:00:00');
    return Math.max(0, Math.round(ms / 86400000));
  }
  let card = $derived(p.kind === 'bugbounty' ? 'programa' : p.practice_type === 'laboratorio' ? 'maquina' : p.practice_type === 'ctf' ? 'evento' : isClient ? 'cliente' : null);
  let program = $derived(p.kind === 'bugbounty' ? [
    ['Plataforma', p.platform], ['Tipo', p.program_type === 'vdp' ? 'VDP · sin recompensa' : 'BBP · con recompensa'],
    ['Visibilidad', p.program_private ? 'Privado' : 'Público'], ['Inicio', fdate(p.start_date)],
    ['Fecha objetivo', p.end_date ? fdate(p.end_date) : 'Sin límite'],
  ] : []);
  let machine = $derived([['Plataforma', p.platform], ['Dificultad', p.difficulty], ['Sistema', p.os_name]]);
  let event = $derived([['Plataforma o evento', p.platform], ['Equipo', p.team], ['Posición final', p.ranking]]);
  let open_ = $derived(p.kind === 'practica' && p.practice_type !== 'ctf');
  let dates = $derived(isClient ? [
    ['Inicio de las pruebas', fdate(p.start_date)], ['Fin de las pruebas', fdate(p.end_date)],
    ['Entrega del informe', fdate(p.report_date)],
    ...(p.retest_enabled ? [[`Límite del re-test (${p.retest_days} días)`, fdate(retestLimit)]] : []),
  ] : p.practice_type === 'ctf' ? [
    ['Inicio del evento', fdate(p.start_date)], ['Fin del evento', fdate(p.end_date)],
  ] : [
    ['Inicio', fdate(p.start_date)],
    [p.practice_type === 'laboratorio' ? 'Completado' : 'Terminado', p.end_date ? fdate(p.end_date) : 'En curso'],
    ['Tiempo dedicado', p.start_date ? ((n) => (n === 0 ? 'Desde hoy' : n === 1 ? '1 día' : `${n} días`))(days(p.start_date, p.end_date)) : '—'],
  ]);
</script>

<section class="card stagecard" data-tour="stages">
  <div class="sh">
    <div class="now">
      <span class="cmd mono"><b>$</b> etapa {String(idx + 1).padStart(2, '0')}<i>/</i>{String(p.stages.length).padStart(2, '0')}</span>
      <h2>{stageLabel(p, p.stage)}</h2>
      <span class="since">{since}</span>
    </div>
    <div class="acts">
      {#if prev}<button class="btn ghost sm" disabled={busy} onclick={() => go(prev)}><Icon name="back" size={15} />{stageLabel(p, prev)}</button>{/if}
      {#if next}<button class="btn sm" disabled={busy || (needsDocs && p.blockers.length > 0)} onclick={() => go(next)}>Pasar a {stageLabel(p, next)}<Icon name="arrow" size={15} /></button>
      {:else}<span class="fin mono"><Icon name="check" size={14} />completado</span>{/if}
    </div>
  </div>
  <ol class="track" style="--n:{p.stages.length}">
    {#each p.stages as s, i}
      <li class:done={i < idx} class:cur={i === idx}>
        <span class="bar"><i></i></span>
        <span class="lbl"><span class="n mono">{i < idx ? '✓' : String(i + 1).padStart(2, '0')}</span><b>{stageLabel(p, s)}</b></span>
        <small class="mono">{p.stage_dates[s] && i <= idx ? fdate(p.stage_dates[s], { year: false }) : i === idx + 1 ? 'siguiente' : '—'}</small>
      </li>
    {/each}
  </ol>
  {#if needsDocs && p.blockers.length}
    <div class="block"><Icon name="lock" size={15} stroke="#bea27a" />
      <div><b>Antes de pasar a Ejecución:</b> {p.blockers.join(' · ')}.
        <a href="#/proyectos/{p.id}/{p.blockers.length === 1 && p.blockers[0].includes('alcance') ? 'alcance' : 'documentos'}">Completar →</a></div>
    </div>
  {/if}
  {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>{/if}
</section>

<div class="cols" class:two={!card}>
  {#if card === 'cliente'}
    <section class="card box">
      <div class="sec-title"><h2>Cliente <small>· {person ? 'persona natural' : 'empresa'}</small></h2><Icon name={person ? 'user' : 'briefcase'} size={16} stroke="#8b8b94" /></div>
      <dl>{#each info as [k, v]}<div><dt>{k}</dt><dd>{v || '—'}</dd></div>{/each}</dl>
    </section>
  {:else if card === 'programa'}
    <section class="card box">
      <div class="sec-title"><h2>Programa</h2><Icon name="bug" size={16} stroke="#8b8b94" /></div>
      <dl>{#each program as [k, v]}<div><dt>{k}</dt><dd>{v || '—'}</dd></div>{/each}
        <div><dt>Enlace</dt><dd>{#if p.program_url}<a class="ext" href={p.program_url} target="_blank" rel="noopener noreferrer">Abrir<Icon name="external" size={13} /></a>{:else}—{/if}</dd></div></dl>
    </section>
    <section class="card box">
      <div class="sec-title"><h2>Resultados</h2><Icon name="trophy" size={16} stroke="#8b8b94" /></div>
      <div class="kpis">
        <div><b class="mono">{p.bounty.total}</b><span>enviados</span></div>
        <div><b class="mono ok">{p.bounty.valid}</b><span>válidos</span></div>
        <div><b class="mono">{p.bounty.duplicates}</b><span>duplicados</span></div>
        <div><b class="mono">{p.bounty.acceptance ?? '—'}{p.bounty.acceptance != null ? '%' : ''}</b><span>aceptación</span></div>
      </div>
      <dl><div><dt>Cobrado</dt><dd class="mono ok">{money(p.bounty.earned)}</dd></div><div><dt>Por cobrar</dt><dd class="mono">{money(p.bounty.to_collect)}</dd></div></dl>
      <a class="more" href="#/proyectos/{p.id}/reportes">Ver reportes →</a>
    </section>
  {:else if card === 'maquina'}
    <section class="card box">
      <div class="sec-title"><h2>Máquina</h2><Icon name="server" size={16} stroke="#8b8b94" /></div>
      <dl>{#each machine as [k, v]}<div><dt>{k}</dt><dd>{v || '—'}</dd></div>{/each}</dl>
    </section>
  {:else if card === 'evento'}
    <section class="card box">
      <div class="sec-title"><h2>Evento</h2><Icon name="trophy" size={16} stroke="#8b8b94" /></div>
      <dl>{#each event as [k, v]}<div><dt>{k}</dt><dd>{v || '—'}</dd></div>{/each}</dl>
    </section>
  {/if}
  {#if p.kind !== 'bugbounty'}
    <section class="card box">
      <div class="sec-title"><h2>Fechas clave</h2><Icon name="calendar" size={16} stroke="#8b8b94" /></div>
      <dl>{#each dates as [k, v]}<div><dt>{k}</dt><dd class="mono">{v}</dd></div>{/each}</dl>
      {#if open_ && !p.end_date}<p class="muted sm">Sin fecha de fin: se registra sola cuando lo marques como {stageLabel(p, 'cierre').toLowerCase()}.</p>{/if}
      {#if isClient && !p.retest_enabled}<p class="muted sm">Este proyecto no incluye re-test.</p>{/if}
    </section>
  {/if}
  <Upcoming items={p.upcoming} showProject={false} empty="Sin fechas próximas para este proyecto." />
</div>

{#if svc}
  <section class="card box svcbox">
    <div class="svh"><CatIcon icon={svc.icon} color={svc.color} size={38} /><div><small>Servicio</small><b>{svc.name}</b></div></div>
    {#if svcFields.length}<dl class="hz">{#each svcFields as [k, v]}<div><dt>{k}</dt><dd>{v || '—'}</dd></div>{/each}</dl>{/if}
  </section>
{/if}

{#if p.practice_type === 'laboratorio'}<Flags project={p} />{/if}

{#if p.description}
  <section class="card box"><div class="sec-title"><h2>Notas</h2></div><p class="desc">{p.description}</p></section>
{/if}

<style>
  .stagecard { padding: 22px 24px 24px; display: flex; flex-direction: column; gap: 22px; position: relative; overflow: hidden; }
  .stagecard::before { content: ''; position: absolute; left: -60px; top: -120px; width: 380px; height: 260px; pointer-events: none;
    background: radial-gradient(closest-side, rgba(224, 52, 63, .07), transparent); }
  .sh { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; position: relative; }
  .now { display: flex; flex-direction: column; gap: 4px; }
  .cmd { font-size: 11.5px; color: var(--tx-4); letter-spacing: .3px; }
  .cmd b { color: var(--red); font-weight: 600; }
  .cmd i { font-style: normal; color: var(--line-3); margin: 0 2px; }
  .now h2 { margin: 0; font-size: 22px; font-weight: 800; letter-spacing: -.4px; }
  .since { font-size: 12.5px; color: var(--tx-3); }
  .acts { display: flex; gap: 10px; }
  .fin { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: #77a88d; }
  .track { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 6px; position: relative; }
  .track li { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
  .bar { height: 4px; border-radius: 3px; background: var(--raise); overflow: hidden; }
  .bar i { display: block; height: 100%; width: 0; border-radius: 3px; }
  .done .bar i { width: 100%; background: var(--tx-5); }
  .cur .bar i { width: 100%; background: linear-gradient(90deg, #7a1d24, #c43a43); box-shadow: 0 0 12px rgba(224, 52, 63, .35); }
  .lbl { display: flex; align-items: baseline; gap: 8px; min-width: 0; }
  .n { font-size: 11px; color: var(--tx-5); flex: none; }
  .lbl b { font-size: 13px; font-weight: 600; color: #5f5f68; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .done .n { color: #77a88d; } .done .lbl b { color: var(--tx-2); }
  .cur .n { color: var(--red-2); } .cur .lbl b { color: var(--hi); }
  .track small { font-size: 11px; color: var(--tx-5); padding-left: 26px; margin-top: -6px; }
  .done small { color: var(--tx-4); } .cur small { color: var(--tx-3); }
  .block { display: flex; gap: 10px; align-items: flex-start; padding: 12px 14px; border-radius: 10px; font-size: 13px; color: #f0c48f;
    background: rgba(232, 163, 61, .07); border: 1px solid rgba(232, 163, 61, .25); }
  .block b { color: #f6d3a8; }
  .block a { color: var(--hi); font-weight: 600; margin-left: 4px; }
  .cols { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; align-items: stretch; }
  .cols.two { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
  .kpis div { display: flex; flex-direction: column; align-items: center; gap: 2px; padding: 12px 6px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); }
  .kpis b { font-size: 20px; font-weight: 600; }
  .kpis span { font-size: 11.5px; color: var(--tx-4); }
  .ok { color: #77a88d; }
  .more { margin-top: auto; align-self: flex-end; font-size: 13px; color: var(--tx-3); }
  .more:hover { color: var(--hi); }
  .ext { display: inline-flex; align-items: center; gap: 6px; color: var(--hi); }
  .ext:hover { color: var(--red-2); }
  .box { padding: 20px 22px; display: flex; flex-direction: column; gap: 10px; }
  dl { margin: 0; display: flex; flex-direction: column; }
  dl div { display: flex; justify-content: space-between; gap: 16px; padding: 10px 0; border-top: 1px dashed var(--line); font-size: 13.5px; }
  dl div:first-child { border-top: 0; }
  dt { color: var(--tx-3); }
  dd { margin: 0; text-align: right; font-weight: 600; overflow-wrap: anywhere; }
  .sm { font-size: 12.5px; margin: 0; }
  .svcbox { flex-direction: row; align-items: center; gap: 28px; }
  .svh { display: flex; align-items: center; gap: 14px; min-width: 260px; }
  .svh div { display: flex; flex-direction: column; }
  .svh small { font-size: 11.5px; color: var(--tx-4); font-family: var(--mono); text-transform: uppercase; letter-spacing: 1px; }
  .svh b { font-size: 15px; }
  dl.hz { flex: 1; display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 0 24px; padding-left: 28px; border-left: 1px solid var(--line); }
  dl.hz div { flex-direction: column; justify-content: flex-start; gap: 3px; border: 0; padding: 4px 0; }
  dl.hz dd { text-align: left; }
  .desc { margin: 0; white-space: pre-wrap; color: var(--tx-1); font-size: 14px; }
  @media (max-width: 1100px) { .cols, .cols.two { grid-template-columns: 1fr; } .track b { font-size: 11.5px; } }
</style>
