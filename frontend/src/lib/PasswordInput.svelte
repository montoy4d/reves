<script>
  import Icon from './Icon.svelte';
  let { value = $bindable(''), id, label, autocomplete = 'current-password', autofocus = false, placeholder = '' } = $props();
  let show = $state(false);
  let el = $state();
  $effect(() => { if (autofocus) el?.focus(); });
</script>

<div class="field">
  <label for={id}>{label}</label>
  <div class="wrap">
    <input bind:this={el} {id} class="input mono" type={show ? 'text' : 'password'} bind:value {autocomplete} {placeholder} spellcheck="false" />
    <button type="button" class="eye" onclick={() => (show = !show)} aria-label={show ? 'Ocultar' : 'Mostrar'} title={show ? 'Ocultar' : 'Mostrar'}>
      <Icon name={show ? 'eyeoff' : 'eye'} size={16} />
    </button>
  </div>
</div>

<style>
  .wrap { position: relative; }
  .wrap .input { padding-right: 46px; }
  .eye { position: absolute; right: 6px; top: 6px; width: 34px; height: 34px; display: grid; place-items: center;
    background: none; border: 0; border-radius: 8px; color: var(--tx-4); cursor: pointer; }
  .eye:hover { color: var(--tx); background: var(--card-2); }
</style>
