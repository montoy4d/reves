<script>
  import PageHead from '../lib/PageHead.svelte';
  import NotesPanel from '../lib/NotesPanel.svelte';
</script>

<PageHead cmd="cat ~/notas/*.md" title="Notas" />
<NotesPanel emptyTitle="Tu cuaderno general"
  emptyText="Cheatsheets, metodología, payloads o lo que quieras tener a mano fuera de un proyecto. Markdown, capturas y GIFs, todo cifrado." />
