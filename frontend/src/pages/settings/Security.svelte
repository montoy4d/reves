<script>
  import { slide } from 'svelte/transition';
  import PasswordInput from '../../lib/PasswordInput.svelte';
  import PinInput from '../../lib/PinInput.svelte';
  import Strength from '../../lib/Strength.svelte';
  import RecoveryKey from '../../lib/RecoveryKey.svelte';
  import Icon from '../../lib/Icon.svelte';
  import Select from '../../lib/Select.svelte';
  import { strength } from '../../lib/strength.js';
  import { ago } from '../../lib/time.js';
  import { get, put, post } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  let s = $state({ idle_minutes: 30, master_hours: 12 });
  let sum = $state({});
  let open = $state(null);

  function load() {
    get('/settings').then((v) => (s = v)).catch(() => {});
    get('/security/summary').then((v) => (sum = v)).catch(() => {});
  }
  $effect(load);

  function toggle(id) {
    open = open === id ? null : id;
    reset();
  }
  function reset() {
    cur = npw = npw2 = pwErr = '';
    pinPw = pin = pinErr = '';
    recPw = recErr = '';
  }

  async function saveLock() {
    try {
      s = await put('/settings', { idle_minutes: +s.idle_minutes, master_hours: +s.master_hours });
      toast('Bloqueo automático guardado.');
    } catch (e) { toast(e.message, 'err'); }
  }

  let cur = $state(''), npw = $state(''), npw2 = $state(''), pwErr = $state(''), pwBusy = $state(false);
  let pwOk = $derived(cur && npw.length >= 12 && strength(npw).score >= 2 && npw === npw2);
  async function changePw(e) {
    e.preventDefault();
    pwBusy = true; pwErr = '';
    try {
      await post('/security/password', { current: cur, new: npw });
      open = null; reset(); load();
      toast('Contraseña maestra actualizada.');
    } catch (ex) { pwErr = ex.message; } finally { pwBusy = false; }
  }

  let pinPw = $state(''), pin = $state(''), pinErr = $state(''), pinBusy = $state(false);
  async function changePin(e) {
    e.preventDefault();
    pinBusy = true; pinErr = '';
    try {
      await post('/security/pin', { password: pinPw, pin });
      open = null; reset(); load();
      toast('PIN actualizado.');
    } catch (ex) { pinErr = ex.message; } finally { pinBusy = false; }
  }

  let recPw = $state(''), recErr = $state(''), recBusy = $state(false), newCode = $state(''), recOk = $state(false);
  async function newRecovery(e) {
    e.preventDefault();
    recBusy = true; recErr = '';
    try {
      newCode = (await post('/security/recovery-key', { password: recPw })).recovery_code;
      recPw = '';
      load();
    } catch (ex) { recErr = ex.message; } finally { recBusy = false; }
  }
  function doneRecovery() { newCode = ''; recOk = false; open = null; toast('Nueva clave de recuperación lista.'); }

  let rows = $derived([
    { id: 'lock', icon: 'clock', title: 'Bloqueo automático', text: `PIN a los ${s.idle_minutes} min sin actividad · contraseña cada ${s.master_hours} h`, meta: null, action: 'Ajustar' },
    { id: 'password', icon: 'lock', title: 'Contraseña maestra', text: 'Protege la llave que cifra toda tu bóveda', meta: sum.password, action: 'Cambiar' },
    { id: 'pin', icon: 'pin', title: 'PIN de desbloqueo', text: '6 dígitos · 5 intentos antes de pedir la contraseña', meta: sum.pin, action: 'Cambiar' },
    { id: 'recovery', icon: 'key', title: 'Clave de recuperación', text: 'Tu acceso si olvidas la contraseña maestra', meta: sum.recovery, action: 'Generar nueva' },
  ]);
</script>

<section class="card hero">
  <div class="shield"><Icon name="shield" size={24} stroke="#e0343f" /></div>
  <div class="ht">
    <h2>Tu bóveda está protegida</h2>
    <p>Todo se cifra en este equipo. La llave solo existe en memoria mientras Reves está abierto.</p>
  </div>
  <div class="chips">
    <span><i class="g"></i>AES-256 · Argon2id</span>
    <span><i class="y"></i>PIN a los {s.idle_minutes} min</span>
    <span><i class="r"></i>Contraseña cada {s.master_hours} h</span>
  </div>
</section>

<section class="card list">
  {#each rows as r (r.id)}
    <div class="item" class:open={open === r.id}>
      <button class="row" onclick={() => toggle(r.id)} aria-expanded={open === r.id}>
        <span class="ic"><Icon name={r.icon} size={16} stroke={open === r.id ? '#e0343f' : 'currentColor'} /></span>
        <span class="tx"><b>{r.title}</b><small>{r.text}</small></span>
        {#if r.meta}<span class="meta mono">{ago(r.meta)}</span>{/if}
        <span class="act">{open === r.id ? 'Cerrar' : r.action}<svg class="chev" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 9l6 6 6-6" /></svg></span>
      </button>

      {#if open === r.id}
        <div class="panel" transition:slide={{ duration: 180 }}>
          {#if r.id === 'lock'}
            <div class="two">
              <div class="field"><label for="idle">Pedir PIN tras inactividad</label>
                <Select id="idle" bind:value={s.idle_minutes} onchange={saveLock} options={[5, 10, 15, 30, 60, 120].map((m) => ({ value: m, label: `${m} minutos` }))} /></div>
              <div class="field"><label for="mh">Pedir contraseña maestra cada</label>
                <Select id="mh" bind:value={s.master_hours} onchange={saveLock} options={[4, 8, 12, 24].map((h) => ({ value: h, label: `${h} horas` }))} /></div>
            </div>
            <ol class="flow" aria-label="Cómo se bloquea Reves">
              <li><span class="dot ok"></span><b>Abierto</b><small>mientras trabajas</small></li>
              <li><span class="dot pin"></span><b>{s.idle_minutes} min</b><small>sin actividad: PIN</small></li>
              <li><span class="dot pw"></span><b>{s.master_hours} h</b><small>pide contraseña</small></li>
            </ol>
            <p class="hint"><Icon name="check" size={14} stroke="#3fb950" />Los cambios se guardan al elegir.</p>
          {:else if r.id === 'password'}
            <form onsubmit={changePw}>
              <PasswordInput id="cur" label="Contraseña actual" bind:value={cur} autocomplete="current-password" autofocus />
              <div class="two">
                <PasswordInput id="npw" label="Contraseña nueva" bind:value={npw} autocomplete="new-password" />
                <PasswordInput id="npw2" label="Repite la contraseña nueva" bind:value={npw2} autocomplete="new-password" />
              </div>
              <Strength password={npw} />
              {#if npw2 && npw !== npw2}<p class="bad">Las contraseñas no coinciden.</p>{/if}
              {#if pwErr}<div class="error"><Icon name="alert" size={15} />{pwErr}</div>{/if}
              <div class="btns">
                <button type="button" class="btn ghost sm" onclick={() => toggle(null)}>Cancelar</button>
                <button class="btn sm" disabled={!pwOk || pwBusy}>{pwBusy ? 'Guardando…' : 'Cambiar contraseña'}</button>
              </div>
            </form>
          {:else if r.id === 'pin'}
            <form onsubmit={changePin}>
              <div class="two">
                <PasswordInput id="pinpw" label="Contraseña maestra" bind:value={pinPw} autocomplete="current-password" autofocus />
                <div class="field"><span class="lb">PIN nuevo</span><PinInput bind:value={pin} label="PIN nuevo" /></div>
              </div>
              {#if pinErr}<div class="error"><Icon name="alert" size={15} />{pinErr}</div>{/if}
              <div class="btns">
                <button type="button" class="btn ghost sm" onclick={() => toggle(null)}>Cancelar</button>
                <button class="btn sm" disabled={!pinPw || pin.length !== 6 || pinBusy}>{pinBusy ? 'Guardando…' : 'Cambiar PIN'}</button>
              </div>
            </form>
          {:else}
            {#if newCode}
              <RecoveryKey code={newCode} bind:confirmed={recOk} />
              <div class="btns"><button class="btn sm" disabled={!recOk} onclick={doneRecovery}>Listo</button></div>
            {:else}
              <form onsubmit={newRecovery}>
                <div class="warn"><Icon name="alert" size={15} stroke="#d9731f" />Al generar una clave nueva, la anterior deja de funcionar. La nueva se muestra una sola vez.</div>
                <PasswordInput id="recpw" label="Contraseña maestra" bind:value={recPw} autocomplete="current-password" autofocus />
                {#if recErr}<div class="error"><Icon name="alert" size={15} />{recErr}</div>{/if}
                <div class="btns">
                  <button type="button" class="btn ghost sm" onclick={() => toggle(null)}>Cancelar</button>
                  <button class="btn sm" disabled={!recPw || recBusy}>{recBusy ? 'Generando…' : 'Generar clave nueva'}</button>
                </div>
              </form>
            {/if}
          {/if}
        </div>
      {/if}
    </div>
  {/each}
</section>

<style>
  .hero { position: relative; overflow: hidden; display: grid; grid-template-columns: auto 1fr; gap: 6px 18px; align-items: center; padding: 24px 26px; }
  .hero::before { content: ''; position: absolute; right: -60px; top: -120px; width: 380px; height: 260px; pointer-events: none;
    background: radial-gradient(closest-side, rgba(224, 52, 63, .12), transparent); }
  .shield { grid-row: span 2; width: 54px; height: 54px; display: grid; place-items: center; border-radius: 14px; background: var(--tint); border: 1px solid var(--tint-line); }
  .ht h2 { margin: 0; font-size: 18px; font-weight: 700; }
  .ht p { margin: 4px 0 0; font-size: 13.5px; color: var(--tx-3); }
  .chips { grid-column: 2; display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
  .chips span { display: inline-flex; align-items: center; gap: 8px; padding: 6px 11px; border-radius: 999px; background: var(--sunk); border: 1px solid var(--line);
    font-family: var(--mono); font-size: 12px; color: var(--tx-1); }
  .chips i { width: 7px; height: 7px; border-radius: 50%; }
  .chips .g { background: #3fb950; } .chips .y { background: #c49a2c; } .chips .r { background: #e0343f; }

  .list { padding: 6px; display: flex; flex-direction: column; }
  .item { border-radius: 11px; transition: background .15s; }
  .item + .item { border-top: 1px solid var(--line); }
  .item.open { background: var(--hover); border-top-color: transparent; }
  .item.open + .item { border-top-color: transparent; }
  .row { width: 100%; display: flex; align-items: center; gap: 14px; padding: 16px 16px; background: none; border: 0; text-align: left; cursor: pointer; color: var(--tx-2); border-radius: 11px; }
  .row:hover .act { color: var(--hi); border-color: var(--line-3); }
  .ic { width: 36px; height: 36px; flex: none; display: grid; place-items: center; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); }
  .open .ic { background: var(--tint); border-color: var(--tint-line); }
  .tx { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .tx b { font-size: 14.5px; font-weight: 600; color: var(--tx); }
  .tx small { font-size: 12.5px; color: var(--tx-3); }
  .meta { font-size: 11.5px; color: var(--tx-4); white-space: nowrap; }
  .act { display: inline-flex; align-items: center; gap: 6px; height: 34px; padding: 0 12px; border-radius: 9px; border: 1px solid var(--line-2);
    font-size: 13px; font-weight: 600; color: var(--tx-1); white-space: nowrap; transition: all .15s; }
  .chev { transition: transform .2s; }
  .open .chev { transform: rotate(180deg); }
  .open .act { border-color: var(--tint-line); color: var(--hi); }

  .panel { padding: 4px 16px 20px 66px; display: flex; flex-direction: column; gap: 16px; }
  form { display: flex; flex-direction: column; gap: 16px; }
  .two { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; align-items: start; }
  .btns { display: flex; justify-content: flex-end; gap: 10px; }
  .lb { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .bad { margin: -6px 0 0; font-size: 12.5px; color: #ff8a91; }
  .hint { display: flex; align-items: center; gap: 8px; margin: 0; font-size: 12.5px; color: var(--tx-4); }
  .warn { display: flex; gap: 10px; align-items: flex-start; padding: 10px 12px; border-radius: 10px; font-size: 13px; color: #f0b98a;
    background: rgba(217, 115, 31, .07); border: 1px solid rgba(217, 115, 31, .28); }
  .flow { list-style: none; margin: 0; padding: 16px 14px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; position: relative;
    background: var(--sunk); border: 1px solid var(--line); border-radius: 12px; }
  .flow li { position: relative; display: flex; flex-direction: column; align-items: center; gap: 3px; text-align: center; }
  /* Cada tramo une el centro de un punto con el centro del siguiente: la línea nace y muere en los círculos */
  .flow li:not(:last-child)::after { content: ''; position: absolute; top: 5.5px; left: 50%; width: calc(100% + 8px); height: 1px; opacity: .5; }
  .flow li:nth-child(1)::after { background: linear-gradient(90deg, #3fb950, #c49a2c); }
  .flow li:nth-child(2)::after { background: linear-gradient(90deg, #c49a2c, #e0343f); }
  .flow .dot { position: relative; z-index: 1; width: 12px; height: 12px; border-radius: 50%; margin-bottom: 6px; box-shadow: 0 0 0 3px var(--sunk); }
  .dot.ok { background: #3fb950; } .dot.pin { background: #c49a2c; } .dot.pw { background: #e0343f; }
  .flow b { font-family: var(--mono); font-size: 13px; }
  .flow small { font-size: 11.5px; color: var(--tx-4); }
  @media (max-width: 900px) { .two { grid-template-columns: 1fr; } .panel { padding-left: 16px; } .meta { display: none; } }
</style>
