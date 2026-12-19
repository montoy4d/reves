// Markdown seguro: GFM, código resaltado y HTML limpio con DOMPurify.
// Solo se muestran imágenes guardadas en Reves: nada se carga desde internet.
import { Marked } from 'marked';
import DOMPurify from 'dompurify';
import hljs from 'highlight.js/lib/core';
import bash from 'highlight.js/lib/languages/bash';
import python from 'highlight.js/lib/languages/python';
import javascript from 'highlight.js/lib/languages/javascript';
import json from 'highlight.js/lib/languages/json';
import xml from 'highlight.js/lib/languages/xml';
import sql from 'highlight.js/lib/languages/sql';
import http from 'highlight.js/lib/languages/http';
import powershell from 'highlight.js/lib/languages/powershell';
import php from 'highlight.js/lib/languages/php';
import yaml from 'highlight.js/lib/languages/yaml';
import c from 'highlight.js/lib/languages/c';
import go from 'highlight.js/lib/languages/go';

for (const [n, l] of Object.entries({ bash, python, javascript, json, xml, sql, http, powershell, php, yaml, c, go })) hljs.registerLanguage(n, l);
hljs.registerAliases(['sh', 'shell', 'zsh', 'console'], { languageName: 'bash' });
hljs.registerAliases(['py'], { languageName: 'python' });
hljs.registerAliases(['js', 'ts'], { languageName: 'javascript' });
hljs.registerAliases(['html', 'svg'], { languageName: 'xml' });
hljs.registerAliases(['ps', 'ps1'], { languageName: 'powershell' });

const esc = (s) => s.replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[ch]);

const md = new Marked({ gfm: true, breaks: true });
md.use({
  renderer: {
    checkbox({ checked }) {
      return `<span class="tk${checked ? ' on' : ''}" aria-label="${checked ? 'hecho' : 'pendiente'}"></span>`;
    },
    code({ text, lang }) {
      const l = (lang || '').trim().split(/\s+/)[0].toLowerCase();
      const body = l && hljs.getLanguage(l) ? hljs.highlight(text, { language: l, ignoreIllegals: true }).value : esc(text);
      return `<pre class="code"><span class="lang">${esc(l || 'texto')}</span><code class="hljs">${body}</code></pre>`;
    },
  },
});

DOMPurify.addHook('afterSanitizeAttributes', (node) => {
  if (node.tagName === 'A') {
    node.setAttribute('target', '_blank');
    node.setAttribute('rel', 'noopener noreferrer');
  }
  if (node.tagName === 'IMG') {
    const src = node.getAttribute('src') || '';
    if (!src.startsWith('/api/files/')) {
      const span = document.createElement('span');
      span.className = 'img-blocked';
      span.textContent = `[imagen externa bloqueada: ${node.getAttribute('alt') || src}]`;
      node.replaceWith(span);
    } else node.setAttribute('loading', 'lazy');
  }
});

export function render(src) {
  return DOMPurify.sanitize(md.parse(src || ''), { USE_PROFILES: { html: true }, FORBID_TAGS: ['style', 'form', 'input', 'iframe'] });
}
