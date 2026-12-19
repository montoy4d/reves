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
export const assetType = (id) => cat.asset_type.find((t) => t.id === id) || { id, name: id, color: '#9a9aa3', icon: 'cube' };
export const GROUPS = { legal: 'Legales', anexo: 'Anexos', otro: 'Otros' };
export const PALETTE = ['#7c93f5', '#6fb4e8', '#56b6d6', '#4cc38a', '#3fa98a', '#a98af0', '#d98bd0', '#e2a957', '#e88a5a', '#e5555f', '#b8a36a', '#9a9aa3'];
// Íconos que puedes elegir para lo que agregas (los mismos que acepta el servidor).
export const ICON_CHOICES = ['web', 'api', 'domain', 'host', 'range', 'mobile', 'cube', 'server', 'cloud', 'wifi', 'database', 'container',
  'key', 'lock', 'code', 'terminal', 'chip', 'mail', 'user', 'tree', 'perimeter', 'shield', 'layers', 'bolt', 'beaker', 'doc', 'clip',
  'eye', 'magnifier', 'network', 'picture', 'puzzle', 'chain', 'pwn', 'reverse'];
export const PLATFORM_GROUPS = { bugbounty: 'Bug bounty', practica: 'Práctica' };
