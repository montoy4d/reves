<script>
  let { size = 26 } = $props();
</script>

<span class="brand" style="font-size:{size}px">re<span class="v">v</span>ǝs</span>

<style>
  .brand { font-family: var(--mono); font-weight: 600; letter-spacing: -0.04em; line-height: 1; color: var(--tx); }
  .v { color: var(--red); }
</style>
