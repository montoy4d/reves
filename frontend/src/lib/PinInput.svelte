<script>
  // Seis casillas para el PIN. Acepta pegar, borrar y flechas.
  let { value = $bindable(''), oncomplete = () => {}, autofocus = false, error = false, label = 'PIN' } = $props();
  const LEN = 6;
  let boxes = $state([]);
  let digits = $derived(Array.from({ length: LEN }, (_, i) => value[i] || ''));

  $effect(() => {
    if (autofocus) boxes[0]?.focus();
  });

  function set(str) {
    value = str.replace(/\D/g, '').slice(0, LEN);
    if (value.length === LEN) oncomplete(value);
  }
  function onInput(i, e) {
    const d = e.target.value.replace(/\D/g, '');
    if (!d) { e.target.value = digits[i]; return; }
    const arr = [...digits];
    if (d.length > 1) { set(value.slice(0, i) + d); boxes[Math.min(value.length, LEN - 1)]?.focus(); return; }
    arr[i] = d;
    set(arr.join('').slice(0, LEN));
    e.target.value = d;
    if (i < LEN - 1) boxes[i + 1]?.focus();
  }
  function onKey(i, e) {
    if (e.key === 'Backspace') {
      e.preventDefault();
      const idx = digits[i] ? i : Math.max(0, i - 1);
      value = value.slice(0, idx);
      boxes[idx]?.focus();
    } else if (e.key === 'ArrowLeft' && i > 0) boxes[i - 1].focus();
    else if (e.key === 'ArrowRight' && i < LEN - 1) boxes[i + 1].focus();
  }
  function onPaste(e) {
    e.preventDefault();
    set((e.clipboardData?.getData('text') || ''));
    boxes[Math.min(value.length, LEN - 1)]?.focus();
  }
  export function clear() {
    value = '';
    boxes[0]?.focus();
  }
</script>

<div class="pin" class:error role="group" aria-label={label}>
  {#each digits as d, i}
    <input
      bind:this={boxes[i]}
      class:filled={d}
      type="text"
      inputmode="numeric"
      autocomplete="one-time-code"
      name="reves-pin-{i}"
      data-lpignore="true"
      data-1p-ignore
      spellcheck="false"
      maxlength="6"
      value={d}
      aria-label="{label}, dígito {i + 1}"
      oninput={(e) => onInput(i, e)}
      onkeydown={(e) => onKey(i, e)}
      onpaste={onPaste}
      onfocus={(e) => e.target.select()}
    />
  {/each}
</div>

<style>
  .pin { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; }
  input {
    -webkit-text-security: disc;
    height: 58px; width: 100%; text-align: center;
    background: var(--bg); border: 1px solid var(--line-2); border-radius: 12px;
    font-family: var(--mono); font-size: 22px; color: var(--tx);
    transition: border-color .15s, box-shadow .15s, background .15s;
  }
  input:focus { outline: none; border-color: var(--red); box-shadow: 0 0 0 3px rgba(224, 52, 63, .18); }
  input.filled { background: var(--hover); border-color: var(--line-3); }
  .error input { border-color: rgba(224, 52, 63, .6); animation: shake .35s; }
  @keyframes shake { 25% { transform: translateX(-4px); } 75% { transform: translateX(4px); } }
</style>
