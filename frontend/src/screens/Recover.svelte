<script>
  import AuthLayout from '../lib/AuthLayout.svelte';
  import PasswordInput from '../lib/PasswordInput.svelte';
  import Strength from '../lib/Strength.svelte';
  import Icon from '../lib/Icon.svelte';
  import { strength } from '../lib/strength.js';
  import { post, setCsrf } from '../lib/api.js';

  let { ondone, onback } = $props();
  let code = $state('');
  let pw = $state('');
  let pw2 = $state('');
  let busy = $state(false);
  let err = $state('');
  let codeOk = $derived(code.replace(/[^a-z0-9]/gi, '').length === 32);
  let ok = $derived(codeOk && pw.length >= 12 && strength(pw).score >= 2 && pw === pw2);

  async function submit(e) {
    e.preventDefault();
    if (!ok || busy) return;
    busy = true; err = '';
    try {
      const st = await post('/vault/recover', { code, new_password: pw });
      setCsrf(st.csrf);
      ondone(st);
    } catch (ex) {
      err = ex.message;
    } finally {
      busy = false;
    }
  }
</script>

<AuthLayout wide>
  <form class="f" onsubmit={submit}>
    <div class="head">
      <h1>Recupera el acceso</h1>
      <p>Ingresa la clave de recuperación que guardaste al crear la bóveda y elige una contraseña maestra nueva.</p>
    </div>
    <div class="field">
      <label for="code">Clave de recuperación</label>
      <input id="code" class="input mono up" bind:value={code} placeholder="XXXX-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX" autocomplete="off" spellcheck="false" />
    </div>
    <PasswordInput id="npw" label="Contraseña maestra nueva" bind:value={pw} autocomplete="new-password" />
    <Strength password={pw} />
    <PasswordInput id="npw2" label="Repite la contraseña" bind:value={pw2} autocomplete="new-password" />
    {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>{/if}
    <div class="row">
      <button type="button" class="btn ghost" onclick={onback}>Volver</button>
      <button class="btn" disabled={!ok || busy}><Icon name="key" />{busy ? 'Recuperando…' : 'Recuperar acceso'}</button>
    </div>
  </form>
</AuthLayout>

<style>
  .f { display: flex; flex-direction: column; gap: 18px; }
  .head { display: flex; flex-direction: column; gap: 6px; }
  h1 { margin: 0; font-size: 20px; font-weight: 700; }
  .head p { margin: 0; font-size: 14px; color: #9a9aa3; }
  .up { text-transform: uppercase; font-size: 13.5px; }
  .up::placeholder { color: #3e3e46; }
  .row { display: grid; grid-template-columns: 1fr 2fr; gap: 10px; }
</style>
