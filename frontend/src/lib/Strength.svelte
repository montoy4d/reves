<script>
  import { strength } from './strength.js';
  let { password = '' } = $props();
  let s = $derived(strength(password));
  const colors = ['#4a4a52', '#b31b26', '#d9731f', '#c49a2c', '#3fb950'];
</script>

<div class="meter" aria-live="polite">
  <div class="bars">
    {#each [1, 2, 3, 4] as n}
      <span style="background:{password && s.score >= n ? colors[s.score] : '#25252b'}"></span>
    {/each}
  </div>
  <span class="lbl" style="color:{password ? colors[s.score] : 'var(--tx-4)'}">{password ? s.label : 'Mínimo 12 caracteres'}</span>
</div>

<style>
  .meter { display: flex; align-items: center; gap: 12px; }
  .bars { flex: 1; display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
  .bars span { height: 4px; border-radius: 4px; transition: background .2s; }
  .lbl { font-size: 12px; font-family: var(--mono); min-width: 130px; text-align: right; }
</style>
