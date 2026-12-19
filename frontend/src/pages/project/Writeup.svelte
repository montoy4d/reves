<script>
  // Write-up de un laboratorio o de un entorno propio: opcional, uno por proyecto.
  import Icon from '../../lib/Icon.svelte';
  import Empty from '../../lib/Empty.svelte';
  import NoteEditor from '../../lib/NoteEditor.svelte';
  import { get, post } from '../../lib/api.js';
  import { labStarter, envStarter } from '../../lib/writeups.js';

  let { project: p } = $props();
  let note = $state(undefined);
  const base = `/projects/${p.id}/notes?kind=writeup`;
  const lab = p.practice_type === 'laboratorio';

  async function load() {
    const items = (await get(base)).items;
    note = items[0] ? await get(`/notes/${items[0].id}`) : null;
  }
  $effect(() => { load(); });

  async function start(blank = false) {
    let body = '';
    if (!blank) {
      const flags = lab ? (await get(`/projects/${p.id}/flags`)).items : [];
      body = lab ? labStarter(p, flags) : envStarter();
    }
    note = await post(base, { title: `Write-up: ${p.name}`, body });
  }
</script>

{#if note === null}
  <Empty icon="file" title="Sin write-up"
    text={lab ? 'Documenta cómo resolviste la máquina: reconocimiento, acceso, escalada y flags. Es opcional y puedes exportarlo a Markdown o PDF.'
      : 'Documenta qué probaste en tu entorno, qué encontraste y cómo lo corregiste. Es opcional y puedes exportarlo a Markdown o PDF.'}>
    {#snippet action()}
      <div class="acts">
        <button class="btn sm" onclick={() => start()}><Icon name="plus" size={15} width={2.4} />Empezar con estructura</button>
        <button class="btn ghost sm" onclick={() => start(true)}>En blanco</button>
      </div>
    {/snippet}
  </Empty>
{:else if note}
  {#key note.id}<NoteEditor {note} noun="write-up" docMeta={[p.name, p.platform, p.difficulty, p.os_name]} ondeleted={() => (note = null)} placeholder="Escribe tu write-up en Markdown… pega capturas con Ctrl+V" />{/key}
{/if}

<style>
  .acts { display: flex; gap: 10px; justify-content: center; }
</style>
