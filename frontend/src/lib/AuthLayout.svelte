<script>
  import Brand from './Brand.svelte';
  import Signature from './Signature.svelte';
  import Icon from './Icon.svelte';
  let { children, wide = false } = $props();
</script>

<div class="auth">
  <div class="col" class:wide>
    <Brand size={52} />
    <div class="card box">
      {@render children()}
      <div class="foot"><Icon name="shield" size={14} stroke="#e0343f" /><span class="mono">127.0.0.1 · sin conexiones externas</span></div>
    </div>
  </div>
  <Signature />
</div>

<style>
  .auth { position: relative; z-index: 1; min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 40px; padding: 48px 24px; }
  .col { width: 100%; max-width: 420px; display: flex; flex-direction: column; align-items: center; gap: 28px; }
  .col.wide { max-width: 520px; }
  .box { width: 100%; padding: 32px; display: flex; flex-direction: column; gap: 20px; border-color: #25252b; border-radius: 16px;
    background: rgba(20, 20, 24, 0.88); backdrop-filter: blur(6px); box-shadow: 0 30px 80px -40px rgba(0, 0, 0, .8); }
  .foot { display: flex; align-items: center; gap: 8px; padding-top: 14px; border-top: 1px solid var(--line); font-size: 12.5px; color: var(--tx-3); }
</style>
