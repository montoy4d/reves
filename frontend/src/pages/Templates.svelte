<script>
  import PageHead from '../lib/PageHead.svelte';
  import Empty from '../lib/Empty.svelte';
</script>

<PageHead cmd="ls ~/plantillas" title="Plantillas" />

<Empty icon="template" title="Sin plantillas todavía"
  text="Reves no trae plantillas por defecto: aquí subirás tus propios documentos de Word para informes, propuestas y cartas, y Reves completará sus variables."
  cmd="próximamente · plantillas e informes" />
