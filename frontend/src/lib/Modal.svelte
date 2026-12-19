<script>
  import { fade, scale } from 'svelte/transition';
  let { title, cmd = '', onclose, children, width = 560 } = $props();
  // Un menú abierto dentro del modal se cierra primero (marca el evento como atendido).
  function key(e) { if (e.key === 'Escape' && !e.defaultPrevented) onclose(); }
</script>

<svelte:window onkeydown={key} />
<div class="back" transition:fade={{ duration: 120 }} onclick={onclose} role="presentation"></div>
<div class="wrap" role="dialog" aria-modal="true" aria-label={title}>
  <div class="card modal" style="max-width:{width}px" transition:scale={{ duration: 150, start: 0.97 }}>
    <div class="hd">
      <div class="tt">{#if cmd}<span class="cmd"><b>$</b> {cmd}</span>{/if}<h2>{title}</h2></div>
      <button class="x" onclick={onclose} aria-label="Cerrar">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18" /></svg>
      </button>
    </div>
    {@render children()}
  </div>
</div>

<style>
  .back { position: fixed; inset: 0; z-index: 40; background: rgba(5, 5, 7, .72); backdrop-filter: blur(3px); }
  .wrap { position: fixed; inset: 0; z-index: 41; display: grid; place-items: center; padding: 24px; pointer-events: none; overflow-y: auto; }
  .modal { pointer-events: auto; width: 100%; padding: 24px 26px; display: flex; flex-direction: column; gap: 18px; border-color: var(--line-2); box-shadow: 0 40px 100px -30px var(--shade); }
  .hd { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; }
  .tt { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
  .cmd { font-family: var(--mono); font-size: 11.5px; color: var(--tx-4); letter-spacing: .2px; }
  .cmd b { color: var(--red); font-weight: 600; }
  h2 { margin: 0; font-size: 20px; font-weight: 800; letter-spacing: -.3px; }
  .x { width: 34px; height: 34px; display: grid; place-items: center; border-radius: 9px; border: 1px solid var(--line); background: none; color: var(--tx-3); cursor: pointer; }
  .x:hover { color: var(--hi); border-color: var(--line-3); }
</style>
