<script>
  // Campo de texto en Markdown con pestaña de vista previa (para hallazgos).
  import { render } from './markdown.js';
  let { label, value = $bindable(''), placeholder = '', rows = 5, onsave = () => {}, hint = '' } = $props();
  let view = $state(false);
  let html = $derived(render(value));
  let start = value;
</script>

<div class="mf">
  <div class="mh">
    <span class="lb">{label}{#if hint}<small>{hint}</small>{/if}</span>
    <div class="tg" role="tablist">
      <button type="button" role="tab" aria-selected={!view} class:on={!view} onclick={() => (view = false)}>Escribir</button>
      <button type="button" role="tab" aria-selected={view} class:on={view} onclick={() => (view = true)}>Vista</button>
    </div>
  </div>
  {#if view}
    <div class="pv md">{#if value.trim()}{@html html}{:else}<p class="muted">Nada escrito todavía.</p>{/if}</div>
  {:else}
    <textarea class="input" {rows} bind:value {placeholder} spellcheck="false"
      onfocus={() => (start = value)} onblur={() => value !== start && onsave(value)}></textarea>
  {/if}
</div>

<style>
  .mf { display: flex; flex-direction: column; gap: 8px; }
  .mh { display: flex; align-items: center; justify-content: space-between; }
  .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); display: flex; gap: 8px; align-items: baseline; }
  .lb small { font-weight: 400; font-size: 12px; color: var(--tx-4); }
  .tg { display: inline-flex; gap: 2px; padding: 2px; border-radius: 8px; background: var(--sunk); border: 1px solid var(--line); }
  .tg button { height: 24px; padding: 0 10px; border: 0; border-radius: 6px; background: none; font-size: 11.5px; color: var(--tx-3); cursor: pointer; }
  .tg button.on { background: var(--on); color: var(--hi); }
  textarea { resize: vertical; font-family: var(--mono); font-size: 13px; line-height: 1.6; min-height: 96px; }
  .pv { min-height: 96px; padding: 12px 14px; border-radius: 10px; border: 1px solid var(--line); background: var(--sunk); }
</style>
