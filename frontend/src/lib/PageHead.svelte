<script>
  let { cmd, title, children = null } = $props();
</script>

<header class="ph">
  <div>
    <p class="cmd"><span>$</span> {cmd}</p>
    <h1>{title}</h1>
  </div>
  {#if children}<div class="acts">{@render children()}</div>{/if}
</header>

<style>
  .ph { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 16px; }
  .cmd { margin: 0 0 6px; font-family: var(--mono); font-size: 13px; color: var(--tx-3); }
  .cmd span { color: var(--red); }
  h1 { margin: 0; font-size: 30px; font-weight: 800; letter-spacing: -0.8px; line-height: 1.1; }
  .acts { display: flex; flex-wrap: wrap; gap: 10px; }
</style>
