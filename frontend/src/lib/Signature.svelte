<script>
  let { small = false } = $props();
</script>

<!-- Firma junto a la gorra: montoy4d en minúscula -->
<a class="sig" class:small href="https://montoy4d.com" target="_blank" rel="noopener noreferrer">
  by <img src="/gorra.png" alt="" /> <b>montoy4d</b>
</a>

<style>
  .sig { display: inline-flex; align-items: center; gap: 7px; font-family: var(--mono); font-size: 12px; color: var(--tx-4); }
  .sig:hover { color: var(--tx-3); }
  .sig:hover b { color: var(--hi); }
  img { height: 12px; width: auto; filter: brightness(1.7); }
  b { color: var(--tx-1); font-weight: 600; transition: color 0.15s; }
  .small { font-size: 11px; }
  .small img { height: 10px; }
</style>
