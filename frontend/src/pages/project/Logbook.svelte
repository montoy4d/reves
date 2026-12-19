<script>
  import { loc } from '../../lib/i18n.js';
  // Bitácora: qué hiciste, cuándo, desde dónde y contra qué.
  import Icon from '../../lib/Icon.svelte';
  import Modal from '../../lib/Modal.svelte';
  import Select from '../../lib/Select.svelte';
  import Combobox from '../../lib/Combobox.svelte';
  import { get, post, api, download } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';
  import { profileOf, PROFILES } from '../../lib/labels.js';

  let { project: p } = $props();
  let data = $state(null);
  let scope = $state([]);
  let f = $state({ source_ip: '', target: '', tool: '', activity: '', result: '' });
  let state_ = $state('');
  let confirmOut = $state(false);
  let newIp = $state('');
  let newLabel = $state('');
  let edit = $state(null);
  let now = $state(Date.now());
  const base = `/projects/${p.id}/log`;
  // Primero las herramientas típicas del servicio; luego el resto, sin repetir.
  const TOOLS = [...new Set([...profileOf(p).tools, ...(p.kind === 'bugbounty' ? PROFILES.web.tools : []), ...PROFILES.general.tools])];

  async function load() {
    data = await get(base);
    if (!f.source_ip) f.source_ip = localStorage_get() || data.ips[0]?.ip || '';
  }
  function localStorage_get() { try { return localStorage.getItem(`reves.ip.${p.id}`); } catch { return null; } }
  function localStorage_set(v) { try { localStorage.setItem(`reves.ip.${p.id}`, v); } catch {} }
  $effect(() => {
    load();
    get(`/projects/${p.id}/scope`).then((d) => (scope = d.items.filter((i) => i.in_scope).map((i) => i.value))).catch(() => {});
    const t = setInterval(() => (now = Date.now()), 1000);
    return () => clearInterval(t);
  });

  let checkTimer;
  $effect(() => {
    const t = f.target;
    clearTimeout(checkTimer);
    if (!t.trim()) { state_ = ''; return; }
    checkTimer = setTimeout(async () => { state_ = (await get(`${base}/check?target=${encodeURIComponent(t)}`)).state; }, 250);
  });

  async function add(e, force = false) {
    e?.preventDefault();
    if (!f.activity.trim()) return;
    if (state_ === 'out' && !force) { confirmOut = true; return; }
    confirmOut = false;
    try {
      await post(base, { ...f });
      localStorage_set(f.source_ip);
      f = { ...f, activity: '', result: '' };
      await load();
    } catch (ex) { toast(ex.message, 'err'); }
  }
  async function session(action) { await post(`${base}/session/${action}`); await load(); toast(action === 'start' ? 'Sesión de pruebas iniciada.' : 'Sesión terminada.'); }
  async function addIp(e) {
    e.preventDefault();
    try { await post(`${base}/ips`, { ip: newIp, label: newLabel }); f.source_ip = f.source_ip || newIp.trim(); newIp = newLabel = ''; await load(); }
    catch (ex) { toast(ex.message, 'err'); }
  }
  async function delIp(i) { await api('DELETE', `${base}/ips/${i.id}`); await load(); }
  async function saveEdit(e) {
    e.preventDefault();
    try { await api('PATCH', `${base}/${edit.id}`, { target: edit.target, tool: edit.tool, activity: edit.activity, result: edit.result, source_ip: edit.source_ip }); edit = null; await load(); }
    catch (ex) { toast(ex.message, 'err'); }
  }
  async function del(en) { await api('DELETE', `${base}/${en.id}`); await load(); }

  const t2 = (iso) => new Date(iso).toLocaleTimeString(loc(), { hour: '2-digit', minute: '2-digit' });
  const dayKey = (iso) => new Date(iso).toDateString();
  const dayLabel = (iso) => new Date(iso).toLocaleDateString(loc(), { weekday: 'long', day: 'numeric', month: 'long' });
  function dur(ms) { const s = Math.max(0, Math.floor(ms / 1000)); return `${String(Math.floor(s / 3600)).padStart(2, '0')}:${String(Math.floor(s / 60) % 60).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`; }
  let days = $derived.by(() => {
    const out = [];
    for (const e of data?.items || []) {
      const k = dayKey(e.ts);
      if (!out.length || out.at(-1).key !== k) out.push({ key: k, label: dayLabel(e.ts), items: [] });
      out.at(-1).items.push(e);
    }
    return out;
  });
  let totalMs = $derived((data?.sessions || []).reduce((acc, s) => acc + ((s.ended_at ? new Date(s.ended_at) : now) - new Date(s.started_at)), 0));
  let outCount = $derived((data?.items || []).filter((e) => e.scope_state === 'out').length);
  let ipOpts = $derived((data?.ips || []).map((i) => ({ value: i.ip, label: i.ip, hint: i.label })));
  const STATE = { in: ['dentro del alcance', '#3fbf86'], out: ['FUERA de alcance', '#ff5a64'], unknown: ['no figura en el alcance', '#e8a33d'] };

  async function copyTable() {
    const rows = [...(data?.items || [])].sort((a, b) => a.ts.localeCompare(b.ts));
    const md = ['| Fecha y hora | IP de origen | Objetivo | Herramienta | Actividad | Resultado |', '|---|---|---|---|---|---|',
      ...rows.map((e) => `| ${new Date(e.ts).toLocaleString(loc())} | ${e.source_ip} | ${e.target} | ${e.tool} | ${e.activity.replace(/\|/g, '\\|')} | ${e.result.replace(/\|/g, '\\|')} |`)].join('\n');
    try { await navigator.clipboard.writeText(md); toast('Tabla copiada en Markdown.'); } catch {}
  }
</script>

{#if data}
  <div class="top3">
    <section class="card box sess" class:live={data.open_session}>
      <div class="sec-title"><h2>Sesión de pruebas</h2><span class="dot" class:on={data.open_session}></span></div>
      {#if data.open_session}
        <b class="clock mono">{dur(now - new Date(data.open_session.started_at))}</b>
        <span class="muted sm">Desde las {t2(data.open_session.started_at)} · las entradas se agrupan en esta sesión</span>
        <button class="btn ghost sm" onclick={() => session('end')}><Icon name="stop" size={13} />Terminar sesión</button>
      {:else}
        <b class="clock mono idle">00:00:00</b>
        <span class="muted sm">Marca el inicio y el fin de cada sesión para demostrar que respetaste la ventana horaria.</span>
        <button class="btn sm" onclick={() => session('start')}><Icon name="play" size={13} />Iniciar sesión</button>
      {/if}
    </section>
    <section class="card box">
      <div class="sec-title"><h2>IPs de ataque</h2><Icon name="network" size={16} stroke="#8b8b94" /></div>
      <div class="ips">
        {#each data.ips as i (i.id)}<span class="chip mono">{i.ip}{#if i.label}<small>{i.label}</small>{/if}<button onclick={() => delIp(i)} aria-label="Quitar {i.ip}">×</button></span>
        {:else}<span class="muted sm">Registra la IP de tu VPS o VPN para cada entrada.</span>{/each}
      </div>
      <form class="ipf" onsubmit={addIp}>
        <input class="input sm mono" bind:value={newIp} placeholder="198.51.100.24" aria-label="IP" />
        <input class="input sm" bind:value={newLabel} placeholder="VPS" aria-label="Etiqueta" />
        <button class="btn ghost sm" disabled={!newIp.trim()}><Icon name="plus" size={14} width={2.4} /></button>
      </form>
    </section>
    <section class="card box">
      <div class="sec-title"><h2>Resumen</h2><Icon name="activity" size={16} stroke="#8b8b94" /></div>
      <div class="kp">
        <div><b class="mono">{data.items.length}</b><span>entradas</span></div>
        <div><b class="mono">{data.sessions.length}</b><span>sesiones</span></div>
        <div><b class="mono">{dur(totalMs).slice(0, 5)}</b><span>horas</span></div>
        <div><b class="mono" class:bad={outCount}>{outCount}</b><span>fuera</span></div>
      </div>
      <div class="exports">
        <button class="btn ghost sm" onclick={() => download(`${base}/export.csv`, 'bitacora.csv')}><Icon name="download" size={14} />CSV</button>
        <button class="btn ghost sm" onclick={copyTable}><Icon name="copy" size={14} />Tabla para el informe</button>
      </div>
    </section>
  </div>

  <section class="card quick">
    <form class="qf" onsubmit={add}>
      <div class="q-ip"><Select size="sm" bind:value={f.source_ip} options={ipOpts} placeholder="IP de origen" label="IP de origen" empty="Agrega una IP arriba" /></div>
      <div class="q-tg"><Combobox size="sm" bind:value={f.target} options={scope} placeholder="Objetivo" label="Objetivo" mono /></div>
      <div class="q-tl"><Combobox size="sm" bind:value={f.tool} options={TOOLS} placeholder="Herramienta" label="Herramienta" /></div>
      <input class="input sm q-ac" bind:value={f.activity} placeholder="¿Qué hiciste? Ej.: escaneo de puertos TCP" aria-label="Actividad" />
      <input class="input sm q-rs" bind:value={f.result} placeholder="Resultado (opcional)" aria-label="Resultado" />
      <button class="btn sm" disabled={!f.activity.trim()}><Icon name="plus" size={14} width={2.4} />Registrar</button>
    </form>
    <div class="qs">
      {#if state_}<span class="st" style="color:{STATE[state_][1]}"><i style="background:{STATE[state_][1]}"></i>{f.target} · {STATE[state_][0]}</span>
      {:else}<span class="muted">La fecha y la hora se registran solas{data.open_session ? ' · se suma a la sesión en curso' : ''}.</span>{/if}
    </div>
    {#if confirmOut}
      <div class="warn">
        <Icon name="alert" size={16} stroke="#ff5a64" />
        <div><b>{f.target} está fuera del alcance.</b> Si de verdad lo probaste, regístralo: la bitácora debe reflejar la realidad.</div>
        <button class="btn ghost sm" onclick={() => (confirmOut = false)}>Cancelar</button>
        <button class="btn sm" onclick={() => add(null, true)}>Registrar igual</button>
      </div>
    {/if}
  </section>

  {#if !data.items.length}
    <div class="emptyl card"><Icon name="activity" size={20} stroke="#8b8b94" /><b>La bitácora está vacía</b><span>Cada actividad que registres aparecerá aquí, por día y con su hora exacta.</span></div>
  {:else}
    <section class="card list">
      {#each days as d (d.key)}
        <div class="day">{d.label}</div>
        {#each d.items as e (e.id)}
          <div class="row" class:out={e.scope_state === 'out'}>
            <span class="tm mono">{t2(e.ts)}</span>
            <span class="src mono">{e.source_ip || '—'}</span>
            <span class="tg mono">{#if e.scope_state}<i style="background:{STATE[e.scope_state][1]}" title={STATE[e.scope_state][0]}></i>{/if}{e.target || '—'}</span>
            <span>{#if e.tool}<span class="tool">{e.tool}</span>{/if}</span>
            <span class="ac"><b>{e.activity}</b>{#if e.result}<small>{e.result}</small>{/if}{#if e.edited}<em>editada</em>{/if}</span>
            <span class="ra">
              <button class="icon-btn" onclick={() => (edit = { ...e })} aria-label="Editar"><Icon name="edit" size={14} /></button>
              <button class="icon-btn danger" onclick={() => del(e)} aria-label="Eliminar"><Icon name="trash" size={14} /></button>
            </span>
          </div>
        {/each}
      {/each}
    </section>
  {/if}
{/if}

{#if edit}
  <Modal cmd="reves log --edit" title="Editar entrada" onclose={() => (edit = null)} width={600}>
    <form class="ef" onsubmit={saveEdit}>
      <div class="grid2">
        <div class="field"><label for="eip">IP de origen</label><Select id="eip" bind:value={edit.source_ip} options={ipOpts} /></div>
        <div class="field"><label for="etg">Objetivo</label><Combobox id="etg" bind:value={edit.target} options={scope} mono /></div>
      </div>
      <div class="field"><label for="etl">Herramienta</label><Combobox id="etl" bind:value={edit.tool} options={TOOLS} /></div>
      <div class="field"><label for="eac">Actividad</label><input id="eac" class="input" bind:value={edit.activity} /></div>
      <div class="field"><label for="ers">Resultado</label><input id="ers" class="input" bind:value={edit.result} /></div>
      <p class="muted sm">La entrada quedará marcada como editada. La hora original se conserva.</p>
      <div class="btns"><button type="button" class="btn ghost sm" onclick={() => (edit = null)}>Cancelar</button><button class="btn sm" disabled={!edit.activity.trim()}>Guardar</button></div>
    </form>
  </Modal>
{/if}

<style>
  .top3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; align-items: stretch; }
  .box { padding: 20px 22px; display: flex; flex-direction: column; gap: 12px; }
  .sess.live { border-color: rgba(63, 191, 134, .35); }
  .dot { width: 9px; height: 9px; border-radius: 50%; background: var(--line-3); }
  .dot.on { background: #3fbf86; box-shadow: 0 0 0 4px rgba(63, 191, 134, .15); animation: pulse 2s ease-in-out infinite; }
  @keyframes pulse { 50% { box-shadow: 0 0 0 7px rgba(63, 191, 134, .05); } }
  .clock { font-size: 30px; font-weight: 600; letter-spacing: 1px; }
  .clock.idle { color: var(--line-3); }
  .sm { font-size: 12.5px; margin: 0; }
  .box .btn { margin-top: auto; align-self: flex-start; }
  .ips { display: flex; flex-wrap: wrap; gap: 8px; }
  .chip { display: inline-flex; align-items: center; gap: 8px; height: 30px; padding: 0 6px 0 10px; border-radius: 8px; background: var(--sunk); border: 1px solid var(--line-2); font-size: 12.5px; }
  .chip small { font-family: var(--sans); color: var(--tx-4); font-size: 11px; }
  .chip button { width: 20px; height: 20px; border: 0; border-radius: 5px; background: none; color: var(--tx-4); cursor: pointer; font-size: 15px; line-height: 1; }
  .chip button:hover { background: var(--raise); color: var(--hi); }
  .ipf { display: grid; grid-template-columns: 1.4fr 1fr 38px; gap: 8px; margin-top: auto; }
  .ipf .btn { padding: 0; margin: 0; align-self: auto; }
  .kp { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
  .kp div { display: flex; flex-direction: column; align-items: center; padding: 10px 4px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); }
  .kp b { font-size: 18px; } .kp b.bad { color: #ff5a64; }
  .kp span { font-size: 11px; color: var(--tx-4); }
  .exports { display: flex; gap: 8px; margin-top: auto; }
  .exports .btn { margin: 0; }
  .quick { padding: 16px 18px; display: flex; flex-direction: column; gap: 10px; }
  .qf { display: grid; grid-template-columns: 170px minmax(0, 1.3fr) 150px minmax(0, 2fr) minmax(0, 1.3fr) auto; gap: 8px; align-items: center; }
  .qs { font-size: 12.5px; min-height: 18px; }
  .st { display: inline-flex; align-items: center; gap: 8px; font-family: var(--mono); font-size: 12px; }
  .st i, .tg i { width: 7px; height: 7px; border-radius: 50%; flex: none; }
  .warn { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 10px; background: rgba(224, 52, 63, .08); border: 1px solid rgba(224, 52, 63, .35); font-size: 13px; color: #ffc2c6; }
  .warn div { flex: 1; } .warn b { color: var(--hi); }
  .emptyl { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 36px; text-align: center; }
  .emptyl span { color: var(--tx-3); font-size: 13.5px; }
  .list { padding: 8px 20px 14px; }
  .day { padding: 14px 4px 8px; font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); border-bottom: 1px solid var(--line); }
  .row { display: grid; grid-template-columns: 54px 130px minmax(0, 1.2fr) 120px minmax(0, 2.4fr) 72px; gap: 12px; align-items: center; padding: 10px 4px; border-bottom: 1px dashed var(--line); font-size: 13.5px; }
  .row.out { background: linear-gradient(90deg, rgba(224, 52, 63, .08), transparent 60%); }
  .tm { color: var(--hi); font-size: 13px; }
  .src { color: var(--tx-3); font-size: 12px; }
  .tg { display: flex; align-items: center; gap: 8px; min-width: 0; font-size: 12.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tool { display: inline-block; padding: 3px 8px; border-radius: 6px; background: var(--raise); border: 1px solid var(--line-2); font-size: 11.5px; color: var(--tx-1); white-space: nowrap; }
  .ac { min-width: 0; display: flex; flex-direction: column; }
  .ac b { font-weight: 500; }
  .ac small { color: var(--tx-3); font-size: 12.5px; }
  .ac em { font-style: normal; font-size: 10.5px; color: var(--tx-4); font-family: var(--mono); }
  .ra { display: flex; justify-content: flex-end; gap: 2px; opacity: .5; } .row:hover .ra { opacity: 1; }
  .ef { display: flex; flex-direction: column; gap: 14px; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  @media (max-width: 1300px) { .qf { grid-template-columns: 1fr 1fr 1fr; } .qf .q-ac { grid-column: span 2; } }
  @media (max-width: 1100px) { .top3 { grid-template-columns: 1fr; } .row { grid-template-columns: 54px 1fr 72px; } .row > .src, .row > span:nth-child(4) { display: none; } }
</style>
