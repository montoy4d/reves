<script>
  // Campo de texto libre con sugerencias, con el estilo de Reves (reemplaza a <datalist>).
  import { tick } from 'svelte';
  let { value = $bindable(''), options = [], placeholder = '', id = undefined, size = 'md', label = undefined, mono = false, footer = null, oncommit = null } = $props();
  // oncommit: se llama al salir del campo o al elegir una sugerencia (para guardar solo).
  let committed = value;
  function commit() { if (oncommit && value !== committed) { committed = value; oncommit(value); } }
  let open = $state(false);
  let input = $state();
  let list = $state();
  let active = $state(-1);
  let pos = $state({ top: 0, left: 0, width: 0 });
  let shown = $derived(options.filter((o) => !value || o.toLowerCase().includes(value.toLowerCase())).filter((o) => o !== value));

  function show() {
    const r = input.getBoundingClientRect();
    pos = { top: r.bottom + 6, left: r.left, width: r.width };
    active = -1;
    open = true;
  }
  function pick(o) { value = o; open = false; commit(); }
  async function key(e) {
    if (!open && e.key === 'ArrowDown') { show(); return; }
    if (!open) return;
    if (e.key === 'Escape' && open) { e.preventDefault(); open = false; }
    else if (e.key === 'ArrowDown') { e.preventDefault(); active = Math.min(shown.length - 1, active + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); active = Math.max(-1, active - 1); }
    else if (e.key === 'Enter' && active >= 0 && shown[active]) { e.preventDefault(); pick(shown[active]); }
    await tick();
    list?.querySelector('[data-active="true"]')?.scrollIntoView({ block: 'nearest' });
  }
  function outside(e) { if (open && e.target !== input && !list?.contains(e.target)) open = false; }
</script>

<svelte:window onpointerdown={outside} onresize={() => (open = false)} onscrollcapture={(e) => open && !list?.contains(e.target) && (open = false)} />

<input bind:this={input} {id} class="input {size}" class:mono bind:value {placeholder} aria-label={label} autocomplete="off"
  onfocus={() => { committed = value; show(); }} onblur={commit} oninput={() => !open && show()} onkeydown={key} role="combobox" aria-expanded={open && (shown.length > 0 || !!footer)} aria-autocomplete="list" />

{#if open && (shown.length || footer)}
  <div bind:this={list} class="pop" style="left:{pos.left}px;top:{pos.top}px;width:{pos.width}px" role="listbox">
    {#if shown.length}
      <div class="opts">
        {#each shown as o, i}
          <div class="opt" role="option" aria-selected={i === active} data-active={i === active} tabindex="-1"
            onpointerenter={() => (active = i)} onpointerdown={(e) => { e.preventDefault(); pick(o); }} onkeydown={() => {}}>{o}</div>
        {/each}
      </div>
    {/if}
    {#if footer}<div class="foot" class:only={!shown.length}>{@render footer()}</div>{/if}
  </div>
{/if}

<style>
  .pop { position: fixed; z-index: 80; display: flex; flex-direction: column; background: var(--hover); border: 1px solid var(--line-2); border-radius: 12px;
    box-shadow: 0 24px 60px -18px var(--shade); animation: pop .12s ease-out; }
  @keyframes pop { from { opacity: 0; transform: translateY(-4px); } }
  .opts { max-height: 260px; overflow-y: auto; padding: 6px; display: flex; flex-direction: column; gap: 2px; }
  .opt { display: flex; align-items: center; min-height: 34px; padding: 0 10px; border-radius: 8px; font-size: 13.5px; color: var(--tx-1); cursor: pointer; }
  .opt[data-active="true"] { background: var(--line); color: var(--hi); }
  .foot { border-top: 1px solid var(--on); padding: 6px; }
  .foot.only { border-top: 0; }
</style>
