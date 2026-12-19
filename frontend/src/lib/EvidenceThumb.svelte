<script>
  // Miniatura de una evidencia: imagen en línea o tarjeta con la extensión del archivo.
  let { ev, size = 'md', onclick = () => {} } = $props();
  const img = (m) => /^image\/(png|jpeg|gif|webp)$/.test(m || '');
  const ext = (n) => (n.includes('.') ? n.split('.').pop().slice(0, 5) : 'file');
</script>

<button type="button" class="th {size}" {onclick} title={ev.caption || ev.name}>
  {#if img(ev.mime)}<img src="/api/files/{ev.file_id}" alt={ev.caption || ev.name} loading="lazy" />
  {:else}<span class="ext mono">.{ext(ev.name)}</span>{/if}
</button>

<style>
  .th { display: grid; place-items: center; padding: 0; overflow: hidden; border-radius: 9px; border: 1px solid var(--line-2); background: var(--sunk); cursor: pointer; }
  .th:hover { border-color: var(--line-3); }
  .th.md { width: 100%; aspect-ratio: 16 / 10; }
  .th.sm { width: 96px; height: 64px; flex: none; }
  img { width: 100%; height: 100%; object-fit: cover; }
  .ext { font-size: 12px; color: var(--tx-3); padding: 4px 8px; border-radius: 6px; background: var(--raise); }
</style>
