<script>
  import Icon from '../../lib/Icon.svelte';
  import ProjectForm from './ProjectForm.svelte';
  import Summary from './Summary.svelte';
  import Scope from './Scope.svelte';
  import Documents from './Documents.svelte';
  import Modal from '../../lib/Modal.svelte';
  import Reports from './Reports.svelte';
  import Logbook from './Logbook.svelte';
  import NotesPanel from '../../lib/NotesPanel.svelte';
  import { kindOf } from '../../lib/labels.js';
  import Tag from '../../lib/Tag.svelte';
  import Challenges from './Challenges.svelte';
  import Writeup from './Writeup.svelte';
  import Findings from './Findings.svelte';
  import Evidence from './Evidence.svelte';
  import Report from './Report.svelte';
  import CtfWriteups from './CtfWriteups.svelte';
  import Tools from './Tools.svelte';
  import { get, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { id, tab = 'resumen' } = $props();
  let p = $state(null);
  let missing = $state(false);
  let editing = $state(false);
  let menu = $state(false);
  let confirmDel = $state(false);
  let delText = $state('');

  function load() {
    get(`/projects/${id}`).then((d) => { p = d; missing = false; }).catch((e) => { if (e.status === 404) missing = true; });
  }
  $effect(() => { id; load(); });

  // Cada tipo de proyecto tiene sus propias pestañas.
  let tabs = $derived.by(() => {
    if (!p) return [];
    const soon = (id, label) => ({ id, label, soon: true });
    const T = (id, label) => ({ id, label });
    if (p.kind === 'cliente') return [T('resumen', 'Resumen'), T('alcance', 'Alcance'), T('documentos', 'Documentos'), T('bitacora', 'Bitácora'),
      T('hallazgos', 'Hallazgos'), T('evidencias', 'Evidencias'), T('informe', 'Informe'), T('notas', 'Notas'), T('herramientas', 'Herramientas')];
    if (p.kind === 'bugbounty') return [T('resumen', 'Resumen'), T('alcance', 'Alcance'), T('reportes', 'Reportes'), T('evidencias', 'Evidencias'),
      T('bitacora', 'Bitácora'), T('notas', 'Notas'), T('herramientas', 'Herramientas')];
    if (p.practice_type === 'ctf') return [T('resumen', 'Resumen'), T('retos', 'Retos'), T('writeups', 'Write-ups'), T('notas', 'Notas'), T('herramientas', 'Herramientas')];
    if (p.practice_type === 'laboratorio') return [T('resumen', 'Resumen'), T('alcance', 'Objetivo'), T('writeup', 'Write-up'), T('notas', 'Notas'), T('herramientas', 'Herramientas')];
    return [T('resumen', 'Resumen'), T('alcance', 'Alcance'), T('hallazgos', 'Hallazgos'), T('evidencias', 'Evidencias'), T('writeup', 'Write-up'),
      T('informe', 'Informe'), T('notas', 'Notas'), T('herramientas', 'Herramientas')];
  });
  let k = $derived(p ? kindOf(p) : null);

  async function archive() {
    menu = false;
    p = await api('PATCH', `/projects/${id}`, { archived: !p.archived });
    toast(p.archived ? 'Proyecto archivado.' : 'Proyecto restaurado.');
  }
  async function remove() {
    await api('DELETE', `/projects/${id}`);
    toast('Proyecto eliminado.');
    location.hash = '#/proyectos';
  }
</script>

{#if missing}
  <section class="card gone"><p>Este proyecto no existe o fue eliminado.</p><a class="btn ghost sm" href="#/proyectos">Volver a proyectos</a></section>
{:else if p}
  <header class="ph">
    <div class="crumb"><a href="#/proyectos">Proyectos</a><span>/</span>{p.name}</div>
    <div class="row">
      <div class="title">
        <div class="t1"><h1>{p.name}</h1>
          <span class="meta"><Tag icon={k.glyph} color={k.color} label={k.label} />
          {#if p.kind === 'cliente' && p.service}<i></i><span class="svc">{p.service}</span>{:else if p.platform}<i></i><span class="svc">{p.platform}</span>{/if}
          {#if p.archived}<i></i><Tag icon="layers" color="#8b8b94" label="Archivado" />{/if}</span></div>
        <p class="mono">{[p.code, ...p.targets].join(' · ')}</p>
      </div>
      <div class="acts">
        <button class="btn ghost sm" onclick={() => (editing = true)}><Icon name="edit" size={15} />Editar</button>
        <div class="menu-wrap">
          <button class="btn ghost sm sq" onclick={() => (menu = !menu)} aria-label="Más acciones"><Icon name="more" size={16} /></button>
          {#if menu}
            <div class="menu card" role="menu">
              <button onclick={archive}><Icon name="stash" size={15} />{p.archived ? 'Restaurar' : 'Archivar'}</button>
              <button class="danger" onclick={() => { menu = false; confirmDel = true; }}><Icon name="trash" size={15} />Eliminar proyecto</button>
            </div>
          {/if}
        </div>
      </div>
    </div>
    <nav class="tabs">
      {#each tabs as t}
        {#if t.soon}<span class="tb soon" title="Llega en una próxima etapa">{t.label}</span>
        {:else}<a class="tb" class:on={tab === t.id} href="#/proyectos/{id}/{t.id}" data-tour="tab-{t.id}">{t.label}</a>{/if}
      {/each}
    </nav>
  </header>

  {#if tab === 'alcance' && p.practice_type !== 'ctf'}<Scope project={p} onchange={load} />
  {:else if tab === 'retos' && p.practice_type === 'ctf'}<Challenges project={p} />
  {:else if tab === 'hallazgos' && (p.kind === 'cliente' || p.practice_type === 'entorno')}<Findings project={p} />
  {:else if tab === 'evidencias' && (p.kind !== 'practica' || p.practice_type === 'entorno')}<Evidence project={p} />
  {:else if tab === 'informe' && (p.kind === 'cliente' || p.practice_type === 'entorno')}<Report project={p} />
  {:else if tab === 'writeups' && p.practice_type === 'ctf'}<CtfWriteups project={p} />
  {:else if tab === 'writeup' && p.kind === 'practica' && p.practice_type !== 'ctf'}<Writeup project={p} />
  {:else if tab === 'documentos' && p.kind === 'cliente'}<Documents project={p} onchange={load} />
  {:else if tab === 'reportes' && p.kind === 'bugbounty'}<Reports project={p} onchange={load} />
  {:else if tab === 'bitacora' && p.kind !== 'practica'}<Logbook project={p} />
  {:else if tab === 'herramientas'}<Tools project={p} />
  {:else if tab === 'notas'}<NotesPanel pid={p.id} emptyTitle="Sin notas en este proyecto"
    emptyText="Tu cuaderno de trabajo: salida de herramientas, ideas, payloads, capturas y GIFs. Es opcional: úsalo solo si te sirve." />
  {:else}<Summary project={p} onchange={(np) => { if (np) p = { ...p, ...np }; load(); }} />{/if}
{/if}

{#if editing}<ProjectForm project={p} onclose={() => (editing = false)} onsaved={(np) => { editing = false; p = { ...p, ...np }; load(); toast('Proyecto actualizado.'); }} />{/if}
{#if confirmDel}
  <Modal cmd="reves rm --proyecto" title="Eliminar proyecto" onclose={() => { confirmDel = false; delText = ''; }} width={480}>
    <p class="warnp">Se eliminarán para siempre el alcance, los documentos y sus archivos cifrados. Esta acción no se puede deshacer.</p>
    <div class="field"><label for="dt">Escribe <b>{p.name}</b> para confirmar</label><input id="dt" class="input" bind:value={delText} autocomplete="off" /></div>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = false)}>Cancelar</button>
      <button class="btn sm" disabled={delText.trim() !== p.name} onclick={remove}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}

<svelte:window onclick={(e) => { if (menu && !e.target.closest('.menu-wrap')) menu = false; }} />

<style>
  .ph { display: flex; flex-direction: column; gap: 14px; }
  .crumb { display: flex; gap: 8px; font-size: 13px; color: var(--tx-3); }
  .crumb a { color: var(--tx-3); } .crumb a:hover { color: var(--hi); }
  .crumb span { color: var(--tx-4); }
  .row { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 16px; }
  .title { min-width: 0; display: flex; flex-direction: column; gap: 6px; }
  .t1 { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
  h1 { margin: 0; font-size: 28px; font-weight: 800; letter-spacing: -0.6px; }
  .svc { font-size: 13px; color: var(--tx-3); }
  .meta { display: inline-flex; align-items: center; gap: 12px; margin-left: 6px; padding-top: 4px; }
  .meta i { width: 4px; height: 4px; border-radius: 1px; background: var(--line-3); transform: rotate(45deg); }
  .title p { margin: 0; font-size: 12.5px; color: var(--tx-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .acts { display: flex; gap: 10px; }
  .sq { width: 38px; padding: 0; }
  .menu-wrap { position: relative; }
  .menu { position: absolute; right: 0; top: 44px; z-index: 30; min-width: 210px; padding: 6px; display: flex; flex-direction: column; border-color: var(--line-2); box-shadow: 0 20px 50px -20px var(--shade); }
  .menu button { display: flex; align-items: center; gap: 10px; padding: 9px 10px; border-radius: 8px; background: none; border: 0; text-align: left; font-size: 13.5px; color: var(--tx-1); cursor: pointer; }
  .menu button:hover { background: var(--raise); color: var(--hi); }
  .menu .danger:hover { color: #ff6b74; }
  .tabs { display: flex; gap: 4px; padding: 5px; border-radius: 12px; background: var(--glass); border: 1px solid var(--line); overflow-x: auto; align-self: flex-start; max-width: 100%; }
  .tb { padding: 8px 14px; border-radius: 8px; font-size: 13.5px; color: var(--tx-3); white-space: nowrap; transition: background .15s, color .15s; }
  .tb:hover { color: var(--hi); background: var(--card-2); }
  .tb.on { color: var(--hi); font-weight: 600; background: var(--on); box-shadow: inset 0 0 0 1px var(--line-3); }
  .tb.soon { color: var(--tx-5); cursor: default; }
  .tb.soon:hover { background: none; }
  .gone { padding: 32px; display: flex; flex-direction: column; align-items: flex-start; gap: 14px; }
  .gone p { margin: 0; color: var(--tx-3); }
  .warnp { margin: -6px 0 0; color: #f0b98a; font-size: 13.5px; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
</style>
