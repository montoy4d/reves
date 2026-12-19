<script>
  import { loc } from '../../lib/i18n.js';
  // Comandos reutilizables con variables: la pestaña Herramientas de cada proyecto los rellena.
  import Icon from '../../lib/Icon.svelte';
  import Select from '../../lib/Select.svelte';
  import Modal from '../../lib/Modal.svelte';
  import { CMD_CATEGORIES, CMD_VARS, cmdParts } from '../../lib/labels.js';
  import { get, post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  const base = '/library/commands';
  let items = $state(null);
  let edit = $state(null);
  let confirmDel = $state(null);
  const catOpts = Object.entries(CMD_CATEGORIES).map(([k, v]) => ({ value: k, label: v }));

  async function load() { items = (await get(`${base}?lang=${loc()}`)).items; }
  $effect(() => { load(); });

  const blank = () => ({ name: '', tool: '', command: '', category: 'reconocimiento', notes: '' });
  async function submit(e) {
    e.preventDefault();
    const { id, name, tool, command, category, notes } = edit;
    try {
      if (id) await api('PATCH', `${base}/${id}`, { name, tool, command, category, notes });
      else await post(base, { name, tool, command, category, notes });
      edit = null; await load();
    } catch (ex) { toast(ex.message, 'err'); }
  }
  async function remove() {
    await api('DELETE', `${base}/${confirmDel.id}`); confirmDel = null; await load();
  }
  function insertVar(v) {
    edit.command = (edit.command.replace(/\s*$/, '') + ' {' + v + '}').trimStart();
  }
  let groups = $derived(items ? Object.keys(CMD_CATEGORIES).map((k) => [k, items.filter((c) => c.category === k)]).filter(([, l]) => l.length) : []);
</script>

{#if items}
  <div class="ly">
    <div class="main">
      <div class="bar card">
        <span class="muted">{items.length} comando{items.length === 1 ? '' : 's'} · se rellenan con los datos de cada proyecto en su pestaña Herramientas</span>
        <button class="btn sm" onclick={() => (edit = blank())}><Icon name="plus" size={15} width={2.4} />Nuevo comando</button>
      </div>
      {#each groups as [k, list] (k)}
        <section class="card grp">
          <p class="gh">{CMD_CATEGORIES[k]}<span class="mono">{list.length}</span></p>
          {#each list as c (c.id)}
            <div class="row">
              <div class="info">
                <div class="l1"><b>{c.name}</b>{#if c.tool}<span class="tool mono">{c.tool}</span>{/if}</div>
                <code class="cmd">{#each cmdParts(c.command) as part}{#if part.v}<span class="var">{'{' + part.v + '}'}</span>{:else}{part.t}{/if}{/each}</code>
                {#if c.notes}<span class="note">{c.notes}</span>{/if}
              </div>
              <div class="acts">
                <button class="icon-btn" onclick={() => (edit = { ...c })} aria-label="Editar {c.name}"><Icon name="edit" size={15} /></button>
                <button class="icon-btn danger" onclick={() => (confirmDel = c)} aria-label="Eliminar {c.name}"><Icon name="trash" size={15} /></button>
              </div>
            </div>
          {/each}
        </section>
      {:else}
        <section class="card grp"><p class="none">Sin comandos. Agrega los que usas en cada pentest.</p></section>
      {/each}
    </div>
    <aside class="card help">
      <span class="hi"><Icon name="terminal" size={18} stroke="#e0343f" /></span>
      <h2>Variables</h2>
      <p>Escríbelas entre llaves. En cada proyecto se reemplazan solas y puedes cambiarlas antes de copiar.</p>
      <ul>
        {#each Object.entries(CMD_VARS) as [v, txt]}<li><code class="mono">{'{' + v + '}'}</code><span>{txt}</span></li>{/each}
      </ul>
    </aside>
  </div>
{/if}

{#if edit}
  <Modal cmd={edit.id ? 'reves edit --comando' : 'reves add --comando'} title={edit.id ? 'Editar comando' : 'Nuevo comando'} onclose={() => (edit = null)} width={620}>
    <form class="nf" onsubmit={submit}>
      <div class="g2">
        <div class="field"><label for="cn">Nombre</label><input id="cn" class="input" bind:value={edit.name} placeholder="Fuzzing de parámetros" required /></div>
        <div class="field"><label for="ct">Herramienta <span class="opt">opcional</span></label><input id="ct" class="input mono" bind:value={edit.tool} placeholder="ffuf" /></div>
      </div>
      <div class="field"><label for="cc">Comando</label>
        <textarea id="cc" class="input mono" rows="3" bind:value={edit.command} placeholder={'ffuf -u {url}/FUZZ -w {wordlist}'} required></textarea>
        <div class="chips">{#each Object.keys(CMD_VARS) as v}<button type="button" class="chip mono" onclick={() => insertVar(v)}>{'{' + v + '}'}</button>{/each}</div>
      </div>
      <div class="field"><label for="cg">Categoría</label><Select id="cg" bind:value={edit.category} options={catOpts} /></div>
      <div class="field"><label for="cno">Nota <span class="opt">opcional</span></label><input id="cno" class="input" bind:value={edit.notes} placeholder="Ajusta -mc según la app" /></div>
      <div class="btns"><button type="button" class="btn ghost sm" onclick={() => (edit = null)}>Cancelar</button><button class="btn sm" disabled={!edit.name.trim() || !edit.command.trim()}>{edit.id ? 'Guardar' : 'Agregar comando'}</button></div>
    </form>
  </Modal>
{/if}
{#if confirmDel}
  <Modal cmd="reves rm --comando" title="Eliminar comando" onclose={() => (confirmDel = null)} width={440}>
    <p class="warnp">Se eliminará «{confirmDel.name}» de tus comandos.</p>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = null)}>Cancelar</button><button class="btn sm" onclick={remove}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}

<style>
  .ly { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 20px; align-items: start; }
  .main { display: flex; flex-direction: column; gap: 14px; min-width: 0; }
  .bar { display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 12px 14px 12px 20px; font-size: 13px; }
  .grp { padding: 8px 8px 6px; display: flex; flex-direction: column; }
  .gh { margin: 0; padding: 8px 12px 6px; display: flex; gap: 8px; align-items: baseline; font-family: var(--mono); font-size: 11px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .gh span { letter-spacing: 0; }
  .row { display: flex; align-items: flex-start; gap: 12px; padding: 12px; border-radius: 10px; }
  .row:hover { background: var(--hover); }
  .row + .row { border-top: 1px dashed var(--line); }
  .info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 6px; }
  .l1 { display: flex; align-items: center; gap: 10px; }
  .l1 b { font-size: 14px; font-weight: 600; }
  .tool { font-size: 11px; padding: 2px 7px; border-radius: 5px; background: var(--raise); border: 1px solid var(--line-2); color: var(--tx-1); }
  .cmd { display: block; font-family: var(--mono); font-size: 12.5px; color: var(--tx-1); background: var(--sunk); border: 1px solid var(--line); border-radius: 8px; padding: 8px 12px; white-space: pre-wrap; word-break: break-all; }
  .var { color: #c0767c; }
  .note { font-size: 12px; color: var(--tx-4); }
  .acts { display: flex; gap: 2px; opacity: .55; transition: opacity .15s; }
  .row:hover .acts { opacity: 1; }
  .none { margin: 0; padding: 30px; text-align: center; color: var(--tx-4); font-size: 13px; }
  .help { padding: 24px; display: flex; flex-direction: column; gap: 10px; position: sticky; top: 20px; }
  .hi { width: 42px; height: 42px; display: grid; place-items: center; border-radius: 11px; background: var(--tint); border: 1px solid var(--tint-line); margin-bottom: 4px; }
  .help h2 { margin: 0; font-size: 17px; }
  .help p { margin: 0; color: var(--tx-3); font-size: 13.5px; }
  .help ul { list-style: none; margin: 8px 0 0; padding: 14px 0 0; border-top: 1px solid var(--line); display: flex; flex-direction: column; gap: 10px; }
  .help li { display: grid; grid-template-columns: 92px 1fr; gap: 10px; font-size: 12.5px; color: var(--tx-1); align-items: baseline; }
  .help li code { font-size: 11.5px; color: #c0767c; }
  .nf { display: flex; flex-direction: column; gap: 14px; }
  .g2 { display: grid; grid-template-columns: 1.4fr 1fr; gap: 12px; }
  .opt { font-weight: 400; color: var(--tx-4); font-size: 12px; margin-left: 4px; }
  textarea { resize: vertical; font-size: 13px; line-height: 1.5; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .chip { font-size: 11.5px; padding: 4px 9px; border-radius: 6px; border: 1px solid var(--line-2); background: var(--hover); color: #c0767c; cursor: pointer; }
  .chip:hover { border-color: var(--line-3); color: #e0a0a5; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  .warnp { margin: -6px 0 0; color: #d9b48f; font-size: 13.5px; }
  @media (max-width: 1100px) { .ly { grid-template-columns: 1fr; } .help { position: static; } }
</style>
