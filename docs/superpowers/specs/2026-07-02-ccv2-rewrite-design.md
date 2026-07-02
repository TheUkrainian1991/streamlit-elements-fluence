# streamlit-elements-fluence 3.0 — CCv2 rewrite design

Date: 2026-07-02
Status: Approved by Peter (in-session)

## Goal

Rebuild the fork so that:

1. MUI and Nivo are on their latest majors, with all current Nivo chart types available
   (including ones missing today: BoxPlot, Tree, Icicle, PolarBar, …).
2. Streamlit integration uses **Custom Components v2** (`st.components.v2.component`) —
   no iframe, no `streamlit-component-lib`, no `register_widget` monkey-patch — with
   Python callbacks (button clicks, DataGrid selection) working natively.
3. The result is a reproducible, `pip install`-able package (sdist/wheel with prebuilt
   frontend assets) that survives future Streamlit upgrades.

## Why CCv2 solves the historical failures

The two failure modes seen after past rebuilds — dead callbacks and the "funny cursor" —
both stemmed from the v1 iframe architecture: hydration/chunk resolution inside the
iframe, emotion injecting CSS into the wrong document, `setFrameHeight` misreporting,
and `streamlit-component-lib` postMessage schema drift. CCv2 renders the component in
the host page (no iframe) and provides a first-class event channel
(`setTriggerValue` + `on_<key>_change`), so these failure classes are removed
structurally rather than patched.

## Decisions (confirmed with user)

- **MUI Grid**: `mui.Grid` is the modern Grid (`size={...}` prop). MUI v9 (current
  latest) has removed the legacy Grid entirely — there is no `GridLegacy` escape hatch.
  The 7 old-style call sites in `reporting_dashboard` get updated to the new API.
- **DataGrid**: community `@mui/x-data-grid` v9 only. `x-data-grid-pro`,
  `x-license-pro`, and the `session_state["mui_license"]` plumbing are removed.
- **Slim bundle**: Monaco (`editor.*`), react-player (`media.*`), TinyMCE, and
  react-swipeable-views (`mui.SwipeableViews`) are removed. `dashboard`, `mui`, `nivo`,
  `html`, `event`, `extras` remain.
- **Style isolation**: `isolate_styles=False`. MUI portals (Menu/Tooltip/Dialog/DataGrid
  column menus) must land in the main document with working emotion styles; shadow-DOM
  isolation recreates the misaligned-hit-area bug class. Emotion class names are hashed
  and MUI emits no global styles (no CssBaseline), so bleed risk into the Streamlit page
  is minimal. Fallback if bleed appears: shadow DOM + portal-container redirection.

## Target stack

| Layer | Now | Target |
|---|---|---|
| Build | Next.js 12 + `next export` | Vite (official `component-template` v2, React + TS) |
| React | 17.0.2 | 19.x (fallback 18.x only if `npm ci` peer-dep resolution forces it) |
| react-grid-layout | 1.3 | 2.x (fallback 1.5.x if the v2 API breaks `Responsive`/`WidthProvider`) |
| MUI | 5.5 | @mui/material 9.x, @mui/icons-material 9.x, @mui/lab 9.x beta |
| MUI X | 5.x + Pro | @mui/x-data-grid 9.x (community) |
| Nivo | 0.79 | latest (≈0.99), **all** published chart packages |
| Streamlit bridge | streamlit-component-lib (v1 iframe) | `st.components.v2.component`, `@streamlit/component-v2-lib` types |
| Streamlit min | (monkey-patch era) | `streamlit>=1.55` |

## Architecture

### Repo layout (post-rewrite)

```
pyproject.toml                     # dist: streamlit-elements-fluence 3.0.0
streamlit_elements_fluence/
  pyproject.toml                   # CCv2 manifest: asset_dir = "frontend/build"
  __init__.py                      # elements(), exports — API unchanged
  core/                            # frame, element, callback, jscallback, exceptions
  modules/                         # dashboard, mui, nivo, html, events, extras, callbacks
  frontend/                        # Vite + React + TS source
    src/
      index.tsx                    # CCv2 default-export renderer
      ElementsApp.tsx              # eval'd-JS tree renderer (ported)
      ElementsTheme.tsx            # MUI theme from --st-* CSS vars
      modules/                     # mui/, charts/Nivo, dashboard/Grid, html, events, extras
    build/                         # built assets — committed and shipped in the wheel (see Packaging)
Example.py
smoke_test_app.py                  # callback/chart/grid verification app
Makefile                           # npm ci → npm run build → python -m build
```

Scaffold is generated from Streamlit's official `component-template` (cookiecutter
`--directory cookiecutter/v2`, framework "React + Typescript") per Streamlit's
template-only policy, then existing code is ported in. The old `frontend/` (Next.js),
`setup.py`/`setup.cfg`, and `dist/` legacy artifacts are replaced.

### Frontend renderer (CCv2 contract)

- `export default function (component)` receives
  `{ data, key, parentElement, setStateValue, setTriggerValue }`.
- A React 19 `createRoot` is created per `parentElement` (WeakMap-keyed) and re-rendered
  on each invocation; cleanup unmounts the root.
- `data.js` carries the serialized element tree (same string the Python side already
  produces). It is evaluated exactly as today:
  `new Function("render", "send", "window", js)(render, send, window)` inside an
  ErrorBoundary.
- `send(payload)` → `setTriggerValue("events", JSON.stringify(payload, getReplacer()))`.
  The `timestamp` uniqueness hack is removed (triggers are per-event by design).
- Errors reach Python the same way: `send({error: message})`.
- Module loaders keep the registry shape (`chartNivo`, `dashboardGrid`, `muiElements`,
  `muiIcons`, `muiLab`, `html`, `eventHotkey`, `eventInterval`, `extrasInnerHTML`);
  `next/dynamic` becomes `React.lazy(() => import(...))` + Suspense so charts stay
  code-split. Icons keep the per-name lazy lookup against `@mui/icons-material`.

### Python bridge

- `core/render.py`: `render_component = st.components.v2.component("streamlit-elements-fluence.elements", html=..., js="<glob>", css="<glob>", isolate_styles=False)` —
  declared once at import, asset-dir-relative globs matching exactly one built file each.
- `core/frame.py`: on frame exit, mount with
  `render_component(data={"js": javascript}, key=key, on_events_change=frame._callback_manager.dispatch)`.
  `default`/`license` args removed.
- `core/callback.py`: **delete** `_patch_register_widget` entirely. `dispatch()` reads
  `payload = st.session_state[self._key].events` (CCv2 state object), ignores empty
  payloads, then `json.loads` + ordered callback dispatch exactly as today.
  `ElementsCallback` serialization (`send({...})`, lazy/window.lazyData) is unchanged.
- `modules/callbacks.py` (`sync`, `lazy`, `partial`) and `JSCallback`: unchanged.
- `modules/editors.py`, `modules/media.py`: removed, plus their `__init__` exports.
  Accessing `editor`/`media` raises a clear ImportError-style message.

### Error handling & diagnostics

Today a bad prop passed from Python into an MUI/Nivo element surfaces as a bare
"Component Error" (the ErrorBoundary falls back to an empty `<div/>` and only a short
message reaches Python). The rewrite makes errors descriptive at both ends:

- **Visible error panel instead of a blank fallback.** The ErrorBoundary fallback
  renders an alert panel inside the component (styled via `--st-*` variables, always
  readable in light/dark) showing: the error message, the React component stack
  (which identifies *which* mui/nivo element failed), and a hint that the error
  originated from props passed via Python.
- **Richer payload to Python.** `send({error})` becomes
  `send({error: {message, stack, componentStack}})`. `ElementsCallbackManager.dispatch`
  raises `ElementsFrontendError` with the full multi-line detail (frame key, message,
  component stack), so the Streamlit exception view shows the real cause, not a
  one-liner.
- **Eval and loader errors are equally descriptive.** The `new Function` wrapper's
  catch reports message + stack; `render()`'s "Module X does not exist" /
  "Element Y does not exist in module X" errors keep their specific messages and now
  also appear in the panel, not just as a silent send.
- **Per-element containment.** Each top-level child rendered from the element tree is
  wrapped in its own ErrorBoundary, so one broken chart shows its error panel while
  sibling elements keep rendering — today the whole frame dies.
- **Console passthrough.** Errors are also `console.error`'d with the frame key so the
  browser devtools retain the native stack.

### Theming

`ElementsTheme` builds the MUI theme by reading Streamlit's injected `--st-*` CSS
variables (`--st-primary-color`, `--st-background-color`,
`--st-secondary-background-color`, `--st-text-color`, base/dark detection) from
`getComputedStyle` on the mount element, with `createTheme()` defaults as fallback.
Re-read on each render invocation (theme changes arrive as re-renders).

### Height & hotkeys

- No `ElementsResizer` / `setFrameHeight`: CCv2 auto-sizes. Wrapper is a plain div.
- The v1 "press r to rerun" Mousetrap binding is removed (it would be page-global
  without an iframe). `event.Hotkey` remains but is documented as page-global.

## Known breaking changes for dashboard code

1. `mui.Grid(item=True, xs=N)` → `mui.Grid(size={"xs": N})` (7 call sites);
   no legacy Grid exists in MUI v9, so these must be updated.
2. Nivo 0.79→latest upstream changes, chiefly: HeatMap data shape
   (`{id, data:[{x,y}]}` rows), theme typography now under `theme.text`
   (this enables the font customization that motivated the original rebuild),
   Waffle rewrite. Affected props in `reporting_dashboard` get updated during
   verification.
3. `editor.*`, `media.*`, `mui.SwipeableViews`, DataGridPro removed.
4. `session_state["mui_license"]` no longer read.

## Risks & mitigations

- **Code-split chunks under CCv2 asset serving**: verified immediately after scaffold
  generation with a two-chunk probe. Fallback: eager single-bundle Vite build
  (functionally identical, larger initial download).
- **React 19 peer-dep conflicts** (react-grid-layout, nivo): resolved at `npm ci` time;
  drop to React 18 if needed — both MUI 7 and Nivo latest support 18 and 19.
- **Style bleed with `isolate_styles=False`**: react-grid-layout/resizable CSS is
  class-scoped; MUI/emotion styles are hashed. If bleed is observed, switch to
  isolated mode with an explicit portal container (documented fallback, not default).
- **Trigger payload coalescing** (rapid multiple `send`s in one frame): the existing
  protocol already batches (callback-ID-keyed dict per `send`); if event loss is
  observed in testing, JS-side queue + array payload is the documented fix.

## Packaging & reproducibility

- Root `pyproject.toml` (setuptools), version 3.0.0, `requires-python>=3.9`,
  `dependencies=["streamlit>=1.55"]`.
- Built frontend assets ship inside the wheel/sdist (MANIFEST.in / package-data),
  so `pip install` needs no Node.
- Makefile: `make frontend` = `npm ci && npm run build` (never `npm install` — lockfile
  is the contract); `make dist` = frontend + `python -m build`.
- `package-lock.json` committed.

## Verification plan

Run via `streamlit run` (Streamlit 1.55.0, the dashboard's pinned version):

1. `Example.py` (updated) renders and callbacks fire.
2. `smoke_test_app.py` exercises, at minimum:
   - `mui.Button(onClick=<python callback>)` increments session state → proves the
     trigger/dispatch loop;
   - `sync()` two-way binding on a text field;
   - `JSCallback` chart-download path (JS-only events);
   - `mui.DataGrid` row-selection Python callback;
   - `nivo.Bar`, `nivo.Line`, `nivo.BoxPlot` (new) render with custom `theme.text` fonts;
   - `dashboard.Grid` drag/resize with correct cursors and no click-swallowing overlay;
   - a deliberately broken element (bad prop passed from Python into an MUI and a Nivo
     element) shows the descriptive in-component error panel naming the failing element,
     sibling elements keep rendering, and Python raises `ElementsFrontendError` with the
     full message + component stack.
3. `reporting_dashboard` pages load against the new package (Grid call sites and Nivo
   props updated as needed).

## Out of scope

- Publishing to PyPI (user installs from the repo / built artifacts).
- Restoring Monaco/media/TinyMCE (can be re-added later behind the same loader registry).
- Upstreaming to okld/streamlit-elements.
