<script>
  // Ícono de catálogo dentro de un cuadro oscuro: el color va solo en el trazo.
  import Glyph from './Glyph.svelte';
  let { icon, color = '#8d8d96', size = 30 } = $props();
</script>

<span class="ci" style="width:{size}px;height:{size}px;--c:{color}"><Glyph name={icon} size={Math.round(size * 0.56)} {color} /></span>

<style>
  .ci { flex: none; display: grid; place-items: center; border-radius: 9px; background: var(--bg-2);
    border: 1px solid var(--on); box-shadow: inset 0 1px 0 rgba(255, 255, 255, .025); }
</style>
