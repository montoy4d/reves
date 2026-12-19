<script>
  import PageHead from '../lib/PageHead.svelte';
  import Icon from '../lib/Icon.svelte';
  import Security from './settings/Security.svelte';
  import Backups from './settings/Backups.svelte';
  import About from './settings/About.svelte';
  import ProjectDefaults from './settings/ProjectDefaults.svelte';
  import Brand from './settings/Brand.svelte';

  let { tab, status } = $props();
  const tabs = [
    { id: 'seguridad', label: 'Seguridad', icon: 'shield', sub: 'Bloqueo, contraseña y PIN' },
    { id: 'proyectos', label: 'Proyectos', icon: 'sliders', sub: 'Re-test y valores iniciales' },
    { id: 'marca', label: 'Tu marca', icon: 'palette', sub: 'Logo y datos del informe' },
    { id: 'respaldos', label: 'Respaldos', icon: 'archive', sub: 'Copias y exportación' },
    { id: 'acerca', label: 'Acerca de', icon: 'info', sub: 'Versión y licencia' },
  ];
</script>

<PageHead cmd="reves --ajustes" title="Ajustes" />

<div class="layout">
  <nav class="card sub">
    {#each tabs as t}
      <a href="#/ajustes/{t.id}" class:on={tab === t.id}>
        <span class="ic"><Icon name={t.icon} size={16} stroke={tab === t.id ? '#e0343f' : 'currentColor'} /></span>
        <span class="tx"><b>{t.label}</b><small>{t.sub}</small></span>
      </a>
    {/each}
  </nav>
  <div class="content">
    {#if tab === 'respaldos'}<Backups />
    {:else if tab === 'proyectos'}<ProjectDefaults />
    {:else if tab === 'marca'}<Brand />
    {:else if tab === 'acerca'}<About {status} />
    {:else}<Security />{/if}
  </div>
</div>

<style>
  .layout { display: grid; grid-template-columns: 250px minmax(0, 1fr); gap: 20px; align-items: start; }
  .sub { padding: 8px; display: flex; flex-direction: column; gap: 4px; position: sticky; top: 24px; }
  .sub a { display: flex; align-items: center; gap: 12px; padding: 11px 12px; border-radius: 10px; color: var(--tx-2); transition: background .15s; }
  .sub a:hover { background: var(--card-2); color: var(--tx); }
  .sub a.on { background: var(--raise); color: var(--hi); }
  .ic { width: 32px; height: 32px; flex: none; display: grid; place-items: center; border-radius: 9px; background: var(--sunk); border: 1px solid var(--line); }
  .on .ic { background: var(--tint); border-color: var(--tint-line); }
  .tx { display: flex; flex-direction: column; }
  .tx b { font-size: 14px; font-weight: 600; }
  .tx small { font-size: 12px; color: var(--tx-4); }
  .content { min-width: 0; display: flex; flex-direction: column; gap: 20px; }
  @media (max-width: 900px) { .layout { grid-template-columns: 1fr; } .sub { position: static; } }
</style>
