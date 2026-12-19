<script>
  // Crear o editar un proyecto. Al crear, primero se elige el tipo; cada tipo pide sus propios datos.
  import Modal from '../../lib/Modal.svelte';
  import Icon from '../../lib/Icon.svelte';
  import DatePicker from '../../lib/DatePicker.svelte';
  import NumberInput from '../../lib/NumberInput.svelte';
  import Combobox from '../../lib/Combobox.svelte';
  import Select from '../../lib/Select.svelte';
  import { KINDS, PRACTICE, PROFILES } from '../../lib/labels.js';
  import Tag from '../../lib/Tag.svelte';
  import Glyph from '../../lib/Glyph.svelte';
  import CatIcon from '../../lib/CatIcon.svelte';
  import { cat } from '../../lib/catalog.svelte.js';
  import { untrack } from 'svelte';
  import { post, api, get } from '../../lib/api.js';

  let { project = null, onclose, onsaved, presetKind = null, presetPtype = null } = $props();
  const editing = !!project;
  const v = (k, d = '') => project?.[k] ?? d;
  let kind = $state(project?.kind || presetKind || null);
  let ptype = $state(project?.practice_type || presetPtype || 'laboratorio');
  let f = $state({
    name: v('name'), code: v('code'), service: v('service'), client_type: v('client_type', 'empresa'), location: v('location'),
    company: v('company'), contact_name: v('contact_name'), contact_role: v('contact_role'), contact_email: v('contact_email'),
    contact_phone: v('contact_phone'), emergency: v('emergency'), start_date: v('start_date') || (project ? '' : new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10)), end_date: v('end_date') || '',
    report_date: v('report_date') || '', retest_enabled: v('retest_enabled', true), retest_days: v('retest_days', 30), description: v('description'),
    platform: v('platform'), program_url: v('program_url'), program_type: v('program_type', 'bbp') || 'bbp', program_private: v('program_private', false),
    difficulty: v('difficulty'), os_name: v('os_name'), team: v('team'), ranking: v('ranking'),
    extra: { ...(project?.extra || {}) },
  });
  let hasTarget = $state(!!project?.end_date);
  const TODAY = f.start_date;
  // En un CTF las fechas del evento son opcionales: no se propone la de hoy.
  // Solo reacciona al cambiar de tipo, nunca a la fecha que elijas.
  let lastSub = '';
  $effect(() => {
    const now = sub;
    if (editing || now === lastSub) return;
    untrack(() => {
      if (now === 'ctf' && f.start_date === TODAY) f.start_date = '';
      else if (now !== 'ctf' && !f.start_date) f.start_date = TODAY;
    });
    lastSub = now;
  });
  // Si el inicio pasa a ser posterior al fin (o a la entrega), esas fechas se vacían.
  function startChanged(v) {
    if (v && f.end_date && f.end_date < v) f.end_date = '';
    if (v && f.report_date && f.report_date < v) f.report_date = '';
  }
  function endChanged(v) { if (v && f.report_date && f.report_date < v) f.report_date = ''; }
  let err = $state('');
  let busy = $state(false);
  let sub = $derived(kind === 'practica' ? ptype : kind);
  const EX = {
    cliente: { name: 'Pentest web · Tu Empresa', notes: 'Contexto del cliente, objetivos o acuerdos de la reunión' },
    bugbounty: { name: 'Programa de Tu Empresa', notes: 'Reglas especiales del programa, cuentas de prueba o ideas por explorar' },
    laboratorio: { name: 'Máquina Linux · Media', notes: 'Técnicas que quieres practicar o lo que aprendiste' },
    ctf: { name: 'picoCTF 2026', notes: 'Reglas del evento, categorías o retos pendientes' },
    entorno: { name: 'Mi homelab', notes: 'Qué quieres probar en tus propios sistemas' },
  };
  let ex = $derived(EX[sub] || EX.cliente);
  const DIFF = ['Fácil', 'Media', 'Difícil', 'Insane'].map((x) => ({ value: x, label: x }));
  const OS = ['Linux', 'Windows', 'Otro'].map((x) => ({ value: x, label: x }));
  let platforms = $derived(cat.platform.filter((x) => x.grp === (kind === 'bugbounty' ? 'bugbounty' : 'practica')).map((x) => x.name));

  $effect(() => {
    if (!editing) get('/settings').then((s) => { f.retest_enabled = !!s.retest_default; f.retest_days = s.retest_days; }).catch(() => {});
  });

  const FIELDS = {
    cliente: ['service', 'extra', 'client_type', 'location', 'company', 'contact_name', 'contact_role', 'contact_email', 'contact_phone', 'emergency', 'report_date', 'retest_enabled', 'retest_days'],
    bugbounty: ['platform', 'program_url', 'program_type', 'program_private'],
    laboratorio: ['platform', 'difficulty', 'os_name'],
    ctf: ['platform', 'team', 'ranking'],
    entorno: [],
  };
  async function save(e) {
    e.preventDefault();
    busy = true; err = '';
    if (kind === 'cliente' && (!f.start_date || !f.end_date)) { err = 'Indica el inicio y el fin de las pruebas.'; busy = false; return; }
    const body = { name: f.name, code: f.code, description: f.description, start_date: f.start_date || null };
    // Labs y entornos propios no llevan fecha de fin: se registra sola al completarlos.
    if (kind === 'cliente' || sub === 'ctf') body.end_date = f.end_date || null;
    if (kind === 'bugbounty') body.end_date = hasTarget ? f.end_date || null : null;
    for (const k of FIELDS[sub]) body[k] = f[k];
    if (kind === 'cliente') {
      const keys = (profile?.fields || []).map(([k]) => k);
      body.extra = Object.fromEntries(keys.map((k) => [k, f.extra[k] || '']));
      body.retest_days = +f.retest_days;
      body.report_date = f.report_date || null;
      if (f.client_type === 'persona') { body.company = ''; body.contact_role = ''; } else body.location = '';
    }
    try {
      const p = editing ? await api('PATCH', `/projects/${project.id}`, body)
        : await post('/projects', { kind, ...(kind === 'practica' ? { practice_type: ptype } : {}), ...body });
      onsaved(p);
    } catch (ex) { err = ex.message; } finally { busy = false; }
  }
  let title = $derived(editing ? 'Editar proyecto' : 'Nuevo proyecto');
  let cmd = $derived(editing ? `reves edit ${project.code}` : !kind ? 'reves new' : `reves new --${kind}${kind === 'practica' ? ` --${ptype}` : ''}`);
  let services = $derived(cat.service.map((s) => ({ value: s.name, label: s.name, icon: s.icon, color: s.color, grp: s.grp })));
  let profile = $derived(PROFILES[cat.service.find((s) => s.name === f.service)?.grp] || null);
</script>

<Modal {title} {cmd} {onclose} width={kind ? 680 : 640}>
  {#if !kind}
    <p class="lead">¿Qué tipo de proyecto vas a registrar?</p>
    <div class="kinds">
      {#each Object.entries(KINDS) as [k, kv]}
        <button class="kind" onclick={() => (kind = k)}>
          <CatIcon icon={kv.glyph} color={kv.color} size={44} />
          <span class="kt"><b>{kv.label}</b><span>{kv.text}</span>
            {#if k === 'practica'}<span class="subs">{#each Object.values(PRACTICE) as pv}<Tag icon={pv.glyph} color={pv.color} label={pv.label} size="sm" />{/each}</span>{/if}
          </span>
          <Icon name="chevr" size={16} />
        </button>
      {/each}
    </div>
  {:else}
    <form class="f" onsubmit={save}>
      <div class="body">
      <div class="grid2">
        <div class="field"><label for="pn">Nombre del proyecto</label>
          <input id="pn" class="input" bind:value={f.name} placeholder={ex.name} required /></div>
        <div class="field"><label for="pc">Código <span class="opt">opcional</span></label>
          <input id="pc" class="input mono" bind:value={f.code} placeholder="Se genera solo" /></div>
      </div>
      {#if kind === 'practica' && !editing}
        <div class="field"><span class="lb">Tipo de práctica</span>
          <div class="seg wide" role="radiogroup" aria-label="Tipo de práctica">
            {#each Object.entries(PRACTICE) as [k, pv]}
              <button type="button" role="radio" aria-checked={ptype === k} class:on={ptype === k} onclick={() => (ptype = k)}><Glyph name={pv.glyph} size={15} color={ptype === k ? pv.color : '#8b8b94'} />{pv.label}</button>
            {/each}
          </div>
        </div>
      {/if}
      {#if kind === 'bugbounty'}
        <div class="grid2">
          <div class="field"><label for="pl">Plataforma</label>
            <Combobox id="pl" bind:value={f.platform} options={platforms} placeholder="HackerOne, Bugcrowd, programa propio…">
              {#snippet footer()}<a class="manage" href="#/catalogos/plataformas" onclick={onclose}><Icon name="gear" size={13} />Administrar plataformas</a>{/snippet}
            </Combobox></div>
          <div class="field"><label for="pu">Enlace del programa</label><input id="pu" class="input" bind:value={f.program_url} placeholder="https://hackerone.com/tuempresa" /></div>
        </div>
        <div class="grid2">
          <div class="field"><span class="lb">Tipo de programa</span>
            <div class="seg wide" role="radiogroup" aria-label="Tipo de programa">
              <button type="button" role="radio" aria-checked={f.program_type === 'bbp'} class:on={f.program_type === 'bbp'} onclick={() => (f.program_type = 'bbp')}><Icon name="coin" size={14} />BBP · paga</button>
              <button type="button" role="radio" aria-checked={f.program_type === 'vdp'} class:on={f.program_type === 'vdp'} onclick={() => (f.program_type = 'vdp')}><Icon name="shield" size={14} />VDP · sin pago</button>
            </div></div>
          <div class="field"><span class="lb">Visibilidad</span>
            <div class="seg wide" role="radiogroup" aria-label="Visibilidad">
              <button type="button" role="radio" aria-checked={!f.program_private} class:on={!f.program_private} onclick={() => (f.program_private = false)}><Icon name="globe" size={14} />Público</button>
              <button type="button" role="radio" aria-checked={f.program_private} class:on={f.program_private} onclick={() => (f.program_private = true)}><Icon name="lock" size={14} />Privado</button>
            </div></div>
        </div>
      {:else if sub === 'laboratorio'}
        <div class="grid3">
          <div class="field"><label for="pl">Plataforma</label>
            <Combobox id="pl" bind:value={f.platform} options={platforms} placeholder="Hack The Box…">
              {#snippet footer()}<a class="manage" href="#/catalogos/plataformas" onclick={onclose}><Icon name="gear" size={13} />Administrar plataformas</a>{/snippet}
            </Combobox></div>
          <div class="field"><label for="df">Dificultad</label><Select id="df" bind:value={f.difficulty} options={DIFF} placeholder="Elegir" /></div>
          <div class="field"><label for="os">Sistema</label><Select id="os" bind:value={f.os_name} options={OS} placeholder="Elegir" /></div>
        </div>
      {:else if sub === 'ctf'}
        <div class="grid3">
          <div class="field"><label for="pl">Plataforma o evento</label>
            <Combobox id="pl" bind:value={f.platform} options={platforms} placeholder="picoCTF, CTFtime…">
              {#snippet footer()}<a class="manage" href="#/catalogos/plataformas" onclick={onclose}><Icon name="gear" size={13} />Administrar plataformas</a>{/snippet}
            </Combobox></div>
          <div class="field"><label for="tm">Equipo <span class="opt">opcional</span></label><input id="tm" class="input" bind:value={f.team} placeholder="Solo o nombre del equipo" /></div>
          <div class="field"><label for="rk">Posición final <span class="opt">opcional</span></label><input id="rk" class="input mono" bind:value={f.ranking} placeholder="12 de 340" /></div>
        </div>
      {/if}
      {#if kind === 'cliente'}
        <div class="field"><label for="ps">Servicio</label>
          <Select id="ps" bind:value={f.service} options={services} placeholder="Elige el servicio">
            {#snippet footer()}<a class="manage" href="#/catalogos/servicios" onclick={onclose}><Icon name="gear" size={13} />Agregar o administrar servicios</a>{/snippet}
          </Select></div>
        {#if profile?.fields.length}
          <div class="grid{profile.fields.length > 2 ? 3 : 2}">
            {#each profile.fields as [key, label, ph]}
              <div class="field"><label for="x-{key}">{label} <span class="opt">opcional</span></label><input id="x-{key}" class="input" bind:value={f.extra[key]} placeholder={ph} /></div>
            {/each}
          </div>
        {/if}
        <div class="ghead">
          <p class="group">Cliente</p>
          <div class="seg" role="radiogroup" aria-label="Tipo de cliente">
            <button type="button" role="radio" aria-checked={f.client_type === 'empresa'} class:on={f.client_type === 'empresa'} onclick={() => (f.client_type = 'empresa')}><Icon name="briefcase" size={14} />Empresa</button>
            <button type="button" role="radio" aria-checked={f.client_type === 'persona'} class:on={f.client_type === 'persona'} onclick={() => (f.client_type = 'persona')}><Icon name="user" size={14} />Persona natural</button>
          </div>
        </div>
        {#if f.client_type === 'persona'}
          <div class="grid2">
            <div class="field"><label for="cn">Nombre completo</label><input id="cn" class="input" bind:value={f.contact_name} placeholder="Ana Torres" /></div>
            <div class="field"><label for="lo">Ubicación</label><input id="lo" class="input" bind:value={f.location} placeholder="Ciudad, país" /></div>
            <div class="field"><label for="ce">Correo</label><input id="ce" class="input" type="email" bind:value={f.contact_email} placeholder="ana@correo.com" /></div>
            <div class="field"><label for="cp">Teléfono</label><input id="cp" class="input" bind:value={f.contact_phone} /></div>
            <div class="field span"><label for="em">Contacto de emergencia</label><input id="em" class="input" bind:value={f.emergency} placeholder="Nombre y teléfono" /></div>
          </div>
        {:else}
          <div class="grid2">
            <div class="field"><label for="co">Empresa</label><input id="co" class="input" bind:value={f.company} placeholder="Tu Empresa S.A." /></div>
            <div class="field"><label for="cn">Persona de contacto</label><input id="cn" class="input" bind:value={f.contact_name} /></div>
            <div class="field"><label for="cr">Cargo</label><input id="cr" class="input" bind:value={f.contact_role} placeholder="Jefe de TI" /></div>
            <div class="field"><label for="ce">Correo</label><input id="ce" class="input" type="email" bind:value={f.contact_email} placeholder="ti@tuempresa.com" /></div>
            <div class="field"><label for="cp">Teléfono</label><input id="cp" class="input" bind:value={f.contact_phone} /></div>
            <div class="field"><label for="em">Contacto de emergencia</label><input id="em" class="input" bind:value={f.emergency} placeholder="Nombre y teléfono" /></div>
          </div>
        {/if}
      {/if}
      <p class="group">Fechas</p>
      {#if kind === 'cliente'}
        <div class="grid3">
          <div class="field"><label for="d1">Inicio de las pruebas</label><DatePicker id="d1" bind:value={f.start_date} onchange={startChanged} /></div>
          <div class="field"><label for="d2">Fin de las pruebas</label><DatePicker id="d2" bind:value={f.end_date} min={f.start_date} onchange={endChanged} /></div>
          <div class="field"><label for="d3">Entrega del informe <span class="opt">opcional</span></label><DatePicker id="d3" bind:value={f.report_date} min={f.end_date || f.start_date} /></div>
        </div>
      {:else if kind === 'bugbounty'}
        <div class="grid2">
          <div class="field"><label for="d1">Inicio</label><DatePicker id="d1" bind:value={f.start_date} onchange={startChanged} /></div>
          <div class="field"><span class="lb">Fecha objetivo</span>
            {#if hasTarget}
              <div class="tgt"><DatePicker id="d2" bind:value={f.end_date} min={f.start_date} onchange={endChanged} /><button type="button" class="btn ghost sm" onclick={() => { hasTarget = false; f.end_date = ''; }}>Sin límite</button></div>
            {:else}
              <button type="button" class="nolimit" onclick={() => (hasTarget = true)}><Icon name="clock" size={15} /><span><b>Sin límite</b><small>Trabajas a tu ritmo. Toca para fijar una meta.</small></span></button>
            {/if}
          </div>
        </div>
      {:else if sub === 'ctf'}
        <div class="grid2">
          <div class="field"><label for="d1">Inicio del evento <span class="opt">opcional</span></label><DatePicker id="d1" bind:value={f.start_date} onchange={startChanged} /></div>
          <div class="field"><label for="d2">Fin del evento <span class="opt">opcional</span></label><DatePicker id="d2" bind:value={f.end_date} min={f.start_date} onchange={endChanged} /></div>
        </div>
      {:else}
        <div class="grid2">
          <div class="field"><label for="d1">Inicio</label><DatePicker id="d1" bind:value={f.start_date} onchange={startChanged} /></div>
          <div class="auto"><Icon name="info" size={15} /><span>Sin fecha de fin: se guarda sola al {sub === 'laboratorio' ? 'completarlo' : 'terminarlo'}.</span></div>
        </div>
      {/if}
      {#if kind === 'cliente'}
        <div class="retest" class:on={f.retest_enabled}>
          <label class="sw"><input type="checkbox" bind:checked={f.retest_enabled} /><span class="track"><span></span></span></label>
          <div class="rt"><b>Incluir re-test</b><small>El cliente puede pedir una verificación de las correcciones después del informe.</small></div>
          {#if f.retest_enabled}
            <div class="days"><NumberInput bind:value={f.retest_days} min={1} max={365} label="Días de gracia" /><span>días de gracia</span></div>
          {/if}
        </div>
      {/if}
      <div class="field"><label for="de">Notas <span class="opt">opcional</span></label>
        <textarea id="de" class="input" bind:value={f.description} placeholder={ex.notes}></textarea></div>
      {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>{/if}
      </div>
      <div class="btns">
        {#if !editing}<button type="button" class="btn ghost sm" onclick={() => (kind = null)}>Cambiar tipo</button>{/if}
        <span class="sp"></span>
        <button type="button" class="btn ghost sm" onclick={onclose}>Cancelar</button>
        <button class="btn sm" disabled={busy || !f.name.trim()}>{busy ? 'Guardando…' : editing ? 'Guardar cambios' : 'Crear proyecto'}</button>
      </div>
    </form>
  {/if}
</Modal>

<style>
  .manage { display: flex; align-items: center; gap: 8px; padding: 8px 10px; border-radius: 8px; font-size: 12.5px; color: var(--tx-3); }
  .manage:hover { background: var(--line); color: var(--hi); }
  .lead { margin: -6px 0 0; color: var(--tx-3); }
  .kinds { display: flex; flex-direction: column; gap: 10px; }
  .kind { display: flex; align-items: center; gap: 16px; padding: 16px 18px; border-radius: 12px; border: 1px solid var(--line);
    background: var(--sunk); text-align: left; cursor: pointer; color: var(--tx-3); font-size: 13px; transition: border-color .15s, background .15s; }
  .kind > :global(svg:last-child) { flex: none; color: var(--tx-4); transition: transform .15s, color .15s; }
  .kind:hover { border-color: var(--line-3); background: var(--card); color: var(--tx-1); }
  .kind:hover > :global(svg:last-child) { color: var(--hi); transform: translateX(2px); }
  .tgt { display: grid; grid-template-columns: 1fr auto; gap: 8px; }
  .nolimit { display: flex; align-items: center; gap: 12px; height: 46px; padding: 0 14px; border-radius: 10px; border: 1px dashed var(--line-3); background: var(--sunk); color: var(--tx-3); cursor: pointer; text-align: left; }
  .nolimit:hover { border-color: var(--tx-5); color: var(--hi); }
  .nolimit span { display: flex; flex-direction: column; line-height: 1.25; }
  .nolimit b { font-size: 13.5px; color: var(--tx); }
  .nolimit small { font-size: 11.5px; color: var(--tx-4); }
  .auto { display: flex; align-items: center; gap: 10px; align-self: end; min-height: 46px; padding: 8px 14px; line-height: 1.35; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); font-size: 12.5px; color: var(--tx-3); }
  .auto :global(svg) { flex: none; color: var(--tx-4); }
  .ki { width: 44px; height: 44px; flex: none; display: grid; place-items: center; border-radius: 12px; border: 1px solid; }
  .kt { flex: 1; display: flex; flex-direction: column; gap: 4px; }
  .kt b { font-size: 15px; color: var(--tx); }
  .subs { display: flex; flex-wrap: wrap; gap: 6px 16px; margin-top: 6px; }
  .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .seg.wide { display: flex; }
  .seg.wide button { flex: 1; justify-content: center; height: 38px; }
  .f { display: flex; flex-direction: column; gap: 16px; }
  .body { display: flex; flex-direction: column; gap: 14px; max-height: min(64vh, 680px); overflow-y: auto; margin: 0 -10px; padding: 2px 10px 4px; }
  .opt { font-weight: 400; color: var(--tx-4); font-size: 12px; margin-left: 4px; }
  .ghead { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 6px; }
  .ghead .group { margin: 0; }
  .seg { display: inline-flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); }
  .seg button { display: inline-flex; align-items: center; gap: 7px; height: 30px; padding: 0 12px; border-radius: 7px; border: 0; background: none; font-size: 12.5px; color: var(--tx-3); cursor: pointer; transition: background .15s, color .15s; }
  .seg button:hover { color: var(--hi); }
  .seg button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
  .seg button.on :global(svg) { color: var(--red); }
  .span { grid-column: 1 / -1; }
  .group { margin: 6px 0 -4px; font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .retest { display: flex; align-items: center; gap: 14px; padding: 14px 16px; border-radius: 12px; border: 1px solid var(--line); background: var(--sunk); }
  .retest.on { border-color: var(--tint-line); }
  .rt { flex: 1; display: flex; flex-direction: column; }
  .rt b { font-size: 14px; }
  .rt small { color: var(--tx-3); font-size: 12.5px; }
  .days { display: flex; align-items: center; gap: 8px; font-size: 12.5px; color: var(--tx-3); white-space: nowrap; }
  .sw { position: relative; flex: none; cursor: pointer; }
  .sw input { position: absolute; opacity: 0; inset: 0; }
  .track { display: block; width: 40px; height: 22px; border-radius: 11px; background: var(--line-2); transition: background .15s; position: relative; }
  .track span { position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: var(--tx-1); transition: transform .15s; }
  .sw input:checked + .track { background: var(--red); }
  .sw input:checked + .track span { transform: translateX(18px); background: #fff; }
  .sw input:focus-visible + .track { box-shadow: 0 0 0 3px rgba(224,52,63,.3); }
  .btns { display: flex; gap: 10px; padding-top: 16px; border-top: 1px solid var(--line); }
  .sp { flex: 1; }
  @media (max-width: 640px) { .kinds { grid-template-columns: 1fr; } }
</style>
