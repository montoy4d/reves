<script>
  // Logotipo de Reves (vector): misma altura en todas las letras y la "v" con corte fino.
  import { prefs } from './prefs.svelte.js';
  let { size = 26 } = $props();
</script>

<img class="brand" src={prefs.theme === 'light' ? '/reves-light.svg?v=4' : '/reves.svg?v=4'} alt="Reves" style="height:{Math.round(size * 0.62)}px" />

<style>
  .brand { display: block; width: auto; user-select: none; -webkit-user-drag: none; }
</style>
