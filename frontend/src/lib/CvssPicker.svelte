<script>
  // Calculadora CVSS 4.0: métricas base y, si quieres, la madurez del exploit. También acepta pegar el vector.
  import Modal from './Modal.svelte';
  import { METRICS, DEFAULT, parse, vector, score, severityOf } from './cvss4.js';
  import { SEVERITY } from './labels.js';

  let { value = '', onapply, onclose } = $props();
  let m = $state({ ...DEFAULT, ...(parse(value) || {}) });
  let text = $state(parse(value) ? value : vector(m));
  let bad = $state(false);
  let s = $derived(score(m));
  let sev = $derived(severityOf(s));
  function set(k, v) { m[k] = v; text = vector(m); bad = false; }
  function typed() { const p = parse(text.trim()); bad = !p; if (p) m = p; }
</script>

<Modal cmd="reves cvss --4.0" title="Calcular CVSS 4.0" {onclose} width={760}>
  <div class="cv">
    <div class="sc" style="--c:{SEVERITY[sev].solid}">
      <b class="mono">{s.toFixed(1)}</b>
      <span><i></i>{SEVERITY[sev].label}</span>
      <small class="mono">{m.E && m.E !== 'X' ? 'CVSS-BT' : 'CVSS-B'}</small>
    </div>
    {#each METRICS as g}
      <div class="grp">
        <p class="gh">{g.group}</p>
        {#each g.items as mt}
          <div class="row">
            <span class="lb">{mt.label}<small class="mono">{mt.k}</small></span>
            <div class="seg" role="radiogroup" aria-label="{g.group}: {mt.label}">
              {#each mt.opts as [v, l]}
                <button type="button" role="radio" aria-checked={m[mt.k] === v} class:on={m[mt.k] === v} onclick={() => set(mt.k, v)}>{l}</button>
              {/each}
            </div>
          </div>
        {/each}
      </div>
    {/each}
    <div class="field"><label for="cvv">Vector</label>
      <input id="cvv" class="input mono" class:bad bind:value={text} oninput={typed} spellcheck="false" />
      {#if bad}<small class="err">Pega un vector CVSS 4.0 con las 11 métricas base, por ejemplo CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N</small>{/if}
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
  .cv { display: flex; flex-direction: column; gap: 14px; }
  .sc { display: flex; align-items: center; gap: 16px; padding: 14px 18px; border-radius: 12px; background: var(--sunk); border: 1px solid var(--line); }
  .sc b { font-size: 34px; font-weight: 600; line-height: 1; }
  .sc span { display: inline-flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 600; color: var(--tx-1); }
  .sc i { width: 10px; height: 10px; border-radius: 3px; background: var(--c); }
  .sc small { margin-left: auto; font-size: 11px; color: var(--tx-4); }
  .grp { display: flex; flex-direction: column; gap: 6px; }
  .gh { margin: 4px 0 2px; font-family: var(--mono); font-size: 10.5px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .row { display: grid; grid-template-columns: 210px 1fr; align-items: center; gap: 12px; }
  .lb { font-size: 13px; color: var(--tx-1); display: flex; align-items: baseline; gap: 8px; }
  .lb small { font-size: 10.5px; color: var(--tx-4); }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 9px; background: var(--sunk); border: 1px solid var(--line); }
  .seg button { flex: 1; height: 28px; border: 0; border-radius: 6px; background: none; color: var(--tx-3); font-size: 12.5px; cursor: pointer; }
  .seg button:hover { color: var(--hi); }
  .seg button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
  .bad { border-color: #8a3a40; }
  .err { color: #c0767c; font-size: 12px; margin-top: 6px; display: block; }
  .btns { display: flex; gap: 10px; }
  .sp { flex: 1; }
</style>
