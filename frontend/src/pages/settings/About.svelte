<script>
  import Brand from '../../lib/Brand.svelte';
  import Signature from '../../lib/Signature.svelte';
  let { status } = $props();
  const rows = $derived([
    ['versión', status?.version ?? '—'],
    ['datos', status?.data_dir ?? '—'],
    ['servidor', '127.0.0.1 · solo este equipo'],
    ['cifrado', 'AES-256 · SQLCipher · Argon2id'],
    ['telemetría', 'ninguna'],
    ['licencia', 'MIT'],
  ]);
</script>

<section class="card about">
  <div class="top">
    <Brand size={40} />
    <p>El expediente completo de cada pentest, local y cifrado.</p>
  </div>
  <dl>
    {#each rows as [k, v]}<div><dt>{k}</dt><dd class="mono">{v}</dd></div>{/each}
  </dl>
  <div class="ft">
    <span>Creado por <b class="au">Adrián Montoya</b></span>
    <Signature small />
  </div>
</section>

<style>
  .about { padding: 28px; display: flex; flex-direction: column; gap: 22px; position: relative; overflow: hidden; }
  .about::before { content: ''; position: absolute; right: -80px; top: -120px; width: 360px; height: 260px; pointer-events: none;
    background: radial-gradient(closest-side, rgba(224, 52, 63, .12), transparent); }
  .top { display: flex; flex-direction: column; gap: 12px; }
  .top p { margin: 0; color: var(--tx-3); }
  dl { margin: 0; display: flex; flex-direction: column; }
  dl div { display: flex; justify-content: space-between; gap: 20px; padding: 11px 0; border-top: 1px dashed var(--on); }
  dt { font-family: var(--mono); font-size: 13px; color: var(--tx-4); }
  dd { margin: 0; font-size: 13px; font-weight: 600; text-align: right; overflow-wrap: anywhere; }
  .au { color: var(--tx); font-weight: 600; }
  .ft { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; padding-top: 16px; border-top: 1px solid var(--line); font-size: 13px; color: var(--tx-3); }
</style>
