<script>
  import { loc } from '../../lib/i18n.js';
  import Section from './Section.svelte';
  import Icon from '../../lib/Icon.svelte';
  import Select from '../../lib/Select.svelte';
  import { get, put, post, api } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let data = $state({ folder: '', items: [] });
  let keep = $state(7);
  let busy = $state(false);

  $effect(() => {
    get('/backups').then((d) => (data = d)).catch(() => {});
    get('/settings').then((s) => (keep = s.backups_keep)).catch(() => {});
  });

  async function exportNow() {
    busy = true;
    try {
      const res = await api('POST', '/backups/export', {}, { raw: true });
      const name = /filename="([^"]+)"/.exec(res.headers.get('content-disposition') || '')?.[1] || 'reves.reves';
      const a = document.createElement('a');
      a.href = URL.createObjectURL(await res.blob());
      a.download = name;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
      toast('Respaldo exportado.');
    } catch (e) { toast(e.message, 'err'); } finally { busy = false; }
  }
  async function backupNow() {
    try { data = await post('/backups/now'); toast('Copia creada.'); } catch (e) { toast(e.message, 'err'); }
  }
  async function saveKeep() {
    try { keep = (await put('/settings', { backups_keep: +keep })).backups_keep; toast('Preferencia guardada.'); }
    catch (e) { toast(e.message, 'err'); }
  }
  const size = (b) => (b > 1048576 ? (b / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB');
  const when = (iso) => new Date(iso).toLocaleString(loc(), { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
</script>

<div class="grid">
  <Section icon="download" title="Exportar bóveda" text="Descarga un archivo .reves con toda tu bóveda. Sigue cifrado: para abrirlo se pide su contraseña o su clave de recuperación.">
    <ul class="pts">
      <li><Icon name="check" size={14} stroke="#3fb950" />Incluye proyectos, archivos y ajustes</li>
      <li><Icon name="check" size={14} stroke="#3fb950" />Verificado con sha256 en cada parte</li>
    </ul>
    {#snippet foot()}<button class="btn sm" disabled={busy} onclick={exportNow}><Icon name="download" size={15} />{busy ? 'Preparando…' : 'Exportar .reves'}</button>{/snippet}
  </Section>

  <Section icon="history" title="Copias automáticas" text="Al abrir Reves por primera vez cada día se guarda una copia en tu carpeta de datos.">
    <div class="field"><label for="keep">Conservar</label>
      <Select id="keep" bind:value={keep} onchange={saveKeep} options={[3, 7, 14, 30].map((n) => ({ value: n, label: `Las últimas ${n} copias` }))} /></div>
    {#snippet foot()}<button class="btn ghost sm" onclick={backupNow}><Icon name="archive" size={15} />Crear copia ahora</button>{/snippet}
  </Section>
</div>

<section class="card list">
  <div class="lh"><h2>Copias guardadas</h2><span class="mono path" title={data.folder}>{data.folder}</span></div>
  {#if data.items.length}
    <div class="rows">
      {#each data.items as b, i}
        <div class="row">
          <span class="dot" class:new={i === 0}></span>
          <span class="nm mono">{b.name}</span>
          <span class="wh">{when(b.created_at)}</span>
          <span class="sz mono">{size(b.size)}</span>
        </div>
      {/each}
    </div>
  {:else}
    <p class="none">Todavía no hay copias.</p>
  {/if}
</section>

<style>
  .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; }
  .pts { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; font-size: 13.5px; color: var(--tx-1); }
  .pts li { display: flex; align-items: center; gap: 10px; }
  .list { padding: 22px 24px; display: flex; flex-direction: column; gap: 14px; }
  .lh { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 10px; }
  h2 { margin: 0; font-size: 16px; font-weight: 700; }
  .path { font-size: 12px; color: var(--tx-4); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 60%; }
  .rows { display: flex; flex-direction: column; }
  .row { display: grid; grid-template-columns: 12px minmax(0, 1fr) auto 70px; align-items: center; gap: 14px; padding: 11px 4px; border-top: 1px dashed var(--line); font-size: 13.5px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--line-3); }
  .dot.new { background: var(--ok); box-shadow: 0 0 0 3px rgba(63, 185, 80, .15); }
  .nm { color: var(--tx-1); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12.5px; }
  .wh { color: var(--tx-3); }
  .sz { color: var(--tx-4); text-align: right; font-size: 12px; }
  .none { margin: 0; color: var(--tx-4); }
  @media (max-width: 1180px) { .grid { grid-template-columns: 1fr; } }
</style>
