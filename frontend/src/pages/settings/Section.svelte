<script>
  import Icon from '../../lib/Icon.svelte';
  let { icon, title, text, children, foot = null } = $props();
</script>

<section class="card sec">
  <div class="hd">
    <span class="ic"><Icon name={icon} size={16} stroke="#e0343f" /></span>
    <div><h2>{title}</h2>{#if text}<p>{text}</p>{/if}</div>
  </div>
  <div class="bd">{@render children()}</div>
  {#if foot}<div class="ft">{@render foot()}</div>{/if}
</section>

<style>
  .sec { padding: 22px 24px; display: flex; flex-direction: column; gap: 18px; height: 100%; }
  .hd { display: flex; gap: 14px; align-items: flex-start; }
  .ic { width: 34px; height: 34px; flex: none; display: grid; place-items: center; border-radius: 9px; background: var(--tint); border: 1px solid var(--tint-line); }
  h2 { margin: 2px 0 0; font-size: 16px; font-weight: 700; }
  p { margin: 4px 0 0; font-size: 13px; color: var(--tx-3); }
  .bd { display: flex; flex-direction: column; gap: 14px; flex: 1; }
  .ft { display: flex; justify-content: flex-end; gap: 10px; padding-top: 16px; border-top: 1px solid var(--line); }
</style>
