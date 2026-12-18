<script>
  import CatalogList from './CatalogList.svelte';
  import DocTypes from './DocTypes.svelte';
</script>

<div class="two">
  <CatalogList kind="service" icon="target" title="Servicios" text="Los servicios que ofreces, con tus propios nombres. Aparecen al crear un proyecto."
    placeholder="Pentesting Web, Red Team, Auditoría de nube…" emptyText="Todavía no registras servicios." />
  <CatalogList kind="env" icon="terminal" title="Entornos" text="Dónde viven los activos del alcance. Se sugieren al agregarlos."
    placeholder="Producción, Staging, Laboratorio…" emptyText="Sin entornos." />
</div>
<DocTypes />
<CatalogList kind="asset_type" icon="archive" title="Tipos de activo" text="Cómo clasificas lo que entra en el alcance. Elige un color para reconocerlos de un vistazo."
  placeholder="Wi-Fi, Contenedor, Bucket S3…" emptyText="Sin tipos de activo." colors />

<style>
  .two { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; align-items: stretch; }
  @media (max-width: 1100px) { .two { grid-template-columns: 1fr; } }
</style>
