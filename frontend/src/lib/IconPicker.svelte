<script>
  // Botón con el ícono actual; al tocarlo, elige ícono y color de una lista corta.
  import CatIcon from './CatIcon.svelte';
  import Glyph from './Glyph.svelte';
  import { PALETTE, ICON_CHOICES } from './catalog.svelte.js';
  let { icon = 'cube', color = '#9a9aa3', onpick = () => {}, disabled = false, size = 34 } = $props();
  let open = $state(false);
  let ic = $state(icon);
  let co = $state(color);
  let wrap;
  let up = $state(false);
  function toggle() {
    if (disabled) return;
    ic = icon; co = color;
    const r = wrap.getBoundingClientRect();
    up = r.bottom + 260 > window.innerHeight && r.top > 260;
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
        {#each ICON_CHOICES as i}
          <button type="button" class:on={i === ic} onclick={() => choose(i, co)} aria-label={i}><Glyph name={i} size={17} color={i === ic ? co : '#a5a5ad'} /></button>
        {/each}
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
  .ib:not(.dis):hover :global(.ci) { border-color: #3a3a42; }
  .ib.dis { cursor: default; }
  .pop { position: absolute; top: calc(100% + 8px); left: -6px; z-index: 30; width: 296px; padding: 10px; border-radius: 12px; background: #17171c; border: 1px solid #2c2c33;
    box-shadow: 0 24px 60px -20px rgba(0, 0, 0, .95); display: flex; flex-direction: column; gap: 10px; }
  .pop.up { top: auto; bottom: calc(100% + 8px); }
  .ics { display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; }
  .ics button { height: 34px; display: grid; place-items: center; border-radius: 8px; border: 1px solid transparent; background: none; cursor: pointer; }
  .ics button:hover { background: #202027; }
  .ics button.on { background: #24242b; border-color: #3a3a42; }
  .pal { display: grid; grid-template-columns: repeat(12, 1fr); gap: 4px; padding-top: 10px; border-top: 1px solid #26262c; }
  .pc { aspect-ratio: 1; border-radius: 6px; border: 2px solid #17171c; cursor: pointer; }
  .pc.on, .pc:hover { box-shadow: 0 0 0 2px #fff; }
</style>
