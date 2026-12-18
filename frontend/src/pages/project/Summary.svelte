<script>
  import Icon from '../../lib/Icon.svelte';
  import Upcoming from '../../lib/Upcoming.svelte';
  import { STAGES } from '../../lib/labels.js';
  import { fdate } from '../../lib/fmt.js';
  import { post } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p, onchange } = $props();
  let err = $state('');
  let busy = $state(false);
  let idx = $derived(p.stages.indexOf(p.stage));
  let next = $derived(p.stages[idx + 1]);
  let prev = $derived(p.stages[idx - 1]);
  let isClient = $derived(p.kind === 'cliente');
  let needsDocs = $derived(isClient && next && p.stages.indexOf(next) >= p.stages.indexOf('ejecucion') && idx < p.stages.indexOf('ejecucion'));

  async function go(stage) {
    busy = true; err = '';
    try {
      const np = await post(`/projects/${p.id}/stage`, { stage });
      onchange(np);
      toast(`Etapa: ${STAGES[stage]}.`);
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
    ['Nombre', p.contact_name], ['Ciudad / país', p.location],
    ['Correo', p.contact_email], ['Teléfono', p.contact_phone], ['Emergencia', p.emergency],
  ] : [
    ['Empresa', p.company], ['Contacto', [p.contact_name, p.contact_role].filter(Boolean).join(' · ')],
    ['Correo', p.contact_email], ['Teléfono', p.contact_phone], ['Emergencia', p.emergency],
  ]);
  let dates = $derived([
    [isClient ? 'Inicio de las pruebas' : 'Inicio', p.start_date],
    [isClient ? 'Fin de las pruebas' : 'Fin', p.end_date],
    ...(isClient ? [['Entrega del informe', p.report_date]] : []),
    ...(isClient && p.retest_enabled ? [[`Límite del re-test (${p.retest_days} días)`, retestLimit]] : []),
  ]);
</script>

<section class="card stagecard">
  <div class="sec-title">
    <h2>Etapa actual: <span class="cur">{STAGES[p.stage]}</span></h2>
    <div class="acts">
      {#if prev}<button class="btn ghost sm" disabled={busy} onclick={() => go(prev)}><Icon name="back" size={15} />{STAGES[prev]}</button>{/if}
      {#if next}<button class="btn sm" disabled={busy || (needsDocs && p.blockers.length > 0)} onclick={() => go(next)}>Pasar a {STAGES[next]}<Icon name="arrow" size={15} /></button>{/if}
    </div>
  </div>
  <ol class="track" style="--n:{p.stages.length}">
    {#each p.stages as s, i}
      <li class:done={i < idx} class:now={i === idx}>
        <span class="dot">{i < idx ? '✓' : String(i + 1).padStart(2, '0')}</span>
        <b>{STAGES[s]}</b>
        <small class="mono">{p.stage_dates[s] && i <= idx ? fdate(p.stage_dates[s], { year: false }) : '—'}</small>
      </li>
    {/each}
  </ol>
  {#if needsDocs && p.blockers.length}
    <div class="block"><Icon name="lock" size={15} stroke="#e8a33d" />
      <div><b>Antes de pasar a Ejecución:</b> {p.blockers.join(' · ')}.
        <a href="#/proyectos/{p.id}/{p.blockers.length === 1 && p.blockers[0].includes('alcance') ? 'alcance' : 'documentos'}">Completar →</a></div>
    </div>
  {/if}
  {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>{/if}
</section>

<div class="cols" class:lab={!isClient}>
  {#if isClient}
    <section class="card box">
      <div class="sec-title"><h2>Cliente <small>· {person ? 'persona natural' : 'empresa'}</small></h2><Icon name={person ? 'user' : 'briefcase'} size={16} stroke="#8b8b94" /></div>
      <dl>{#each info as [k, v]}<div><dt>{k}</dt><dd>{v || '—'}</dd></div>{/each}</dl>
    </section>
  {/if}
  <section class="card box">
    <div class="sec-title"><h2>Fechas clave</h2><Icon name="calendar" size={16} stroke="#8b8b94" /></div>
    <dl>{#each dates as [k, v]}<div><dt>{k}</dt><dd class="mono">{fdate(v)}</dd></div>{/each}</dl>
    {#if isClient && !p.retest_enabled}<p class="muted sm">Este proyecto no incluye re-test.</p>{/if}
  </section>
  <Upcoming items={p.upcoming} showProject={false} empty="Sin fechas próximas para este proyecto." />
</div>

{#if p.description}
  <section class="card box"><div class="sec-title"><h2>Notas</h2></div><p class="desc">{p.description}</p></section>
{/if}

<style>
  .stagecard { padding: 22px 24px; display: flex; flex-direction: column; gap: 22px; }
  .cur { color: var(--red-2); }
  .acts { display: flex; gap: 10px; }
  .track { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(var(--n), 1fr); }
  .track li { position: relative; display: flex; flex-direction: column; align-items: center; gap: 6px; text-align: center; }
  .track li:not(:last-child)::after { content: ''; position: absolute; top: 16px; left: calc(50% + 22px); right: calc(-50% + 22px); height: 2px; border-radius: 2px; background: #26262c; }
  .track li.done:not(:last-child)::after { background: var(--red); }
  .dot { width: 32px; height: 32px; border-radius: 50%; display: grid; place-items: center; font-family: var(--mono); font-size: 12px; font-weight: 600;
    border: 2px solid #2c2c33; background: #0d0d10; color: #5f5f67; }
  .done .dot { border-color: var(--red); background: var(--red); color: #fff; }
  .now .dot { border-color: var(--red); color: var(--red-2); box-shadow: 0 0 0 5px rgba(224, 52, 63, .15), 0 0 18px rgba(224, 52, 63, .45); }
  .track b { font-size: 13px; font-weight: 600; color: var(--tx-3); }
  .done b { color: var(--tx); } .now b { color: var(--red-2); }
  .track small { font-size: 11px; color: var(--tx-4); }
  .block { display: flex; gap: 10px; align-items: flex-start; padding: 12px 14px; border-radius: 10px; font-size: 13px; color: #f0c48f;
    background: rgba(232, 163, 61, .07); border: 1px solid rgba(232, 163, 61, .25); }
  .block b { color: #f6d3a8; }
  .block a { color: #fff; font-weight: 600; margin-left: 4px; }
  .cols { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; align-items: stretch; }
  .cols.lab { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .box { padding: 20px 22px; display: flex; flex-direction: column; gap: 10px; }
  dl { margin: 0; display: flex; flex-direction: column; }
  dl div { display: flex; justify-content: space-between; gap: 16px; padding: 10px 0; border-top: 1px dashed #24242a; font-size: 13.5px; }
  dl div:first-child { border-top: 0; }
  dt { color: var(--tx-3); }
  dd { margin: 0; text-align: right; font-weight: 600; overflow-wrap: anywhere; }
  .sm { font-size: 12.5px; margin: 0; }
  .desc { margin: 0; white-space: pre-wrap; color: #c9c9cf; font-size: 14px; }
  @media (max-width: 1100px) { .cols, .cols.lab { grid-template-columns: 1fr; } .track b { font-size: 11.5px; } }
</style>
