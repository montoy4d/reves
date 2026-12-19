<script>
  // Lista de opciones con el estilo de Reves (reemplaza al <select> del sistema).
  // options: [{ value, label, color?, hint? }]
  import { tick } from 'svelte';
  import Glyph from './Glyph.svelte';
  let {
    value = $bindable(), options = [], placeholder = 'Elegir…', size = 'md', id = undefined,
    label = undefined, disabled = false, onchange = () => {}, variant = 'input', empty = 'Sin opciones',
    footer = null,
  } = $props();

  let open = $state(false);
  let btn = $state();
  let list = $state();
  let active = $state(0);
  let pos = $state({ top: 0, left: 0, width: 0, up: false });
  let current = $derived(options.find((o) => o.value === value));

  async function show() {
    if (disabled) return;
    const r = btn.getBoundingClientRect();
    const h = Math.min(300, options.length * 38 + 12 + (footer ? 44 : 0));
    const up = r.bottom + h + 8 > window.innerHeight && r.top > h + 8;
    pos = { top: up ? r.top - 6 : r.bottom + 6, left: r.left, width: Math.max(r.width, 180), up };
    active = Math.max(0, options.findIndex((o) => o.value === value));
    open = true;
    await tick();
    list?.querySelector('[data-active="true"]')?.scrollIntoView({ block: 'nearest' });
    list?.focus();
  }
  function hide(refocus = true) {
    open = false;
    if (refocus) btn?.focus();
  }
  function pick(o) {
    value = o.value;
    hide();
    onchange(o.value);
  }
  function keyBtn(e) {
    if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(e.key)) { e.preventDefault(); show(); }
  }
  let typed = '', typedAt = 0;
  function keyList(e) {
    if (e.key === 'Escape' || e.key === 'Tab') { e.preventDefault(); hide(); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); active = Math.min(options.length - 1, active + 1); scroll(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); active = Math.max(0, active - 1); scroll(); }
    else if (e.key === 'Home') { e.preventDefault(); active = 0; scroll(); }
    else if (e.key === 'End') { e.preventDefault(); active = options.length - 1; scroll(); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (options[active]) pick(options[active]); }
    else if (e.key.length === 1) {
      const now = Date.now();
      typed = now - typedAt > 700 ? e.key.toLowerCase() : typed + e.key.toLowerCase();
      typedAt = now;
      const i = options.findIndex((o) => String(o.label).toLowerCase().startsWith(typed));
      if (i >= 0) { active = i; scroll(); }
    }
  }
  async function scroll() { await tick(); list?.querySelector('[data-active="true"]')?.scrollIntoView({ block: 'nearest' }); }
  function outside(e) {
    if (open && !btn.contains(e.target) && !list?.contains(e.target)) hide(false);
  }
</script>

<svelte:window onpointerdown={outside} onresize={() => open && hide(false)} onscrollcapture={(e) => open && !list?.contains(e.target) && hide(false)} />

<button
  bind:this={btn} {id} type="button" class="sel {variant} {size}" class:open {disabled}
  aria-haspopup="listbox" aria-expanded={open} aria-label={label}
  onclick={() => (open ? hide() : show())} onkeydown={keyBtn}
  style={variant === 'pill' && current?.color ? `color:${current.color};background:${current.bg || current.color + '1f'}` : ''}
>
  {#if current?.icon}<Glyph name={current.icon} size={15} color={current.color} />{:else if current?.color && variant !== 'pill'}<i class="sw" style="background:{current.color}"></i>{/if}
  <span class="val" class:ph={!current}>{current ? current.label : placeholder}</span>
  <svg class="chev" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M6 9l6 6 6-6" /></svg>
</button>

{#if open}
  <div
    bind:this={list} class="pop" class:up={pos.up} role="listbox" tabindex="-1" onkeydown={keyList}
    style="left:{pos.left}px;{pos.up ? `bottom:${window.innerHeight - pos.top}px` : `top:${pos.top}px`};min-width:{pos.width}px"
  >
    <div class="opts">
      {#each options as o, i}
        <div
          class="opt" role="option" aria-selected={o.value === value} data-active={i === active}
          onpointerenter={() => (active = i)} onclick={() => pick(o)} onkeydown={() => {}} tabindex="-1"
        >
          {#if o.icon}<Glyph name={o.icon} size={15} color={o.color} />{:else if o.color}<i class="sw" style="background:{o.color}"></i>{/if}
          <span class="ol">{o.label}{#if o.hint}<small>{o.hint}</small>{/if}</span>
          {#if o.value === value}<svg class="ck" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#e0343f" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7" /></svg>{/if}
        </div>
      {:else}
        <div class="none">{empty}</div>
      {/each}
    </div>
    {#if footer}<div class="foot">{@render footer(() => hide(false))}</div>{/if}
  </div>
{/if}

<style>
  .sel { display: inline-flex; align-items: center; gap: 10px; width: 100%; min-width: 0; text-align: left; cursor: pointer; font: inherit; color: var(--tx);
    transition: border-color .15s, box-shadow .15s, background .15s; }
  .sel.input { height: 46px; padding: 0 14px; background: var(--bg); border: 1px solid var(--line-2); border-radius: 10px; font-size: 15px; }
  .sel.input.sm { height: 38px; padding: 0 12px; font-size: 13.5px; border-radius: 9px; }
  .sel.input:hover:not(:disabled) { border-color: var(--line-3); }
  .sel.input:focus-visible, .sel.input.open { outline: none; border-color: var(--red); box-shadow: 0 0 0 3px rgba(224, 52, 63, .18); }
  .sel.pill { width: auto; height: 26px; padding: 0 8px 0 10px; gap: 6px; border: 0; border-radius: 6px; font-size: 11.5px; font-weight: 600; }
  .sel.pill:focus-visible, .sel.pill.open { outline: none; box-shadow: 0 0 0 2px rgba(255, 255, 255, .18); }
  .sel:disabled { opacity: .45; cursor: not-allowed; }
  .val { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .val.ph { color: var(--tx-4); }
  .chev { flex: none; color: var(--tx-4); transition: transform .15s; }
  .pill .chev { color: currentColor; opacity: .7; }
  .open .chev { transform: rotate(180deg); }
  .sw { flex: none; width: 9px; height: 9px; border-radius: 3px; }
  .pop { position: fixed; z-index: 80; max-width: 360px; display: flex; flex-direction: column; background: var(--hover); border: 1px solid var(--line-2); border-radius: 12px;
    box-shadow: 0 24px 60px -18px var(--shade), 0 0 0 1px rgba(0, 0, 0, .3); animation: pop .12s ease-out; outline: none; }
  .pop.up { animation-name: popup; }
  @keyframes pop { from { opacity: 0; transform: translateY(-4px); } }
  @keyframes popup { from { opacity: 0; transform: translateY(4px); } }
  .opts { max-height: 300px; overflow-y: auto; padding: 6px; display: flex; flex-direction: column; gap: 2px; }
  .opt { display: flex; align-items: center; gap: 10px; min-height: 36px; padding: 0 10px; border-radius: 8px; font-size: 13.5px; color: var(--tx-1); cursor: pointer; }
  .opt[data-active="true"] { background: var(--line); color: var(--hi); }
  .opt[aria-selected="true"] { color: var(--hi); font-weight: 600; }
  .ol { flex: 1; min-width: 0; display: flex; flex-direction: column; padding: 6px 0; }
  .ol small { font-weight: 400; font-size: 11.5px; color: var(--tx-4); }
  .ck { flex: none; }
  .none { padding: 10px; font-size: 13px; color: var(--tx-4); }
  .foot { border-top: 1px solid var(--on); padding: 6px; }
</style>
