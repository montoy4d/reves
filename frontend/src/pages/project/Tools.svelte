<script>
  import { loc } from '../../lib/i18n.js';
  // Herramientas: tus comandos rellenados con los datos del proyecto, listos para copiar.
  import Icon from '../../lib/Icon.svelte';
  import Combobox from '../../lib/Combobox.svelte';
  import { CMD_CATEGORIES, CMD_VARS, cmdParts } from '../../lib/labels.js';
  import { get, post } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let { project: p } = $props();
  const canLog = p.kind === 'cliente' || p.kind === 'bugbounty';
  const KEY = `reves.tools.${p.id}`;
  const GLOBAL = 'reves.tools';
  let cmds = $state(null);
  let assets = $state([]);
  let ips = $state([]);
  let cat = $state('todas');
  let q = $state('');
  let copied = $state(null);
  let v = $state({ objetivo: '', url: '', dominio: '', puerto: '', lhost: '', wordlist: '', usuario: '' });

  // Preferencias ligeras de este navegador: lo que escribiste por proyecto y tu diccionario de siempre.
  const read = (k) => { try { return JSON.parse(localStorage.getItem(k) || '{}'); } catch { return {}; } };
  function remember() {
    try {
      localStorage.setItem(KEY, JSON.stringify(v));
      localStorage.setItem(GLOBAL, JSON.stringify({ wordlist: v.wordlist, lhost: v.lhost }));
    } catch {}
  }
  const host = (s) => (s || '').replace(/^[a-z]+:\/\//i, '').replace(/[/?#].*$/, '').replace(/^\*\./, '');
  function derive(a) {
    const h = host(a);
    return { objetivo: h, dominio: h.replace(/:\d+$/, ''), url: /^https?:\/\//i.test(a) ? a.replace(/\/$/, '') : h ? `https://${h}` : '' };
  }

  $effect(() => {
    (async () => {
      const [c, s, l] = await Promise.all([
        get(`/library/commands?lang=${loc()}`),
        p.practice_type === 'ctf' ? Promise.resolve({ items: [] }) : get(`/projects/${p.id}/scope`),
        canLog ? get(`/projects/${p.id}/log`) : Promise.resolve({ ips: [] }),
      ]);
      cmds = c.items;
      assets = s.items.filter((i) => i.in_scope).map((i) => i.value);
      ips = l.ips.map((i) => i.ip);
      const saved = read(KEY);
      const g = read(GLOBAL);
      v = {
        ...v,
        ...derive(assets[0] || ''),
        puerto: '80,443',
        lhost: ips[0] || g.lhost || '',
        wordlist: g.wordlist || '/usr/share/seclists/Discovery/Web-Content/common.txt',
        ...saved,
      };
    })().catch((e) => toast(e.message, 'err'));
  });

  function setTarget(a) { v = { ...v, ...derive(a) }; remember(); }
  const fill = (cmd) => cmdParts(cmd).map((x) => (x.v ? v[x.v] || `{${x.v}}` : x.t)).join('');
  const missing = (cmd) => cmdParts(cmd).filter((x) => x.v && !v[x.v]).map((x) => x.v);
  async function copy(c) {
    try { await navigator.clipboard.writeText(fill(c.command)); copied = c.id; setTimeout(() => (copied = copied === c.id ? null : copied), 1400); }
    catch { toast('No se pudo copiar. Selecciona el texto y usa Ctrl+C.', 'err'); }
  }
  async function log(c) {
    try {
      const e = await post(`/projects/${p.id}/log`, { target: v.objetivo, source_ip: v.lhost, tool: c.tool || c.name, activity: `${c.name}: ${fill(c.command)}` });
      toast(e.scope_state === 'out' ? 'Registrado en la bitácora. Atención: el objetivo está fuera del alcance.' : 'Registrado en la bitácora.', e.scope_state === 'out' ? 'err' : undefined);
    } catch (ex) { toast(ex.message, 'err'); }
  }

  let cats = $derived(cmds ? Object.keys(CMD_CATEGORIES).filter((k) => cmds.some((c) => c.category === k)) : []);
  let shown = $derived((cmds || []).filter((c) => (cat === 'todas' || c.category === cat)
    && (!q.trim() || `${c.name} ${c.tool} ${c.command}`.toLowerCase().includes(q.trim().toLowerCase()))));
</script>

{#if cmds}
  <section class="card vars">
    <div class="vh"><h2>Variables del proyecto</h2><span class="muted">Se guardan en este navegador · cámbialas cuando quieras</span></div>
    <div class="vg">
      <div class="field c4"><label for="tv">objetivo</label>
        <Combobox id="tv" bind:value={v.objetivo} options={assets} placeholder="203.0.113.10" mono oncommit={setTarget} /></div>
      <div class="field c4"><label for="v-url">url</label><input id="v-url" class="input mono" bind:value={v.url} placeholder={CMD_VARS.url} onblur={remember} /></div>
      <div class="field c4"><label for="v-dom">dominio</label><input id="v-dom" class="input mono" bind:value={v.dominio} placeholder={CMD_VARS.dominio} onblur={remember} /></div>
      <div class="field c2"><label for="v-pt">puerto</label><input id="v-pt" class="input mono" bind:value={v.puerto} placeholder="80,443" onblur={remember} /></div>
      <div class="field c3"><label for="v-lh">lhost</label>
        {#if ips.length}<Combobox id="v-lh" bind:value={v.lhost} options={ips} mono placeholder="10.10.14.7" oncommit={remember} />
        {:else}<input id="v-lh" class="input mono" bind:value={v.lhost} placeholder="10.10.14.7" onblur={remember} />{/if}</div>
      <div class="field c2"><label for="v-us">usuario</label><input id="v-us" class="input mono" bind:value={v.usuario} placeholder="invitado" onblur={remember} /></div>
      <div class="field c5"><label for="v-wl">wordlist</label><input id="v-wl" class="input mono" bind:value={v.wordlist} onblur={remember} /></div>
    </div>
  </section>

  <div class="bar">
    <div class="seg" role="radiogroup" aria-label="Categoría">
      <button class:on={cat === 'todas'} onclick={() => (cat = 'todas')}>Todas</button>
      {#each cats as k}<button class:on={cat === k} onclick={() => (cat = k)}>{CMD_CATEGORIES[k]}</button>{/each}
    </div>
    <div class="srch"><Icon name="search" size={15} /><input class="input" bind:value={q} placeholder="Buscar comando" aria-label="Buscar comando" /></div>
    <a class="btn ghost sm" href="#/plantillas/comandos"><Icon name="edit" size={14} />Editar comandos</a>
  </div>

  <section class="card list">
    {#each shown as c (c.id)}
      {@const miss = missing(c.command)}
      <div class="row">
        <div class="info">
          <div class="l1"><b>{c.name}</b>{#if c.tool}<span class="tool mono">{c.tool}</span>{/if}<span class="cg">{CMD_CATEGORIES[c.category]}</span></div>
          <code class="cmd">{#each cmdParts(c.command) as part}{#if part.v}{#if v[part.v]}<span class="val">{v[part.v]}</span>{:else}<span class="miss">{'{' + part.v + '}'}</span>{/if}{:else}{part.t}{/if}{/each}</code>
          {#if miss.length}<span class="warn">Falta: {miss.join(', ')}</span>{:else if c.notes}<span class="note">{c.notes}</span>{/if}
        </div>
        <div class="acts">
          <button class="btn ghost sm" onclick={() => copy(c)}><Icon name={copied === c.id ? 'check' : 'copy'} size={14} stroke={copied === c.id ? '#3fb950' : 'currentColor'} />{copied === c.id ? 'Copiado' : 'Copiar'}</button>
          {#if canLog}<button class="icon-btn" onclick={() => log(c)} title="Registrar en la bitácora" aria-label="Registrar en la bitácora"><Icon name="history" size={15} /></button>{/if}
        </div>
      </div>
    {:else}
      <p class="none">{cmds.length ? 'Nada coincide con la búsqueda.' : 'Aún no tienes comandos. Agrégalos en Plantillas → Comandos.'}</p>
    {/each}
  </section>
{/if}

<style>
  .vars { padding: 18px 20px; display: flex; flex-direction: column; gap: 14px; }
  .vh { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
  .vh h2 { margin: 0; font-size: 15px; }
  .vh .muted { font-size: 12px; }
  .vg { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 12px; }
  .c2 { grid-column: span 2; } .c3 { grid-column: span 3; } .c4 { grid-column: span 4; } .c5 { grid-column: span 5; }
  .vg label { font-family: var(--mono); font-size: 12px; color: #c0767c; }
  .bar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); height: 42px; overflow-x: auto; }
  .seg button { display: inline-flex; align-items: center; padding: 0 12px; border-radius: 7px; border: 0; background: none; font-size: 12.5px; color: var(--tx-3); cursor: pointer; white-space: nowrap; }
  .seg button:hover { color: var(--hi); }
  .seg button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
  .srch { position: relative; flex: 1; min-width: 200px; }
  .srch :global(svg) { position: absolute; left: 14px; top: 50%; transform: translateY(-50%); color: var(--tx-4); pointer-events: none; }
  .srch .input { padding-left: 40px; height: 42px; }
  .bar .btn { height: 42px; }
  .list { padding: 6px; display: flex; flex-direction: column; }
  .row { display: flex; align-items: center; gap: 14px; padding: 12px 14px; border-radius: 10px; }
  .row:hover { background: var(--hover); }
  .row + .row { border-top: 1px dashed var(--line); }
  .info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 6px; }
  .l1 { display: flex; align-items: center; gap: 10px; }
  .l1 b { font-size: 14px; font-weight: 600; }
  .tool { font-size: 11px; padding: 2px 7px; border-radius: 5px; background: var(--raise); border: 1px solid var(--line-2); color: var(--tx-1); }
  .cg { margin-left: auto; font-size: 11.5px; color: var(--tx-4); }
  .cmd { display: block; font-family: var(--mono); font-size: 12.5px; color: var(--tx-1); background: var(--sunk); border: 1px solid var(--line); border-radius: 8px; padding: 9px 12px; white-space: pre-wrap; word-break: break-all; }
  .val { color: #93a47c; }
  .miss { color: #c0767c; }
  .warn { font-size: 12px; color: #c0767c; }
  .note { font-size: 12px; color: var(--tx-4); }
  .acts { display: flex; align-items: center; gap: 4px; flex: none; }
  .none { margin: 0; padding: 34px; text-align: center; color: var(--tx-4); font-size: 13px; }
  @media (max-width: 1000px) { .vg { grid-template-columns: 1fr 1fr; } .vg > * { grid-column: auto; } }
</style>
