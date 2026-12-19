// Imprime un documento Markdown ya renderizado (Chrome: "Guardar como PDF").
export function printDoc(title, html) {
  let root = document.getElementById('print-root');
  if (!root) {
    root = document.createElement('div');
    root.id = 'print-root';
    document.body.appendChild(root);
  }
  root.innerHTML = '';
  const head = document.createElement('div');
  head.className = 'ph';
  const h = document.createElement('h1');
  h.textContent = title;
  const s = document.createElement('span');
  s.textContent = 'revǝs · ' + new Date().toLocaleDateString('es');
  head.append(h, s);
  const body = document.createElement('div');
  body.className = 'md';
  body.innerHTML = html; // ya sanitizado con DOMPurify
  root.append(head, body);
  const imgs = [...body.querySelectorAll('img')];
  Promise.all(imgs.map((i) => (i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; })))).then(() => {
    const old = document.title;
    document.title = title;
    window.print();
    document.title = old;
  });
}
