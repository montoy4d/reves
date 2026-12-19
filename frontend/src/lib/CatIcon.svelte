<script>
  // Ícono de catálogo dentro de un cuadro oscuro: el color va solo en el trazo.
  import Glyph from './Glyph.svelte';
  let { icon, color = '#9a9aa3', size = 30 } = $props();
</script>

<span class="ci" style="width:{size}px;height:{size}px;--c:{color}"><Glyph name={icon} size={Math.round(size * 0.56)} {color} /></span>

<style>
  .ci { flex: none; display: grid; place-items: center; border-radius: 9px; background: #121216;
    border: 1px solid #26262c; box-shadow: inset 0 1px 0 rgba(255, 255, 255, .03), inset 0 -10px 18px -14px var(--c); }
</style>
