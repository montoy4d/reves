<script>
  import PageHead from '../lib/PageHead.svelte';
  import Icon from '../lib/Icon.svelte';
  import CatalogList from './catalogs/CatalogList.svelte';
  import DocTypes from './catalogs/DocTypes.svelte';
  import { cat, loadCatalog, PLATFORM_GROUPS } from '../lib/catalog.svelte.js';

  let { tab = 'servicios' } = $props();
  $effect(() => { loadCatalog(); });

  const TABS = [
    { id: 'servicios', label: 'Servicios', icon: 'briefcase', kind: 'service' },
    { id: 'documentos', label: 'Documentos', icon: 'file', kind: 'doc_type' },
    { id: 'activos', label: 'Activos', icon: 'target', kind: 'asset_type' },
    { id: 'entornos', label: 'Entornos', icon: 'server', kind: 'env' },
    { id: 'plataformas', label: 'Plataformas', icon: 'globe', kind: 'platform' },
  ];
  const HELP = {
    servicios: {
      title: 'Lo que ofreces', icon: 'briefcase',
      text: 'Registra tus servicios con los nombres que usas con tus clientes. Aparecen como opciones al crear un proyecto de cliente.',
      points: ['Al renombrar un servicio, se actualiza en todos los proyectos que lo usan.', 'Puedes escribir un servicio nuevo al crear un proyecto, sin registrarlo antes.', 'Ordénalos para que los más usados salgan primero.'],
    },
    documentos: {
      title: 'Tus reglas de documentos', icon: 'file',
      text: 'Define qué documentos maneja tu proceso y cuáles son condición para empezar a atacar.',
      points: ['Obligatorio: debe estar firmado para pasar un proyecto a Ejecución.', 'Vence: pide su fecha de vencimiento, muestra la vigencia y avisa en Próximas fechas.', 'El grupo ordena los filtros de la pestaña Documentos de cada proyecto.'],
    },
    activos: {
      title: 'Cómo clasificas el alcance', icon: 'target',
      text: 'Cada activo del alcance lleva un tipo. Su color te ayuda a reconocerlo en tablas y resúmenes.',
      points: ['Crea tipos para lo que pruebas: Wi-Fi, contenedores, buckets, apps de escritorio…', 'Un tipo en uso no se puede borrar: primero cambia el tipo de esos activos.', 'Toca el color de un tipo para cambiarlo.'],
    },
    entornos: {
      title: 'Dónde viven los activos', icon: 'server',
      text: 'Los entornos se sugieren al agregar un activo al alcance, pero siempre puedes escribir uno distinto.',
      points: ['Al renombrar un entorno, se actualiza en todos los activos que lo usan.', 'Úsalos para distinguir producción de pruebas en el informe.'],
    },
    plataformas: {
      title: 'Dónde cazas y practicas', icon: 'globe',
      text: 'Las plataformas se sugieren al crear proyectos de bug bounty y de práctica. Cada una pertenece a un grupo.',
      points: ['Bug bounty: HackerOne, Bugcrowd, Intigriti o el programa propio de una empresa.', 'Práctica: Hack The Box, TryHackMe, PortSwigger, eventos CTF…', 'Al renombrar una plataforma, se actualiza en todos sus proyectos.'],
    },
  };
  let t = $derived(TABS.find((x) => x.id === tab) || TABS[0]);
  let h = $derived(HELP[t.id]);
</script>

<PageHead cmd="reves --catalogos" title="Catálogos" />
<p class="lead">Las opciones que usa Reves en tus proyectos, a tu manera. Nada viene impuesto: todo se puede renombrar, ordenar o eliminar.</p>

<nav class="tabs">
  {#each TABS as x}
    <a class="tb" class:on={t.id === x.id} href="#/catalogos/{x.id}">
      <Icon name={x.icon} size={15} stroke={t.id === x.id ? '#e0343f' : 'currentColor'} />{x.label}<span class="n mono">{cat[x.kind].length}</span>
    </a>
  {/each}
</nav>

<div class="layout">
  <div class="main">
    {#if t.id === 'documentos'}<DocTypes />
    {:else if t.id === 'activos'}<CatalogList kind="asset_type" title="Tipos de activo" placeholder="Wi-Fi, Contenedor, Bucket S3…" emptyText="Sin tipos de activo." colors noun="activo" />
    {:else if t.id === 'entornos'}<CatalogList kind="env" title="Entornos" placeholder="Producción, Staging, Laboratorio…" emptyText="Sin entornos." noun="activo" />
    {:else if t.id === 'plataformas'}<CatalogList kind="platform" title="Plataformas" placeholder="Synack, Immunefi, OffSec Proving Grounds…" emptyText="Sin plataformas." noun="proyecto" groups={PLATFORM_GROUPS} />
    {:else}<CatalogList kind="service" title="Servicios" placeholder="Pentesting Web, Red Team, Auditoría de nube…" emptyText="Todavía no registras servicios. Agrega el primero abajo." noun="proyecto" />{/if}
  </div>
  <aside class="card help">
    <span class="hi"><Icon name={h.icon} size={18} stroke="#e0343f" /></span>
    <h2>{h.title}</h2>
    <p>{h.text}</p>
    <ul>{#each h.points as pt}<li><Icon name="check" size={14} stroke="#3fb950" /><span>{pt}</span></li>{/each}</ul>
  </aside>
</div>

<style>
  .lead { margin: -14px 0 0; color: var(--tx-3); font-size: 14px; max-width: 720px; }
  .tabs { display: flex; gap: 4px; padding: 5px; border-radius: 12px; background: rgba(20, 20, 24, .7); border: 1px solid var(--line); align-self: flex-start; max-width: 100%; overflow-x: auto; }
  .tb { display: inline-flex; align-items: center; gap: 8px; padding: 8px 14px; border-radius: 8px; font-size: 13.5px; color: var(--tx-3); white-space: nowrap; transition: background .15s, color .15s; }
  .tb:hover { color: #fff; background: #18181d; }
  .tb.on { color: #fff; font-weight: 600; background: #24242b; box-shadow: inset 0 0 0 1px #34343c; }
  .n { font-size: 11px; color: var(--tx-4); font-weight: 400; }
  .layout { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 20px; align-items: stretch; }
  .main { min-width: 0; display: flex; flex-direction: column; }
  .help { padding: 24px; display: flex; flex-direction: column; gap: 10px; position: relative; overflow: hidden; }
  .help::before { content: ''; position: absolute; right: -80px; top: -100px; width: 280px; height: 220px; pointer-events: none; background: radial-gradient(closest-side, rgba(224, 52, 63, .1), transparent); }
  .hi { width: 42px; height: 42px; display: grid; place-items: center; border-radius: 11px; background: #1a1215; border: 1px solid #3a2a2d; margin-bottom: 4px; }
  .help h2 { margin: 0; font-size: 17px; }
  .help p { margin: 0; color: var(--tx-3); font-size: 13.5px; }
  .help ul { list-style: none; margin: 8px 0 0; padding: 14px 0 0; border-top: 1px solid var(--line); display: flex; flex-direction: column; gap: 12px; }
  .help li { display: flex; gap: 10px; font-size: 13px; color: #c9c9cf; }
  .help li :global(svg) { flex: none; margin-top: 2px; }
  @media (max-width: 1100px) { .layout { grid-template-columns: 1fr; } }
</style>
