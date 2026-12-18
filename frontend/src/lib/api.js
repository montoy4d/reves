// Cliente de la API local de Reves.
let csrf = null;
const listeners = new Set();

export function setCsrf(token) {
  csrf = token || null;
}

export function onLocked(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export class ApiError extends Error {
  constructor(message, status, data) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

export async function api(method, path, body, { raw = false } = {}) {
  const headers = { 'X-Reves': '1' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (csrf) headers['X-Reves-CSRF'] = csrf;
  let res;
  try {
    res = await fetch('/api' + path, {
      method,
      headers,
      credentials: 'same-origin',
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError('No hay conexión con Reves. ¿Sigue abierto en la terminal?', 0);
  }
  if (raw && res.ok) return res;
  const data = (res.headers.get('content-type') || '').includes('json') ? await res.json() : {};
  // Bóveda bloqueada o sesión vencida: la app vuelve a consultar el estado.
  if (res.status === 423 || data.detail === 'Sesión no válida.') listeners.forEach((fn) => fn());
  if (!res.ok) throw new ApiError(data.detail || 'Algo salió mal.', res.status, data);
  return data;
}

export const get = (p) => api('GET', p);
export const post = (p, b = {}) => api('POST', p, b);
export const put = (p, b = {}) => api('PUT', p, b);
