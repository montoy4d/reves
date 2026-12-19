<script>
  // Calendario propio de Reves. value en formato AAAA-MM-DD (o vacío).
  import { tick } from 'svelte';
  let { value = $bindable(''), id = undefined, placeholder = 'Elegir fecha', size = 'md', label = undefined, min = '', max = '', onchange = () => {} } = $props();
  // Fuera de rango: por ejemplo, un fin anterior al inicio no se puede elegir.
  const allowed = (v) => (!min || v >= min) && (!max || v <= max);

  import { loc } from './i18n.js';
  const EN = loc() === 'en';
  const MONTHS = EN ? ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
    : ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  const DAYS = EN ? ['mo', 'tu', 'we', 'th', 'fr', 'sa', 'su'] : ['lu', 'ma', 'mi', 'ju', 'vi', 'sá', 'do'];
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const parse = (s) => (s ? new Date(s + 'T00:00:00') : null);
  const todayIso = iso(new Date());

  let open = $state(false);
  let btn = $state();
  let pop = $state();
  let view = $state(new Date());
  let focus = $state(todayIso);
  let pos = $state({ top: 0, left: 0, up: false });
  let mode = $state('days'); // 'days' | 'months'

  let label_ = $derived.by(() => {
    const d = parse(value);
    return d ? `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}` : '';
  });
  let weeks = $derived.by(() => {
    const y = view.getFullYear(), m = view.getMonth();
    const first = new Date(y, m, 1);
    const start = new Date(y, m, 1 - ((first.getDay() + 6) % 7));
    return Array.from({ length: 6 }, (_, w) => Array.from({ length: 7 }, (_, d) => {
      const day = new Date(start.getFullYear(), start.getMonth(), start.getDate() + w * 7 + d);
      return { iso: iso(day), n: day.getDate(), out: day.getMonth() !== m, wk: d > 4 };
    }));
  });

  async function show() {
    const r = btn.getBoundingClientRect();
    const h = 360;
    const up = r.bottom + h > window.innerHeight && r.top > h;
    pos = { top: up ? r.top - 8 : r.bottom + 8, left: Math.min(r.left, window.innerWidth - 312), up };
    const d = parse(value) || (min && min > todayIso ? parse(min) : new Date());
    view = new Date(d.getFullYear(), d.getMonth(), 1);
    focus = value || todayIso;
    mode = 'days';
    open = true;
    await tick();
    pop?.querySelector('[data-focus="true"]')?.focus();
  }
  function hide(refocus = true) { open = false; if (refocus) btn?.focus(); }
  function pick(v) { if (!allowed(v)) return; value = v; onchange(v); hide(); }
  function shift(months) { view = new Date(view.getFullYear(), view.getMonth() + months, 1); }
  async function move(days) {
    const d = parse(focus);
    d.setDate(d.getDate() + days);
    focus = iso(d);
    if (d.getMonth() !== view.getMonth() || d.getFullYear() !== view.getFullYear()) view = new Date(d.getFullYear(), d.getMonth(), 1);
    await tick();
    pop?.querySelector('[data-focus="true"]')?.focus();
  }
  function key(e) {
    const map = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };
    if (e.key === 'Escape') { e.preventDefault(); hide(); }
    else if (mode === 'days' && map[e.key]) { e.preventDefault(); move(map[e.key]); }
    else if (mode === 'days' && e.key === 'PageUp') { e.preventDefault(); shift(-1); }
    else if (mode === 'days' && e.key === 'PageDown') { e.preventDefault(); shift(1); }
  }
  function outside(e) { if (open && !btn.contains(e.target) && !pop?.contains(e.target)) hide(false); }
</script>

<svelte:window onpointerdown={outside} onresize={() => open && hide(false)} onscrollcapture={(e) => open && !pop?.contains(e.target) && hide(false)} />

<button bind:this={btn} {id} type="button" class="dp {size}" class:open aria-label={label} aria-haspopup="dialog" onclick={() => (open ? hide() : show())}>
  <svg class="cal" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4" /></svg>
  <span class="val mono" class:ph={!label_}>{label_ || placeholder}</span>
  {#if value}<span class="clr" role="button" tabindex="-1" aria-label="Quitar fecha" onclick={(e) => { e.stopPropagation(); value = ''; onchange(''); }} onkeydown={() => {}}>
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18" /></svg></span>{/if}
</button>

{#if open}
  <div bind:this={pop} class="pop" class:up={pos.up} role="dialog" aria-label="Calendario" tabindex="-1" onkeydown={key}
    style="left:{pos.left}px;{pos.up ? `bottom:${window.innerHeight - pos.top}px` : `top:${pos.top}px`}">
    <div class="hd">
      <button type="button" class="nav" onclick={() => (mode === 'days' ? shift(-1) : (view = new Date(view.getFullYear() - 1, view.getMonth(), 1)))} aria-label="Anterior">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M15 6l-6 6 6 6" /></svg></button>
      <button type="button" class="title" onclick={() => (mode = mode === 'days' ? 'months' : 'days')}>
        {#if mode === 'days'}<b>{MONTHS[view.getMonth()]}</b> <span class="mono">{view.getFullYear()}</span>{:else}<span class="mono">{view.getFullYear()}</span>{/if}
      </button>
      <button type="button" class="nav" onclick={() => (mode === 'days' ? shift(1) : (view = new Date(view.getFullYear() + 1, view.getMonth(), 1)))} aria-label="Siguiente">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6" /></svg></button>
    </div>
    {#if mode === 'days'}
      <div class="grid dow">{#each DAYS as d}<span>{d}</span>{/each}</div>
      <div class="grid">
        {#each weeks as w}{#each w as d}
          <button type="button" class="day" class:out={d.out} class:wk={d.wk} class:today={d.iso === todayIso} class:sel={d.iso === value} class:off={!allowed(d.iso)} disabled={!allowed(d.iso)}
            data-focus={d.iso === focus} tabindex={d.iso === focus ? 0 : -1} onclick={() => pick(d.iso)} aria-label={d.iso}>{d.n}</button>
        {/each}{/each}
      </div>
    {:else}
      <div class="months">
        {#each MONTHS as m, i}
          <button type="button" class="mo" class:sel={i === view.getMonth()} onclick={() => { view = new Date(view.getFullYear(), i, 1); mode = 'days'; }}>{m.slice(0, 3)}</button>
        {/each}
      </div>
    {/if}
    <div class="ft">
      <button type="button" class="lnk" disabled={!allowed(todayIso)} onclick={() => pick(todayIso)}>Hoy</button>
      {#if value}<button type="button" class="lnk" onclick={() => { value = ''; onchange(''); hide(); }}>Quitar fecha</button>{/if}
    </div>
  </div>
{/if}

<style>
  .dp { display: inline-flex; align-items: center; gap: 10px; width: 100%; min-width: 0; text-align: left; cursor: pointer; font: inherit; color: var(--tx);
    height: 46px; padding: 0 12px 0 14px; background: var(--bg); border: 1px solid var(--line-2); border-radius: 10px; transition: border-color .15s, box-shadow .15s; }
  .dp.sm { height: 38px; border-radius: 9px; padding: 0 10px 0 12px; font-size: 13.5px; }
  .dp:hover { border-color: var(--line-3); }
  .dp:focus-visible, .dp.open { outline: none; border-color: var(--red); box-shadow: 0 0 0 3px rgba(224, 52, 63, .18); }
  .cal { flex: none; color: var(--tx-4); }
  .open .cal { color: var(--red); }
  .val { flex: 1; font-size: 14px; letter-spacing: .3px; }
  .val.ph { color: var(--tx-4); font-family: var(--sans); letter-spacing: 0; }
  .clr { width: 24px; height: 24px; border-radius: 6px; display: grid; place-items: center; color: var(--tx-4); }
  .clr:hover { background: var(--raise); color: var(--hi); }
  .pop { position: fixed; z-index: 90; width: 296px; padding: 12px; display: flex; flex-direction: column; gap: 8px; background: var(--hover); border: 1px solid var(--line-2);
    border-radius: 14px; box-shadow: 0 30px 70px -20px var(--shade); animation: pop .12s ease-out; outline: none; }
  .pop.up { animation-name: popup; }
  @keyframes pop { from { opacity: 0; transform: translateY(-4px); } }
  @keyframes popup { from { opacity: 0; transform: translateY(4px); } }
  .hd { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
  .nav { width: 32px; height: 32px; border-radius: 8px; display: grid; place-items: center; background: none; border: 1px solid transparent; color: var(--tx-3); cursor: pointer; }
  .nav:hover { border-color: var(--line-2); color: var(--hi); background: var(--raise); }
  .title { flex: 1; height: 32px; border-radius: 8px; background: none; border: 0; color: var(--tx); cursor: pointer; font-size: 14px; }
  .title:hover { background: var(--raise); }
  .title b { text-transform: capitalize; font-weight: 700; }
  .title span { color: var(--tx-3); margin-left: 4px; }
  .grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 2px; }
  .dow span { text-align: center; font-family: var(--mono); font-size: 10.5px; text-transform: uppercase; color: var(--tx-4); padding: 4px 0; }
  .day { height: 34px; border-radius: 8px; border: 1px solid transparent; background: none; color: var(--tx-1); font-family: var(--mono); font-size: 13px; cursor: pointer; position: relative; }
  .day:hover { background: var(--line); color: var(--hi); }
  .day:focus-visible { outline: none; border-color: var(--tx-5); }
  .day.wk { color: #9a9aa3; }
  .day.out { color: #45454d; }
  .day.today { color: var(--red-2); font-weight: 600; }
  .day.today::after { content: ''; position: absolute; left: 50%; bottom: 5px; width: 4px; height: 4px; margin-left: -2px; border-radius: 50%; background: var(--red); }
  .day.sel { background: var(--red); color: var(--hi); font-weight: 600; }
  .day.sel::after { background: #fff; }
  .months { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; padding: 4px 0; }
  .mo { height: 44px; border-radius: 9px; border: 1px solid transparent; background: none; color: var(--tx-1); font-size: 13px; text-transform: capitalize; cursor: pointer; }
  .mo:hover { background: var(--line); color: var(--hi); }
  .mo.sel { border-color: var(--red); color: var(--hi); background: rgba(224, 52, 63, .12); }
  .ft { display: flex; justify-content: space-between; padding-top: 8px; border-top: 1px solid var(--on); }
  .lnk { background: none; border: 0; padding: 4px 6px; border-radius: 6px; font-size: 12.5px; color: var(--tx-3); cursor: pointer; }
  .lnk:hover { color: var(--hi); background: var(--raise); }
  .lnk:first-child { color: var(--red-2); }
  .day.off { opacity: .22; cursor: not-allowed; text-decoration: line-through; text-decoration-color: rgba(255,255,255,.25); }
  .day.off:hover { background: none; }
  .lnk:disabled { opacity: .35; cursor: not-allowed; }
</style>
