<script>
  import Icon from '../../lib/Icon.svelte';
  import Select from '../../lib/Select.svelte';
  import { get, put } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let s = $state(null);
  $effect(() => { get('/settings').then((v) => (s = v)).catch(() => {}); });
  async function save(patch) {
    try { s = await put('/settings', patch); toast('Preferencia guardada.'); } catch (e) { toast(e.message, 'err'); }
  }
</script>

{#if s}
  <section class="card box">
    <div class="hd"><span class="ic"><Icon name="refresh" size={16} stroke="#e0343f" /></span>
      <div><h2>Re-test en proyectos de cliente</h2><p>Valores con los que nace cada proyecto nuevo. Cada proyecto puede cambiarlos en su edición.</p></div></div>
    <div class="row">
      <div class="tx"><b>Incluir re-test por defecto</b><small>Si tu servicio no incluye re-test, desactívalo y no aparecerá en las etapas.</small></div>
      <label class="sw"><input type="checkbox" checked={!!s.retest_default} onchange={(e) => save({ retest_default: e.target.checked ? 1 : 0 })} /><span class="track"><span></span></span></label>
    </div>
    <div class="row" class:off={!s.retest_default}>
      <div class="tx"><b>Días de gracia</b><small>Tiempo que tiene el cliente para pedir el re-test, contado desde la entrega del informe.</small></div>
      <div class="pick"><Select size="sm" value={s.retest_days} disabled={!s.retest_default} onchange={(v) => save({ retest_days: v })} options={[7, 15, 30, 45, 60, 90].map((d) => ({ value: d, label: `${d} días` }))} /></div>
    </div>
  </section>
{/if}

<style>
  .box { padding: 22px 24px; display: flex; flex-direction: column; gap: 6px; }
  .hd { display: flex; gap: 14px; align-items: flex-start; margin-bottom: 10px; }
  .ic { width: 34px; height: 34px; flex: none; display: grid; place-items: center; border-radius: 9px; background: var(--tint); border: 1px solid var(--tint-line); }
  h2 { margin: 2px 0 0; font-size: 16px; font-weight: 700; }
  .hd p { margin: 4px 0 0; font-size: 13px; color: var(--tx-3); }
  .row { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 14px 0; border-top: 1px solid var(--line); }
  .row.off .tx { opacity: .5; }
  .tx { display: flex; flex-direction: column; }
  .tx b { font-size: 14px; font-weight: 600; }
  .tx small { font-size: 12.5px; color: var(--tx-3); }
  .pick { width: 140px; flex: none; }
  .sw { position: relative; flex: none; cursor: pointer; }
  .sw input { position: absolute; opacity: 0; inset: 0; cursor: pointer; }
  .track { display: block; width: 40px; height: 22px; border-radius: 11px; background: var(--line-2); transition: background .15s; position: relative; }
  .track span { position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: var(--tx-1); transition: transform .15s; }
  .sw input:checked + .track { background: var(--red); }
  .sw input:checked + .track span { transform: translateX(18px); background: #fff; }
</style>
