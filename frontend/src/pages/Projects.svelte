<script>
  import PageHead from '../lib/PageHead.svelte';
  import Empty from '../lib/Empty.svelte';
  import Icon from '../lib/Icon.svelte';
  import { get } from '../lib/api.js';

  let settings = $state(null);
  let last = $state(null);

  $effect(() => {
    get('/settings').then((s) => (settings = s)).catch(() => {});
    get('/backups').then((b) => (last = b.items[0] || null)).catch(() => {});
  });

  function fmt(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    const today = new Date();
    const same = d.toDateString() === today.toDateString();
    const time = d.toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' });
    return same ? `hoy, ${time}` : d.toLocaleDateString('es', { day: 'numeric', month: 'short' }) + `, ${time}`;
  }
</script>

<PageHead cmd="ls ~/proyectos" title="Proyectos">
  <button class="btn sm" disabled title="Llega en la siguiente etapa"><Icon name="plus" size={15} width={2.4} />Nuevo proyecto</button>
</PageHead>

<div class="stats">
  <div class="card st">
    <div class="ic"><Icon name="shield" size={18} stroke="#e0343f" /></div>
    <div><span class="k">Bóveda</span><b>Cifrada · AES-256</b><span class="s mono">SQLCipher · Argon2id</span></div>
  </div>
  <div class="card st">
    <div class="ic"><Icon name="clock" size={18} stroke="#e0343f" /></div>
    <div><span class="k">Autobloqueo</span><b>{settings ? `${settings.idle_minutes} min · PIN` : '—'}</b><span class="s mono">contraseña cada {settings?.master_hours ?? '—'} h</span></div>
  </div>
  <div class="card st">
    <div class="ic"><Icon name="archive" size={18} stroke="#e0343f" /></div>
    <div><span class="k">Último respaldo</span><b>{fmt(last?.created_at)}</b><span class="s mono">copia automática diaria</span></div>
  </div>
</div>

<Empty icon="folder" title="Todavía no hay proyectos"
  text="Aquí vivirá el expediente de cada pentest: alcance, documentos, bitácora, notas, hallazgos y evidencias. La gestión de proyectos llega en la siguiente etapa de Reves."
  cmd="reves --etapa 2   # proyectos, alcance y documentos" />

<style>
  .stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
  .st { display: flex; align-items: center; gap: 14px; padding: 18px 20px; }
  .st > div:last-child { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  .ic { width: 42px; height: 42px; flex: none; display: grid; place-items: center; border-radius: 11px; background: #1a1215; border: 1px solid #3a2a2d; }
  .k { font-size: 12px; color: var(--tx-3); }
  b { font-size: 15.5px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .s { font-size: 11.5px; color: var(--tx-4); }
  @media (max-width: 1000px) { .stats { grid-template-columns: 1fr; } }
</style>
