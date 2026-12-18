<script>
  import Section from './Section.svelte';
  import PasswordInput from '../../lib/PasswordInput.svelte';
  import PinInput from '../../lib/PinInput.svelte';
  import Strength from '../../lib/Strength.svelte';
  import RecoveryKey from '../../lib/RecoveryKey.svelte';
  import Icon from '../../lib/Icon.svelte';
  import { strength } from '../../lib/strength.js';
  import { get, put, post } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let s = $state({ idle_minutes: 30, master_hours: 12 });
  $effect(() => { get('/settings').then((v) => (s = v)).catch(() => {}); });

  async function saveLock() {
    try {
      s = await put('/settings', { idle_minutes: +s.idle_minutes, master_hours: +s.master_hours });
      toast('Bloqueo automático actualizado.');
    } catch (e) { toast(e.message, 'err'); }
  }

  let cur = $state(''), npw = $state(''), npw2 = $state(''), pwErr = $state(''), pwBusy = $state(false);
  let pwOk = $derived(cur && npw.length >= 12 && strength(npw).score >= 2 && npw === npw2);
  async function changePw() {
    pwBusy = true; pwErr = '';
    try {
      await post('/security/password', { current: cur, new: npw });
      cur = npw = npw2 = '';
      toast('Contraseña maestra actualizada.');
    } catch (e) { pwErr = e.message; } finally { pwBusy = false; }
  }

  let pinPw = $state(''), pin = $state(''), pinErr = $state(''), pinBusy = $state(false);
  async function changePin() {
    pinBusy = true; pinErr = '';
    try {
      await post('/security/pin', { password: pinPw, pin });
      pinPw = ''; pin = '';
      toast('PIN actualizado.');
    } catch (e) { pinErr = e.message; } finally { pinBusy = false; }
  }

  let recPw = $state(''), recErr = $state(''), recBusy = $state(false), newCode = $state(''), recOk = $state(false);
  async function newRecovery() {
    recBusy = true; recErr = '';
    try {
      newCode = (await post('/security/recovery-key', { password: recPw })).recovery_code;
      recPw = '';
    } catch (e) { recErr = e.message; } finally { recBusy = false; }
  }
  function doneRecovery() { newCode = ''; recOk = false; toast('Nueva clave de recuperación guardada.'); }
</script>

<div class="grid">
  <Section icon="clock" title="Bloqueo automático" text="Tras la inactividad se pide el PIN; al cumplirse el límite, la contraseña maestra.">
    <div class="field"><label for="idle">Bloquear tras inactividad</label>
      <select id="idle" class="input" bind:value={s.idle_minutes}>
        {#each [5, 10, 15, 30, 60, 120] as m}<option value={m}>{m} minutos</option>{/each}
      </select></div>
    <div class="field"><label for="mh">Pedir contraseña maestra cada</label>
      <select id="mh" class="input" bind:value={s.master_hours}>
        {#each [4, 8, 12, 24] as h}<option value={h}>{h} horas</option>{/each}
      </select></div>
    <ol class="flow" aria-label="Cómo se bloquea Reves">
      <li><span class="dot ok"></span><b>Abierto</b><small>mientras trabajas</small></li>
      <li><span class="dot pin"></span><b>{s.idle_minutes} min</b><small>sin actividad: PIN</small></li>
      <li><span class="dot pw"></span><b>{s.master_hours} h</b><small>pide contraseña</small></li>
    </ol>
    {#snippet foot()}<button class="btn sm" onclick={saveLock}>Guardar</button>{/snippet}
  </Section>

  <Section icon="lock" title="Contraseña maestra" text="Cambiarla no recifra tus datos: solo protege la llave con la nueva contraseña.">
    <PasswordInput id="cur" label="Contraseña actual" bind:value={cur} />
    <PasswordInput id="npw" label="Contraseña nueva" bind:value={npw} autocomplete="new-password" />
    <Strength password={npw} />
    <PasswordInput id="npw2" label="Repite la contraseña nueva" bind:value={npw2} autocomplete="new-password" />
    {#if pwErr}<div class="error"><Icon name="alert" size={15} />{pwErr}</div>{/if}
    {#snippet foot()}<button class="btn sm" disabled={!pwOk || pwBusy} onclick={changePw}>{pwBusy ? 'Guardando…' : 'Cambiar contraseña'}</button>{/snippet}
  </Section>

  <Section icon="pin" title="PIN de desbloqueo" text="Sirve solo mientras Reves está abierto. Tras 5 intentos fallidos se pide la contraseña.">
    <PasswordInput id="pinpw" label="Contraseña maestra" bind:value={pinPw} />
    <div class="field"><span class="lb">PIN nuevo</span><PinInput bind:value={pin} label="PIN nuevo" /></div>
    {#if pinErr}<div class="error"><Icon name="alert" size={15} />{pinErr}</div>{/if}
    {#snippet foot()}<button class="btn sm" disabled={!pinPw || pin.length !== 6 || pinBusy} onclick={changePin}>{pinBusy ? 'Guardando…' : 'Cambiar PIN'}</button>{/snippet}
  </Section>

  <Section icon="key" title="Clave de recuperación" text="Genera una clave nueva si perdiste la anterior. La anterior deja de funcionar.">
    {#if newCode}
      <RecoveryKey code={newCode} bind:confirmed={recOk} />
    {:else}
      <PasswordInput id="recpw" label="Contraseña maestra" bind:value={recPw} />
      <ul class="tips">
        <li><Icon name="check" size={14} stroke="#3fb950" />Funciona aunque olvides la contraseña maestra</li>
        <li><Icon name="check" size={14} stroke="#3fb950" />Guárdala fuera de este equipo</li>
        <li><Icon name="info" size={14} />La clave nueva se muestra una sola vez</li>
      </ul>
      {#if recErr}<div class="error"><Icon name="alert" size={15} />{recErr}</div>{/if}
    {/if}
    {#snippet foot()}
      {#if newCode}<button class="btn sm" disabled={!recOk} onclick={doneRecovery}>Listo</button>
      {:else}<button class="btn sm" disabled={!recPw || recBusy} onclick={newRecovery}>{recBusy ? 'Generando…' : 'Generar clave nueva'}</button>{/if}
    {/snippet}
  </Section>
</div>

<style>
  .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; }
  .lb { font-size: 13px; font-weight: 600; color: #c9c9cf; }
  .tips { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 9px; font-size: 13px; color: #c9c9cf; }
  .tips li { display: flex; align-items: center; gap: 10px; }
  .tips li:last-child { color: var(--tx-4); }
  .flow { list-style: none; margin: 4px 0 0; padding: 16px 14px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; position: relative;
    background: #0f0f13; border: 1px solid var(--line); border-radius: 12px; }
  .flow::before { content: ''; position: absolute; left: 16.6%; right: 16.6%; top: 22px; height: 1px;
    background: linear-gradient(90deg, #3fb950, #c49a2c, #e0343f); opacity: .45; }
  .flow li { position: relative; display: flex; flex-direction: column; align-items: center; gap: 3px; text-align: center; }
  .flow .dot { width: 12px; height: 12px; border-radius: 50%; border: 2px solid #0f0f13; margin-bottom: 6px; }
  .dot.ok { background: #3fb950; } .dot.pin { background: #c49a2c; } .dot.pw { background: #e0343f; }
  .flow b { font-family: var(--mono); font-size: 13px; }
  .flow small { font-size: 11.5px; color: var(--tx-4); }
  @media (max-width: 1180px) { .grid { grid-template-columns: 1fr; } }
</style>
