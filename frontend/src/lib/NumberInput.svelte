<script>
  // Número con botones − / + propios (sin las flechas del sistema).
  let { value = $bindable(0), min = 0, max = 9999, step = 1, label = undefined, size = 'sm', full = false, onchange = () => {} } = $props();
  function set(v) {
    const n = Math.min(max, Math.max(min, Math.round(Number.isFinite(+v) ? +v : min)));
    value = n;
    onchange(n);
  }
  function key(e) {
    if (e.key === 'ArrowUp') { e.preventDefault(); set(value + step); }
    if (e.key === 'ArrowDown') { e.preventDefault(); set(value - step); }
  }
</script>

<div class="num {size}" class:full>
  <button type="button" onclick={() => set(value - step)} disabled={value <= min} aria-label="Menos">
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M5 12h14" /></svg>
  </button>
  <input type="number" inputmode="numeric" {min} {max} value={value} aria-label={label} onchange={(e) => set(e.target.value)} onkeydown={key} />
  <button type="button" onclick={() => set(value + step)} disabled={value >= max} aria-label="Más">
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M12 5v14M5 12h14" /></svg>
  </button>
</div>

<style>
  .num { display: inline-flex; align-items: stretch; height: 38px; border: 1px solid var(--line-2); border-radius: 9px; background: var(--bg); overflow: hidden; transition: border-color .15s, box-shadow .15s; }
  .num.md { height: 46px; border-radius: 10px; }
  .num.full { display: flex; width: 100%; }
  .num.full input { flex: 1; width: auto; min-width: 0; }
  .num.md button { width: 40px; }
  .num:focus-within { border-color: var(--red); box-shadow: 0 0 0 3px rgba(224, 52, 63, .18); }
  button { width: 32px; display: grid; place-items: center; background: none; border: 0; color: var(--tx-3); cursor: pointer; transition: background .15s, color .15s; }
  button:hover:not(:disabled) { background: var(--raise); color: var(--hi); }
  button:disabled { opacity: .3; cursor: default; }
  input { width: 44px; text-align: center; background: none; border: 0; border-left: 1px solid var(--raise); border-right: 1px solid var(--raise); font-family: var(--mono); font-size: 13.5px; color: var(--tx); outline: none; }
</style>
