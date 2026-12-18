<script>
  // Crear o editar un proyecto. Al crear, primero se elige el tipo.
  import Modal from '../../lib/Modal.svelte';
  import Icon from '../../lib/Icon.svelte';
  import DatePicker from '../../lib/DatePicker.svelte';
  import NumberInput from '../../lib/NumberInput.svelte';
  import Combobox from '../../lib/Combobox.svelte';
  import { KINDS, tagStyle } from '../../lib/labels.js';
  import { cat } from '../../lib/catalog.svelte.js';
  import { post, api, get } from '../../lib/api.js';

  let { project = null, onclose, onsaved } = $props();
  const editing = !!project;
  let kind = $state(project?.kind || null);
  let f = $state({
    name: project?.name || '', code: project?.code || '', service: project?.service || '',
    client_type: project?.client_type || 'empresa', location: project?.location || '',
    company: project?.company || '', contact_name: project?.contact_name || '', contact_role: project?.contact_role || '',
    contact_email: project?.contact_email || '', contact_phone: project?.contact_phone || '', emergency: project?.emergency || '',
    start_date: project?.start_date || '', end_date: project?.end_date || '', report_date: project?.report_date || '',
    retest_enabled: project?.retest_enabled ?? true, retest_days: project?.retest_days ?? 30, description: project?.description || '',
  });
  let err = $state('');
  let busy = $state(false);
  let isClient = $derived(kind === 'cliente');
  // Ejemplos distintos según el tipo de proyecto.
  const EX = {
    cliente: { name: 'Plataforma de reservas', notes: 'Contexto del cliente, objetivos o acuerdos de la reunión' },
    laboratorio: { name: 'HTB · máquina Linux', notes: 'Técnicas que quieres practicar o lo que aprendiste' },
    ctf: { name: 'picoCTF 2026 · categoría web', notes: 'Equipo, reglas del evento o retos pendientes' },
    propio: { name: 'Mi homelab', notes: 'Qué quieres probar en tus propios sistemas' },
  };
  let ex = $derived(EX[kind] || EX.cliente);

  $effect(() => {
    if (!editing) get('/settings').then((s) => { f.retest_enabled = !!s.retest_default; f.retest_days = s.retest_days; }).catch(() => {});
  });

  async function save(e) {
    e.preventDefault();
    busy = true; err = '';
    const body = { ...f, retest_days: +f.retest_days };
    if (!isClient) {
      for (const k of ['client_type', 'location', 'company', 'contact_name', 'contact_role', 'contact_email', 'contact_phone', 'emergency', 'report_date']) delete body[k];
      delete body.retest_enabled; delete body.retest_days;
    } else if (body.client_type === 'persona') {
      body.company = ''; body.contact_role = '';
    } else {
      body.location = '';
    }
    for (const k of ['start_date', 'end_date', 'report_date']) if (k in body && !body[k]) body[k] = null;
    try {
      const p = editing ? await api('PATCH', `/projects/${project.id}`, body) : await post('/projects', { kind, ...body });
      onsaved(p);
    } catch (ex) { err = ex.message; } finally { busy = false; }
  }
</script>

<Modal title={editing ? 'Editar proyecto' : kind ? `Nuevo proyecto · ${KINDS[kind].label}` : 'Nuevo proyecto'} {onclose} width={kind ? 680 : 620}>
  {#if !kind}
    <p class="lead">¿Qué tipo de proyecto vas a registrar?</p>
    <div class="kinds">
      {#each Object.entries(KINDS) as [k, v]}
        <button class="kind" onclick={() => (kind = k)}>
          <span class="tag" style={tagStyle(v.color)}>{v.label}</span>
          <span>{v.text}</span>
          <Icon name="plus" size={14} />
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
      {#if isClient}
        <div class="field"><label for="ps">Servicio</label>
          <Combobox id="ps" bind:value={f.service} options={cat.service.map((s) => s.name)} placeholder={cat.service.length ? 'Elige o escribe un servicio' : 'Escribe el servicio'}>
            {#snippet footer()}<a class="manage" href="#/catalogos/servicios" onclick={onclose}><Icon name="gear" size={13} />Administrar mis servicios</a>{/snippet}
          </Combobox></div>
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
            <div class="field"><label for="lo">Ciudad / país</label><input id="lo" class="input" bind:value={f.location} placeholder="Quito, Ecuador" /></div>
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
      <div class={isClient ? 'grid3' : 'grid2'}>
        <div class="field"><label for="d1">{isClient ? 'Inicio de las pruebas' : 'Inicio'}</label><DatePicker id="d1" bind:value={f.start_date} /></div>
        <div class="field"><label for="d2">{isClient ? 'Fin de las pruebas' : 'Fin'}</label><DatePicker id="d2" bind:value={f.end_date} /></div>
        {#if isClient}<div class="field"><label for="d3">Entrega del informe</label><DatePicker id="d3" bind:value={f.report_date} /></div>{/if}
      </div>
      {#if isClient}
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
  .manage:hover { background: #222229; color: #fff; }
  .lead { margin: -6px 0 0; color: var(--tx-3); }
  .kinds { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .kind { display: flex; flex-direction: column; align-items: flex-start; gap: 10px; padding: 16px; border-radius: 12px; border: 1px solid var(--line);
    background: #101014; text-align: left; cursor: pointer; color: var(--tx-3); font-size: 13px; position: relative; transition: border-color .15s, background .15s; }
  .kind :global(svg) { position: absolute; top: 16px; right: 16px; color: var(--tx-4); }
  .kind:hover { border-color: #3a2a2d; background: #15121a; color: #c9c9cf; }
  .f { display: flex; flex-direction: column; gap: 16px; }
  .body { display: flex; flex-direction: column; gap: 14px; max-height: min(64vh, 680px); overflow-y: auto; margin: 0 -10px; padding: 2px 10px 4px; }
  .opt { font-weight: 400; color: var(--tx-4); font-size: 12px; margin-left: 4px; }
  .ghead { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 6px; }
  .ghead .group { margin: 0; }
  .seg { display: inline-flex; gap: 2px; padding: 3px; border-radius: 10px; background: #0f0f13; border: 1px solid var(--line); }
  .seg button { display: inline-flex; align-items: center; gap: 7px; height: 30px; padding: 0 12px; border-radius: 7px; border: 0; background: none; font-size: 12.5px; color: var(--tx-3); cursor: pointer; transition: background .15s, color .15s; }
  .seg button:hover { color: #fff; }
  .seg button.on { background: #24242b; color: #fff; font-weight: 600; box-shadow: inset 0 0 0 1px #34343c; }
  .seg button.on :global(svg) { color: var(--red); }
  .span { grid-column: 1 / -1; }
  .group { margin: 6px 0 -4px; font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .retest { display: flex; align-items: center; gap: 14px; padding: 14px 16px; border-radius: 12px; border: 1px solid var(--line); background: #101014; }
  .retest.on { border-color: #3a2a2d; }
  .rt { flex: 1; display: flex; flex-direction: column; }
  .rt b { font-size: 14px; }
  .rt small { color: var(--tx-3); font-size: 12.5px; }
  .days { display: flex; align-items: center; gap: 8px; font-size: 12.5px; color: var(--tx-3); white-space: nowrap; }
  .sw { position: relative; flex: none; cursor: pointer; }
  .sw input { position: absolute; opacity: 0; inset: 0; }
  .track { display: block; width: 40px; height: 22px; border-radius: 11px; background: #2a2a31; transition: background .15s; position: relative; }
  .track span { position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: #c9c9cf; transition: transform .15s; }
  .sw input:checked + .track { background: var(--red); }
  .sw input:checked + .track span { transform: translateX(18px); background: #fff; }
  .sw input:focus-visible + .track { box-shadow: 0 0 0 3px rgba(224,52,63,.3); }
  .btns { display: flex; gap: 10px; padding-top: 16px; border-top: 1px solid var(--line); }
  .sp { flex: 1; }
  @media (max-width: 640px) { .kinds { grid-template-columns: 1fr; } }
</style>
