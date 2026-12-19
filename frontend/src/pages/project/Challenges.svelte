<script>
  // Retos de un CTF: cada uno con su categoría, puntos, conexión, flag, nota corta y archivos.
  import Icon from '../../lib/Icon.svelte';
  import Glyph from '../../lib/Glyph.svelte';
  import CatIcon from '../../lib/CatIcon.svelte';
  import Empty from '../../lib/Empty.svelte';
  import Select from '../../lib/Select.svelte';
  import NumberInput from '../../lib/NumberInput.svelte';
  import Modal from '../../lib/Modal.svelte';
  import { cat } from '../../lib/catalog.svelte.js';
  import { get, post, api, upload, download } from '../../lib/api.js';
  import { size as fsize } from '../../lib/fmt.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p } = $props();
  const base = `/projects/${p.id}/challenges`;
  let data = $state(null);
  let sel = $state(null);
  let d = $state(null);
  let view = $state('retos');
  let catFilter = $state('');
  let adding = $state(false);
  let nf = $state({ name: '', category: 'web', points: 100 });
  let pathOpen = $state(false);
  let path = $state('');
  let confirmDel = $state(false);
  let showFlag = $state(false);
  let busy = $state(0);
  let picker;

  const STATUS = {
    pendiente: { label: 'Pendiente', color: '#8b8b94' },
    en_curso: { label: 'En curso', color: '#bea27a' },
    resuelto: { label: 'Resuelto', color: '#77a88d' },
  };
  const category = (id) => cat.ctf_category.find((c) => c.id === id) || { id, name: id, icon: 'puzzle', color: '#8d8d96' };
  let catOpts = $derived(cat.ctf_category.map((c) => ({ value: c.id, label: c.name, icon: c.icon, color: c.color })));

  async function load(keep = sel) {
    data = await get(base);
    const id = keep && data.items.some((c) => c.id === keep) ? keep : data.items[0]?.id || null;
    pick(id);
  }
  function pick(id) {
    sel = id;
    const c = data.items.find((x) => x.id === id);
    d = c ? { ...c } : null;
    showFlag = false; pathOpen = false;
  }
  $effect(() => { load(); });

  let groups = $derived.by(() => {
    const out = [];
    for (const c of cat.ctf_category) {
      const items = (data?.items || []).filter((x) => x.category === c.id && (!catFilter || catFilter === c.id));
      if (items.length) out.push({ cat: c, items });
    }
    return out;
  });
  let used = $derived(cat.ctf_category.filter((c) => (data?.items || []).some((x) => x.category === c.id)));

  async function create(e) {
    e.preventDefault();
    try {
      const c = await post(base, { name: nf.name, category: nf.category, points: +nf.points || 0 });
      adding = false; nf = { name: '', category: nf.category, points: nf.points };
      await load(c.id);
    } catch (ex) { toast(ex.message, 'err'); }
  }
  async function save(fields) {
    try {
      const c = await api('PATCH', `${base}/${d.id}`, fields);
      const i = data.items.findIndex((x) => x.id === c.id);
      data.items[i] = c;
      d = { ...c };
      data = { ...data, stats: recount(data.items) };
    } catch (ex) { toast(ex.message, 'err'); }
  }
  function recount(items) {
    const solved = items.filter((c) => c.status === 'resuelto');
    return { total: items.length, solved: solved.length, points: solved.reduce((a, c) => a + c.points, 0), points_total: items.reduce((a, c) => a + c.points, 0) };
  }
  const changed = (k) => d && d[k] !== data.items.find((x) => x.id === d.id)?.[k];
  async function remove() { await api('DELETE', `${base}/${d.id}`); confirmDel = false; await load(null); toast('Reto eliminado.'); }
  async function addFiles(list) {
    for (const f of list) {
      busy++;
      try { await upload(`${base}/${d.id}/files`, f); } catch (ex) { toast(ex.message, 'err'); } finally { busy--; }
    }
    await load(d.id);
  }
  async function addPath(e) {
    e.preventDefault();
    try { await post(`${base}/${d.id}/paths`, { path }); path = ''; pathOpen = false; await load(d.id); } catch (ex) { toast(ex.message, 'err'); }
  }
  async function delFile(cid, x) { await api('DELETE', `${base}/${cid}/files/${x.id}`); await load(sel); }
  async function copy(v, what) { try { await navigator.clipboard.writeText(v); toast(`${what} copiada.`); } catch {} }
  let allFiles = $derived((data?.items || []).filter((c) => c.files.length));
</script>

{#if data && !data.items.length && !adding}
  <Empty icon="target" title="Agrega los retos del evento"
    text="Cada reto tiene su categoría, puntos, conexión, flag, una nota corta y sus archivos. Lo que resuelvas suma a tu marcador.">
    {#snippet action()}<button class="btn sm" onclick={() => (adding = true)}><Icon name="plus" size={15} width={2.4} />Nuevo reto</button>{/snippet}
  </Empty>
{:else if data}
  <div class="card top">
    <div class="st2"><b class="mono">{data.stats.solved}<small>/{data.stats.total}</small></b><span>retos resueltos</span></div>
    <div class="st2"><b class="mono">{data.stats.points}<small>/{data.stats.points_total}</small></b><span>puntos</span></div>
    <div class="bar"><i style="width:{data.stats.total ? (data.stats.solved / data.stats.total) * 100 : 0}%"></i></div>
    <div class="views" role="tablist" aria-label="Vista">
      <button role="tab" aria-selected={view === 'retos'} class:on={view === 'retos'} onclick={() => (view = 'retos')}>Retos</button>
      <button role="tab" aria-selected={view === 'archivos'} class:on={view === 'archivos'} onclick={() => (view = 'archivos')}>Archivos<span class="mono">{allFiles.reduce((a, c) => a + c.files.length, 0)}</span></button>
    </div>
  </div>

  {#if view === 'archivos'}
    <section class="card files-all">
      {#each allFiles as c (c.id)}
        {@const k = category(c.category)}
        <div class="fg">
          <button class="fgh" onclick={() => { view = 'retos'; pick(c.id); }}><Glyph name={k.icon} size={15} color={k.color} /><b>{c.name}</b><span>{k.name}</span><Icon name="chevr" size={14} /></button>
          {#each c.files as x (x.id)}
            <div class="fr">
              <Icon name={x.file_id ? 'lock' : 'folder'} size={14} stroke={x.file_id ? '#77a88d' : '#8b8b94'} />
              <span class="fn mono" title={x.path || x.name}>{x.path || x.name}</span>
              <span class="fs">{x.file_id ? `${fsize(x.size)} · cifrado en Reves` : 'en tu equipo'}</span>
              <span class="ra">
                {#if x.file_id}<button class="icon-btn" onclick={() => download(`${base}/${c.id}/files/${x.id}`, x.name)} aria-label="Descargar"><Icon name="download" size={14} /></button>
                {:else}<button class="icon-btn" onclick={() => copy(x.path, 'Ruta')} aria-label="Copiar ruta"><Icon name="copy" size={14} /></button>{/if}
              </span>
            </div>
          {/each}
        </div>
      {:else}
        <p class="none">Ningún reto tiene archivos todavía. Súbelos o registra su ruta desde cada reto.</p>
      {/each}
    </section>
  {:else}
    <div class="ly">
      <aside class="card side">
        <div class="sh">
          <Select size="sm" bind:value={catFilter} options={[{ value: '', label: 'Todas las categorías' }, ...used.map((c) => ({ value: c.id, label: c.name, icon: c.icon, color: c.color }))]} label="Filtrar por categoría" />
          <button class="btn sm sq" onclick={() => (adding = true)} aria-label="Nuevo reto" title="Nuevo reto"><Icon name="plus" size={15} width={2.4} /></button>
        </div>
        <div class="items">
          {#each groups as g (g.cat.id)}
            <div class="gh"><Glyph name={g.cat.icon} size={13} color={g.cat.color} />{g.cat.name}<span class="mono">{g.items.filter((x) => x.status === 'resuelto').length}/{g.items.length}</span></div>
            {#each g.items as c (c.id)}
              <button class="it" class:on={sel === c.id} onclick={() => pick(c.id)}>
                <i class="st" style="background:{STATUS[c.status].color}" title={STATUS[c.status].label}></i>
                <b>{c.name}</b>
                <span class="pts mono">{c.points}</span>
              </button>
            {/each}
          {/each}
        </div>
      </aside>

      {#if d}
        {@const k = category(d.category)}
        <section class="card det">
          <div class="dh">
            <CatIcon icon={k.icon} color={k.color} size={42} />
            <input class="title" bind:value={d.name} onblur={() => changed('name') && d.name.trim() && save({ name: d.name })} aria-label="Nombre del reto" />
            <button class="icon-btn danger" onclick={() => (confirmDel = true)} aria-label="Eliminar reto"><Icon name="trash" size={15} /></button>
          </div>

          <div class="g3">
            <div class="field"><label for="cc">Categoría</label><Select id="cc" bind:value={d.category} options={catOpts} onchange={(v) => save({ category: v })}>
              {#snippet footer()}<a class="manage" href="#/catalogos/categorias"><Icon name="gear" size={13} />Administrar categorías</a>{/snippet}
            </Select></div>
            <div class="field"><label for="cp">Puntos</label><NumberInput id="cp" size="md" full bind:value={d.points} min={0} max={100000} step={50} label="Puntos" onchange={() => save({ points: +d.points || 0 })} /></div>
            <div class="field"><span class="lb">Estado</span>
              <div class="seg" role="radiogroup" aria-label="Estado">
                {#each Object.entries(STATUS) as [sk, sv]}
                  <button type="button" role="radio" aria-checked={d.status === sk} class:on={d.status === sk} onclick={() => d.status !== sk && save({ status: sk })}><i style="background:{sv.color}"></i>{sv.label}</button>
                {/each}
              </div></div>
          </div>

          <div class="g2">
            <div class="field"><label for="ct">Conexión o enlace <span class="opt">opcional</span></label>
              <div class="iw"><input id="ct" class="input mono" bind:value={d.target} placeholder="nc 10.10.14.2 1337 o https://reto.ctf.local" onblur={() => changed('target') && save({ target: d.target })} />
                {#if d.target}<button class="icon-btn in" onclick={() => copy(d.target, 'Conexión')} aria-label="Copiar"><Icon name="copy" size={14} /></button>{/if}</div></div>
            <div class="field"><label for="cf">Flag</label>
              <div class="iw"><input id="cf" class="input mono" class:solved={d.status === 'resuelto' && d.flag} type={showFlag || !d.flag ? 'text' : 'password'} bind:value={d.flag} placeholder="flag{'{'}…{'}'}" onblur={() => changed('flag') && save({ flag: d.flag })} />
                {#if d.flag}<span class="in2"><button class="icon-btn" onclick={() => (showFlag = !showFlag)} aria-label="Mostrar"><Icon name={showFlag ? 'eyeoff' : 'eye'} size={14} /></button><button class="icon-btn" onclick={() => copy(d.flag, 'Flag')} aria-label="Copiar"><Icon name="copy" size={14} /></button></span>{/if}</div>
              <small class="hint">Al guardar la flag, el reto queda como resuelto.</small></div>
          </div>

          <div class="field"><label for="cn">Nota <span class="opt">opcional · lo esencial para resolverlo</span></label>
            <textarea id="cn" class="input" rows="4" bind:value={d.note} placeholder="Idea, pasos clave o el comando que funcionó" onblur={() => changed('note') && save({ note: d.note })}></textarea></div>

          <div class="files">
            <div class="fh"><span class="lb">Archivos <span class="opt">opcional</span></span>
              <div class="fa">
                <button class="btn ghost sm" onclick={() => picker.click()} disabled={busy > 0}><Icon name="upload" size={14} />{busy ? 'Subiendo…' : 'Subir'}</button>
                <button class="btn ghost sm" onclick={() => (pathOpen = !pathOpen)}><Icon name="folder" size={14} />Ruta en mi equipo</button>
              </div>
              <input type="file" multiple hidden bind:this={picker} onchange={(e) => { addFiles([...e.target.files]); e.target.value = ''; }} />
            </div>
            {#if pathOpen}
              <form class="pf" onsubmit={addPath}><input class="input sm mono" bind:value={path} placeholder="C:\ctf\evento\reto\binario.elf o ~/ctf/reto/captura.pcap" aria-label="Ruta" />
                <button class="btn sm" disabled={!path.trim()}>Registrar</button></form>
            {/if}
            {#each d.files as x (x.id)}
              <div class="fr">
                <Icon name={x.file_id ? 'lock' : 'folder'} size={14} stroke={x.file_id ? '#77a88d' : '#8b8b94'} />
                <span class="fn mono" title={x.path || x.name}>{x.path || x.name}</span>
                <span class="fs">{x.file_id ? `${fsize(x.size)} · cifrado` : 'en tu equipo'}</span>
                <span class="ra">
                  {#if x.file_id}<button class="icon-btn" onclick={() => download(`${base}/${d.id}/files/${x.id}`, x.name)} aria-label="Descargar"><Icon name="download" size={14} /></button>
                  {:else}<button class="icon-btn" onclick={() => copy(x.path, 'Ruta')} aria-label="Copiar ruta"><Icon name="copy" size={14} /></button>{/if}
                  <button class="icon-btn danger" onclick={() => delFile(d.id, x)} aria-label="Quitar"><Icon name="trash" size={14} /></button>
                </span>
              </div>
            {:else}
              {#if !pathOpen}<p class="none">Sin archivos. Los retos web normalmente no necesitan ninguno.</p>{/if}
            {/each}
          </div>
        </section>
      {/if}
    </div>
  {/if}
{/if}

{#if adding}
  <Modal cmd="reves add --reto" title="Nuevo reto" onclose={() => (adding = false)} width={560}>
    <form class="nf" onsubmit={create}>
      <div class="field"><label for="nn">Nombre</label><input id="nn" class="input" bind:value={nf.name} placeholder="Login Bypass" required /></div>
      <div class="g2">
        <div class="field"><label for="nc">Categoría</label><Select id="nc" bind:value={nf.category} options={catOpts} /></div>
        <div class="field"><label for="np">Puntos</label><NumberInput id="np" size="md" full bind:value={nf.points} min={0} max={100000} step={50} label="Puntos" /></div>
      </div>
      <div class="btns"><button type="button" class="btn ghost sm" onclick={() => (adding = false)}>Cancelar</button><button class="btn sm" disabled={!nf.name.trim()}>Agregar reto</button></div>
    </form>
  </Modal>
{/if}
{#if confirmDel && d}
  <Modal cmd="reves rm --reto" title="Eliminar reto" onclose={() => (confirmDel = false)} width={440}>
    <p class="warnp">Se eliminarán «{d.name}», su nota y sus archivos cifrados. Las rutas de tu equipo no se tocan.</p>
    <div class="btns"><button class="btn ghost sm" onclick={() => (confirmDel = false)}>Cancelar</button><button class="btn sm" onclick={remove}><Icon name="trash" size={15} />Eliminar</button></div>
  </Modal>
{/if}

<style>
  .top { display: grid; grid-template-columns: auto auto minmax(0, 1fr) auto; align-items: center; gap: 32px; padding: 14px 16px 14px 22px; }
  .st2 { display: flex; flex-direction: column; }
  .st2 b { font-size: 20px; font-weight: 600; line-height: 1.2; }
  .st2 b small { font-size: 12px; color: var(--tx-4); font-weight: 400; margin-left: 2px; }
  .st2 span { font-size: 11.5px; color: var(--tx-4); }
  .bar { height: 4px; border-radius: 3px; background: var(--raise); overflow: hidden; }
  .bar i { display: block; height: 100%; background: linear-gradient(90deg, #7a1d24, #c43a43); border-radius: 3px; transition: width .3s; }
  .views { display: inline-flex; gap: 2px; padding: 3px; border-radius: 9px; background: var(--sunk); border: 1px solid var(--line); }
  .views button { display: inline-flex; align-items: center; gap: 7px; height: 30px; padding: 0 14px; border-radius: 7px; border: 0; background: none; color: var(--tx-3); font-size: 12.5px; cursor: pointer; }
  .views button:hover { color: var(--hi); }
  .views button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
  .views span { font-size: 10.5px; color: var(--tx-4); font-weight: 400; }
  .ly { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 20px; align-items: stretch; }
  .side { display: flex; flex-direction: column; min-height: 560px; overflow: hidden; }
  .sh { display: flex; gap: 8px; padding: 12px; border-bottom: 1px solid var(--line); }
  .sh :global(.sel) { flex: 1; }
  .sq { flex: none; width: 38px; padding: 0; justify-content: center; }
  .items { flex: 1; overflow-y: auto; padding: 4px 8px 10px; }
  .gh { display: flex; align-items: center; gap: 8px; padding: 14px 6px 6px; font-size: 11px; font-family: var(--mono); letter-spacing: .8px; text-transform: uppercase; color: var(--tx-4); }
  .gh span { margin-left: auto; letter-spacing: 0; }
  .it { width: 100%; display: flex; align-items: center; gap: 10px; padding: 9px 10px; border-radius: 9px; border: 1px solid transparent; background: none; color: var(--tx); text-align: left; cursor: pointer; }
  .it:hover { background: var(--card-2); }
  .it.on { background: var(--raise); border-color: var(--line-2); }
  .it b { flex: 1; min-width: 0; font-size: 13.5px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .st { flex: none; width: 7px; height: 7px; border-radius: 50%; }
  .pts { font-size: 11.5px; color: var(--tx-4); }
  .det { padding: 22px 24px; display: flex; flex-direction: column; gap: 16px; }
  .dh { display: flex; align-items: center; gap: 14px; }
  .title { flex: 1; min-width: 0; background: none; border: 0; outline: none; font-size: 22px; font-weight: 800; letter-spacing: -.4px; color: var(--tx); border-bottom: 1px solid transparent; padding: 4px 0; }
  .title:focus { border-bottom-color: var(--line-2); }
  .g3 { display: grid; grid-template-columns: 1.2fr .8fr 1.6fr; gap: 14px; align-items: end; }
  .g2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .opt { font-weight: 400; color: var(--tx-4); font-size: 12px; margin-left: 4px; }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); height: 46px; }
  .seg button { flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: 7px; border-radius: 7px; border: 0; background: none; font-size: 12.5px; color: var(--tx-3); cursor: pointer; }
  .seg button:hover { color: var(--hi); }
  .seg button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
  .seg i { width: 7px; height: 7px; border-radius: 50%; }
  .iw { position: relative; }
  .iw .input { width: 100%; padding-right: 76px; }
  .in { position: absolute; right: 8px; top: 50%; transform: translateY(-50%); }
  .in2 { position: absolute; right: 6px; top: 50%; transform: translateY(-50%); display: flex; gap: 2px; }
  .solved { border-color: rgba(76, 195, 138, .45); color: #7fe0b0; }
  .hint { font-size: 11.5px; color: var(--tx-4); margin-top: 6px; display: block; }
  textarea { resize: vertical; min-height: 96px; }
  .files { display: flex; flex-direction: column; gap: 8px; padding-top: 14px; border-top: 1px solid var(--line); }
  .fh { display: flex; align-items: center; justify-content: space-between; }
  .fa { display: flex; gap: 8px; }
  .pf { display: grid; grid-template-columns: 1fr auto; gap: 8px; }
  .fr { display: grid; grid-template-columns: 16px minmax(0, 1fr) auto 72px; gap: 10px; align-items: center; padding: 8px 10px; border-radius: 9px; background: var(--sunk); border: 1px solid var(--line); font-size: 13px; }
  .fn { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12.5px; }
  .fs { font-size: 11.5px; color: var(--tx-4); white-space: nowrap; }
  .ra { display: flex; justify-content: flex-end; gap: 2px; }
  .none { margin: 0; font-size: 12.5px; color: var(--tx-4); }
  .files-all { padding: 14px 20px 20px; display: flex; flex-direction: column; gap: 14px; }
  .fg { display: flex; flex-direction: column; gap: 6px; }
  .fgh { display: flex; align-items: center; gap: 10px; padding: 8px 2px; background: none; border: 0; border-bottom: 1px dashed var(--line); color: var(--tx); cursor: pointer; text-align: left; }
  .fgh b { font-size: 14px; } .fgh span { font-size: 12px; color: var(--tx-4); flex: 1; }
  .fgh:hover b { color: var(--red-2); }
  .manage { display: flex; align-items: center; gap: 8px; padding: 8px 10px; border-radius: 8px; font-size: 12.5px; color: var(--tx-3); }
  .manage:hover { background: var(--line); color: var(--hi); }
  .nf { display: flex; flex-direction: column; gap: 14px; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  .warnp { margin: -6px 0 0; color: #f0b98a; font-size: 13.5px; }
  @media (max-width: 1100px) { .ly, .top { grid-template-columns: 1fr; } .g3, .g2 { grid-template-columns: 1fr; } }
</style>
