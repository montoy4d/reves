<script>
  // Plantillas: biblioteca de hallazgos, comandos reutilizables y plantillas propias de Word.
  import PageHead from '../lib/PageHead.svelte';
  import Icon from '../lib/Icon.svelte';
  import FindingLibrary from './templates/FindingLibrary.svelte';
  import Commands from './templates/Commands.svelte';
  import WordTemplates from './templates/WordTemplates.svelte';

  let { tab = 'hallazgos' } = $props();
  const TABS = [
    { id: 'hallazgos', label: 'Hallazgos', icon: 'book' },
    { id: 'comandos', label: 'Comandos', icon: 'terminal' },
    { id: 'word', label: 'Plantillas de Word', icon: 'word' },
  ];
  let t = $derived(TABS.find((x) => x.id === tab) || TABS[0]);
</script>

<PageHead cmd="ls ~/plantillas" title="Plantillas" />
<p class="lead">Lo que repites en cada proyecto, escrito una sola vez: hallazgos listos para el informe, tus comandos de siempre y el formato de Word de tu empresa.</p>

<nav class="tabs">
  {#each TABS as x}
    <a class="tb" class:on={t.id === x.id} href="#/plantillas/{x.id}">
      <Icon name={x.icon} size={15} stroke={t.id === x.id ? '#e0343f' : 'currentColor'} />{x.label}
    </a>
  {/each}
</nav>

{#if t.id === 'comandos'}<Commands />
{:else if t.id === 'word'}<WordTemplates />
{:else}<FindingLibrary />{/if}

<style>
  .lead { margin: -14px 0 0; color: var(--tx-3); font-size: 14px; max-width: 720px; }
  .tabs { display: flex; gap: 4px; padding: 5px; border-radius: 12px; background: var(--glass); border: 1px solid var(--line); align-self: flex-start; max-width: 100%; overflow-x: auto; }
  .tb { display: inline-flex; align-items: center; gap: 8px; padding: 8px 14px; border-radius: 8px; font-size: 13.5px; color: var(--tx-3); white-space: nowrap; transition: background .15s, color .15s; }
  .tb:hover { color: var(--hi); background: var(--card-2); }
  .tb.on { color: var(--hi); font-weight: 600; background: var(--on); box-shadow: inset 0 0 0 1px var(--line-3); }
</style>
