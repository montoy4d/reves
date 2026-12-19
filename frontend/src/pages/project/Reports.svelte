<script>
  // Reportes de bug bounty: lo que enviaste al programa, su estado y su recompensa.
  import Icon from '../../lib/Icon.svelte';
  import Modal from '../../lib/Modal.svelte';
  import Select from '../../lib/Select.svelte';
  import Combobox from '../../lib/Combobox.svelte';
  import DatePicker from '../../lib/DatePicker.svelte';
  import { SEVERITY, BB_STATUS, WEAKNESSES, money } from '../../lib/labels.js';
  import { fdate } from '../../lib/fmt.js';
  import { get, post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';
  import ReportWriter from './ReportWriter.svelte';

  let { project: p, onchange } = $props();
  let items = $state([]);
  let assets = $state([]);
  let filter = $state('todos');
  let modal = $state(null);
  let f = $state({});
  let err = $state('');
  let busy = $state(false);
  let confirmDel = $state(null);
  let writing = $state(null);
  const today = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);

  function load() {
    get(`/projects/${p.id}/reports`).then((d) => (items = d.items)).catch(() => {});
    get(`/projects/${p.id}/scope`).then((d) => (assets = d.items.filter((i) => i.in_scope).map((i) => i.value))).catch(() => {});
  }
  $effect(load);

  const GROUPS = [['todos', 'Todos'], ['abierto', 'En curso'], ['valido', 'Válidos'], ['cerrado', 'Cerrados'], ['borrador', 'Borradores']];
  let counts = $derived(Object.fromEntries(GROUPS.map(([g]) => [g, items.filter((r) => g === 'todos' || BB_STATUS[r.status].group === g).length])));
  let shown = $derived(items.filter((r) => filter === 'todos' || BB_STATUS[r.status].group === filter));
  let st = $derived(p.bounty);
  const sevOpts = Object.entries(SEVERITY).map(([k, v]) => ({ value: k, label: v.label, color: v.solid }));
  const statusOpts = Object.entries(BB_STATUS).map(([k, v]) => ({ value: k, label: v.label, color: v.color, bg: v.color + '1f' }));
  const CURRENCIES = ['USD', 'EUR', 'GBP', 'MXN', 'BRL', 'COP', 'ARS', 'CLP', 'PEN'];
  let paysBounty = $derived(p.program_type !== 'vdp');

  function open(r = null) {
    err = '';
    f = r ? { ...r, bounty: r.bounty || '', submitted_at: r.submitted_at || '', paid_at: r.paid_at || '' }
      : { title: '', asset: '', weakness: '', severity: 'media', cvss: '', report_ref: '', report_url: '', status: 'borrador', duplicate_of: '',
          submitted_at: '', bounty: '', currency: 'USD', paid: false, paid_at: '', notes: '' };
    modal = r ? { mode: 'edit', id: r.id } : { mode: 'new' };
  }
  async function submit(e) {
    e.preventDefault();
    busy = true; err = '';
    const body = { ...f, bounty: f.bounty === '' ? 0 : +String(f.bounty).replace(',', '.'), submitted_at: f.submitted_at || null, paid_at: f.paid ? f.paid_at || null : null };
    for (const k of ['id', 'project_id', 'created_at', 'updated_at']) delete body[k];
    if (body.status !== 'duplicado') body.duplicate_of = '';
    if (!body.submitted_at && body.status !== 'borrador') body.submitted_at = new Date().toISOString().slice(0, 10);
    try {
      if (modal.mode === 'edit') await api('PATCH', `/projects/${p.id}/reports/${modal.id}`, body);
      else await post(`/projects/${p.id}/reports`, body);
      modal = null; load(); onchange(); toast('Reporte guardado.');
    } catch (ex) { err = ex.message; } finally { busy = false; }
  }
  async function setStatus(r, status) {
    const body = { status };
    if (!r.submitted_at && status !== 'borrador') body.submitted_at = new Date().toISOString().slice(0, 10);
    await api('PATCH', `/projects/${p.id}/reports/${r.id}`, body); load(); onchange();
  }
  async function togglePaid(r) {
    await api('PATCH', `/projects/${p.id}/reports/${r.id}`, { paid: !r.paid, paid_at: !r.paid ? new Date().toISOString().slice(0, 10) : null });
    load(); onchange();
  }
  async function del() {
    await api('DELETE', `/projects/${p.id}/reports/${confirmDel.id}`);
    confirmDel = null; load(); onchange(); toast('Reporte eliminado.');
  }
  const fmtMoney = (r) => (r.bounty > 0 ? money({ [r.currency]: r.bounty }) : '—');
</script>

<div class="kpis">
  <div class="card k"><span class="ki"><Icon name="send" size={16} stroke="#9b8fbf" /></span><div><b class="mono">{st.total}</b><span>Enviados{st.drafts ? ` · ${st.drafts} borrador${st.drafts > 1 ? 'es' : ''}` : ''}</span></div></div>
  <div class="card k"><span class="ki"><Icon name="check" size={16} stroke="#77a88d" /></span><div><b class="mono">{st.valid}</b><span>Válidos · {st.acceptance ?? '—'}{st.acceptance != null ? '% aceptación' : ''}</span></div></div>
  <div class="card k"><span class="ki"><Icon name="copy" size={16} stroke="#b39a7e" /></span><div><b class="mono">{st.duplicates}</b><span>Duplicados · {st.rejected} rechazados</span></div></div>
  <div class="card k"><span class="ki"><Icon name="coin" size={16} stroke="#bea27a" /></span><div><b class="mono">{paysBounty ? money(st.earned) : 'VDP'}</b><span>{paysBounty ? `Cobrado · por cobrar ${money(st.to_collect)}` : 'Programa sin recompensas'}</span></div></div>
</div>

<section class="card main">
  <div class="sec-title">
    <h2>Reportes <small>· {items.length}</small></h2>
    <button class="btn sm" onclick={() => open()}><Icon name="plus" size={15} width={2.4} />Nuevo reporte</button>
  </div>
  <div class="chips">
    {#each GROUPS as [g, label]}<button class="chip" class:on={filter === g} onclick={() => (filter = g)}>{label} <span class="n">{counts[g]}</span></button>{/each}
  </div>
  {#if shown.length}
    <div class="head"><span>Severidad</span><span>Reporte</span><span>Estado</span><span>Enviado</span><span>Recompensa</span><span></span></div>
    {#each shown as r (r.id)}
      <div class="r">
        <span><span class="sev" style="background:{SEVERITY[r.severity].solid};color:{r.severity === 'baja' ? '#141417' : '#fff'}">{SEVERITY[r.severity].label}</span></span>
        <span class="tt">
          <b>{r.title}</b>
          <small class="mono">{[r.report_ref, r.weakness, r.asset].filter(Boolean).join(' · ') || 'sin detalles'}{r.status === 'duplicado' && r.duplicate_of ? ` · duplicado de ${r.duplicate_of}` : ''}</small>
        </span>
        <span><Select variant="pill" value={r.status} options={statusOpts} label="Estado" onchange={(v) => setStatus(r, v)} /></span>
        <span class="mono dt">{fdate(r.submitted_at)}</span>
        <span class="money">
          <b class="mono">{fmtMoney(r)}</b>
          {#if r.bounty > 0}<button class="paid" class:on={r.paid} onclick={() => togglePaid(r)} title={r.paid ? `Pagado el ${fdate(r.paid_at)}` : 'Marcar como pagado'}>{r.paid ? 'pagado' : 'por cobrar'}</button>{/if}
        </span>
        <span class="ra">
          {#if r.report_url}<a class="icon-btn" href={r.report_url} target="_blank" rel="noopener noreferrer" aria-label="Abrir en la plataforma"><Icon name="external" size={15} /></a>{/if}
          <button class="icon-btn wbtn" class:has={r.body} onclick={() => (writing = r)} aria-label="Redactar reporte" title={r.body ? 'Reporte redactado' : 'Redactar reporte'}><Icon name="note" size={15} /></button>
          <button class="icon-btn" onclick={() => open(r)} aria-label="Editar"><Icon name="edit" size={15} /></button>
          <button class="icon-btn danger" onclick={() => (confirmDel = r)} aria-label="Eliminar"><Icon name="trash" size={15} /></button>
        </span>
      </div>
    {/each}
  {:else}
    <div class="empty"><Icon name="bug" size={22} stroke="#bea27a" /><p>{items.length ? 'Ningún reporte en este grupo.' : 'Registra cada vulnerabilidad que reportes al programa para seguir su estado y tus recompensas.'}</p></div>
  {/if}
</section>

{#if modal}
  <Modal cmd={modal.mode === 'edit' ? 'reves edit --reporte' : 'reves add --reporte'} title={modal.mode === 'edit' ? 'Editar reporte' : 'Nuevo reporte'} onclose={() => !busy && (modal = null)} width={720}>
    <form class="f" onsubmit={submit}>
      <div class="body">
        <div class="field"><label for="rt">Título</label><input id="rt" class="input" bind:value={f.title} placeholder="IDOR permite ver facturas de otros usuarios" required /></div>
        <div class="grid2">
          <div class="field"><label for="ra">Activo</label><Combobox id="ra" bind:value={f.asset} options={assets} placeholder="api.tuempresa.com" mono /></div>
          <div class="field"><label for="rw">Tipo de debilidad</label><Combobox id="rw" bind:value={f.weakness} options={WEAKNESSES} placeholder="IDOR, XSS, SSRF…" /></div>
        </div>
        <div class="grid3">
          <div class="field"><label for="rs">Severidad</label><Select id="rs" bind:value={f.severity} options={sevOpts} /></div>
          <div class="field span2"><label for="rc">CVSS <span class="opt">opcional</span></label><input id="rc" class="input mono" bind:value={f.cvss} placeholder="CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N" /></div>
        </div>
        <p class="group">En la plataforma</p>
        <div class="grid3">
          <div class="field"><label for="rst">Estado</label><Select id="rst" bind:value={f.status} options={statusOpts} /></div>
          <div class="field"><label for="rid">ID del reporte</label><input id="rid" class="input mono" bind:value={f.report_ref} placeholder="#2481337" /></div>
          <div class="field"><label for="rd">Enviado el</label><DatePicker id="rd" bind:value={f.submitted_at} max={today} onchange={(v) => { if (f.paid_at && f.paid_at < v) f.paid_at = ""; }} /></div>
        </div>
        <div class={f.status === 'duplicado' ? 'grid2' : ''}>
          <div class="field"><label for="ru">Enlace del reporte <span class="opt">opcional</span></label><input id="ru" class="input" bind:value={f.report_url} placeholder="https://hackerone.com/reports/…" /></div>
          {#if f.status === 'duplicado'}<div class="field"><label for="rdup">Duplicado de</label><input id="rdup" class="input mono" bind:value={f.duplicate_of} placeholder="#2470001" /></div>{/if}
        </div>
        {#if paysBounty}
          <p class="group">Recompensa</p>
          <div class="grid3">
            <div class="field"><label for="rb">Monto</label><input id="rb" class="input mono" inputmode="decimal" bind:value={f.bounty} placeholder="0" /></div>
            <div class="field"><label for="rcur">Moneda</label><Combobox id="rcur" bind:value={f.currency} options={CURRENCIES} mono /></div>
            <div class="field"><span class="lb">Pago</span>
              <div class="seg wide" role="radiogroup" aria-label="Pago">
                <button type="button" role="radio" aria-checked={!f.paid} class:on={!f.paid} onclick={() => (f.paid = false)}>Por cobrar</button>
                <button type="button" role="radio" aria-checked={f.paid} class:on={f.paid} onclick={() => (f.paid = true)}>Pagado</button>
              </div></div>
          </div>
          {#if f.paid}<div class="grid3"><div class="field"><label for="rpd">Pagado el</label><DatePicker id="rpd" bind:value={f.paid_at} min={f.submitted_at} max={today} /></div></div>{/if}
        {/if}
        <div class="field"><label for="rn">Notas <span class="opt">opcional</span></label><textarea id="rn" class="input" bind:value={f.notes} placeholder="Respuesta del triager, pasos pendientes, ideas para escalar el impacto…"></textarea></div>
        {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>{/if}
      </div>
      <div class="btns"><button type="button" class="btn ghost sm" disabled={busy} onclick={() => (modal = null)}>Cancelar</button>
        <button class="btn sm" disabled={busy || !f.title.trim()}>{busy ? 'Guardando…' : 'Guardar reporte'}</button></div>
    </form>
  </Modal>
{/if}
{#if writing}<ReportWriter project={p} report={writing} onclose={() => { writing = null; load(); }} />{/if}
{#if confirmDel}
  <Modal cmd="reves rm --reporte" title="Eliminar reporte" onclose={() => (confirmDel = null)} width={440}>
    <p class="muted">Se eliminará «{confirmDel.title}». No se puede deshacer.</p>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = null)}>Cancelar</button><button class="btn sm" onclick={del}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}

<style>
  .wbtn.has { color: #77a88d; }
  .kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; }
  .k { display: flex; align-items: center; gap: 14px; padding: 18px 20px; }
  .ki { width: 40px; height: 40px; flex: none; display: grid; place-items: center; border-radius: 11px; background: var(--sunk); border: 1px solid var(--line); }
  .k div { min-width: 0; display: flex; flex-direction: column; }
  .k b { font-size: 20px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .k span { font-size: 12px; color: var(--tx-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .main { padding: 20px 22px; display: flex; flex-direction: column; gap: 14px; }
  .head, .r { display: grid; grid-template-columns: 96px minmax(0, 1fr) 160px 92px 150px 140px; gap: 12px; align-items: center; }
  .head { padding: 4px 4px 0; font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .r { padding: 11px 4px; border-top: 1px dashed var(--line); font-size: 13.5px; }
  .sev { display: inline-flex; padding: 4px 9px; border-radius: 6px; font-size: 11.5px; font-weight: 700; }
  .tt { min-width: 0; display: flex; flex-direction: column; }
  .tt b { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tt small { font-size: 11.5px; color: var(--tx-4); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .dt { font-size: 12.5px; color: var(--tx-3); }
  .money { display: flex; flex-direction: column; align-items: flex-start; gap: 3px; }
  .money b { font-size: 13px; }
  .paid { padding: 1px 7px; border-radius: 5px; border: 1px solid var(--line-3); background: none; font-size: 10.5px; color: var(--tx-3); cursor: pointer; }
  .paid.on { border-color: rgba(63, 191, 134, .45); color: #77a88d; background: rgba(63, 191, 134, .08); }
  .ra { display: flex; justify-content: flex-end; gap: 2px; }
  .empty { display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 36px 16px; text-align: center; }
  .empty p { margin: 0; color: var(--tx-3); font-size: 13.5px; max-width: 420px; }
  .f { display: flex; flex-direction: column; gap: 16px; }
  .body { display: flex; flex-direction: column; gap: 14px; max-height: min(66vh, 700px); overflow-y: auto; margin: 0 -10px; padding: 2px 10px 4px; }
  .span2 { grid-column: span 2; }
  .group { margin: 6px 0 -4px; font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .opt { font-weight: 400; color: var(--tx-4); font-size: 12px; margin-left: 4px; }
  .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); height: 46px; }
  .seg button { flex: 1; border-radius: 7px; border: 0; background: none; font-size: 13px; color: var(--tx-3); cursor: pointer; }
  .seg button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
  .btns { display: flex; justify-content: flex-end; gap: 10px; padding-top: 16px; border-top: 1px solid var(--line); }
  @media (max-width: 1200px) { .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  @media (max-width: 900px) { .head { display: none; } .r { grid-template-columns: auto 1fr auto; } .r > span:nth-child(4), .r > span:nth-child(5) { display: none; } }
</style>
