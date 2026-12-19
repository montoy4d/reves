<script>
  import { toasts } from './toast.svelte.js';
  import Icon from './Icon.svelte';
</script>

<div class="toasts" aria-live="polite">
  {#each toasts.list as t (t.id)}
    <div class="t {t.kind}"><Icon name={t.kind === 'ok' ? 'check' : 'alert'} size={15} stroke={t.kind === 'ok' ? '#3fb950' : '#ff5a64'} />{t.text}</div>
  {/each}
</div>

<style>
  .toasts { position: fixed; right: 24px; bottom: 24px; z-index: 50; display: flex; flex-direction: column; gap: 8px; }
  .t { display: flex; align-items: center; gap: 10px; padding: 12px 16px; border-radius: 12px; background: var(--card-2); border: 1px solid var(--line-2);
    font-size: 13.5px; box-shadow: 0 20px 40px -20px var(--shade); animation: in .25s ease-out; }
  @keyframes in { from { opacity: 0; transform: translateY(8px); } }
</style>
