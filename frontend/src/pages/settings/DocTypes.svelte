<script>
  import Icon from '../../lib/Icon.svelte';
  import Select from '../../lib/Select.svelte';
  import { cat, loadCatalog, GROUPS } from '../../lib/catalog.svelte.js';
  import { post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let name = $state('');
  const groupOpts = Object.entries(GROUPS).map(([k, v]) => ({ value: k, label: v }));

  async function patch(t, body) {
    try { await api('PATCH', `/catalog/doc_type/${t.id}`, body); await loadCatalog(); } catch (ex) { toast(ex.message, 'err'); await loadCatalog(); }
  }
  async function add(e) {
    e.preventDefault();
    if (!name.trim()) return;
    try { await post('/catalog/doc_type', { name, grp: 'legal' }); name = ''; await loadCatalog(); } catch (ex) { toast(ex.message, 'err'); }
  }
  async function del(t) {
    try { await api('DELETE', `/catalog/doc_type/${t.id}`); await loadCatalog(); toast(`«${t.name}» eliminado.`); } catch (ex) { toast(ex.message, 'err'); }
  }
  async function move(i, d) {
    const ids = cat.doc_type.map((x) => x.id);
    [ids[i], ids[i + d]] = [ids[i + d], ids[i]];
    await api('PUT', '/catalog/doc_type/order', { ids }); await loadCatalog();
  }
</script>

<section class="card box">
  <div class="hd"><span class="ic"><Icon name="file" size={16} stroke="#e0343f" /></span>
    <div><h2>Tipos de documento <small class="mono">· {cat.doc_type.length}</small></h2>
      <p>Los que marques como obligatorios deben estar firmados para pasar a Ejecución. Los que venzan muestran su vigencia y avisan antes de la fecha.</p></div></div>
  <div class="head"><span>Nombre</span><span>Grupo</span><span>Obligatorio</span><span>Vence</span><span></span></div>
  {#each cat.doc_type as t, i (t.id)}
    <div class="r">
      <input class="nm" value={t.name} aria-label="Nombre" onblur={(e) => e.target.value.trim() && e.target.value.trim() !== t.name && patch(t, { name: e.target.value })} onkeydown={(e) => e.key === 'Enter' && e.target.blur()} />
      <Select size="sm" value={t.grp} options={groupOpts} label="Grupo" onchange={(v) => patch(t, { grp: v })} />
      <label class="sw"><input type="checkbox" checked={t.required} onchange={(e) => patch(t, { required: e.target.checked })} aria-label="Obligatorio para ejecutar" /><span class="track"><span></span></span></label>
      <label class="sw"><input type="checkbox" checked={t.expires} onchange={(e) => patch(t, { expires: e.target.checked })} aria-label="Tiene vencimiento" /><span class="track"><span></span></span></label>
      <span class="acts">
        <button class="icon-btn" disabled={i === 0} onclick={() => move(i, -1)} aria-label="Subir"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 15l6-6 6 6" /></svg></button>
        <button class="icon-btn" disabled={i === cat.doc_type.length - 1} onclick={() => move(i, 1)} aria-label="Bajar"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 9l6 6 6-6" /></svg></button>
        <button class="icon-btn danger" onclick={() => del(t)} aria-label="Eliminar"><Icon name="trash" size={14} /></button>
      </span>
    </div>
  {/each}
  <form class="add" onsubmit={add}>
    <input class="input sm" bind:value={name} placeholder="Contrato marco, Acta de inicio, Póliza…" aria-label="Nuevo tipo de documento" />
    <button class="btn sm" disabled={!name.trim()}><Icon name="plus" size={14} width={2.4} />Agregar</button>
  </form>
</section>

<style>
  .box { padding: 22px 24px; display: flex; flex-direction: column; gap: 10px; }
  .hd { display: flex; gap: 14px; align-items: flex-start; margin-bottom: 6px; }
  .ic { width: 34px; height: 34px; flex: none; display: grid; place-items: center; border-radius: 9px; background: #1a1215; border: 1px solid #3a2a2d; }
  h2 { margin: 2px 0 0; font-size: 16px; font-weight: 700; }
  h2 small { font-weight: 400; font-size: 12.5px; color: var(--tx-4); }
  .hd p { margin: 4px 0 0; font-size: 13px; color: var(--tx-3); max-width: 640px; }
  .head, .r { display: grid; grid-template-columns: minmax(0, 1fr) 150px 96px 70px 108px; gap: 12px; align-items: center; }
  .head { font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); padding: 0 10px; }
  .r { padding: 6px 0; border-top: 1px dashed #24242a; }
  .nm { min-width: 0; height: 34px; padding: 0 10px; border-radius: 8px; border: 1px solid transparent; background: none; font-size: 14px; color: var(--tx); }
  .nm:hover { border-color: var(--line); }
  .nm:focus { outline: none; border-color: var(--red); background: var(--bg); }
  .acts { display: flex; justify-content: flex-end; gap: 2px; }
  .icon-btn:disabled { opacity: .3; cursor: default; }
  .add { display: flex; gap: 8px; padding-top: 12px; margin-top: 4px; border-top: 1px solid var(--line); }
  .add .input { flex: 1; }
  .sw { position: relative; width: 40px; cursor: pointer; }
  .sw input { position: absolute; opacity: 0; inset: 0; cursor: pointer; margin: 0; }
  .track { display: block; width: 40px; height: 22px; border-radius: 11px; background: #2a2a31; transition: background .15s; position: relative; }
  .track span { position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: #c9c9cf; transition: transform .15s; }
  .sw input:checked + .track { background: var(--red); }
  .sw input:checked + .track span { transform: translateX(18px); background: #fff; }
  .sw input:focus-visible + .track { box-shadow: 0 0 0 3px rgba(224, 52, 63, .3); }
  @media (max-width: 900px) { .head { display: none; } .r { grid-template-columns: 1fr 1fr; } }
</style>
