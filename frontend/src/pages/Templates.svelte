<script>
  import PageHead from '../lib/PageHead.svelte';
  import Empty from '../lib/Empty.svelte';
  import Icon from '../lib/Icon.svelte';
</script>

<PageHead cmd="ls ~/plantillas" title="Plantillas">
  <button class="btn sm" disabled title="Llega en una próxima etapa"><Icon name="plus" size={15} width={2.4} />Subir plantilla</button>
</PageHead>

<Empty icon="template" title="Sin plantillas todavía"
  text="Reves no trae plantillas por defecto: aquí subirás tus propios documentos de Word para informes, propuestas y cartas, y Reves completará sus variables."
  cmd="reves --etapa 5   # plantillas e informes" />
