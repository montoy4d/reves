<script>
  // Calculadora CVSS 3.1: se elige cada métrica o se pega el vector; el puntaje se ve al instante.
  import Modal from './Modal.svelte';
  import { METRICS, parse, vector, score, severityOf } from './cvss.js';
  import { SEVERITY } from './labels.js';

  let { value = '', onapply, onclose } = $props();
  const DEF = { AV: 'N', AC: 'L', PR: 'N', UI: 'N', S: 'U', C: 'N', I: 'N', A: 'N' };
  let m = $state({ ...DEF, ...(parse(value) || {}) });
  let text = $state(value || vector(m));
  let bad = $state(false);
  let s = $derived(score(m));
  let sev = $derived(severityOf(s));
  function set(k, v) { m[k] = v; text = vector(m); bad = false; }
  function typed() { const p = parse(text.trim()); bad = !p; if (p) m = p; }
</script>

<Modal cmd="reves cvss --3.1" title="Calcular CVSS" {onclose} width={720}>
  <div class="cv">
    <div class="sc" style="--c:{SEVERITY[sev].solid}">
      <b class="mono">{s.toFixed(1)}</b>
      <span><i></i>{SEVERITY[sev].label}</span>
    </div>
    <div class="grid">
      {#each METRICS as mt}
        <div class="row">
          <span class="lb">{mt.label}<small class="mono">{mt.k}</small></span>
          <div class="seg" role="radiogroup" aria-label={mt.label}>
            {#each mt.opts as [v, l]}
              <button type="button" role="radio" aria-checked={m[mt.k] === v} class:on={m[mt.k] === v} onclick={() => set(mt.k, v)}>{l}</button>
            {/each}
          </div>
        </div>
      {/each}
    </div>
    <div class="field"><label for="cvv">Vector</label>
      <input id="cvv" class="input mono" class:bad bind:value={text} oninput={typed} spellcheck="false" />
      {#if bad}<small class="err">Pega un vector CVSS 3.1 completo, por ejemplo CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H</small>{/if}
    </div>
    <div class="btns">
      {#if value}<button type="button" class="btn ghost sm" onclick={() => onapply('')}>Quitar CVSS</button>{/if}
      <span class="sp"></span>
      <button type="button" class="btn ghost sm" onclick={onclose}>Cancelar</button>
      <button type="button" class="btn sm" disabled={bad} onclick={() => onapply(vector(m))}>Aplicar {s.toFixed(1)}</button>
    </div>
  </div>
</Modal>

<style>
  .cv { display: flex; flex-direction: column; gap: 16px; }
  .sc { display: flex; align-items: center; gap: 16px; padding: 14px 18px; border-radius: 12px; background: #101014; border: 1px solid var(--line); }
  .sc b { font-size: 34px; font-weight: 600; line-height: 1; }
  .sc span { display: inline-flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 600; color: #d4d4da; }
  .sc i { width: 10px; height: 10px; border-radius: 3px; background: var(--c); }
  .grid { display: flex; flex-direction: column; gap: 8px; }
  .row { display: grid; grid-template-columns: 200px 1fr; align-items: center; gap: 12px; }
  .lb { font-size: 13px; color: #c9c9cf; display: flex; align-items: baseline; gap: 8px; }
  .lb small { font-size: 10.5px; color: var(--tx-4); }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 9px; background: #0f0f13; border: 1px solid var(--line); }
  .seg button { flex: 1; height: 28px; border: 0; border-radius: 6px; background: none; color: var(--tx-3); font-size: 12.5px; cursor: pointer; }
  .seg button:hover { color: #fff; }
  .seg button.on { background: #24242b; color: #fff; font-weight: 600; box-shadow: inset 0 0 0 1px #34343c; }
  .bad { border-color: #8a3a40; }
  .err { color: #c0767c; font-size: 12px; margin-top: 6px; display: block; }
  .btns { display: flex; gap: 10px; }
  .sp { flex: 1; }
</style>
