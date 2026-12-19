<script>
  import { loc } from '../../lib/i18n.js';
  // Biblioteca de hallazgos: textos reutilizables que se copian a un proyecto con un clic.
  import Icon from '../../lib/Icon.svelte';
  import Select from '../../lib/Select.svelte';
  import Combobox from '../../lib/Combobox.svelte';
  import Modal from '../../lib/Modal.svelte';
  import MdField from '../../lib/MdField.svelte';
  import CvssPicker from '../../lib/CvssPicker.svelte';
  import { SEVERITY } from '../../lib/labels.js';
  import { CWES } from '../../lib/cwe.js';
  import { get, post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  const base = '/library/findings';
  let items = $state(null);
  let sel = $state(null);
  let d = $state(null);
  let q = $state('');
  let adding = $state(false);
  let nt = $state('');
  let cvssOpen = $state(false);
  let confirmDel = $state(false);
  const sevOpts = Object.entries(SEVERITY).map(([k, v]) => ({ value: k, label: v.label, color: v.solid }));

  async function load(keep = sel) {
    items = (await get(`${base}?lang=${loc()}`)).items;
    pick(keep && items.some((t) => t.id === keep) ? keep : items[0]?.id || null);
  }
  function pick(id) {
    sel = id;
    const t = items.find((x) => x.id === id);
    d = t ? { ...t } : null;
  }
  $effect(() => { load(); });

  async function save(fields) {
    try {
      const t = await api('PATCH', `${base}/${d.id}`, fields);
      if (d?.id === t.id) for (const k of [...Object.keys(fields), 'severity', 'cvss_score', 'updated_at']) d[k] = t[k];
      items = (await get(`${base}?lang=${loc()}`)).items;
    } catch (e) { toast(e.message, 'err'); }
  }
  async function create(e) {
    e.preventDefault();
    try { const t = await post(base, { title: nt, severity: 'media' }); adding = false; nt = ''; await load(t.id); }
    catch (ex) { toast(ex.message, 'err'); }
  }
  async function remove() {
    await api('DELETE', `${base}/${d.id}`); confirmDel = false; await load(null); toast('Plantilla eliminada. Los hallazgos ya creados con ella no cambian.');
  }
  const changed = (k) => d && d[k] !== items.find((x) => x.id === d.id)?.[k];
  let shown = $derived((items || []).filter((t) => !q.trim() || (t.title + ' ' + t.cwe).toLowerCase().includes(q.trim().toLowerCase())));
</script>

{#if items}
  <div class="ly">
    <aside class="card side">
      <div class="sh">
        <div class="srch"><Icon name="search" size={15} /><input class="input" bind:value={q} placeholder="Buscar" aria-label="Buscar en la biblioteca" /></div>
        <button class="btn sm" onclick={() => (adding = true)} aria-label="Nueva plantilla"><Icon name="plus" size={15} width={2.4} /></button>
      </div>
      <div class="list">
        {#each shown as t (t.id)}
          <button class="it" class:on={sel === t.id} onclick={() => pick(t.id)}>
            <span class="sevb" style="background:{SEVERITY[t.severity].solid}"></span>
            <span class="tx">
              <b>{t.title}</b>
              <span class="l2 mono">{t.cvss_score != null ? t.cvss_score.toFixed(1) + ' · ' : ''}{SEVERITY[t.severity].label}{t.uses ? ` · usada ${t.uses} ${t.uses === 1 ? 'vez' : 'veces'}` : ''}</span>
            </span>
          </button>
        {:else}
          <p class="none">{items.length ? 'Nada coincide con la búsqueda.' : 'Sin plantillas. Crea una o guarda un hallazgo desde su detalle.'}</p>
        {/each}
      </div>
    </aside>

    {#if d}
      <section class="card det">
        <div class="dh">
          <span class="code mono"><Icon name="book" size={13} />plantilla</span>
          <input class="title" bind:value={d.title} onblur={() => changed('title') && d.title.trim() && save({ title: d.title })} aria-label="Título de la plantilla" />
          <button class="icon-btn danger" onclick={() => (confirmDel = true)} aria-label="Eliminar plantilla"><Icon name="trash" size={15} /></button>
        </div>
        <div class="g3">
          <div class="field"><span class="lb">Severidad</span>
            {#if d.cvss_vector}<div class="ro"><i style="background:{SEVERITY[d.severity].solid}"></i>{SEVERITY[d.severity].label}<small>según CVSS</small></div>
            {:else}<Select bind:value={d.severity} options={sevOpts} onchange={(v) => save({ severity: v })} />{/if}</div>
          <div class="field"><span class="lb">CVSS 4.0 <span class="opt">de referencia</span></span>
            <button class="cvb" onclick={() => (cvssOpen = true)}>
              {#if d.cvss_vector}<b class="mono">{d.cvss_score.toFixed(1)}</b><span class="mono">{d.cvss_vector.replace(/^CVSS:4\.0\//, '')}</span>
              {:else}<span class="ph">Calcular</span>{/if}<Icon name="sliders" size={14} />
            </button></div>
          <div class="field"><label for="lc">Debilidad (CWE)</label>
            <Combobox id="lc" bind:value={d.cwe} options={CWES} placeholder="CWE-639 · IDOR" oncommit={(v) => save({ cwe: v })} /></div>
        </div>
        <MdField label="Descripción" bind:value={d.description} placeholder="Qué es la vulnerabilidad, en general." onsave={(v) => save({ description: v })} />
        <MdField label="Pasos para reproducir" hint="guía" bind:value={d.steps} rows={4} placeholder={'1. …\n2. …'} onsave={(v) => save({ steps: v })} />
        <div class="g2">
          <MdField label="Impacto" bind:value={d.impact} rows={4} onsave={(v) => save({ impact: v })} />
          <MdField label="Recomendación" bind:value={d.recommendation} rows={4} onsave={(v) => save({ recommendation: v })} />
        </div>
        <MdField label="Referencias" bind:value={d.refs} rows={3} onsave={(v) => save({ refs: v })} />
        <p class="foot"><Icon name="info" size={14} />Al usarla en un proyecto se copia el texto: lo que cambies allí no toca la plantilla, y lo que cambies aquí no toca hallazgos ya creados.</p>
      </section>
    {/if}
  </div>
{/if}

{#if adding}
  <Modal cmd="reves add --plantilla" title="Nueva plantilla de hallazgo" onclose={() => (adding = false)} width={520}>
    <form class="nf" onsubmit={create}>
      <div class="field"><label for="ntt">Título</label><input id="ntt" class="input" bind:value={nt} placeholder="Subida de archivos sin validar" required /></div>
      <div class="btns"><button type="button" class="btn ghost sm" onclick={() => (adding = false)}>Cancelar</button><button class="btn sm" disabled={!nt.trim()}>Crear plantilla</button></div>
    </form>
  </Modal>
{/if}
{#if cvssOpen && d}<CvssPicker value={d.cvss_vector} onclose={() => (cvssOpen = false)} onapply={(v) => { cvssOpen = false; save({ cvss_vector: v }); }} />{/if}
{#if confirmDel && d}
  <Modal cmd="reves rm --plantilla" title="Eliminar plantilla" onclose={() => (confirmDel = false)} width={460}>
    <p class="warnp">Se eliminará «{d.title}» de tu biblioteca. Los hallazgos que ya creaste con ella se quedan como están.</p>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = false)}>Cancelar</button><button class="btn sm" onclick={remove}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}

<style>
  .ly { display: grid; grid-template-columns: 340px minmax(0, 1fr); gap: 20px; align-items: stretch; }
  .side { padding: 8px; display: flex; flex-direction: column; gap: 6px; min-height: 600px; }
  .sh { display: flex; gap: 8px; padding: 4px 4px 6px; }
  .sh .btn { width: 46px; justify-content: center; padding: 0; flex: none; }
  .srch { position: relative; flex: 1; }
  .srch :global(svg) { position: absolute; left: 14px; top: 50%; transform: translateY(-50%); color: var(--tx-4); pointer-events: none; }
  .srch .input { padding-left: 40px; }
  .list { display: flex; flex-direction: column; gap: 2px; }
  .it { display: flex; align-items: center; gap: 12px; padding: 10px 12px 10px 10px; border-radius: 10px; border: 1px solid transparent; background: none; text-align: left; cursor: pointer; color: var(--tx); }
  .it:hover { background: var(--card-2); }
  .it.on { background: var(--raise); border-color: var(--line-2); }
  .sevb { width: 4px; align-self: stretch; border-radius: 3px; flex: none; }
  .tx { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .tx b { font-size: 13.5px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .l2 { font-size: 11px; color: var(--tx-4); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .none { margin: 0; padding: 26px 16px; text-align: center; font-size: 13px; color: var(--tx-4); }
  .det { padding: 22px 24px; display: flex; flex-direction: column; gap: 18px; }
  .dh { display: flex; align-items: center; gap: 12px; }
  .code { display: inline-flex; align-items: center; gap: 6px; font-size: 11.5px; padding: 4px 8px; border-radius: 6px; background: var(--raise); border: 1px solid var(--line-2); color: var(--tx-1); flex: none; }
  .title { flex: 1; min-width: 0; background: none; border: 0; border-bottom: 1px solid transparent; outline: none; font-size: 21px; font-weight: 800; letter-spacing: -.4px; color: var(--tx); padding: 4px 0; }
  .title:focus { border-bottom-color: var(--line-2); }
  .g3 { display: grid; grid-template-columns: 1fr 1.6fr 1.2fr; gap: 14px; }
  .g2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .opt { font-weight: 400; color: var(--tx-4); font-size: 12px; margin-left: 4px; }
  .ro { display: flex; align-items: center; gap: 8px; height: 46px; padding: 0 14px; border-radius: 10px; border: 1px solid var(--line); background: var(--sunk); font-size: 14px; }
  .ro i { width: 9px; height: 9px; border-radius: 3px; }
  .ro small { margin-left: auto; font-size: 11px; color: var(--tx-4); }
  .cvb { display: flex; align-items: center; gap: 10px; width: 100%; height: 46px; padding: 0 14px; border-radius: 10px; border: 1px solid var(--line-2); background: var(--bg); color: var(--tx); cursor: pointer; text-align: left; }
  .cvb:hover { border-color: var(--line-3); }
  .cvb b { font-size: 16px; }
  .cvb span { flex: 1; min-width: 0; font-size: 11px; color: var(--tx-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .cvb .ph { font-family: var(--sans); font-size: 14px; color: var(--tx-4); }
  .cvb :global(svg) { flex: none; color: var(--tx-4); }
  .foot { margin: 0; display: flex; gap: 8px; align-items: flex-start; padding-top: 14px; border-top: 1px solid var(--line); font-size: 12.5px; color: var(--tx-4); }
  .foot :global(svg) { flex: none; margin-top: 2px; }
  .nf { display: flex; flex-direction: column; gap: 14px; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  .warnp { margin: -6px 0 0; color: #d9b48f; font-size: 13.5px; }
  @media (max-width: 1100px) { .ly, .g3, .g2 { grid-template-columns: 1fr; } .side { min-height: 0; } }
</style>
