export const toasts = $state({ list: [] });
let id = 0;
export function toast(text, kind = 'ok') {
  const t = { id: ++id, text, kind };
  toasts.list.push(t);
  setTimeout(() => {
    toasts.list = toasts.list.filter((x) => x.id !== t.id);
  }, 3200);
}
