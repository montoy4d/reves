<script>
  import Icon from './Icon.svelte';
  let { icon, title, text, cmd } = $props();
</script>

<section class="card empty">
  <div class="ico"><Icon name={icon} size={22} stroke="#e0343f" /></div>
  <h2>{title}</h2>
  <p>{text}</p>
  <code><span>$</span> {cmd}</code>
</section>

<style>
  .empty { flex: 1; min-height: 340px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px;
    padding: 48px 24px; text-align: center; position: relative; overflow: hidden; }
  .empty::before { content: ''; position: absolute; inset: 0; pointer-events: none;
    background: radial-gradient(ellipse 50% 60% at 50% 0%, rgba(224, 52, 63, 0.07), transparent 70%); }
  .ico { width: 52px; height: 52px; display: grid; place-items: center; border-radius: 14px; background: #1a1215; border: 1px solid #3a2a2d; margin-bottom: 6px; }
  h2 { margin: 0; font-size: 18px; font-weight: 700; }
  p { margin: 0; max-width: 440px; color: var(--tx-3); font-size: 14px; }
  code { margin-top: 10px; font-family: var(--mono); font-size: 12.5px; color: var(--tx-4); padding: 8px 14px; border-radius: 8px; background: #0f0f13; border: 1px solid var(--line); }
  code span { color: var(--red); }
</style>
