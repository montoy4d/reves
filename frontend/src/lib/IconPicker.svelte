<script>
  // Botón con el ícono actual; al tocarlo, elige ícono y color de una lista corta.
  import CatIcon from './CatIcon.svelte';
  import Glyph from './Glyph.svelte';
  import { PALETTE } from './catalog.svelte.js';
  import { PAGE1, PAGE2 } from './Glyph.svelte';
  const PAGES = [Object.keys(PAGE1), Object.keys(PAGE2)];
  let page = $state(0);
  let { icon = 'cube', color = '#8d8d96', onpick = () => {}, disabled = false, size = 34 } = $props();
  let open = $state(false);
  let ic = $state(icon);
  let co = $state(color);
  let wrap;
  let up = $state(false);
  function toggle() {
    if (disabled) return;
    ic = icon; co = color; page = PAGES[1].includes(icon) ? 1 : 0;
    const r = wrap.getBoundingClientRect();
    up = r.bottom + 360 > window.innerHeight && r.top > 360;
    open = !open;
  }
  function choose(i, c) { ic = i; co = c; onpick(i, c); }
</script>

<svelte:window onpointerdown={(e) => open && !wrap?.contains(e.target) && (open = false)} onkeydown={(e) => e.key === 'Escape' && (open = false)} />

<span class="ipw" bind:this={wrap}>
  <button type="button" class="ib" class:dis={disabled} onclick={toggle} aria-label={disabled ? 'Ícono de fábrica' : 'Cambiar ícono y color'} title={disabled ? 'De fábrica' : 'Cambiar ícono y color'}>
    <CatIcon {icon} {color} {size} />
  </button>
  {#if open}
    <div class="pop" class:up role="dialog" aria-label="Ícono y color">
      <div class="ics">
        {#each PAGES[page] as i (i)}
          <button type="button" class:on={i === ic} onclick={() => choose(i, co)} aria-label={i}><Glyph name={i} size={17} color={i === ic ? co : '#8d8d96'} /></button>
        {/each}
      </div>
      <div class="pg">
        {#each PAGES as _, n}<button type="button" class:on={page === n} onclick={() => (page = n)} aria-label="Página {n + 1}"></button>{/each}
      </div>
      <div class="pal">
        {#each PALETTE as c}<button type="button" class="pc" class:on={c === co} style="background:{c}" aria-label="Color {c}" onclick={() => choose(ic, c)}></button>{/each}
      </div>
    </div>
  {/if}
</span>

<style>
  .ipw { position: relative; flex: none; display: inline-flex; }
  .ib { padding: 0; border: 0; background: none; cursor: pointer; border-radius: 9px; }
  .ib:not(.dis):hover :global(.ci) { border-color: var(--line-3); }
  .ib.dis { cursor: default; }
  .pop { position: absolute; top: calc(100% + 8px); left: -6px; z-index: 30; width: 296px; padding: 10px; border-radius: 12px; background: var(--hover); border: 1px solid var(--line-2);
    box-shadow: 0 24px 60px -20px var(--shade); display: flex; flex-direction: column; gap: 10px; }
  .pop.up { top: auto; bottom: calc(100% + 8px); }
  .ics { display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; }
  .ics button { height: 34px; display: grid; place-items: center; border-radius: 8px; border: 1px solid transparent; background: none; cursor: pointer; }
  .ics button:hover { background: #202027; }
  .ics button.on { background: var(--on); border-color: var(--line-3); }
  .ics { min-height: 228px; align-content: start; }
  .pg { display: flex; justify-content: center; gap: 8px; }
  .pg button { width: 7px; height: 7px; padding: 0; border-radius: 50%; border: 0; background: var(--line-3); cursor: pointer; }
  .pg button.on { background: var(--tx-1); width: 18px; border-radius: 4px; }
  .pal { display: grid; grid-template-columns: repeat(12, 1fr); gap: 4px; padding-top: 10px; border-top: 1px solid var(--on); }
  .pc { aspect-ratio: 1; border-radius: 6px; border: 2px solid var(--hover); cursor: pointer; }
  .pc.on, .pc:hover { box-shadow: 0 0 0 2px #fff; }
</style>
