# Frontend — Evolutronia

React + Vite + TypeScript. Dueña: Chiara.

```bash
npm install
npm run dev      # http://localhost:5173 — /api se reenvía al backend en :8000
npm run check    # lint + formato + tipos + pruebas (lo mismo que corre CI)
```

- El contrato con el backend está en `../docs/contrato-api.yaml`.
- La plata llega en centavos enteros: para mostrarla usa `src/lib/dinero.ts`.
- `src/App.tsx` es el de la plantilla de Vite: reemplázalo por las pantallas del MVP.
