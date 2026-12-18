<script>
  import Icon from './Icon.svelte';
  let { code, confirmed = $bindable(false) } = $props();
  let copied = $state(false);
  let groups = $derived(code.split('-'));

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      copied = true;
      setTimeout(() => (copied = false), 1800);
    } catch {}
  }
  function download() {
    const text = `Reves · Clave de recuperación\n\n${code}\n\nGuárdala fuera de este equipo. Es la única forma de recuperar tus datos si olvidas la contraseña maestra.\n`;
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/plain' }));
    a.download = 'reves-clave-de-recuperacion.txt';
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
</script>

<div class="rk">
  <div class="code" aria-label="Clave de recuperación">
    {#each groups as g, i}<span><i>{String(i + 1).padStart(2, '0')}</i>{g}</span>{/each}
  </div>
  <div class="acts">
    <button type="button" class="btn ghost sm" onclick={copy}><Icon name={copied ? 'check' : 'copy'} size={15} />{copied ? 'Copiada' : 'Copiar'}</button>
    <button type="button" class="btn ghost sm" onclick={download}><Icon name="download" size={15} />Descargar .txt</button>
  </div>
  <label class="ok">
    <input type="checkbox" bind:checked={confirmed} />
    <span>Guardé la clave en un lugar seguro, fuera de este equipo.</span>
  </label>
</div>

<style>
  .rk { display: flex; flex-direction: column; gap: 16px; }
  .code { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; padding: 16px; border-radius: 12px;
    background: #0b0b0e; border: 1px dashed #3a2a2d; }
  .code span { position: relative; display: flex; align-items: center; justify-content: center; height: 44px;
    font-family: var(--mono); font-size: 16px; font-weight: 600; letter-spacing: 1.5px; color: #fff;
    background: #141418; border: 1px solid var(--line); border-radius: 8px; }
  .code i { position: absolute; top: 3px; left: 6px; font-style: normal; font-size: 9px; color: var(--tx-4); letter-spacing: 0; font-weight: 400; }
  .acts { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .ok { display: flex; gap: 10px; align-items: flex-start; font-size: 13.5px; color: #c9c9cf; cursor: pointer; }
  .ok input { margin-top: 3px; accent-color: var(--red); width: 16px; height: 16px; }
</style>
