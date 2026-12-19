<script>
  // Acceso rápido a la apariencia: tema e idioma, junto a Bloquear.
  import Icon from './Icon.svelte';
  import { prefs, THEMES, LANGS, setTheme, setLang } from './prefs.svelte.js';

  let { collapsed = false } = $props();
  let open = $state(false);
  let cur = $derived(THEMES.find((t) => t.id === prefs.theme) || THEMES[0]);
</script>

<svelte:window onclick={(e) => { if (open && !e.target.closest('.qp')) open = false; }} onkeydown={(e) => { if (open && e.key === 'Escape') open = false; }} />

<div class="qp">
  <button class="qb" class:on={open} onclick={() => (open = !open)} aria-label="Apariencia" aria-expanded={open} title="Tema e idioma">
    <Icon name={cur.icon} size={15} />
  </button>
  {#if open}
    <div class="pop card" class:side={collapsed} role="dialog" aria-label="Apariencia">
      <p class="cap">Tema</p>
      <div class="seg" role="radiogroup" aria-label="Tema">
        {#each THEMES as t}
          <button role="radio" aria-checked={prefs.theme === t.id} class:on={prefs.theme === t.id} onclick={() => setTheme(t.id)}><Icon name={t.icon} size={14} />{t.label}</button>
        {/each}
      </div>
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
  .qb { width: 40px; height: 40px; display: grid; place-items: center; border-radius: 8px; border: 1px solid var(--on); background: none; color: var(--tx-3); cursor: pointer; transition: color .15s, border-color .15s, background .15s; }
  .qb:hover, .qb.on { color: var(--hi); border-color: var(--line-3); background: var(--card-2); }
  .pop { position: absolute; z-index: 40; left: 0; bottom: calc(100% + 8px); width: 208px; padding: 14px; display: flex; flex-direction: column; gap: 8px; box-shadow: 0 24px 60px -18px var(--shade); animation: pop .12s ease-out; }
  .pop.side { left: calc(100% + 10px); bottom: 0; }
  .cap { margin: 0; font-family: var(--mono); font-size: 10.5px; letter-spacing: 1px; text-transform: uppercase; color: var(--tx-4); }
  .cap + .seg, .cap + .langs { margin-bottom: 6px; }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--sunk); border: 1px solid var(--line); height: 40px; }
  .seg button { flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: 7px; border-radius: 7px; border: 0; background: none; font-size: 12.5px; color: var(--tx-3); cursor: pointer; }
  .seg button:hover { color: var(--hi); }
  .seg button.on { background: var(--on); color: var(--hi); font-weight: 600; box-shadow: inset 0 0 0 1px var(--line-3); }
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
