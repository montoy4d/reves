# Interfaz de Reves

Interfaz en Svelte 5 con Vite. Se compila a `src/reves/static/`, que el servidor local de Reves sirve tal cual, así que quien instala Reves no necesita Node.

```bash
npm install
npm run dev     # interfaz con recarga en vivo; inicia antes `reves --no-browser`
npm run build   # compila a src/reves/static/
```

Las fuentes (Inter y JetBrains Mono) se incluyen en el paquete: la interfaz no hace ninguna conexión externa.
