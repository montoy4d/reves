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

// Subida de archivos: el cuerpo es el archivo tal cual; el servidor lo cifra mientras llega.
export function upload(path, file, params = {}, onprogress = () => {}) {
  return new Promise((resolve, reject) => {
    const qs = new URLSearchParams({ name: file.name, ...params }).toString();
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `/api${path}?${qs}`);
    xhr.setRequestHeader('X-Reves', '1');
    if (csrf) xhr.setRequestHeader('X-Reves-CSRF', csrf);
    xhr.setRequestHeader('Content-Type', 'application/octet-stream');
    xhr.upload.onprogress = (e) => e.lengthComputable && onprogress(e.loaded / e.total);
    xhr.onload = () => {
      let data = {};
      try { data = JSON.parse(xhr.responseText); } catch {}
      if (xhr.status >= 200 && xhr.status < 300) resolve(data);
      else reject(new ApiError(data.detail || 'No se pudo subir el archivo.', xhr.status, data));
    };
    xhr.onerror = () => reject(new ApiError('Se perdió la conexión con Reves.', 0));
    xhr.send(file);
  });
}

export async function download(path, fallbackName = 'archivo') {
  const res = await api('GET', path, undefined, { raw: true });
  const cd = res.headers.get('content-disposition') || '';
  const m = /filename\*=UTF-8''([^;]+)/.exec(cd);
  const q = /filename="([^"]+)"/.exec(cd);
  const name = m ? decodeURIComponent(m[1]) : q ? q[1] : fallbackName;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(await res.blob());
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
