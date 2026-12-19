<script>
  // Etiqueta sobria: glifo de color + texto claro, sin caja.
  import Glyph from './Glyph.svelte';
  let { icon, color = '#8d8d96', label, size = 'md', mono = false } = $props();
</script>

<span class="tag2 {size}" class:mono><Glyph name={icon} size={size === 'sm' ? 13 : 15} {color} width={1.8} /><span>{label}</span></span>

<style>
  .tag2 { display: inline-flex; align-items: center; gap: 7px; white-space: nowrap; font-size: 13px; font-weight: 600; color: var(--tx-1); letter-spacing: .1px; }
  .tag2.sm { gap: 6px; font-size: 12px; font-weight: 500; color: var(--tx-1); }
  .tag2.mono span { font-family: var(--mono); font-weight: 500; }
  .tag2 :global(svg) { flex: none; }
</style>
