<script>
  import { prefs, setTheme, setLang } from '../lib/prefs.svelte.js';
  import AuthLayout from '../lib/AuthLayout.svelte';
  import PasswordInput from '../lib/PasswordInput.svelte';
  import Strength from '../lib/Strength.svelte';
  import PinInput from '../lib/PinInput.svelte';
  import RecoveryKey from '../lib/RecoveryKey.svelte';
  import Icon from '../lib/Icon.svelte';
  import { strength } from '../lib/strength.js';
  import { post, setCsrf } from '../lib/api.js';

  let { ondone } = $props();
  let step = $state(1);
  let pw = $state('');
  let pw2 = $state('');
  let pin = $state('');
  let pin2 = $state('');
  let busy = $state(false);
  let err = $state('');
  let result = $state(null);
  let confirmed = $state(false);

  let pwOk = $derived(pw.length >= 12 && strength(pw).score >= 2 && pw === pw2);
  let pinOk = $derived(pin.length === 6 && pin === pin2);
  const steps = ['Contraseña', 'PIN', 'Recuperación'];

  async function create(e) {
    e.preventDefault();
    if (!pinOk || busy) return;
    busy = true; err = '';
    try {
      result = await post('/vault/create', { password: pw, pin });
      setCsrf(result.csrf);
      pw = pw2 = pin = pin2 = '';
      step = 3;
    } catch (ex) {
      err = ex.message;
    } finally {
      busy = false;
    }
  }
</script>

<AuthLayout wide>
  <ol class="steps">
    {#each steps as s, i}
      <li class:on={step === i + 1} class:done={step > i + 1}><span class="n">{step > i + 1 ? '✓' : String(i + 1).padStart(2, '0')}</span>{s}</li>
    {/each}
  </ol>

  {#if step === 1}
    <form class="f" onsubmit={(e) => { e.preventDefault(); if (pwOk) step = 2; }}>
      <div class="head">
        <h1>Crea tu bóveda</h1>
        <p>Todo lo que guardes en Reves se cifra con esta contraseña. No se guarda en ningún lugar: si la olvidas, solo la clave de recuperación te devuelve el acceso.</p>
      </div>
      <div class="prefs">
        <div class="field"><span class="lb">Idioma</span>
          <div class="seg" role="radiogroup" aria-label="Idioma">
            <button type="button" class:on={prefs.lang === 'es'} onclick={() => setLang('es')}>Español</button>
            <button type="button" class:on={prefs.lang === 'en'} onclick={() => setLang('en')}>English</button>
          </div></div>
        <div class="field"><span class="lb">Tema</span>
          <div class="seg" role="radiogroup" aria-label="Tema">
            <button type="button" class:on={prefs.theme === 'dark'} onclick={() => setTheme('dark')}>Oscuro</button>
            <button type="button" class:on={prefs.theme === 'dim'} onclick={() => setTheme('dim')}>Gris</button>
            <button type="button" class:on={prefs.theme === 'light'} onclick={() => setTheme('light')}>Claro</button>
          </div></div>
      </div>
      <PasswordInput id="pw" label="Contraseña maestra" bind:value={pw} autocomplete="new-password" autofocus />
      <Strength password={pw} />
      <PasswordInput id="pw2" label="Repite la contraseña" bind:value={pw2} autocomplete="new-password" />
      {#if pw2 && pw !== pw2}<p class="hint">Las contraseñas no coinciden.</p>{/if}
      <button class="btn block" disabled={!pwOk}>Continuar</button>
    </form>
  {:else if step === 2}
    <form class="f" onsubmit={create}>
      <div class="head">
        <h1>Elige un PIN</h1>
        <p>Con el PIN vuelves a Reves en segundos tras un bloqueo por inactividad. La contraseña maestra se pide al iniciar Reves y cada 12 horas.</p>
      </div>
      <div class="field"><span class="lb">PIN de 6 dígitos</span><PinInput bind:value={pin} autofocus label="PIN" /></div>
      <div class="field"><span class="lb">Repite el PIN</span><PinInput bind:value={pin2} label="Confirmación del PIN" /></div>
      {#if pin2.length === 6 && pin !== pin2}<p class="hint">Los PIN no coinciden.</p>{/if}
      {#if err}<div class="error"><Icon name="alert" size={15} />{err}</div>{/if}
      <div class="row">
        <button type="button" class="btn ghost" onclick={() => (step = 1)} disabled={busy}>Atrás</button>
        <button class="btn" disabled={!pinOk || busy}>{#if busy}<span class="spin"></span>Cifrando…{:else}<Icon name="lock" />Crear bóveda{/if}</button>
      </div>
    </form>
  {:else}
    <div class="f">
      <div class="head">
        <h1>Tu clave de recuperación</h1>
        <p>Es la única forma de recuperar tus datos si olvidas la contraseña maestra. <b>Solo se muestra esta vez.</b></p>
      </div>
      <RecoveryKey code={result.recovery_code} bind:confirmed />
      <button class="btn block" disabled={!confirmed} onclick={() => ondone(result)}>Entrar a Reves</button>
    </div>
  {/if}
</AuthLayout>

<style>
  .steps { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
  .steps li { display: flex; align-items: center; gap: 8px; padding: 9px 10px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line);
    font-size: 12.5px; color: var(--tx-4); transition: all .2s; }
  .steps .n { font-family: var(--mono); font-size: 11px; color: var(--tx-4); }
  .steps li.on { color: var(--hi); border-color: var(--tint-line); background: var(--tint); }
  .steps li.on .n { color: var(--red); }
  .steps li.done { color: var(--tx-2); }
  .steps li.done .n { color: var(--ok); }
  .f { display: flex; flex-direction: column; gap: 18px; }
  .head { display: flex; flex-direction: column; gap: 6px; }
  h1 { margin: 0; font-size: 20px; font-weight: 700; }
  .head p { margin: 0; font-size: 14px; color: #9a9aa3; }
  .head b { color: var(--hi); font-weight: 600; }
  .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .hint { margin: -8px 0 0; font-size: 12.5px; color: #ff8a91; }
  .row { display: grid; grid-template-columns: 1fr 2fr; gap: 10px; }
  .spin { width: 14px; height: 14px; border: 2px solid rgba(255,255,255,.35); border-top-color: #fff; border-radius: 50%; animation: r .8s linear infinite; }
  @keyframes r { to { transform: rotate(360deg); } }
  .prefs { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .prefs .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); height: 42px; }
  .seg button { flex: 1; border: 0; border-radius: 7px; background: none; color: var(--tx-3); font-size: 13px; cursor: pointer; }
  .seg button:hover { color: var(--hi); }
  .seg button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
</style>
