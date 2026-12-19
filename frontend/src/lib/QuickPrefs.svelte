<script>
  // Acceso rápido junto a Bloquear: un botón cambia el tema y otro abre el idioma.
  import Icon from './Icon.svelte';
  import { prefs, LANGS, setTheme, setLang } from './prefs.svelte.js';

  let { collapsed = false } = $props();
  let open = $state(false);
  let dark = $derived(prefs.theme !== 'light');
</script>

<svelte:window onclick={(e) => { if (open && !e.target.closest('.qp')) open = false; }} onkeydown={(e) => { if (open && e.key === 'Escape') open = false; }} />

<button class="qb" onclick={() => setTheme(dark ? 'light' : 'dark')} aria-label={dark ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro'} title={dark ? 'Tema claro' : 'Tema oscuro'}>
  <Icon name={dark ? 'sun' : 'moon'} size={15} />
</button>
<div class="qp">
  <button class="qb lang mono" class:on={open} onclick={() => (open = !open)} aria-label="Idioma" aria-expanded={open} title="Idioma">{prefs.lang}</button>
  {#if open}
    <div class="pop card" class:side={collapsed} role="dialog" aria-label="Idioma">
      <p class="cap">Idioma</p>
      <div class="langs" role="radiogroup" aria-label="Idioma">
        {#each LANGS as l}
          <button role="radio" aria-checked={prefs.lang === l.id} class:on={prefs.lang === l.id} disabled={!l.ready} onclick={() => setLang(l.id)}>
            <span class="code mono">{l.id}</span>{l.label}
            {#if !l.ready}<small>pronto</small>{:else if prefs.lang === l.id}<Icon name="check" size={14} stroke="var(--red)" />{/if}
          </button>
        {/each}
      </div>
    </div>
  {/if}
</div>

<style>
  .qp { position: relative; flex: none; }
  .qb { width: 40px; height: 40px; flex: none; display: grid; place-items: center; border-radius: 8px; border: 1px solid var(--on); background: none; color: var(--tx-3); cursor: pointer; transition: color .15s, border-color .15s, background .15s; }
  .qb:hover, .qb.on { color: var(--hi); border-color: var(--line-3); background: var(--card-2); }
  .lang { font-size: 11.5px; font-weight: 600; letter-spacing: .5px; text-transform: uppercase; }
  .pop { position: absolute; z-index: 40; right: 0; bottom: calc(100% + 8px); width: 208px; padding: 14px; display: flex; flex-direction: column; gap: 8px; box-shadow: 0 24px 60px -18px var(--shade); animation: pop .12s ease-out; }
  .pop.side { right: auto; left: calc(100% + 10px); bottom: 0; }
  .cap { margin: 0; font-family: var(--mono); font-size: 10.5px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .langs { display: flex; flex-direction: column; gap: 2px; }
  .langs button { display: flex; align-items: center; gap: 10px; height: 34px; padding: 0 10px; border-radius: 8px; border: 1px solid transparent; background: none; color: var(--tx-1); font-size: 13px; cursor: pointer; text-align: left; }
  .langs button:hover:not(:disabled) { background: var(--hover); }
  .langs button.on { background: var(--raise); border-color: var(--line-2); color: var(--hi); font-weight: 600; }
  .langs button:disabled { color: var(--tx-4); cursor: default; }
  .code { width: 22px; font-size: 11px; text-transform: uppercase; color: var(--tx-4); }
  .langs small, .langs :global(svg) { margin-left: auto; }
  .langs small { font-size: 10.5px; color: var(--tx-5); font-family: var(--mono); }
  @keyframes pop { from { opacity: 0; transform: translateY(4px); } }
</style>
