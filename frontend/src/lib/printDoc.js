// PDF de un documento Markdown ya renderizado: se arma en un marco aparte con su propio diseño
// claro (A4, márgenes, encabezado y pie) y se imprime con "Guardar como PDF".
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

const CSS = `
@page { size: A4; margin: 20mm 18mm 18mm 18mm;
  @bottom-left { content: __FOOT__; font: 7.5pt 'JetBrains Mono', monospace; color: #9a9aa3; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 7.5pt 'JetBrains Mono', monospace; color: #9a9aa3; } }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font: 10.4pt/1.62 Inter, system-ui, sans-serif; color: #1d1d22; -webkit-print-color-adjust: exact; print-color-adjust: exact; orphans: 3; widows: 3; }
.hd { margin: 0 0 18pt; }
.brand { display: flex; justify-content: space-between; align-items: baseline; font: 600 8pt 'JetBrains Mono', monospace; letter-spacing: .6pt; color: #8a8a93; text-transform: uppercase; }
.brand .logo { font: 800 11pt Inter, sans-serif; letter-spacing: -.2pt; text-transform: none; color: #16161a; }
.brand .logo b { color: #b3262f; font-weight: 800; }
h1.t { margin: 16pt 0 6pt; font-size: 23pt; line-height: 1.15; font-weight: 800; letter-spacing: -.5pt; color: #111114; }
.meta { font: 8.5pt 'JetBrains Mono', monospace; color: #6c6c75; }
.meta span + span::before { content: '·'; margin: 0 7pt; color: #c2c2c8; }
.rule { display: flex; margin-top: 12pt; height: 2pt; }
.rule i { width: 42pt; background: #b3262f; }
.rule s { flex: 1; background: #e6e6ea; height: 1pt; margin-top: .5pt; }
.md > :first-child { margin-top: 0; }
.md h1 { font-size: 17pt; margin: 22pt 0 8pt; font-weight: 800; letter-spacing: -.3pt; break-after: avoid; }
.md h2 { font-size: 13.5pt; margin: 20pt 0 7pt; padding-bottom: 4pt; border-bottom: 1px solid #e6e6ea; font-weight: 700; color: #111114; break-after: avoid; }
.md h3 { font-size: 11.2pt; margin: 15pt 0 5pt; font-weight: 700; break-after: avoid; }
.md h4 { font-size: 10.4pt; margin: 12pt 0 4pt; break-after: avoid; }
.md p { margin: 0 0 8pt; }
.md strong { color: #111114; }
.md a { color: #9e2f38; text-decoration: none; border-bottom: 1px solid #e8c5c8; }
.md ul, .md ol { margin: 0 0 9pt; padding-left: 16pt; }
.md li { margin: 2pt 0; }
.md li::marker { color: #9a9aa3; }
.md li:has(> .tk), .md li:has(> p > .tk) { list-style: none; margin-left: -14pt; }
.md .tk { display: inline-block; width: 8.5pt; height: 8.5pt; margin: 0 6pt -1pt 0; border: 1.1pt solid #9a9aa3; border-radius: 2pt; }
.md .tk.on { border-color: #9e2f38; background: #9e2f38 url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='3.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12l5 5L20 7'/%3E%3C/svg%3E") center/7pt no-repeat; }
.md :not(pre) > code { font: 8.8pt 'JetBrains Mono', monospace; background: #f3f3f6; border: 1px solid #e7e7ec; border-radius: 3pt; padding: .5pt 3.5pt; color: #9e2f38; }
.md pre.code { position: relative; margin: 6pt 0 11pt; padding: 11pt 12pt 10pt; background: #f7f7f9; border: 1px solid #e4e4ea; border-radius: 5pt; white-space: pre-wrap; word-break: break-word; break-inside: avoid; }
.md pre.code .lang { position: absolute; top: 4pt; right: 7pt; font: 600 6.5pt 'JetBrains Mono', monospace; letter-spacing: .8pt; text-transform: uppercase; color: #a5a5ad; }
.md pre.code code { font: 8.6pt/1.6 'JetBrains Mono', monospace; color: #26262c; }
.md blockquote { margin: 0 0 10pt; padding: 7pt 12pt; border-left: 2.5pt solid #d2d2d8; background: #f8f8fa; color: #45454d; border-radius: 0 4pt 4pt 0; }
.md blockquote p:last-child { margin: 0; }
.md hr { border: 0; border-top: 1px dashed #d6d6dc; margin: 16pt 0; }
.md table { width: 100%; border-collapse: collapse; margin: 4pt 0 12pt; font-size: 9.2pt; break-inside: auto; }
.md th { background: #f3f3f6; text-align: left; font-weight: 700; color: #16161a; }
.md th, .md td { border: 1px solid #e3e3e8; padding: 5pt 8pt; vertical-align: top; }
.md tr { break-inside: avoid; }
.md img { display: block; max-width: 100%; max-height: 225mm; margin: 8pt auto 12pt; border: 1px solid #e3e3e8; border-radius: 4pt; break-inside: avoid; }
.md .img-blocked { font: 8pt 'JetBrains Mono', monospace; color: #9a9aa3; }
.hljs-keyword, .hljs-selector-tag, .hljs-built_in, .hljs-type, .hljs-tag, .hljs-name { color: #a8323a; }
.hljs-string, .hljs-attr-value, .hljs-template-tag { color: #2e7a4e; }
.hljs-number, .hljs-literal { color: #9a5b00; }
.hljs-comment, .hljs-quote { color: #8a8a93; font-style: italic; }
.hljs-title, .hljs-section { color: #2b5ba8; }
.hljs-attr, .hljs-attribute, .hljs-variable, .hljs-params { color: #7a5200; }
.hljs-meta, .hljs-symbol, .hljs-bullet { color: #6a4fb8; }
`;

// Estilos de Markdown para papel (se reutilizan en el informe).
export const MD_CSS = `
.md > :first-child { margin-top: 0; }
.md h1 { font-size: 17pt; margin: 22pt 0 8pt; font-weight: 800; letter-spacing: -.3pt; break-after: avoid; }
.md h2 { font-size: 13.5pt; margin: 20pt 0 7pt; padding-bottom: 4pt; border-bottom: 1px solid #e6e6ea; font-weight: 700; color: #111114; break-after: avoid; }
.md h3 { font-size: 11.2pt; margin: 15pt 0 5pt; font-weight: 700; break-after: avoid; }
.md h4 { font-size: 10.4pt; margin: 12pt 0 4pt; break-after: avoid; }
.md p { margin: 0 0 8pt; }
.md strong { color: #111114; }
.md a { color: #9e2f38; text-decoration: none; border-bottom: 1px solid #e8c5c8; }
.md ul, .md ol { margin: 0 0 9pt; padding-left: 16pt; }
.md li { margin: 2pt 0; }
.md li::marker { color: #9a9aa3; }
.md li:has(> .tk), .md li:has(> p > .tk) { list-style: none; margin-left: -14pt; }
.md .tk { display: inline-block; width: 8.5pt; height: 8.5pt; margin: 0 6pt -1pt 0; border: 1.1pt solid #9a9aa3; border-radius: 2pt; }
.md .tk.on { border-color: #9e2f38; background: #9e2f38 url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='3.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12l5 5L20 7'/%3E%3C/svg%3E") center/7pt no-repeat; }
.md :not(pre) > code { font: 8.8pt 'JetBrains Mono', monospace; background: #f3f3f6; border: 1px solid #e7e7ec; border-radius: 3pt; padding: .5pt 3.5pt; color: #9e2f38; }
.md pre.code { position: relative; margin: 6pt 0 11pt; padding: 11pt 12pt 10pt; background: #f7f7f9; border: 1px solid #e4e4ea; border-radius: 5pt; white-space: pre-wrap; word-break: break-word; break-inside: avoid; }
.md pre.code .lang { position: absolute; top: 4pt; right: 7pt; font: 600 6.5pt 'JetBrains Mono', monospace; letter-spacing: .8pt; text-transform: uppercase; color: #a5a5ad; }
.md pre.code code { font: 8.6pt/1.6 'JetBrains Mono', monospace; color: #26262c; }
.md blockquote { margin: 0 0 10pt; padding: 7pt 12pt; border-left: 2.5pt solid #d2d2d8; background: #f8f8fa; color: #45454d; border-radius: 0 4pt 4pt 0; }
.md blockquote p:last-child { margin: 0; }
.md hr { border: 0; border-top: 1px dashed #d6d6dc; margin: 16pt 0; }
.md table { width: 100%; border-collapse: collapse; margin: 4pt 0 12pt; font-size: 9.2pt; break-inside: auto; }
.md th { background: #f3f3f6; text-align: left; font-weight: 700; color: #16161a; }
.md th, .md td { border: 1px solid #e3e3e8; padding: 5pt 8pt; vertical-align: top; }
.md tr { break-inside: avoid; }
.md img { display: block; max-width: 100%; max-height: 225mm; margin: 8pt auto 12pt; border: 1px solid #e3e3e8; border-radius: 4pt; break-inside: avoid; }
.md .img-blocked { font: 8pt 'JetBrains Mono', monospace; color: #9a9aa3; }
.hljs-keyword, .hljs-selector-tag, .hljs-built_in, .hljs-type, .hljs-tag, .hljs-name { color: #a8323a; }
.hljs-string, .hljs-attr-value, .hljs-template-tag { color: #2e7a4e; }
.hljs-number, .hljs-literal { color: #9a5b00; }
.hljs-comment, .hljs-quote { color: #8a8a93; font-style: italic; }
.hljs-title, .hljs-section { color: #2b5ba8; }
.hljs-attr, .hljs-attribute, .hljs-variable, .hljs-params { color: #7a5200; }
.hljs-meta, .hljs-symbol, .hljs-bullet { color: #6a4fb8; }
`;

// Las fuentes ya cargadas en la app (Inter y JetBrains Mono, locales) se reutilizan en el marco.
export function fontFaces() {
  const out = [];
  for (const sheet of document.styleSheets) {
    let rules;
    try { rules = sheet.cssRules; } catch { continue; }
    for (const r of rules) if (r instanceof CSSFontFaceRule) out.push(r.cssText);
  }
  return out.join('\n');
}

// Imprime un documento HTML completo en un marco aparte y luego lo retira.
export function printHtml(full, title) {
  const old = document.getElementById('print-frame');
  if (old) old.remove();
  const frame = document.createElement('iframe');
  frame.id = 'print-frame';
  frame.setAttribute('aria-hidden', 'true');
  frame.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0;visibility:hidden';
  document.body.appendChild(frame);
  const doc = frame.contentDocument;
  doc.open();
  doc.write(full);
  doc.close();
  const imgs = [...doc.querySelectorAll('img')];
  imgs.forEach((i) => { i.removeAttribute('loading'); if (i.getAttribute('src')?.startsWith('/')) i.src = location.origin + i.getAttribute('src'); });
  const loaded = Promise.all([doc.fonts?.ready, ...imgs.map((i) => (i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; })))]);
  Promise.race([loaded, new Promise((r) => setTimeout(r, 6000))]).then(() => {
    const prev = document.title;
    document.title = title;
    frame.contentWindow.focus();
    frame.contentWindow.print();
    document.title = prev;
    setTimeout(() => frame.remove(), 1000);
  });
}

export function printDoc(title, html, { kind = 'Nota', meta = [] } = {}) {
  const old = document.getElementById('print-frame');
  if (old) old.remove();
  const frame = document.createElement('iframe');
  frame.id = 'print-frame';
  frame.setAttribute('aria-hidden', 'true');
  frame.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0;visibility:hidden';
  document.body.appendChild(frame);

  const date = new Date().toLocaleDateString('es', { day: 'numeric', month: 'long', year: 'numeric' });
  const foot = `"revǝs · ${String(title).replace(/["\\]/g, '')}"`;
  const metaHtml = [...meta.filter(Boolean), date].map((m) => `<span>${esc(m)}</span>`).join('');
  const doc = frame.contentDocument;
  doc.open();
  doc.write(`<!doctype html><html lang="es"><head><meta charset="utf-8"><title>${esc(title)}</title>
<style>${fontFaces()}\n${CSS.replace('__FOOT__', foot)}</style></head><body>
<header class="hd"><div class="brand"><span class="logo">re<b>v</b>ǝs</span><span>${esc(kind)}</span></div>
<h1 class="t">${esc(title)}</h1><div class="meta">${metaHtml}</div><div class="rule"><i></i><s></s></div></header>
<main class="md">${html}</main></body></html>`);
  doc.close();

  // Las imágenes se cargan ya (en la vista previa son "lazy") y se espera a fuentes e imágenes.
  const imgs = [...doc.querySelectorAll('img')];
  imgs.forEach((i) => { i.removeAttribute('loading'); if (i.getAttribute('src')?.startsWith('/')) i.src = location.origin + i.getAttribute('src'); });
  const loaded = Promise.all([doc.fonts?.ready, ...imgs.map((i) => (i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; })))]);
  Promise.race([loaded, new Promise((r) => setTimeout(r, 5000))]).then(() => {
    const prev = document.title;
    document.title = title;
    frame.contentWindow.focus();
    frame.contentWindow.print();
    document.title = prev;
    setTimeout(() => frame.remove(), 1000);
  });
}
