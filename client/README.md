# DNA Client

React 19 single-page application for the DNA employee portal. Built with Vite, TypeScript, Material UI v6, Tailwind CSS 4, and React Router v6.

## Getting started

```bash
npm install
npm run dev       # starts Vite dev server on http://localhost:5173
```

Vite proxies `/api`, `/auth`, and `/health` requests to the FastAPI backend at `http://127.0.0.1:8000`. Make sure the backend is running first (see the root README).

## Available scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start Vite dev server with HMR |
| `npm run build` | Type-check and build for production |
| `npm run preview` | Preview the production build locally |
| `npm run lint` | Run ESLint |
| `npm test` | Run Vitest unit tests (single run) |
| `npm run test:watch` | Run Vitest in watch mode |
| `npm run test:e2e` | Run Playwright end-to-end tests |
| `npm run test:e2e:headed` | Run Playwright E2E tests with browser visible |

## Project structure

```
client/
  e2e/                          # Playwright E2E tests
    pages/                      #   Page Object Model classes
      LoginPageObject.ts
      ...
    timesheet.spec.ts
  src/
    components/                 # Presentational (pure UI) components
      timesheet/
      clients/
      ...
      ErrorBoundary.tsx
    containers/                 # Smart components that wire data to UI
      TimesheetContainer.tsx
      ...
    data/                       # React Query hooks (server-state layer)
      queries/
      mutations/
    design-system/              # Branded MUI wrapper components
      tokens/                   #   MUI theme (palette, typography, shape)
      atoms/                    #   DnaButton, DnaTextField, DnaSelect, DnaChip, ...
      molecules/                #   DnaFormField, DnaStatusBadge
      organisms/                #   DnaTable, DnaCard, DnaConfirmDialog
      layout/                   #   DnaShell, DnaPageHeader, DnaSection
    lib/                        # api.ts, auth.ts, date.ts
    pages/                      # Route-level page components (thin wrappers)
    store/                      #   useAppStore (Zustand)
    main.tsx
    App.tsx
```

## Architecture

The frontend follows a **Page -> Container -> Component** pattern:

- **Pages** are thin route-level wrappers that render a header and a container.
- **Containers** are smart components that call React Query hooks and Zustand stores, then pass data down as props.
- **Components** are pure presentational UI built from the design system. They receive data and callbacks via props only.

### Design system

All MUI components are wrapped in branded `Dna*` components (e.g. `DnaButton`, `DnaTextField`, `DnaTable`). Application code imports from `src/design-system` instead of `@mui/material` directly. This gives a single place to enforce defaults and keep the UI consistent.

### Data layer

- **Server state**: `@tanstack/react-query` via hooks in `src/data/queries/` and `src/data/mutations/`.
- **Client UI state**: Zustand store in `src/store/useAppStore.ts` (e.g. inline edit tracking).
- **API calls**: `src/lib/api.ts` -- a thin `fetch` wrapper that handles CSRF tokens and JSON content type automatically.

## Testing

### Unit tests (Vitest)

Unit tests live alongside source code in `__tests__/` directories. They run with jsdom via Vitest.

```bash
npm test              # single run
npm run test:watch    # watch mode
```

### E2E tests (Playwright)

End-to-end tests live in `e2e/` and use the Page Object Model pattern. They require both the backend and frontend to be running.

```bash
# Prerequisites: backend on :8000, frontend on :5173
npm run test:e2e           # headless (default)
npm run test:e2e:headed    # with browser window visible
```