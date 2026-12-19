<script>
  // Editor Markdown con vista previa al lado, capturas pegadas y guardado automático.
  import Icon from './Icon.svelte';
  import Modal from './Modal.svelte';
  import { render } from './markdown.js';
  import { printDoc } from './printDoc.js';
  import { api, upload, download } from './api.js';
  import { toast } from './toast.svelte.js';
  import { ago } from './time.js';

  let { note, onsaved = () => {}, ondeleted = () => {}, deletable = true, noun = 'nota', docMeta = [], placeholder = 'Escribe en Markdown… pega capturas o GIFs con Ctrl+V' } = $props();
  let title = $state(note.title);
  let body = $state(note.body);
  let mode = $state('split');
  let saving = $state(false);
  let savedAt = $state(note.updated_at);
  let dirty = $state(false);
  let uploading = $state(0);
  let ta = $state();
  let confirmDel = $state(false);
  let menu = $state(false);
  let html = $derived(render(body));
  let words = $derived(body.trim() ? body.trim().split(/\s+/).length : 0);
  let timer;

  function touch() {
    dirty = true;
    clearTimeout(timer);
    timer = setTimeout(save, 700);
  }
  async function save() {
    if (!dirty) return;
    saving = true;
    dirty = false;
    try {
      const n = await api('PATCH', `/notes/${note.id}`, { title, body });
      savedAt = n.updated_at;
      onsaved(n);
    } catch (e) { dirty = true; toast(e.message, 'err'); } finally { saving = false; }
  }
  $effect(() => () => { clearTimeout(timer); if (dirty) save(); });

  function insert(before, after = '', fallback = '') {
    const s = ta.selectionStart, e = ta.selectionEnd;
    const sel = body.slice(s, e) || fallback;
    body = body.slice(0, s) + before + sel + after + body.slice(e);
    touch();
    requestAnimationFrame(() => { ta.focus(); ta.selectionStart = s + before.length; ta.selectionEnd = s + before.length + sel.length; });
  }
  function line(prefix) {
    const s = ta.selectionStart;
    const start = body.lastIndexOf('\n', s - 1) + 1;
    body = body.slice(0, start) + prefix + body.slice(start);
    touch();
    requestAnimationFrame(() => { ta.focus(); ta.selectionStart = ta.selectionEnd = s + prefix.length; });
  }
  function key(e) {
    if (e.key === 'Tab') { e.preventDefault(); insert('  '); }
    if ((e.ctrlKey || e.metaKey) && e.key === 'b') { e.preventDefault(); insert('**', '**', 'texto'); }
    if ((e.ctrlKey || e.metaKey) && e.key === 'i') { e.preventDefault(); insert('_', '_', 'texto'); }
    if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); clearTimeout(timer); save(); }
  }
  async function addImages(fileList) {
    const all = [...fileList];
    const imgs = all.filter((f) => /^image\/(png|jpe?g|gif|webp)$/.test(f.type));
    const big = imgs.filter((f) => f.size > 20 * 1024 * 1024);
    if (all.length > imgs.length) toast('Solo se insertan imágenes PNG, JPG, GIF o WebP.', 'err');
    if (big.length) toast('Una imagen supera el límite de 20 MB.', 'err');
    const ok = imgs.filter((f) => f.size <= 20 * 1024 * 1024);
    if (!ok.length) return false;
    const imgsOk = ok;
    for (const f of imgsOk) {
      uploading++;
      try {
        const name = f.name && f.name !== 'image.png' ? f.name : `captura-${Date.now()}.${f.type.split('/')[1]}`;
        const a = await upload(`/notes/${note.id}/assets`, new File([f], name, { type: f.type }));
        insert(`\n![${name.replace(/\.[^.]+$/, '')}](${a.url})\n`);
      } catch (e) { toast(e.message, 'err'); } finally { uploading--; }
    }
    return true;
  }
  function paste(e) {
    const fl = e.clipboardData?.files;
    if (fl?.length && [...fl].some((f) => f.type.startsWith('image/'))) { e.preventDefault(); addImages(fl); }
  }
  function drop(e) {
    if (e.dataTransfer?.files?.length) { e.preventDefault(); addImages(e.dataTransfer.files); }
  }
  let picker;
  async function copyMd() {
    try { await navigator.clipboard.writeText(`# ${title}\n\n${body}`); toast('Markdown copiado.'); } catch {}
  }
  async function togglePin() {
    const n = await api('PATCH', `/notes/${note.id}`, { pinned: !note.pinned });
    note.pinned = n.pinned; onsaved(n);
  }
  async function del() {
    await api('DELETE', `/notes/${note.id}`);
    confirmDel = false;
    ondeleted(note);
  }
</script>

<svelte:window onclick={(e) => { if (menu && !e.target.closest('.exp')) menu = false; }} />

<section class="card ed">
  <header class="top">
    <input class="title" bind:value={title} oninput={touch} placeholder="Título" aria-label="Título" />
    <div class="tools">
      <span class="state mono">{uploading ? 'Subiendo imagen…' : saving ? 'Guardando…' : dirty ? 'Sin guardar' : `Guardado ${ago(savedAt)}`}</span>
      <div class="seg" role="radiogroup" aria-label="Vista">
        <button class:on={mode === 'edit'} onclick={() => (mode = 'edit')} title="Solo editor" aria-label="Solo editor"><Icon name="edit" size={14} /></button>
        <button class:on={mode === 'split'} onclick={() => (mode = 'split')} title="Dividido" aria-label="Dividido"><Icon name="sidebar" size={14} /></button>
        <button class:on={mode === 'view'} onclick={() => (mode = 'view')} title="Solo lectura" aria-label="Solo lectura"><Icon name="eye" size={14} /></button>
      </div>
      {#if 'pinned' in note && deletable}<button class="icon-btn" class:pin={note.pinned} onclick={togglePin} title={note.pinned ? 'Quitar de fijadas' : 'Fijar arriba'} aria-label="Fijar"><Icon name="pin2" size={15} /></button>{/if}
      <div class="exp">
        <button class="btn ghost sm" onclick={() => (menu = !menu)}><Icon name="download" size={15} />Exportar</button>
        {#if menu}
          <div class="menu card" role="menu">
            <button onclick={() => { menu = false; download(`/notes/${note.id}/export`, 'nota.zip'); }}><Icon name="file" size={15} /><span>Markdown<small>.zip con sus imágenes</small></span></button>
            <button onclick={() => { menu = false; printDoc(title, html, { kind: noun === 'nota' ? 'Nota' : 'Write-up', meta: docMeta }); }}><Icon name="download" size={15} /><span>PDF<small>con “Guardar como PDF”</small></span></button>
            <button onclick={() => { menu = false; copyMd(); }}><Icon name="copy" size={15} /><span>Copiar Markdown<small>para pegarlo donde quieras</small></span></button>
          </div>
        {/if}
      </div>
      {#if deletable}<button class="icon-btn danger" onclick={() => (confirmDel = true)} aria-label="Eliminar {noun}"><Icon name="trash" size={15} /></button>{/if}
    </div>
  </header>

  {#if mode !== 'view'}
    <div class="bar">
      <button onclick={() => line('## ')} title="Título" aria-label="Título"><Icon name="heading" size={15} /></button>
      <button onclick={() => insert('**', '**', 'texto')} title="Negrita (Ctrl+B)" aria-label="Negrita"><Icon name="bold" size={15} /></button>
      <button onclick={() => insert('_', '_', 'texto')} title="Cursiva (Ctrl+I)" aria-label="Cursiva"><Icon name="italic" size={15} /></button>
      <button onclick={() => insert('`', '`', 'código')} title="Código en línea" aria-label="Código en línea"><Icon name="codei" size={15} /></button>
      <button onclick={() => insert('\n```bash\n', '\n```\n', 'comando')} title="Bloque de código" aria-label="Bloque de código"><Icon name="codeb" size={15} /></button>
      <span class="sep"></span>
      <button onclick={() => line('- ')} title="Lista" aria-label="Lista"><Icon name="list" size={15} /></button>
      <button onclick={() => line('- [ ] ')} title="Tarea" aria-label="Tarea"><Icon name="task" size={15} /></button>
      <button onclick={() => line('> ')} title="Cita" aria-label="Cita"><Icon name="quote" size={15} /></button>
      <button onclick={() => insert('[', '](https://)', 'enlace')} title="Enlace" aria-label="Enlace"><Icon name="link" size={15} /></button>
      <button onclick={() => insert('\n| Columna | Columna |\n|---|---|\n| ', ' |  |\n', 'dato')} title="Tabla" aria-label="Tabla"><Icon name="table" size={15} /></button>
      <span class="sep"></span>
      <button onclick={() => picker.click()} title="Insertar imagen o GIF" aria-label="Insertar imagen"><Icon name="image" size={15} /></button>
      <input bind:this={picker} type="file" accept="image/png,image/jpeg,image/gif,image/webp" multiple hidden onchange={(e) => { addImages(e.target.files); e.target.value = ''; }} />
      <span class="hint">Imágenes PNG, JPG, GIF o WebP hasta 20 MB · pégalas con Ctrl+V o arrástralas</span>
    </div>
  {/if}

  <div class="panes {mode}">
    {#if mode !== 'view'}
      <textarea bind:this={ta} bind:value={body} oninput={touch} onkeydown={key} onpaste={paste} ondrop={drop} ondragover={(e) => e.preventDefault()} {placeholder} spellcheck="false" aria-label="Contenido en Markdown"></textarea>
    {/if}
    {#if mode !== 'edit'}
      <div class="preview md">{#if body.trim()}{@html html}{:else}<p class="muted">La vista previa aparece aquí.</p>{/if}</div>
    {/if}
  </div>
  <footer class="ft mono"><span>{words} palabras</span><span>Markdown · cifrado en este equipo</span></footer>
</section>

{#if confirmDel}
  <Modal cmd="reves rm --{noun}" title="Eliminar {noun}" onclose={() => (confirmDel = false)} width={440}>
    <p class="muted">Se eliminará «{title}» y sus imágenes. No se puede deshacer.</p>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = false)}>Cancelar</button><button class="btn sm" onclick={del}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}

<style>
  .ed { display: flex; flex-direction: column; min-height: 640px; height: 100%; overflow: hidden; }
  .top { display: flex; align-items: center; gap: 14px; padding: 16px 18px; border-bottom: 1px solid var(--line); }
  .title { flex: 1; min-width: 0; background: none; border: 0; outline: none; font-size: 19px; font-weight: 700; color: var(--tx); }
  .title::placeholder { color: var(--tx-4); }
  .tools { display: flex; align-items: center; gap: 8px; }
  .state { font-size: 11px; color: var(--tx-4); white-space: nowrap; margin-right: 4px; }
  .seg { display: inline-flex; gap: 2px; padding: 3px; border-radius: 9px; background: var(--sunk); border: 1px solid var(--line); }
  .seg button { width: 30px; height: 26px; display: grid; place-items: center; border: 0; border-radius: 6px; background: none; color: var(--tx-3); cursor: pointer; }
  .seg button.on { background: var(--on); color: var(--hi); box-shadow: inset 0 0 0 1px var(--line-3); }
  .icon-btn.pin { color: var(--red-2); }
  .exp { position: relative; }
  .menu { position: absolute; right: 0; top: 44px; z-index: 30; min-width: 240px; padding: 6px; display: flex; flex-direction: column; border-color: var(--line-2); box-shadow: 0 20px 50px -20px var(--shade); }
  .menu button { display: flex; align-items: center; gap: 10px; padding: 9px 10px; border-radius: 8px; background: none; border: 0; text-align: left; font-size: 13.5px; color: var(--tx-1); cursor: pointer; }
  .menu button:hover { background: var(--raise); color: var(--hi); }
  .menu span { display: flex; flex-direction: column; }
  .menu small { font-size: 11.5px; color: var(--tx-4); }
  .bar { display: flex; align-items: center; gap: 2px; padding: 8px 12px; border-bottom: 1px solid var(--line); background: var(--bg-2); flex-wrap: wrap; }
  .bar button { min-width: 30px; height: 30px; padding: 0 8px; display: inline-grid; place-items: center; border: 0; border-radius: 7px; background: none; color: var(--tx-3); font-size: 13px; cursor: pointer; }
  .bar button:hover { background: var(--raise); color: var(--hi); }
  .bar .sep { width: 1px; height: 18px; background: var(--line-2); margin: 0 6px; }
  .hint { margin-left: auto; font-size: 11.5px; color: var(--tx-4); }
  .panes { flex: 1; display: grid; min-height: 0; }
  .panes.split { grid-template-columns: 1fr 1fr; }
  textarea { width: 100%; height: 100%; min-height: 480px; resize: none; padding: 18px 20px; background: #0e0e11; border: 0; outline: none; color: #e2e2e6;
    font-family: var(--mono); font-size: 13.5px; line-height: 1.7; tab-size: 2; }
  .split textarea { border-right: 1px solid var(--line); }
  .preview { padding: 18px 24px; overflow-y: auto; min-height: 480px; }
  .ft { display: flex; justify-content: space-between; padding: 8px 16px; border-top: 1px solid var(--line); font-size: 11px; color: var(--tx-4); }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  @media (max-width: 1000px) { .panes.split { grid-template-columns: 1fr; } .split textarea { border-right: 0; border-bottom: 1px solid var(--line); } .hint { display: none; } }
</style>
