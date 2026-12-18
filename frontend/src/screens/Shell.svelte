<script>
  import Brand from '../lib/Brand.svelte';
  import Signature from '../lib/Signature.svelte';
  import Icon from '../lib/Icon.svelte';
  import Projects from '../pages/Projects.svelte';
  import ProjectView from '../pages/project/ProjectView.svelte';
  import Templates from '../pages/Templates.svelte';
  import Settings from '../pages/Settings.svelte';
  import { loadCatalog } from '../lib/catalog.svelte.js';

  $effect(() => { loadCatalog(); });

  let { route, onlock, status } = $props();
  const nav = [
    { id: 'proyectos', label: 'Proyectos', icon: 'folder' },
    { id: 'plantillas', label: 'Plantillas', icon: 'template' },
    { id: 'ajustes', label: 'Ajustes', icon: 'gear' },
  ];
  let section = $derived(route[0] || 'proyectos');
</script>

<div class="shell">
  <aside>
    <a href="#/proyectos" class="logo" aria-label="Reves, inicio"><Brand size={26} /></a>
    <nav>
      {#each nav as n}
        <a href="#/{n.id}" class="nv" class:on={section === n.id} aria-current={section === n.id ? 'page' : undefined}>
          <Icon name={n.icon} stroke={section === n.id ? '#e0343f' : 'currentColor'} />{n.label}
        </a>
      {/each}
    </nav>
    <div class="bottom">
      <button class="lock" onclick={onlock}><Icon name="lock" size={15} />Bloquear</button>
      <div class="sig"><Signature small /></div>
    </div>
  </aside>
  <main>
    {#if section === 'plantillas'}<Templates />
    {:else if section === 'ajustes'}<Settings tab={route[1] || 'seguridad'} {status} />
    {:else if route[1]}{#key route[1]}<ProjectView id={route[1]} tab={route[2] || 'resumen'} />{/key}
    {:else}<Projects />{/if}
  </main>
</div>

<style>
  .shell { position: relative; z-index: 1; min-height: 100vh; display: flex; }
  aside { position: sticky; top: 0; height: 100vh; width: 240px; flex: none; display: flex; flex-direction: column; gap: 28px; padding: 24px 16px;
    background: rgba(17, 17, 20, 0.86); border-right: 1px solid #1f1f25; backdrop-filter: blur(8px); }
  .logo { padding: 0 8px; }
  nav { display: flex; flex-direction: column; gap: 4px; font-size: 14px; }
  .nv { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 8px; color: var(--tx-2); transition: background .15s, color .15s; }
  .nv:hover { background: #18181d; color: var(--tx); }
  .nv.on { background: #1c1c22; color: #fff; font-weight: 600; }
  .bottom { margin-top: auto; display: flex; flex-direction: column; gap: 14px; }
  .lock { display: flex; align-items: center; gap: 10px; padding: 10px 12px; background: none; border: 1px solid #25252b; border-radius: 8px;
    font-size: 13px; color: #c9c9cf; cursor: pointer; transition: border-color .15s, color .15s; }
  .lock:hover { border-color: #3a2a2d; color: #fff; }
  .sig { padding: 0 8px; }
  main { flex: 1; min-width: 0; padding: 36px 44px 48px; display: flex; flex-direction: column; gap: 26px; }
  @media (max-width: 820px) {
    .shell { flex-direction: column; }
    aside { position: static; height: auto; width: 100%; flex-direction: row; flex-wrap: wrap; align-items: center; gap: 12px; padding: 14px 16px; }
    nav { flex-direction: row; flex-wrap: wrap; }
    .bottom { margin: 0 0 0 auto; flex-direction: row; align-items: center; }
    main { padding: 24px 18px 40px; }
  }
</style>
