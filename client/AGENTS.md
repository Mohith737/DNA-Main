# DNA Client

React 19 single-page application for the DNA employee portal. Uses TypeScript, Vite, Material UI v6, Tailwind CSS 4, and React Router v6.

## Frontend Architecture

The frontend follows a **Page -> Container -> Component** layered pattern:

- **Pages** (`src/pages/`) are thin route-level wrappers. They render a `DnaPageHeader` and a container. No data fetching or business logic lives here.
- **Containers** (`src/containers/`) are smart components that call React Query hooks and Zustand stores, then pass data and callbacks down as props.
- **Components** (`src/components/`) are pure presentational UI. They receive everything via props and are built exclusively from the design system. Never import `@mui/material` directly in components — use the `Dna*` wrappers.

## Design System (`src/design-system/`)

All MUI components are wrapped in branded `Dna*` components. Application code imports from `src/design-system` (barrel export at `src/design-system/index.ts`), never from `@mui/material` directly. This gives a single place to enforce defaults and maintain visual consistency.

### Tokens (`design-system/tokens/theme.ts`)

The MUI theme is the single source of truth for all visual styling. It defines:

- **Palette**: Mapped from Tailwind equivalents for a seamless transition:
  - `primary` — indigo-600 (`#4f46e5`)
  - `secondary` — slate-900 (`#0f172a`)
  - `success` — emerald-600 (`#059669`)
  - `warning` — amber-600 (`#d97706`)
  - `error` — rose-600 (`#dc2626`)
  - `background.default` — slate-100 (`#f1f5f9`), `background.paper` — white
  - `text.primary` — slate-900, `text.secondary` — slate-500
  - `divider` — slate-200 (`#e2e8f0`)
- **Typography**: Inter font family, with weight/size presets for h4–h6, subtitle1/2, body1/2, and button. `subtitle2` uses uppercase letter-spacing for labels. `button` disables text-transform.
- **Shape**: `borderRadius: 8` globally, `16` for Paper and Dialog.
- **Component overrides**: Default props and style overrides are set at the theme level for MuiButton, MuiPaper, MuiTextField, MuiSelect, MuiChip, MuiTableCell, MuiAppBar, and MuiDialog. This means even raw MUI usage picks up the DNA look automatically.

When adding new colors or typography variants, update `theme.ts` — do not use inline hex codes or ad-hoc font sizes in components.

### Atoms (`design-system/atoms/`)

Smallest branded wrappers around individual MUI components. Each atom sets sensible defaults (size, variant, color) so consumers don't repeat boilerplate.

| Atom | Wraps | Defaults |
|------|-------|----------|
| `DnaButton` | `Button` | `variant="contained"`, `color="secondary"` |
| `DnaTextField` | `TextField` | `size="small"` |
| `DnaSelect` | `Select` + `FormControl` + `InputLabel` | `size="small"` |
| `DnaChip` | `Chip` | `size="small"` |
| `DnaIconButton` | `IconButton` | `size="small"` |
| `DnaCheckbox` | `Checkbox` + `FormControlLabel` | — |
| `DnaAlert` | `Alert` | `variant="outlined"` |
| `DnaSkeleton` | `Skeleton` | `variant="rounded"`, `animation="wave"` |

### Molecules (`design-system/molecules/`)

Composed atoms that form small reusable patterns:

- `DnaFormField` — A `Typography` label above its children (any form control). Used in forms for consistent label styling.
- `DnaStatusBadge` — Maps a status string (`"draft"`, `"submitted"`, etc.) to a colored `DnaChip`. Status-to-color mapping is centralized here.

### Organisms (`design-system/organisms/`)

Larger composed components:

- `DnaTable` / `DnaTableRow` / `DnaTableCell` — Wraps MUI Table with column definitions, consistent header styling.
- `DnaCard` — Wraps `Paper` with consistent padding (`p: 3`).
- `DnaConfirmDialog` — Wraps `Dialog` for confirmation prompts with title, message, confirm/cancel buttons.

### Layout (`design-system/layout/`)

App-level structural components:

- `DnaShell` — The app shell (AppBar with navigation, user info, logout). Replaces the old `Layout.tsx`. Renders `<Outlet />` for route content.
- `DnaPageHeader` — Page title, optional subtitle, and an action area (top-right slot for buttons).
- `DnaSection` — A titled card section with optional action slot. Used to group related content within a page.

## MUI MCP

When working with MUI components, use the MUI MCP server to look up documentation. The project uses **MUI Material v6** (`@mui/material@6.x`). Always check the v6 docs — APIs differ from v5 and v7.

Key MUI patterns used in this codebase:
- `ThemeProvider` + `CssBaseline` in `main.tsx` applies the theme globally.
- `slotProps` pattern for nested element props (e.g. `slotProps.input.inputProps` on TextField).
- `sx` prop for one-off styling, not `styled()` or CSS modules.
- Tailwind CSS is kept for layout utilities (`flex`, `gap`, `grid`) via `index.css`. MUI handles component styling.

## Data Layer (`src/data/`)

- **Queries** (`data/queries/`) — `useQuery` hooks for reading data: `useTimesheetEntries`, `useTimesheetWeeks`, `useProjects`, `useClients`.
- **Mutations** (`data/mutations/`) — `useMutation` hooks for writes: `useCreateEntry`, `useUpdateEntry`, `useDeleteEntry`, `useSubmitWeek`, `useCreateClient`, `useUpdateClient`, `useCreateProject`, `useUpdateProject`. Each mutation invalidates relevant query keys on success.

All hooks use the `api()` wrapper from `src/lib/api.ts` which handles CSRF tokens and JSON content type automatically.

## State Management

- **Server state**: React Query (`@tanstack/react-query`). The `QueryClient` is configured in `main.tsx` with `refetchOnWindowFocus: false` and `retry: false`.
- **Client UI state**: Zustand store in `src/store/useAppStore.ts`. Currently tracks inline edit state (which entry is being edited, draft values). Keep UI-only ephemeral state here; server-derived state belongs in React Query.

## API Client (`src/lib/api.ts`)

A thin `fetch` wrapper that:
- Reads the CSRF token from `sessionStorage` (key: `ts_csrf`) and attaches it as `X-CSRF-Token` on POST/PUT/PATCH/DELETE.
- Sets `Content-Type: application/json` on requests with a body.
- Throws on non-OK responses with the response text as the error message.

## Testing

- **Unit tests** (Vitest): Files live in `__tests__/` directories next to source. Run with `npm test`. Test setup in `src/test-setup.ts` imports `@testing-library/jest-dom/vitest`.
- **E2E tests** (Playwright): Files live in `e2e/`. Uses the Page Object Model pattern (`e2e/pages/`). Run with `npm run test:e2e` (headless) or `npm run test:e2e:headed` (visible browser). Each run creates a unique user via dev login for idempotent re-runs. Config in `playwright.config.ts`.

## Playwright MCP

A Playwright MCP server is available for browser-based testing and debugging directly from the IDE. Use it to:

- **Navigate** to the running app (`http://localhost:5173`) and take snapshots of the page structure.
- **Interact** with elements (click, fill, hover, select) using element refs from snapshots — useful for verifying UI changes before writing test code.
- **Inspect** the live DOM to find the correct `data-testid` attributes, MUI class names, or element hierarchy.
- **Debug failing tests** by reproducing the steps manually: navigate to the page, take a snapshot, and interact with elements one at a time to pinpoint where the test diverges from expectations.

### Playwright test conventions

- **Page Object Model**: Every page under test gets a class in `e2e/pages/` (e.g. `LoginPageObject`, `TimesheetPageObject`). Tests instantiate these objects and call high-level methods like `loginPage.devLogin()` or `timesheetPage.addEntry()`. Never put raw selectors in spec files.
- **MUI selector pattern**: MUI components like `TextField` render a wrapper `<div>` with the `data-testid`, not the inner `<input>`. Always chain `.locator('input')` after `getByTestId()` when you need to `fill()` an MUI input field.
- **Idempotent runs**: Use a unique identifier (e.g. `Date.now()`) in test user emails so each run starts with clean state. The dev login endpoint auto-creates users.
- **Sequential execution**: Tests in `timesheet.spec.ts` run sequentially (`fullyParallel: false`) because they build on shared state within a single describe block (login -> create -> edit -> submit).

## Adding a New Feature

1. Define the API types in `src/lib/api.ts`.
2. Create query/mutation hooks in `src/data/`.
3. Build presentational components in `src/components/<feature>/` using only `Dna*` imports from the design system.
4. Create a container in `src/containers/` to wire data hooks to components.
5. Create a page in `src/pages/` with `DnaPageHeader` + the container.
6. Add the route in `App.tsx`.
7. Write a unit test for the most important component interaction and add a Playwright test for the happy path.
