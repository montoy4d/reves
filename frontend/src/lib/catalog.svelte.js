// Catálogos del usuario (servicios, tipos de documento, tipos de activo, entornos).
import { get } from './api.js';

export const cat = $state({ service: [], doc_type: [], asset_type: [], env: [], platform: [], loaded: false });

export async function loadCatalog() {
  try {
    const d = await get('/catalog');
    Object.assign(cat, d, { loaded: true });
  } catch {}
}

export const docType = (id) => cat.doc_type.find((t) => t.id === id) || { id, name: id, grp: 'otro' };
export const assetType = (id) => cat.asset_type.find((t) => t.id === id) || { id, name: id, color: '#a5a5ad' };
export const GROUPS = { legal: 'Legales', anexo: 'Anexos', otro: 'Otros' };
export const PALETTE = ['#6b8afd', '#4fb3d9', '#3fbf86', '#3fa37a', '#b07cf0', '#e07ad0', '#e8a33d', '#ff8a3d', '#e0343f', '#a5a5ad'];
export const PLATFORM_GROUPS = { bugbounty: 'Bug bounty', practica: 'Práctica' };
