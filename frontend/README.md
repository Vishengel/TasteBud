# TasteBud frontend

React (Vite) + TypeScript + Tailwind v4. The look follows `../DESIGN.md`; its tokens live in `src/styles.css` as the Tailwind theme (Tailwind's default colours are switched off).

```bash
npm ci
npm run dev        # http://localhost:5173, proxies the *-api apps and /auth to FastAPI on :8000
npm run typecheck
npm run build      # writes dist/, which FastAPI serves on :8000; the Docker image builds it itself
```

- Routes keep the old NiceGUI paths (`/event-scanner`, `/playlist-manager`, `/blend`, `/login`, ...), so bookmarks keep working.
- `src/api/client.ts` throws `ApiError` with the server's `detail` or `reason`.
- Components: Base UI (`@base-ui/react`) for select, switch, checkbox, slider and tooltip; Sonner for toasts. Fonts are self-hosted through `@fontsource-variable`.
