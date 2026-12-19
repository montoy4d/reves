<script>
  // Tu marca: lo que aparece en la portada y en el pie de cada informe.
  import Icon from '../../lib/Icon.svelte';
  import Section from './Section.svelte';
  import { get, put, api, upload } from '../../lib/api.js';
  import { toast } from '../../lib/toast.svelte.js';

  const COLORS = ['#b3262f', '#8f1d26', '#c2410c', '#1f4e8c', '#2f6b49', '#5b4b8a', '#111114'];
  let b = $state(null);
  let busy = $state(false);
  let picker;
  $effect(() => { get('/brand').then((v) => (b = v)).catch(() => {}); });
  async function save(e) {
    e?.preventDefault();
    try { b = await put('/brand', { name: b.name, role: b.role, company: b.company, email: b.email, web: b.web, color: b.color }); toast('Marca guardada.'); }
    catch (ex) { toast(ex.message, 'err'); }
  }
  async function logo(f) {
    if (!f) return;
    busy = true;
    try { const r = await upload('/brand/logo', f); b.logo = r.logo; toast('Logo actualizado.'); } catch (ex) { toast(ex.message, 'err'); } finally { busy = false; }
  }
  async function dropLogo() { const r = await api('DELETE', '/brand/logo'); b.logo = r.logo; }
</script>

{#if b}
  <Section icon="palette" title="Tu marca en los informes" text="Aparece en la portada, en el control del documento y en el pie de cada página. Todo queda en tu bóveda.">
    <form class="bf" onsubmit={save}>
      <div class="logo">
        <div class="lg" class:has={b.logo}>
          {#if b.logo}<img src="/api/files/{b.logo}" alt="Logo" />{:else}<span>Sin logo</span>{/if}
        </div>
        <div class="la">
          <b>Logo</b><small>PNG, JPG o WebP de hasta 5 MB. Se ve sobre la portada oscura: usa una versión clara o con fondo transparente.</small>
          <div class="lb">
            <button type="button" class="btn ghost sm" disabled={busy} onclick={() => picker.click()}><Icon name="upload" size={14} />{b.logo ? 'Cambiar' : 'Subir logo'}</button>
            {#if b.logo}<button type="button" class="btn ghost sm" onclick={dropLogo}>Quitar</button>{/if}
          </div>
          <input type="file" accept="image/png,image/jpeg,image/webp" hidden bind:this={picker} onchange={(e) => { logo(e.target.files[0]); e.target.value = ''; }} />
        </div>
      </div>
      <div class="g2">
        <div class="field"><label for="bn">Tu nombre</label><input id="bn" class="input" bind:value={b.name} placeholder="Nombre y apellido" /></div>
        <div class="field"><label for="br">Cargo <span class="opt">opcional</span></label><input id="br" class="input" bind:value={b.role} placeholder="Pentester, consultor de seguridad…" /></div>
        <div class="field"><label for="bc">Empresa o marca</label><input id="bc" class="input" bind:value={b.company} placeholder="Tu marca" /></div>
        <div class="field"><label for="be">Correo</label><input id="be" class="input" type="email" bind:value={b.email} placeholder="contacto@tuempresa.com" /></div>
        <div class="field"><label for="bw">Sitio web <span class="opt">opcional</span></label><input id="bw" class="input" bind:value={b.web} placeholder="tuempresa.com" /></div>
        <div class="field"><span class="lbl">Color de acento</span>
          <div class="cols">{#each COLORS as c}<button type="button" class="cc" class:on={b.color === c} style="background:{c}" aria-label="Color {c}" onclick={() => (b.color = c)}></button>{/each}</div></div>
      </div>
      <div class="ft"><button class="btn sm">Guardar marca</button></div>
    </form>
  </Section>
{/if}

<style>
  .bf { display: flex; flex-direction: column; gap: 16px; }
  .logo { display: flex; gap: 16px; align-items: center; }
  .lg { width: 180px; height: 76px; flex: none; border-radius: 10px; background: #0c0c0f; border: 1px dashed var(--line-3); display: grid; place-items: center; overflow: hidden; }
  .lg.has { border-style: solid; border-color: var(--on); }
  .lg img { max-width: 150px; max-height: 50px; object-fit: contain; }
  .lg span { font-size: 12px; color: var(--tx-4); }
  .la { display: flex; flex-direction: column; gap: 3px; }
  .la b { font-size: 14px; } .la small { font-size: 12.5px; color: var(--tx-3); }
  .lb { display: flex; gap: 8px; margin-top: 8px; }
  .g2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .opt { font-weight: 400; color: var(--tx-4); font-size: 12px; margin-left: 4px; }
  .lbl { font-size: 13px; font-weight: 600; color: var(--tx-1); }
  .cols { display: flex; gap: 8px; height: 46px; align-items: center; }
  .cc { width: 26px; height: 26px; border-radius: 7px; border: 2px solid var(--card); cursor: pointer; box-shadow: 0 0 0 1px var(--line-2); }
  .cc.on { box-shadow: 0 0 0 2px #fff; }
  .ft { display: flex; justify-content: flex-end; padding-top: 14px; border-top: 1px solid var(--line); }
</style>
