<script>
  // Estado vacío: un cuadro compacto, centrado en el espacio libre de la sección.
  import Icon from './Icon.svelte';
  let { icon, title, text, cmd = '', action = null } = $props();
</script>

<div class="wrap">
  <section class="card empty">
    <div class="ico"><Icon name={icon} size={22} stroke="#e0343f" /></div>
    <h2>{title}</h2>
    <p>{text}</p>
    {#if action}<div class="act">{@render action()}</div>{/if}
    {#if cmd}<code><span>$</span> {cmd}</code>{/if}
  </section>
</div>

<style>
  .wrap { flex: 1; min-height: 420px; display: grid; place-items: center; padding-bottom: 6vh; }
  .empty { width: 100%; max-width: 500px; display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 40px 36px;
    text-align: center; position: relative; overflow: hidden; box-shadow: 0 30px 80px -40px var(--shade); }
  .empty::before { content: ''; position: absolute; inset: 0; pointer-events: none;
    background: radial-gradient(ellipse 70% 60% at 50% 0%, rgba(224, 52, 63, 0.09), transparent 70%); }
  .ico { width: 52px; height: 52px; display: grid; place-items: center; border-radius: 14px; background: var(--tint); border: 1px solid var(--tint-line); margin-bottom: 4px; }
  h2 { margin: 0; font-size: 18px; font-weight: 700; }
  p { margin: 0; color: var(--tx-3); font-size: 14px; line-height: 1.55; }
  .act { margin-top: 8px; }
  code { margin-top: 8px; font-family: var(--mono); font-size: 12px; color: var(--tx-4); padding: 8px 14px; border-radius: 8px; background: var(--sunk); border: 1px solid var(--line); }
  code span { color: var(--red); }
</style>
