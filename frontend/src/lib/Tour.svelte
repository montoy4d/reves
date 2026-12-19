<script module>
  // Estado del recorrido guiado, compartido con el botón de ayuda del panel.
  export const tour = $state({ chooser: false, steps: [], i: 0, kind: '' });
  export function openTour() { tour.steps = []; tour.chooser = true; }
</script>

<script>
  import Icon from './Icon.svelte';
  import { get, post } from './api.js';
  import ProjectForm from '../pages/project/ProjectForm.svelte';
  import { TOURS, buildTour } from './tour.js';

  let rect = $state(null);
  let missing = $state(false);
  let card = $state(null);
  let cardH = $state(220);
  let vw = $state(window.innerWidth);
  let vh = $state(window.innerHeight);
  let seq = 0;

  // Se ofrece una vez por bóveda: el estado se guarda cifrado en la bóveda, no en el navegador.
  $effect(() => {
    get('/tour').then((r) => { if (!r.seen) tour.chooser = true; }).catch(() => {});
  });

  function remember() { post('/tour/seen').catch(() => {}); }
  function close() { tour.chooser = false; tour.steps = []; rect = null; creating = null; remember(); }

  let creating = $state(null);
  async function projectIds() {
    let ids = {};
    try {
      const { items } = await get('/projects');
      const first = (f) => items.find((p) => !p.archived && f(p))?.id;
      ids = {
        cliente: first((p) => p.kind === 'cliente'),
        bugbounty: first((p) => p.kind === 'bugbounty'),
        ctf: first((p) => p.practice_type === 'ctf'),
        laboratorio: first((p) => p.practice_type === 'laboratorio'),
      };
    } catch {}
    return ids;
  }
  async function start(kind) {
    const ids = await projectIds();
    tour.chooser = false;
    tour.kind = kind;
    tour.steps = buildTour(kind, ids);
    tour.i = 0;
    remember();
  }
  // Crear el proyecto sin salir del recorrido: al guardarlo, el recorrido sigue dentro de él.
  async function created() {
    creating = null;
    const ids = await projectIds();
    const i = tour.i;
    tour.steps = buildTour(tour.kind, ids);
    tour.i = Math.min(i + (tour.steps[i]?.center ? 1 : 0), tour.steps.length - 1);
  }
  function skipPart() {
    const cur = step?.sec;
    const n = tour.steps.findIndex((x, j) => j > tour.i && x.sec !== cur);
    tour.i = n === -1 ? tour.steps.length - 1 : n;
  }

  let step = $derived(tour.steps[tour.i]);

  // Lleva a la ruta del paso y espera a que aparezca el elemento a resaltar.
  $effect(() => {
    const s = step;
    if (!s) return;
    const my = ++seq;
    rect = null;
    missing = false;
    if (s.route && location.hash !== '#' + s.route) location.hash = '#' + s.route;
    if (!s.target || s.center) return;
    let tries = 0;
    const find = () => {
      if (my !== seq) return;
      const el = document.querySelector(s.target);
      if (el && el.getBoundingClientRect().width) {
        el.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
        setTimeout(() => { if (my === seq) rect = el.getBoundingClientRect(); }, 180);
      } else if (++tries < 40) setTimeout(find, 50);
      else if (my === seq) missing = true;
    };
    find();
  });

  function measure() {
    vw = window.innerWidth; vh = window.innerHeight;
    const s = step;
    if (s?.target && rect) { const el = document.querySelector(s.target); if (el) rect = el.getBoundingClientRect(); }
  }

  const PAD = 8;
  const W = 360;
  let pos = $derived.by(() => {
    if (!rect) return { left: (vw - W) / 2, top: Math.max(24, (vh - cardH) / 2) };
    const gap = 16;
    const clampT = (t) => Math.min(Math.max(16, t), vh - cardH - 16);
    const clampL = (l) => Math.min(Math.max(16, l), vw - W - 16);
    if (rect.right + gap + W < vw - 16) return { left: rect.right + PAD + gap, top: clampT(rect.top) };
    if (rect.bottom + gap + cardH < vh - 16) return { left: clampL(rect.left), top: rect.bottom + PAD + gap };
    if (rect.top - gap - cardH > 16) return { left: clampL(rect.left), top: rect.top - PAD - gap - cardH };
    return { left: clampL(rect.left - W - gap - PAD), top: clampT(rect.top) };
  });

  function next() { if (tour.i < tour.steps.length - 1) tour.i++; else close(); }
  function back() { if (tour.i > 0) tour.i--; }
  function key(e) {
    if (creating || (!step && !tour.chooser)) return;
    if (e.key === 'Escape') { e.preventDefault(); close(); }
    else if (step && (e.key === 'ArrowRight' || e.key === 'Enter')) { e.preventDefault(); next(); }
    else if (step && e.key === 'ArrowLeft') { e.preventDefault(); back(); }
  }
</script>

<svelte:window onresize={measure} onscroll={measure} onkeydown={key} />

{#if tour.chooser}
  <div class="veil" role="presentation"></div>
  <div class="chooser card" role="dialog" aria-modal="true" aria-labelledby="tour-t">
    <span class="cmd mono"><b>$</b> reves --tour</span>
    <h2 id="tour-t">¿Qué quieres conocer?</h2>
    <p class="lead">Un recorrido guiado por Reves. Elige el que te sirva; puedes verlo de nuevo cuando quieras con el botón de ayuda del panel.</p>
    <div class="opts">
      {#each TOURS as t}
        <button class="opt" class:main={t.id === 'todo'} onclick={() => start(t.id)}>
          <span class="oi"><Icon name={t.icon} size={17} stroke={t.id === 'todo' ? '#e0343f' : 'currentColor'} /></span>
          <span class="ot"><b>{t.label}</b><small>{t.text}</small></span>
          <Icon name="chevr" size={15} />
        </button>
      {/each}
    </div>
    <button class="skip" onclick={close}>Ahora no</button>
  </div>
{:else if creating}
  <ProjectForm presetKind={creating.kind} presetPtype={creating.ptype || null} onclose={() => (creating = null)} onsaved={created} />
{:else if step}
  {#if rect}
    <div class="hole" style="left:{rect.left - PAD}px;top:{rect.top - PAD}px;width:{rect.width + PAD * 2}px;height:{rect.height + PAD * 2}px"></div>
  {:else}
    <div class="veil" role="presentation"></div>
  {/if}
  <div class="block" role="presentation" onclick={(e) => e.stopPropagation()}></div>
  <div class="tip card" class:center={!rect} role="dialog" aria-modal="true" aria-labelledby="tip-t"
    style="left:{pos.left}px;top:{pos.top}px;width:{W}px" bind:this={card} bind:clientHeight={cardH}>
    <div class="th">
      <span class="n mono">{String(tour.i + 1).padStart(2, '0')}<i>/</i>{String(tour.steps.length).padStart(2, '0')}</span>
      <button class="sk" onclick={close}>Saltar recorrido<Icon name="x" size={13} /></button>
    </div>
    <h3 id="tip-t">{step.title}</h3>
    <p>{step.text}</p>
    {#if missing && !step.create}
      <div class="miss"><Icon name="info" size={14} /><span>Esta parte aparece cuando creas un proyecto que la use. Después, abre de nuevo el recorrido con el botón de ayuda (?) del panel para verla en acción.</span></div>
    {/if}
    {#if step.create && (missing || step.center)}
      <div class="mk">
        {#if missing}<span>Esta pestaña aparece dentro de un proyecto. Créalo ahora y te la muestro en acción.</span>{/if}
        <div class="mkb">
          <button class="btn sm" onclick={() => (creating = step.create)}><Icon name="plus" size={14} width={2.4} />Crear proyecto ahora</button>
          <button class="btn ghost sm" onclick={skipPart}>Omitir esta parte</button>
        </div>
      </div>
    {/if}
    <div class="bar"><i style="width:{((tour.i + 1) / tour.steps.length) * 100}%"></i></div>
    <div class="tf">
      {#if tour.i > 0}<button class="btn ghost sm" onclick={back}><Icon name="chevl" size={14} />Atrás</button>{:else}<span></span>{/if}
      <button class="btn sm" onclick={next}>{step.final ? 'Terminar' : 'Siguiente'}{#if !step.final}<Icon name="chevr" size={14} />{/if}</button>
    </div>
  </div>
{/if}

<style>
  .veil { position: fixed; inset: 0; z-index: 200; background: rgba(5, 5, 8, .62); backdrop-filter: blur(2px); }
  .block { position: fixed; inset: 0; z-index: 201; }
  .hole { position: fixed; z-index: 200; border-radius: 12px; box-shadow: 0 0 0 9999px rgba(5, 5, 8, .62), 0 0 0 1px rgba(224, 52, 63, .7), 0 0 30px rgba(224, 52, 63, .25);
    transition: left .25s ease, top .25s ease, width .25s ease, height .25s ease; pointer-events: none; }
  .chooser { position: fixed; z-index: 202; left: 50%; top: 50%; transform: translate(-50%, -50%); width: min(560px, calc(100vw - 32px)); padding: 28px; display: flex; flex-direction: column; gap: 10px;
    box-shadow: 0 40px 100px -30px var(--shade); animation: rise .18s ease-out; }
  .cmd { font-size: 12px; color: var(--tx-4); }
  .cmd b { color: var(--red); }
  .chooser h2 { margin: 0; font-size: 22px; letter-spacing: -.3px; }
  .lead { margin: 0 0 8px; color: var(--tx-3); font-size: 13.5px; }
  .opts { display: flex; flex-direction: column; gap: 6px; }
  .opt { display: flex; align-items: center; gap: 14px; padding: 12px 14px; border-radius: 12px; border: 1px solid var(--line); background: var(--sunk); color: var(--tx-3); cursor: pointer; text-align: left; transition: border-color .15s, background .15s; }
  .opt:hover { border-color: var(--line-3); background: var(--hover); }
  .opt.main { border-color: var(--tint-line); background: var(--tint); }
  .oi { width: 38px; height: 38px; flex: none; display: grid; place-items: center; border-radius: 10px; background: var(--card); border: 1px solid var(--line-2); color: var(--tx-2); }
  .ot { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .ot b { font-size: 14px; color: var(--hi); }
  .ot small { font-size: 12.5px; color: var(--tx-3); }
  .skip { align-self: center; margin-top: 6px; background: none; border: 0; color: var(--tx-4); font-size: 13px; cursor: pointer; }
  .skip:hover { color: var(--hi); }
  .tip { position: fixed; z-index: 202; padding: 18px 20px; display: flex; flex-direction: column; gap: 8px; box-shadow: 0 30px 80px -24px var(--shade); transition: left .25s ease, top .25s ease; }
  .th { display: flex; align-items: center; justify-content: space-between; }
  .n { font-size: 11.5px; color: var(--red); }
  .n i { color: var(--tx-5); font-style: normal; }
  .sk { display: inline-flex; align-items: center; gap: 6px; height: 26px; padding: 0 8px; border-radius: 7px; border: 1px solid transparent; background: none; color: var(--tx-4); font-size: 12px; cursor: pointer; }
  .sk:hover { color: var(--hi); border-color: var(--line-2); }
  .mk { display: flex; flex-direction: column; gap: 10px; margin-top: 4px; padding: 12px; border-radius: 10px; background: var(--tint); border: 1px solid var(--tint-line); }
  .mk span { font-size: 12.5px; line-height: 1.5; color: var(--tx-1); }
  .mkb { display: flex; gap: 8px; flex-wrap: wrap; }
  .x { width: 26px; height: 26px; display: grid; place-items: center; border-radius: 7px; border: 1px solid transparent; background: none; color: var(--tx-4); cursor: pointer; }
  .x:hover { color: var(--hi); border-color: var(--line-2); }
  .tip h3 { margin: 0; font-size: 17px; }
  .tip p { margin: 0; font-size: 13.5px; line-height: 1.55; color: var(--tx-2); }
  .miss { display: flex; gap: 9px; align-items: flex-start; margin-top: 4px; padding: 10px 12px; border-radius: 10px; background: var(--tint); border: 1px solid var(--tint-line); font-size: 12.5px; line-height: 1.5; color: var(--tx-1); }
  .miss :global(svg) { flex: none; margin-top: 2px; color: var(--red); }
  .bar { height: 3px; border-radius: 3px; background: var(--raise); overflow: hidden; margin-top: 6px; }
  .bar i { display: block; height: 100%; background: var(--red); transition: width .25s ease; }
  .tf { display: flex; justify-content: space-between; margin-top: 6px; }
  @keyframes rise { from { opacity: 0; transform: translate(-50%, calc(-50% + 8px)); } }
</style>
