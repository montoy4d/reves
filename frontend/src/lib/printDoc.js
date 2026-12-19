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
  // Las imágenes de la vista previa son "lazy": aquí se cargan ya, o nunca se imprimirían.
  const imgs = [...body.querySelectorAll('img')];
  imgs.forEach((i) => i.removeAttribute('loading'));
  const loaded = Promise.all(imgs.map((i) => (i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; }))));
  Promise.race([loaded, new Promise((r) => setTimeout(r, 4000))]).then(() => {
    const old = document.title;
    document.title = title;
    window.print();
    document.title = old;
  });
}
