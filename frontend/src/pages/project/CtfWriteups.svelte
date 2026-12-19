<script>
  // Write-ups de un CTF: uno general del evento y uno por reto. Al final se arma un solo documento.
  import Icon from '../../lib/Icon.svelte';
  import Glyph from '../../lib/Glyph.svelte';
  import NoteEditor from '../../lib/NoteEditor.svelte';
  import { cat } from '../../lib/catalog.svelte.js';
  import { get, post, download } from '../../lib/api.js';
  import { render } from '../../lib/markdown.js';
  import { printDoc } from '../../lib/printDoc.js';
  import { toast } from '../../lib/toast.svelte.js';
  import { ctfEventStarter, challengeStarter } from '../../lib/writeups.js';

  let { project: p } = $props();
  let ch = $state(null);
  let wus = $state([]);
  let sel = $state('evento');
  let note = $state(undefined);
  let menu = $state(false);
  const base = `/projects/${p.id}`;
  const category = (id) => cat.ctf_category.find((c) => c.id === id) || { name: id, icon: 'puzzle', color: '#8d8d96' };
  const STATUS = { pendiente: '#8d8d96', en_curso: '#bea27a', resuelto: '#77a88d' };

  async function load() {
    const [c, w] = await Promise.all([get(`${base}/challenges`), get(`${base}/notes?kind=writeup`)]);
    ch = c; wus = w.items;
    await open(sel);
  }
  $effect(() => { load(); });

  const wuOf = (key) => wus.find((w) => (key === 'evento' ? !w.challenge_id : w.challenge_id === key));
  async function open(key) {
    sel = key;
    const w = wuOf(key);
    note = w ? await get(`/notes/${w.id}`) : null;
  }
  async function start(blank = false) {
    const c = sel === 'evento' ? null : ch.items.find((x) => x.id === sel);
    const body = blank ? '' : c ? challengeStarter(c, category(c.category).name) : ctfEventStarter(p, ch.stats);
    note = await post(`${base}/notes?kind=writeup`, { title: c ? c.name : `Write-up: ${p.name}`, body, ...(c ? { challenge_id: c.id } : {}) });
    wus = (await get(`${base}/notes?kind=writeup`)).items;
  }
  async function removed() { wus = (await get(`${base}/notes?kind=writeup`)).items; note = null; }
  function saved(n) { const i = wus.findIndex((w) => w.id === n.id); if (i >= 0) wus[i] = { ...wus[i], size: n.body.length }; }

  // Primero los resueltos, luego el resto; dentro, por categoría.
  let list = $derived((ch?.items || []).toSorted((a, b) => (b.status === 'resuelto') - (a.status === 'resuelto')
    || cat.ctf_category.findIndex((c) => c.id === a.category) - cat.ctf_category.findIndex((c) => c.id === b.category)));
  let current = $derived(sel === 'evento' ? null : ch?.items.find((x) => x.id === sel));

  async function pdf() {
    menu = false;
    try { const d = await get(`${base}/writeups/document`); printDoc(d.title, render(d.markdown.replace(/^# .*\n+/, '')), { kind: 'Write-ups del evento', meta: [p.platform, p.team && `equipo ${p.team}`, ch?.stats && `${ch.stats.solved} de ${ch.stats.total} retos`] }); } catch (e) { toast(e.message, 'err'); }
  }
  async function zip() {
    menu = false;
    try { await download(`${base}/writeups/export`, 'writeups.zip'); } catch (e) { toast(e.message, 'err'); }
  }
</script>

<svelte:window onclick={(e) => { if (menu && !e.target.closest('.exp')) menu = false; }} />

{#if ch}
  <div class="ly">
    <aside class="card side">
      <div class="sh">
        <span class="cnt"><b class="mono">{wus.length}</b> write-up{wus.length === 1 ? '' : 's'}</span>
        <div class="exp">
          <button class="btn ghost sm" disabled={!wus.length} onclick={() => (menu = !menu)}><Icon name="download" size={14} />Documento</button>
          {#if menu}
            <div class="menu card" role="menu">
              <button onclick={zip}><Icon name="file" size={15} /><span>Markdown<small>todos en un .zip con imágenes</small></span></button>
              <button onclick={pdf}><Icon name="download" size={15} /><span>PDF<small>todos en un solo documento</small></span></button>
            </div>
          {/if}
        </div>
      </div>
      <div class="items">
        <button class="it ev" class:on={sel === 'evento'} onclick={() => open('evento')}>
          <Icon name="trophy" size={15} stroke="#c0767c" /><b>Write-up del evento</b>{#if wuOf('evento')}<span class="has" title="Tiene write-up"><Glyph name="doc-pen" size={14} color="#8d8d96" /></span>{/if}
        </button>
        <p class="gh">Retos</p>
        {#each list as c (c.id)}
          {@const k = category(c.category)}
          <button class="it" class:on={sel === c.id} onclick={() => open(c.id)}>
            <Glyph name={k.icon} size={14} color={k.color} />
            <b>{c.name}</b>
            <i class="st" style="background:{STATUS[c.status]}"></i>
            {#if wuOf(c.id)}<span class="has" title="Tiene write-up"><Glyph name="doc-pen" size={14} color="#8d8d96" /></span>{:else}<span class="has"></span>{/if}
          </button>
        {:else}
          <p class="none">Agrega retos en la pestaña Retos para escribir su write-up.</p>
        {/each}
      </div>
    </aside>

    {#if note}
      {#key note.id}<NoteEditor {note} noun="write-up" docMeta={[p.name, current ? category(current.category).name : p.platform]} onsaved={saved} ondeleted={removed} placeholder="Cómo lo resolviste: análisis, comandos, capturas…" />{/key}
    {:else if note === null}
      <section class="card start">
        <span class="ico">{#if current}<Glyph name={category(current.category).icon} size={22} color={category(current.category).color} />{:else}<Icon name="trophy" size={22} stroke="#c0767c" />{/if}</span>
        <h2>{current ? current.name : 'Write-up del evento'}</h2>
        <p>{current ? (current.status === 'resuelto' ? 'Cuenta cómo lo resolviste. La estructura trae la categoría, los puntos, la conexión y la flag.' : 'Todavía no está resuelto, pero puedes ir anotando el análisis.')
          : 'Un resumen del evento: equipo, resultado y lo aprendido. Va al inicio del documento completo.'}</p>
        <div class="acts">
          <button class="btn sm" onclick={() => start()}><Icon name="plus" size={15} width={2.4} />Empezar con estructura</button>
          <button class="btn ghost sm" onclick={() => start(true)}>En blanco</button>
        </div>
        <small>Opcional: solo escribe los que quieras compartir.</small>
      </section>
    {/if}
  </div>
{/if}

<style>
  .ly { display: grid; grid-template-columns: 290px minmax(0, 1fr); gap: 20px; align-items: stretch; flex: 1; min-height: 0; }
  .side { display: flex; flex-direction: column; min-height: 640px; }
  .sh { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 12px 12px 12px 16px; border-bottom: 1px solid var(--line); }
  .cnt { font-size: 12.5px; color: var(--tx-3); }
  .cnt b { color: var(--tx); }
  .exp { position: relative; }
  .menu { position: absolute; right: 0; top: 44px; z-index: 30; width: 250px; padding: 6px; display: flex; flex-direction: column; border-color: var(--line-2); box-shadow: 0 20px 50px -20px var(--shade); }
  .menu button { display: flex; align-items: flex-start; gap: 10px; padding: 9px 10px; border-radius: 8px; background: none; border: 0; text-align: left; font-size: 13.5px; color: var(--tx-1); cursor: pointer; }
  .menu button:hover { background: var(--raise); color: var(--hi); }
  .menu span { display: flex; flex-direction: column; }
  .menu small { font-size: 11.5px; color: var(--tx-4); }
  .items { flex: 1; overflow-y: auto; padding: 8px; display: flex; flex-direction: column; gap: 2px; }
  .gh { margin: 14px 6px 4px; font-family: var(--mono); font-size: 10.5px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .it { display: flex; align-items: center; gap: 10px; padding: 9px 10px; border-radius: 9px; border: 1px solid transparent; background: none; color: var(--tx); text-align: left; cursor: pointer; }
  .it:hover { background: var(--card-2); }
  .it.on { background: var(--raise); border-color: var(--line-2); }
  .it b { flex: 1; min-width: 0; font-size: 13.5px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ev b { font-weight: 600; }
  .st { width: 7px; height: 7px; border-radius: 50%; flex: none; }
  .has { width: 14px; height: 14px; flex: none; display: grid; place-items: center; }
  .none { margin: 6px; font-size: 12.5px; color: var(--tx-4); }
  .start { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; padding: 40px; text-align: center; }
  .start .ico { width: 52px; height: 52px; display: grid; place-items: center; border-radius: 14px; background: var(--bg-2); border: 1px solid var(--on); }
  .start h2 { margin: 0; font-size: 19px; }
  .start p { margin: 0; max-width: 460px; color: var(--tx-3); font-size: 14px; }
  .start small { color: var(--tx-4); font-size: 12px; }
  .acts { display: flex; gap: 10px; margin-top: 6px; }
  @media (max-width: 1000px) { .ly { grid-template-columns: 1fr; } .side { min-height: 0; } }
</style>
