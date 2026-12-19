<script>
  import Brand from '../lib/Brand.svelte';
  import Signature from '../lib/Signature.svelte';
  import Icon from '../lib/Icon.svelte';
  import QuickPrefs from '../lib/QuickPrefs.svelte';
  import Tour, { openTour } from '../lib/Tour.svelte';
  import Projects from '../pages/Projects.svelte';
  import ProjectView from '../pages/project/ProjectView.svelte';
  import Catalogs from '../pages/Catalogs.svelte';
  import Notes from '../pages/Notes.svelte';
  import Templates from '../pages/Templates.svelte';
  import Settings from '../pages/Settings.svelte';
  import { loadCatalog } from '../lib/catalog.svelte.js';

  let { route, onlock, status } = $props();
  const nav = [
    { id: 'proyectos', label: 'Proyectos', icon: 'folder' },
    { id: 'notas', label: 'Notas', icon: 'note' },
    { id: 'catalogos', label: 'Catálogos', icon: 'tags' },
    { id: 'plantillas', label: 'Plantillas', icon: 'template' },
    { id: 'ajustes', label: 'Ajustes', icon: 'gear' },
  ];
  let section = $derived(route[0] || 'proyectos');

  // Panel lateral plegable; la preferencia se recuerda en este navegador.
  let collapsed = $state(false);
  try { collapsed = localStorage.getItem('reves.sidebar') === 'min'; } catch {}
  function toggle() {
    collapsed = !collapsed;
    try { localStorage.setItem('reves.sidebar', collapsed ? 'min' : 'full'); } catch {}
  }
  $effect(() => { loadCatalog(); });
</script>

<div class="shell" class:min={collapsed}>
  <aside>
    <div class="top">
      <a href="#/proyectos" class="logo" aria-label="Reves, inicio">
        {#if collapsed}<img class="mark" src="/favicon.svg?v=4" alt="" />{:else}<Brand size={26} />{/if}
      </a>
      <button class="fold" data-tour="help" onclick={openTour} aria-label="Recorrido guiado" title="Recorrido guiado">
        <Icon name="help" size={15} width={2} />
      </button>
      <button class="fold" onclick={toggle} aria-label={collapsed ? 'Expandir panel' : 'Ocultar panel'} title={collapsed ? 'Expandir panel' : 'Ocultar panel'}>
        <Icon name={collapsed ? 'chevr' : 'chevl'} size={15} width={2.2} />
      </button>
    </div>
    <nav>
      {#each nav as n}
        <a href="#/{n.id}" data-tour="nav-{n.id}" class="nv" class:on={section === n.id} aria-current={section === n.id ? 'page' : undefined} title={collapsed ? n.label : undefined}>
          <Icon name={n.icon} stroke={section === n.id ? '#e0343f' : 'currentColor'} /><span class="lb">{n.label}</span>
        </a>
      {/each}
    </nav>
    <div class="bottom">
      <div class="acts" data-tour="acts">
        <button class="lock" onclick={onlock} title={collapsed ? 'Bloquear' : undefined}><Icon name="lock" size={15} /><span class="lb">Bloquear</span></button>
        <QuickPrefs {collapsed} />
      </div>
      <div class="sig">
        {#if collapsed}<a href="https://montoy4d.com" target="_blank" rel="noopener noreferrer" title="by montoy4d"><img src="/gorra.png" alt="montoy4d" /></a>
        {:else}<Signature small />{/if}
      </div>
    </div>
  </aside>
  <main>
    {#if section === 'plantillas'}<Templates tab={route[1] || 'hallazgos'} />
    {:else if section === 'notas'}<Notes />
    {:else if section === 'catalogos'}<Catalogs tab={route[1] || 'servicios'} />
    {:else if section === 'ajustes'}<Settings tab={route[1] || 'seguridad'} {status} />
    {:else if route[1]}{#key route[1]}<ProjectView id={route[1]} tab={route[2] || 'resumen'} />{/key}
    {:else}<Projects />{/if}
  </main>
</div>
<Tour />

<style>
  .shell { position: relative; z-index: 1; min-height: 100vh; display: flex; }
  aside { position: sticky; top: 0; height: 100vh; width: 240px; flex: none; display: flex; flex-direction: column; gap: 28px; padding: 24px 16px;
    background: var(--side); border-right: 1px solid var(--raise); backdrop-filter: blur(8px); transition: width .2s ease, padding .2s ease; z-index: 5; }
  aside nav, aside .top { overflow: hidden; }
  .top { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-height: 32px; }
  .logo { padding: 0 8px; display: flex; align-items: center; }
  .top > button:first-of-type { margin-left: auto; }
  .min .top > button:first-of-type { margin-left: 0; }
  .mark { width: 22px; height: 22px; display: block; }
  .fold { width: 30px; height: 30px; flex: none; display: grid; place-items: center; border-radius: 8px; border: 1px solid transparent; background: none; color: var(--tx-4); cursor: pointer; }
  .fold:hover { color: var(--hi); border-color: var(--line-2); background: var(--card-2); }
  nav { display: flex; flex-direction: column; gap: 4px; font-size: 14px; }
  .nv { display: flex; align-items: center; gap: 10px; height: 40px; padding: 0 12px; border-radius: 8px; color: var(--tx-2); white-space: nowrap; transition: background .15s, color .15s; }
  .nv :global(svg) { flex: none; }
  .nv:hover { background: var(--card-2); color: var(--tx); }
  .nv.on { background: var(--raise); color: var(--hi); font-weight: 600; }
  .bottom { margin-top: auto; display: flex; flex-direction: column; gap: 14px; }
  .acts { position: relative; display: flex; gap: 8px; }
  .acts .lock { flex: 1; min-width: 0; }
  .min .acts { flex-direction: column; align-items: center; }
  .min .acts .lock { flex: none; width: 40px; height: 40px; }
  .lock { display: flex; align-items: center; gap: 10px; height: 40px; padding: 0 12px; background: none; border: 1px solid var(--on); border-radius: 8px;
    font-size: 13px; color: var(--tx-1); cursor: pointer; white-space: nowrap; transition: border-color .15s, color .15s; }
  .lock :global(svg) { flex: none; }
  .lock:hover { border-color: var(--tint-line); color: var(--hi); }
  .sig { padding: 0 8px; white-space: nowrap; }
  .sig img { height: 12px; width: auto; filter: brightness(1.7); display: block; }

  /* Panel plegado: solo íconos */
  .min aside { width: 76px; padding: 24px 14px; }
  .min .top { flex-direction: column; gap: 14px; }
  .min .logo { padding: 0; }
  .min .lb { display: none; }
  .min .nv, .min .lock { justify-content: center; padding: 0; }
  .min .sig { display: flex; justify-content: center; padding: 0; }

  main { flex: 1; min-width: 0; padding: 36px 44px 48px; display: flex; flex-direction: column; gap: 26px; }
  @media (max-width: 820px) {
    .shell { flex-direction: column; }
    aside, .min aside { position: static; height: auto; width: 100%; flex-direction: row; flex-wrap: wrap; align-items: center; gap: 12px; padding: 14px 16px; }
    .fold { display: none; }
    nav { flex-direction: row; flex-wrap: wrap; }
    .bottom { margin: 0 0 0 auto; flex-direction: row; align-items: center; }
    main { padding: 24px 18px 40px; }
  }
</style>
