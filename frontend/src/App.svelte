<script>
  import Background from './lib/Background.svelte';
  import Brand from './lib/Brand.svelte';
  import Toasts from './lib/Toasts.svelte';
  import Setup from './screens/Setup.svelte';
  import Unlock from './screens/Unlock.svelte';
  import PinLock from './screens/PinLock.svelte';
  import Recover from './screens/Recover.svelte';
  import Shell from './screens/Shell.svelte';
  import { get, post, setCsrf, onLocked } from './lib/api.js';

  let status = $state(null);
  let view = $state(null); // 'recover' | 'password'
  let reason = $state('');
  let offline = $state(false);
  let route = $state(parseHash());
  // La creación de la bóveda sigue en pantalla hasta confirmar la clave de recuperación,
  // aunque el servidor ya la marque como desbloqueada.
  let settingUp = $state(false);
  $effect(() => { if (status?.state === 'none') settingUp = true; });

  function parseHash() {
    return location.hash.replace(/^#\/?/, '').split('/').filter(Boolean);
  }

  async function refresh() {
    try {
      const s = await get('/vault/status');
      offline = false;
      if (s.csrf) setCsrf(s.csrf);
      if (status && status.state !== s.state) view = null;
      status = s;
    } catch {
      offline = true;
    }
  }

  function done(st) {
    view = null;
    reason = '';
    status = { ...status, ...st };
  }

  async function lock() {
    try { await post('/vault/lock'); } finally { refresh(); }
  }

  // Actividad del usuario: mantiene la sesión viva mientras trabajas.
  let lastPing = 0;
  function activity() {
    if (status?.state !== 'unlocked') return;
    const now = Date.now();
    if (now - lastPing < 30000) return;
    lastPing = now;
    post('/vault/activity').catch(() => {});
  }

  $effect(() => {
    refresh();
    const timer = setInterval(refresh, 10000);
    const off = onLocked(refresh);
    const onHash = () => (route = parseHash());
    const events = ['pointerdown', 'keydown', 'wheel', 'pointermove'];
    window.addEventListener('hashchange', onHash);
    events.forEach((e) => window.addEventListener(e, activity, { passive: true }));
    document.addEventListener('visibilitychange', () => document.visibilityState === 'visible' && refresh());
    return () => {
      clearInterval(timer);
      off();
      window.removeEventListener('hashchange', onHash);
      events.forEach((e) => window.removeEventListener(e, activity));
    };
  });
</script>

<Background />

{#if offline && !status}
  <div class="center"><Brand size={44} /><p>No hay conexión con Reves. Revisa que siga abierto en la terminal.</p></div>
{:else if !status}
  <div class="center"><Brand size={44} /></div>
{:else if status.state === 'none' || settingUp}
  <Setup ondone={(st) => { settingUp = false; done(st); }} />
{:else if view === 'recover'}
  <Recover ondone={done} onback={() => (view = null)} />
{:else if status.state === 'pin_locked' && view !== 'password'}
  <PinLock ondone={done} attempts={status.pin_attempts_left} onpassword={(forced) => { view = 'password'; if (forced) refresh(); }} />
{:else if status.state === 'closed' || status.state === 'pin_locked'}
  <Unlock ondone={done} onrecover={() => (view = 'recover')} {reason}
    onpin={status.state === 'pin_locked' ? () => (view = null) : null} />
{:else}
  <Shell {route} {status} onlock={lock} />
{/if}

{#if offline && status}
  <div class="offline">Sin conexión con Reves</div>
{/if}
<Toasts />

<style>
  .center { position: relative; z-index: 1; min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 20px; color: var(--tx-3); }
  .offline { position: fixed; top: 16px; left: 50%; transform: translateX(-50%); z-index: 60; padding: 8px 14px; border-radius: 999px;
    background: var(--tint); border: 1px solid var(--tint-line); color: #ffb3b8; font-size: 12.5px; }
</style>
