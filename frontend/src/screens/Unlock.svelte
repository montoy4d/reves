<script>
  import AuthLayout from '../lib/AuthLayout.svelte';
  import PasswordInput from '../lib/PasswordInput.svelte';
  import Icon from '../lib/Icon.svelte';
  import { post, setCsrf } from '../lib/api.js';

  let { ondone, onrecover, onpin = null, reason = '' } = $props();
  let pw = $state('');
  let busy = $state(false);
  let err = $state('');
  let wait = $state(0);

  async function submit(e) {
    e.preventDefault();
    if (!pw || busy || wait > 0) return;
    busy = true; err = '';
    try {
      const st = await post('/vault/unlock', { password: pw });
      setCsrf(st.csrf);
      pw = '';
      ondone(st);
    } catch (ex) {
      err = ex.message;
      if (ex.data?.retry_after) countdown(Math.ceil(ex.data.retry_after));
    } finally {
      busy = false;
    }
  }
  function countdown(s) {
    wait = s;
    const t = setInterval(() => { wait -= 1; if (wait <= 0) clearInterval(t); }, 1000);
  }
</script>

<AuthLayout>
  <form class="f" onsubmit={submit}>
    <div class="head">
      <h1>Desbloquea tu espacio de trabajo</h1>
      <p>{reason || 'Tus proyectos están cifrados en este equipo.'}</p>
    </div>
    <PasswordInput id="pw" label="Contraseña maestra" bind:value={pw} autofocus />
    {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>{/if}
    <button class="btn block" disabled={!pw || busy || wait > 0}>
      {#if busy}<span class="spin"></span>Descifrando…{:else if wait > 0}Espera {wait} s{:else}<Icon name="unlock" />Desbloquear{/if}
    </button>
    <div class="links">
      <button type="button" class="link-btn" onclick={onrecover}>¿Olvidaste la contraseña?</button>
      {#if onpin}<button type="button" class="link-btn" onclick={onpin}>Usar PIN</button>{/if}
    </div>
  </form>
</AuthLayout>

<style>
  .f { display: flex; flex-direction: column; gap: 20px; }
  .head { display: flex; flex-direction: column; gap: 6px; }
  h1 { margin: 0; font-size: 20px; font-weight: 700; }
  .head p { margin: 0; font-size: 14px; color: #9a9aa3; }
  .links { display: flex; justify-content: space-between; margin-top: -6px; }
  .spin { width: 14px; height: 14px; border: 2px solid rgba(255,255,255,.35); border-top-color: #fff; border-radius: 50%; animation: r .8s linear infinite; }
  @keyframes r { to { transform: rotate(360deg); } }
</style>
