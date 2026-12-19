<script>
  import Icon from './Icon.svelte';
  import { fdate, inDays } from './fmt.js';
  let { items = [], showProject = true, empty = 'Sin fechas próximas.' } = $props();
  const color = (d) => (d < 0 ? '#ff6b74' : d <= 3 ? '#e8a33d' : '#8b8b94');
</script>

<section class="card up" data-tour="upcoming">
  <div class="sec-title"><h2>Próximas fechas</h2><Icon name="bell" size={16} stroke="#8b8b94" /></div>
  {#if items.length}
    <ul>
      {#each items as u}
        <li>
          <span class="day mono"><b>{fdate(u.date, { year: false })}</b><small style="color:{color(u.days)}">{inDays(u.days)}</small></span>
          <span class="tx"><b>{u.label}</b>{#if showProject}<a href="#/proyectos/{u.project_id}">{u.project}</a>{/if}</span>
        </li>
      {/each}
    </ul>
  {:else}
    <p class="none">{empty}</p>
  {/if}
</section>

<style>
  .up { padding: 20px 20px 10px; display: flex; flex-direction: column; gap: 10px; }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; }
  li { display: flex; gap: 14px; align-items: center; padding: 11px 0; border-top: 1px dashed var(--line); }
  li:first-child { border-top: 0; }
  .day { width: 76px; flex: none; display: flex; flex-direction: column; }
  .day b { font-size: 14px; }
  .day small { font-size: 11px; }
  .tx { min-width: 0; display: flex; flex-direction: column; }
  .tx b { font-size: 13.5px; font-weight: 600; }
  .tx a { font-size: 12.5px; color: var(--tx-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tx a:hover { color: var(--hi); }
  .none { margin: 0 0 10px; color: var(--tx-4); font-size: 13px; }
</style>
