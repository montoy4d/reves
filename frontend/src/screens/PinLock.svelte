<script>
  import AuthLayout from '../lib/AuthLayout.svelte';
  import PinInput from '../lib/PinInput.svelte';
  import Icon from '../lib/Icon.svelte';
  import { post, setCsrf } from '../lib/api.js';

  let { ondone, onpassword, attempts = 5 } = $props();
  let pin = $state('');
  let busy = $state(false);
  let err = $state('');
  let shake = $state(false);
  let input;

  async function submit(value) {
    if (busy) return;
    busy = true; err = '';
    try {
      const st = await post('/vault/unlock-pin', { pin: value });
      setCsrf(st.csrf);
      ondone(st);
    } catch (ex) {
      err = ex.message;
      shake = true;
      setTimeout(() => (shake = false), 400);
      input?.clear();
      if (ex.status === 401 && /contraseña maestra/.test(ex.message)) setTimeout(() => onpassword(true), 1400);
    } finally {
      busy = false;
    }
  }
</script>

<AuthLayout>
  <div class="f">
    <div class="ico"><Icon name="lock" size={20} stroke="#e0343f" /></div>
    <div class="head">
      <h1>Reves está bloqueado</h1>
      <p>Se bloqueó por inactividad. Ingresa tu PIN para continuar donde lo dejaste.</p>
    </div>
    <PinInput bind:this={input} bind:value={pin} autofocus error={shake} oncomplete={submit} />
    {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>
    {:else}<p class="left mono">{attempts} intentos disponibles</p>{/if}
    <button type="button" class="link-btn" onclick={() => onpassword(false)}>Usar contraseña maestra</button>
  </div>
</AuthLayout>

<style>
  .f { display: flex; flex-direction: column; gap: 20px; }
  .ico { width: 44px; height: 44px; display: grid; place-items: center; border-radius: 12px; background: var(--tint); border: 1px solid var(--tint-line); }
  .head { display: flex; flex-direction: column; gap: 6px; }
  h1 { margin: 0; font-size: 20px; font-weight: 700; }
  .head p { margin: 0; font-size: 14px; color: #9a9aa3; }
  .left { margin: -6px 0 0; font-size: 12px; color: var(--tx-4); }
  .link-btn { align-self: flex-start; margin-top: -6px; }
</style>
