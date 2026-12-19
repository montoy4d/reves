// Catálogos del usuario (servicios, tipos de documento, tipos de activo, entornos).
import { get } from './api.js';

export const cat = $state({ service: [], doc_type: [], asset_type: [], env: [], platform: [], ctf_category: [], loaded: false });

export async function loadCatalog() {
  try {
    const d = await get('/catalog');
    Object.assign(cat, d, { loaded: true });
  } catch {}
}

export const docType = (id) => cat.doc_type.find((t) => t.id === id) || { id, name: id, grp: 'otro' };
export const assetType = (id) => cat.asset_type.find((t) => t.id === id) || { id, name: id, color: '#8d8d96', icon: 'cube' };
export const GROUPS = { legal: 'Legales', anexo: 'Anexos', otro: 'Otros' };
export const PALETTE = ['#8794c4', '#7d9fbb', '#6ea3a8', '#77a88d', '#93a47c', '#9b8fbf', '#ad8aa6', '#bea27a', '#c2946a', '#c0767c', '#bd8070', '#8d8d96'];
// Los íconos que puedes elegir, en dos páginas (los mismos que acepta el servidor).
export { PAGE1 as ICONS_P1, PAGE2 as ICONS_P2 } from './Glyph.svelte';
export const PLATFORM_GROUPS = { bugbounty: 'Bug bounty', practica: 'Práctica' };
