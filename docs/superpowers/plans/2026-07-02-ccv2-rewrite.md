# streamlit-elements-fluence 3.0 CCv2 Rewrite Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild this fork as a Streamlit Custom Components v2 packaged component with MUI v9, Nivo 0.99 (all chart types incl. BoxPlot/Tree/Icicle/PolarBar), native trigger-based Python callbacks, and descriptive frontend error panels.

**Architecture:** The Python API (`elements`, `mui`, `nivo`, `dashboard`, `html`, `event`, `extras`, `sync`, `lazy`, `JSCallback`) is preserved verbatim; only the transport changes. Python serializes an element tree to a JS string (unchanged), the CCv2 frontend evaluates it and renders with React 19 in the host page (no iframe), and events flow back via `setTriggerValue("events", json)` → `on_events_change` → the existing callback dispatcher. Frontend is a Vite + React + TS build generated from Streamlit's official component-template v2.

**Tech Stack:** Python ≥3.9, Streamlit ≥1.55 (CCv2), React 19, Vite (template version), @mui/material 9.x, @mui/x-data-grid 9.x, @nivo/* 0.99, react-grid-layout 2.x, emotion 11, react-error-boundary 6.

**Spec:** `docs/superpowers/specs/2026-07-02-ccv2-rewrite-design.md` — read it first.

## Global Constraints

- **Never use v1 component APIs**: no `st.components.v1`, no `declare_component`, no `streamlit-component-lib`, no `Streamlit.setComponentValue/setFrameHeight`, no `window.parent.postMessage`.
- **Template-only packaging**: scaffold comes from `gh:streamlit/component-template --directory cookiecutter/v2`; never hand-scaffold manifest/build wiring.
- **`npm ci`, never `npm install`** once `package-lock.json` is committed (first dependency resolution uses `npm install` exactly once, in Task 2).
- Python distribution name `streamlit-elements-fluence`, import name `streamlit_elements_fluence`, version `3.0.0`, `dependencies=["streamlit>=1.55"]`, `requires-python>=3.9`.
- CCv2 registration: `isolate_styles=False`; single trigger key `"events"`; data payload shape `{"js": "<serialized element tree>"}`.
- Vite `base: "./"` must be kept so chunk URLs resolve relative to the component asset URL.
- All Python-side behavior of `core/element.py`, `core/jscallback.py`, `modules/callbacks.py`, `modules/dashboard.py`, `modules/mui.py`, `modules/html.py`, `modules/events.py`, `modules/extras.py` is unchanged unless a task explicitly modifies it.
- Removed modules: `modules/editors.py`, `modules/media.py`, DataGridPro, SwipeableViews, TinyMCE, Monaco, react-player, `mousetrap` "r"-to-rerun binding, `mui_license` plumbing.
- Verification of Streamlit behavior always via `streamlit run` (plain `python -c "import…"` is a false negative for packaged components).
- The Python env for verification: create/reuse `.venv` at repo root with `python3 -m venv .venv && .venv/bin/pip install streamlit==1.55.0 pytest build`. NEVER read any `*secrets.toml*` file; do not touch `reporting_dashboard/.venvnew` except in Task 8.

---

### Task 1: Scaffold from component-template v2 and restructure the repo

The repo currently has a Next.js frontend under `streamlit_elements_fluence/frontend/` and setup.py packaging. This task generates the official CCv2 scaffold in the scratchpad, then transplants its packaging skeleton + Vite frontend into this repo, deleting the Next.js tree. At the end the *template's own demo component* builds and runs from this repo — our code port comes later.

**Files:**
- Create: `pyproject.toml` (root, adapted from template)
- Create: `streamlit_elements_fluence/pyproject.toml` (in-package CCv2 manifest)
- Create: `streamlit_elements_fluence/frontend/` (Vite project from template: `package.json`, `vite.config.ts`, `tsconfig.json`, `src/index.tsx` — template demo content for now)
- Create: `MANIFEST.in` (adapted from template)
- Create: `probe_app.py` (temporary, repo root)
- Delete: `setup.py`, `setup.cfg`, old `MANIFEST.in`, `Makefile` (recreated in Task 6), the entire old Next.js frontend (`streamlit_elements_fluence/frontend/` contents: `components/`, `pages/`, `public/`, `.next/`, `build/`, `next.config.js`, `.babelrc`, `package.json`, `package-lock.json`, `tsconfig*`, `.eslintrc.json`, `next-env.d.ts`, `types/`), `streamlit_elements_fluence.egg-info/`
- Keep untouched: all Python source (`core/`, `modules/`, `__init__.py`, `version.py`), `Example.py`, `README.md`, `dist/`, `reporting_dashboard/`

**Interfaces:**
- Produces: repo layout every later task assumes — Vite frontend at `streamlit_elements_fluence/frontend/` building to `streamlit_elements_fluence/frontend/build/`, manifest `asset_dir = "frontend/build"`, root `pyproject.toml` that packages `frontend/build/**` into the wheel.
- Produces: the component registration name used everywhere later: **`"streamlit-elements-fluence.elements"`** (pattern `<project.name>.<component.name>`; confirm exact pattern against the generated template's wrapper and mirror it — if the template uses a different scheme, adopt the template's scheme and note it in the commit message).

- [ ] **Step 1: Create a working branch and the verification venv**

```bash
cd /Users/peterstasiw/Documents/visual_studio/streamlit-elements-fluence
git checkout -b ccv2-rewrite
python3 -m venv .venv
.venv/bin/pip install --quiet streamlit==1.55.0 pytest build
.venv/bin/python -c "import streamlit; print(streamlit.__version__)"
```
Expected: `1.55.0`. Add `.venv/` to `.gitignore` if not already ignored.

- [ ] **Step 2: Generate the template into the scratchpad**

```bash
SCRATCH=/private/tmp/claude-501/-Users-peterstasiw-Documents-visual-studio-streamlit-elements-fluence/e6ffd659-2e62-458a-a5d1-f3659a8bd60e/scratchpad
uvx --from cookiecutter cookiecutter gh:streamlit/component-template \
  --directory cookiecutter/v2 --no-input -o "$SCRATCH" \
  author_name="Peter Stasiw" author_email="peter.stasiw@culturecounts.cc" \
  project_name="Streamlit Elements Fluence" package_name="streamlit-elements-fluence" \
  import_name="streamlit_elements_fluence" \
  description="Draggable and resizable dashboard elements for Streamlit (CCv2)" \
  open_source_license="MIT License" framework="React + Typescript"
ls "$SCRATCH"/streamlit-elements-fluence*
```
Expected: a generated project containing a root `pyproject.toml`, `<import_name>/pyproject.toml` (manifest), `<import_name>/frontend/` (Vite React TS), `example.py`, `MANIFEST.in`. **Read the generated README and the generated Python wrapper** (`<import_name>/__init__.py`) now — note the exact component registration name pattern and the `js=`/`css=` glob patterns it uses; later tasks must mirror them. If the template layout differs from what this plan assumes (e.g. different `asset_dir`, different build output dir), **the template wins** — adjust paths in later tasks accordingly and record the difference in commit messages.

- [ ] **Step 3: Delete the Next.js frontend and legacy packaging from the repo**

```bash
cd /Users/peterstasiw/Documents/visual_studio/streamlit-elements-fluence
git rm -r --quiet streamlit_elements_fluence/frontend
git rm --quiet setup.py setup.cfg MANIFEST.in Makefile
rm -rf streamlit_elements_fluence.egg-info
```

- [ ] **Step 4: Transplant the template's packaging + frontend**

Copy from the generated project (`$GEN` = the generated project root):

```bash
GEN="$SCRATCH/streamlit-elements-fluence"
cp "$GEN/pyproject.toml" pyproject.toml
cp "$GEN/MANIFEST.in" MANIFEST.in
cp "$GEN/streamlit_elements_fluence/pyproject.toml" streamlit_elements_fluence/pyproject.toml
cp -r "$GEN/streamlit_elements_fluence/frontend" streamlit_elements_fluence/frontend
```

Then edit the **root** `pyproject.toml`: set `version = "3.0.0"`, `dependencies = ["streamlit>=1.55"]`, `requires-python = ">=3.9"`, description/authors as generated. Keep the template's `[tool.setuptools]`/package-data sections exactly as generated (they are what ships `frontend/build/**` in the wheel). Do NOT copy the template's `<import_name>/__init__.py` over ours — our `__init__.py` stays. Save the template's generated `__init__.py` aside for reference:

```bash
cp "$GEN/streamlit_elements_fluence/__init__.py" "$SCRATCH/template_wrapper_reference.py"
```

- [ ] **Step 5: Build the template frontend and install editable**

```bash
cd streamlit_elements_fluence/frontend
npm install        # first-ever resolution; lockfile gets committed
npm run build
ls build/
cd ../..
.venv/bin/pip install -e . --force-reinstall --quiet
```
Expected: `build/` contains hashed `index-*.js` (and possibly `index-*.css`). Exactly one file matches each glob.

- [ ] **Step 6: Verify the template demo runs under Streamlit**

Create `probe_app.py` (temporary) that mounts the template component. Base it on the template's generated `example.py`, but register the component **directly in the app** (since our package `__init__.py` was not replaced). Copy the registration + mount code from `$SCRATCH/template_wrapper_reference.py`, e.g. (adjust to what the template actually generated):

```python
import streamlit as st
from streamlit.components.v2 import component

demo = component(
    "streamlit-elements-fluence.elements",   # use the template's exact name pattern
    js="index-*.js",                          # use the template's exact globs
)
result = demo(data={"name": "probe"}, key="probe")
st.write(result)
```

```bash
.venv/bin/streamlit run probe_app.py --server.headless true --server.port 8599 &
sleep 6
curl -s http://localhost:8599 | head -c 200   # server answers
```
Then verify the component actually loaded: fetch the page and check the streamlit app boots without a manifest error in the terminal output (no `asset_dir` / "component not found" errors in the server log). Kill the server afterwards (`kill %1`). If registration fails with a name/manifest error, re-read `$SCRATCH/template_wrapper_reference.py` and `streamlit_elements_fluence/pyproject.toml` and align the name — this is the single most common failure.

- [ ] **Step 7: Commit**

```bash
git add -A
git commit -m "Replace Next.js frontend with CCv2 template scaffold (template demo working)"
```

---

### Task 2: Prove code-split chunk loading (the go/no-go probe)

The spec requires verifying that Vite `React.lazy` chunks resolve under CCv2 asset serving **before** porting everything. If chunks 404, all module registries must be eager instead — decide here, once.

**Files:**
- Modify: `streamlit_elements_fluence/frontend/src/index.tsx` (temporary probe content, overwritten in Task 4)
- Create: `streamlit_elements_fluence/frontend/src/LazyProbe.tsx` (temporary, deleted in Task 4)
- Modify: `probe_app.py`

**Interfaces:**
- Produces: a recorded decision in the commit message: `chunks: OK` (keep `React.lazy` everywhere) or `chunks: BROKEN` (Tasks 4–5 must use eager static imports instead of `React.lazy`; functional result identical).

- [ ] **Step 1: Write the probe frontend**

`streamlit_elements_fluence/frontend/src/LazyProbe.tsx`:
```tsx
export default function LazyProbe({ onReady }: { onReady: () => void }) {
  onReady()
  return <div data-testid="lazy-probe">LAZY CHUNK LOADED</div>
}
```

`streamlit_elements_fluence/frontend/src/index.tsx` (replace template demo; keep the template's export style):
```tsx
import React, { Suspense } from "react"
import { createRoot, Root } from "react-dom/client"

const Probe = React.lazy(() => import("./LazyProbe"))
const roots = new WeakMap<any, Root>()

export default function render(component: any) {
  const { parentElement, setTriggerValue } = component
  let root = roots.get(parentElement)
  if (!root) {
    const el = document.createElement("div")
    parentElement.appendChild(el)
    root = createRoot(el)
    roots.set(parentElement, root)
  }
  root.render(
    <Suspense fallback={<div>loading chunk…</div>}>
      <Probe onReady={() => setTriggerValue("events", "chunk-loaded")} />
    </Suspense>
  )
}
```

- [ ] **Step 2: Update probe_app.py to detect the trigger**

```python
import streamlit as st
from streamlit.components.v2 import component

probe = component(
    "streamlit-elements-fluence.elements",  # same name as Task 1
    js="index-*.js",
    isolate_styles=False,
)

def on_events():
    st.session_state["chunk_result"] = st.session_state["probe"].events

probe(data={}, key="probe", on_events_change=on_events)
st.write("chunk trigger:", st.session_state.get("chunk_result", "<not fired>"))
```

- [ ] **Step 3: Build and run**

```bash
cd streamlit_elements_fluence/frontend && npm run build && cd ../..
.venv/bin/streamlit run probe_app.py --server.headless true --server.port 8599 &
sleep 8
```
Open-check: `curl -s http://localhost:8599` proves boot; the real check is browser-side. Verify in the built `build/` dir that a **separate chunk file** for LazyProbe exists (e.g. `LazyProbe-*.js`) — if Vite inlined it, force splitting is moot and chunks are trivially "OK". If a separate chunk exists, confirm loading with a headless check: `curl -s "http://localhost:8599/_stcore/..."` is not reliable — instead ask the user to open http://localhost:8599 **or** run a 5-line playwright script if available in the environment; if neither is possible, fall back to this deterministic check: serve, then `curl` the component asset endpoint for the chunk file path exactly as the browser would. Find the URL pattern by grepping installed Streamlit:

```bash
grep -rn "component_assets\|assets/" .venv/lib/python*/site-packages/streamlit/components/v2/component_path_utils.py | head
```
and request the chunk via that route. HTTP 200 for the chunk file = `chunks: OK`. 404 = `chunks: BROKEN`.

- [ ] **Step 4: Kill server, commit with the verdict**

```bash
kill %1
git add -A && git commit -m "CCv2 chunk-loading probe — chunks: OK"   # or BROKEN
```

---

### Task 3: Port the Python core to CCv2 (with unit tests)

Replace the v1 bridge: no `declare_component`, no `register_widget` monkey-patch, richer frontend-error raising. Pure-Python behavior (serialization, callback IDs, lazy/sync) is unchanged and now unit-tested.

**Files:**
- Rewrite: `streamlit_elements_fluence/core/render.py`
- Modify: `streamlit_elements_fluence/core/frame.py` (mount call only)
- Modify: `streamlit_elements_fluence/core/callback.py` (delete monkey-patch; new `dispatch`)
- Modify: `streamlit_elements_fluence/modules/__init__.py` (drop editor/media)
- Delete: `streamlit_elements_fluence/modules/editors.py`, `streamlit_elements_fluence/modules/media.py`
- Modify: `streamlit_elements_fluence/version.py`
- Create: `tests/test_serialization.py`, `tests/test_dispatch.py`
- Delete: `probe_app.py`

**Interfaces:**
- Consumes: component name + globs settled in Tasks 1–2.
- Produces: `render_component(data={"js": str}, key=str, on_events_change=callable)` — the only mount call; trigger payload contract: JSON string, top-level keys = zero-padded callback IDs (or `"error"`), read in Python from `session_state[key].events`.

- [ ] **Step 1: Write failing unit tests**

`tests/test_serialization.py`:
```python
import types
import pytest


@pytest.fixture()
def fake_session_state(monkeypatch):
    state = {}

    class FakeSessionState(dict):
        pass

    fake = FakeSessionState()
    import streamlit_elements_fluence.core.callback as cb
    import streamlit_elements_fluence.core.frame as fr
    monkeypatch.setattr(cb, "session_state", fake)
    monkeypatch.setattr(fr, "session_state", fake)
    return fake


def test_element_repr_props_and_children(fake_session_state):
    from streamlit_elements_fluence.core.frame import ElementsFrame
    from streamlit_elements_fluence.core.element import Element

    frame = ElementsFrame("k")
    el = Element(frame, "muiElements", "Button")
    el(variant="contained")
    assert repr(el) == 'render("muiElements","Button",{"variant":"contained"},[])'


def test_python_callback_serializes_to_send(fake_session_state):
    from streamlit_elements_fluence.core.frame import ElementsFrame
    from streamlit_elements_fluence.core.element import Element

    frame = ElementsFrame("k")
    el = Element(frame, "muiElements", "Button")
    el(onClick=lambda: None)
    # callback id = key + 8-digit index; serialized as ()=>{send({...})...}
    assert '"k00000000":{}' in repr(el)
    assert "send({" in repr(el)


def test_underscore_props_stripped(fake_session_state):
    from streamlit_elements_fluence.core.frame import ElementsFrame
    from streamlit_elements_fluence.core.element import Element

    frame = ElementsFrame("k")
    el = Element(frame, "muiElements", "Collapse")
    el(in_=True)
    assert '"in":true' in repr(el)
```

`tests/test_dispatch.py`:
```python
import json
import types
import pytest


@pytest.fixture()
def fake_session_state(monkeypatch):
    fake = {}
    import streamlit_elements_fluence.core.callback as cb
    monkeypatch.setattr(cb, "session_state", fake)
    return fake


def _component_state(events_payload):
    return types.SimpleNamespace(events=events_payload)


def test_dispatch_calls_callback_with_params(fake_session_state):
    from streamlit_elements_fluence.core.callback import ElementsCallbackManager

    got = {}
    mgr = ElementsCallbackManager("k")
    mgr.register(lambda value: got.update(value=value))

    fake_session_state["k"] = _component_state(json.dumps({"k00000000": {"value": 42}}))
    mgr.dispatch()
    assert got == {"value": 42}


def test_dispatch_ignores_empty_payload(fake_session_state):
    from streamlit_elements_fluence.core.callback import ElementsCallbackManager

    mgr = ElementsCallbackManager("k")
    fake_session_state["k"] = _component_state(None)
    mgr.dispatch()  # must not raise


def test_dispatch_raises_descriptive_frontend_error(fake_session_state):
    from streamlit_elements_fluence.core.callback import ElementsCallbackManager
    from streamlit_elements_fluence.core.exceptions import ElementsFrontendError

    mgr = ElementsCallbackManager("k")
    fake_session_state["k"] = _component_state(json.dumps({
        "error": {
            "message": "boom",
            "componentStack": "at Bar\nat ElementsApp",
            "stack": "Error: boom\n  at foo.js:1",
        }
    }))
    with pytest.raises(ElementsFrontendError) as exc:
        mgr.dispatch()
    text = str(exc.value)
    assert "boom" in text
    assert "at Bar" in text
    assert "foo.js:1" in text


def test_dispatch_string_error_still_supported(fake_session_state):
    from streamlit_elements_fluence.core.callback import ElementsCallbackManager
    from streamlit_elements_fluence.core.exceptions import ElementsFrontendError

    mgr = ElementsCallbackManager("k")
    fake_session_state["k"] = _component_state(json.dumps({"error": "plain message"}))
    with pytest.raises(ElementsFrontendError, match="plain message"):
        mgr.dispatch()
```

- [ ] **Step 2: Run tests, verify they fail**

```bash
.venv/bin/pytest tests/ -q
```
Expected: FAIL — `test_dispatch_*` fail because `dispatch` still reads `session_state[key]` as a JSON string and the module still monkey-patches `components.register_widget` (import may even fail on Streamlit 1.55, which is exactly the bug this removes).

- [ ] **Step 3: Rewrite `core/render.py`**

```python
from streamlit.components.v2 import component

# Registered once at import time. Assets are resolved from the manifest in
# streamlit_elements_fluence/pyproject.toml (asset_dir = "frontend/build").
render_component = component(
    "streamlit-elements-fluence.elements",  # keep in sync with Task 1's settled name
    js="index-*.js",
    css="index-*.css",
    isolate_styles=False,
)
```
If Task 2's build produced no CSS file, omit `css=` (a glob matching zero files raises). Check `ls streamlit_elements_fluence/frontend/build/`. (The final frontend imports react-grid-layout CSS, so from Task 5 on a CSS file exists; if this ordering bites, add `css=` in Task 5 instead.)

- [ ] **Step 4: Update the mount call in `core/frame.py`**

Replace the `new_frame` body's render call:
```python
    try:
        yield
        javascript = repr(frame)

        if javascript:
            render_component(
                data={"js": javascript},
                key=key,
                on_events_change=frame._callback_manager.dispatch,
            )

    finally:
        del session_state[ELEMENTS_FRAME_KEY]
```
(`default=`, `license=` args are gone; everything else in the file is unchanged.)

- [ ] **Step 5: Rewrite `core/callback.py` top + dispatch**

Delete `_patch_register_widget` and the `from streamlit.components.v1 import components` import entirely. New file top and `dispatch`:

```python
import inspect
import json
import re

from streamlit import session_state
from typing import Callable

from streamlit_elements_fluence.core.exceptions import ElementsFrontendError

CALLBACK_KEY = f"{__name__}.elements_callback_manager"
FORBIDDEN_PARAM_CHAR_RE = re.compile("\\W+")
```

```python
    def dispatch(self):
        # CCv2: session_state[key] is the component's state object; the JSON
        # payload sent by the frontend lives on its "events" trigger attribute.
        state = session_state.get(self._key) if hasattr(session_state, "get") else None
        if state is None and self._key in session_state:
            state = session_state[self._key]
        payload = getattr(state, "events", None)
        if not payload:
            return

        frontend_data = json.loads(payload, object_hook=lambda d: ElementsCallbackData(d))

        if "error" in frontend_data:
            err = frontend_data["error"]
            if isinstance(err, dict):
                parts = [err.get("message"), err.get("componentStack"), err.get("stack")]
                detail = "\n\n".join(p for p in parts if p)
            else:
                detail = str(err)
            raise ElementsFrontendError(
                f"In elements frame '{self._key}':\n{detail}"
            )

        # Sort data by key to make sure callbacks are called in order.
        frontend_data = {k: v for k, v in sorted(frontend_data.items())}

        for callback_id, frontend_params in frontend_data.items():
            if callback_id in self._callbacks:
                callback = self._callbacks[callback_id]

                undefined_params = (
                    param
                    for param in _get_parameters(callback)
                    if param not in frontend_params.keys()
                )
                for param in undefined_params:
                    frontend_params[param] = None

                callback(**frontend_params)
```
Everything else (`ElementsCallbackManager.__init__/register`, `ElementsCallback`, `ElementsCallbackData`, `_get_parameters`) is unchanged.

- [ ] **Step 6: Trim modules and bump version**

`streamlit_elements_fluence/modules/__init__.py`:
```python
from streamlit_elements_fluence.modules.callbacks import sync, lazy, partial
from streamlit_elements_fluence.modules.dashboard import Dashboard
from streamlit_elements_fluence.modules.events import Events
from streamlit_elements_fluence.modules.html import HTML
from streamlit_elements_fluence.modules.mui import MUI
from streamlit_elements_fluence.modules.nivo import Nivo
from streamlit_elements_fluence.modules.extras import Extras

__all__ = [
    "dashboard",
    "event",
    "html",
    "lazy",
    "mui",
    "nivo",
    "partial",
    "sync",
    "extras",
]

dashboard = Dashboard()
event = Events()
html = HTML()
mui = MUI()
nivo = Nivo()
extras = Extras()


def __getattr__(name):
    if name in ("editor", "media"):
        raise AttributeError(
            f"'{name}' was removed in streamlit-elements-fluence 3.0 "
            "(Monaco editor and media player are no longer bundled)."
        )
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
```

```bash
git rm streamlit_elements_fluence/modules/editors.py streamlit_elements_fluence/modules/media.py
```

`streamlit_elements_fluence/version.py`:
```python
__version__ = "3.0.0"
```
Check nothing else imports `version.__release__`: `grep -rn "__release__" streamlit_elements_fluence/` must return nothing after the render.py rewrite.

- [ ] **Step 7: Run tests, verify pass**

```bash
.venv/bin/pytest tests/ -q
```
Expected: all PASS.

- [ ] **Step 8: Delete probe app, commit**

```bash
git rm probe_app.py
git add -A && git commit -m "Port Python core to CCv2 triggers; drop register_widget monkey-patch"
```

---

### Task 4: Frontend core — renderer, theme, error panels, MUI/html/events/extras loaders

Replace the template demo `index.tsx` with the real renderer. After this task `npm run build` is green and the mui/html/events/extras modules work; nivo + dashboard come in Task 5 (stubs here so the registry compiles).

**Files:**
- Rewrite: `streamlit_elements_fluence/frontend/src/index.tsx`
- Create: `streamlit_elements_fluence/frontend/src/ElementsApp.tsx`
- Create: `streamlit_elements_fluence/frontend/src/ElementsTheme.tsx`
- Create: `streamlit_elements_fluence/frontend/src/ErrorPanel.tsx`
- Create: `streamlit_elements_fluence/frontend/src/ElementsLoading.tsx`
- Create: `streamlit_elements_fluence/frontend/src/loaderUtils.tsx`
- Create: `streamlit_elements_fluence/frontend/src/modules/mui/Elements.tsx`
- Create: `streamlit_elements_fluence/frontend/src/modules/mui/Icons.tsx`
- Create: `streamlit_elements_fluence/frontend/src/modules/mui/Lab.tsx`
- Create: `streamlit_elements_fluence/frontend/src/modules/html/HTML.tsx`
- Create: `streamlit_elements_fluence/frontend/src/modules/events/Hotkey.tsx`
- Create: `streamlit_elements_fluence/frontend/src/modules/events/Interval.tsx`
- Create: `streamlit_elements_fluence/frontend/src/modules/extras/InnerHTML.tsx`
- Create: `streamlit_elements_fluence/frontend/src/modules/charts/Nivo.tsx` (stub: `export default (e: string) => undefined as any` — replaced in Task 5)
- Create: `streamlit_elements_fluence/frontend/src/modules/dashboard/Grid.tsx` (stub, same)
- Create: `streamlit_elements_fluence/frontend/src/types.d.ts`
- Delete: `streamlit_elements_fluence/frontend/src/LazyProbe.tsx`
- Modify: `streamlit_elements_fluence/frontend/package.json` (dependencies)

**Interfaces:**
- Consumes: trigger contract from Task 3 (`setTriggerValue("events", jsonString)`, error payload `{error: {message, stack, componentStack}}`).
- Produces: `ElementsLoader = (element: string) => React.ComponentType<any> | string`, loader registry keys `chartNivo, dashboardGrid, html, eventHotkey, eventInterval, muiElements, muiIcons, muiLab, extrasInnerHTML`; helpers `lazyFrom(loader, name, module)` and `MissingElement` in `loaderUtils.tsx` that Task 5 reuses.

- [ ] **Step 1: Set dependencies**

Edit `streamlit_elements_fluence/frontend/package.json` dependencies (keep template devDependencies/scripts/vite versions as generated; add what's missing):

```json
"dependencies": {
  "@emotion/react": "^11.14.0",
  "@emotion/styled": "^11.14.0",
  "@mui/icons-material": "^9.1.1",
  "@mui/lab": "9.0.0-beta.5",
  "@mui/material": "^9.1.2",
  "@mui/x-data-grid": "^9.7.0",
  "dequal": "^2.0.3",
  "mousetrap": "^1.6.5",
  "react": "^19.2.7",
  "react-dom": "^19.2.7",
  "react-error-boundary": "^6.1.2",
  "react-grid-layout": "^2.2.3"
},
```
(Nivo packages are added in Task 5.) Also add to devDependencies if not present: `"@types/mousetrap": "^1.6.15"`, `"@types/react-grid-layout": "^1.3.5"` (only if RGL v2 doesn't ship its own types — check `node_modules/react-grid-layout/package.json` `types` field after install; RGL 2.x is TypeScript-native, so likely unneeded).

```bash
cd streamlit_elements_fluence/frontend && npm install && git add package.json package-lock.json
```
(This is the one allowed `npm install` — new deps. Everything after uses `npm ci`.)
If React 19 peer conflicts arise, retry with `react@^18.3 react-dom@^18.3` per the spec fallback and record it in the commit message.

- [ ] **Step 2: Write `types.d.ts`**

```ts
declare global {
  interface Window {
    lazyData: Record<string, any>
  }

  type ElementsComponentType = React.ComponentType<any> | string
  type ElementsLoader = (element: string) => ElementsComponentType
  type ElementsRecord = Record<string, ElementsComponentType>
  type ElementsLoaderRecord = Record<string, ElementsLoader>
  type ElementsFunctionType = (...args: any[]) => any
  type ElementsSend = (payload: Record<string, any>) => void
}

export {}
```

- [ ] **Step 3: Write `loaderUtils.tsx`**

```tsx
import React from "react"

// A render-time throw so missing elements surface in the ErrorPanel with a
// precise message instead of a blank component.
export const MissingElement = (module: string, element: string): React.ComponentType<any> => {
  return () => {
    throw new Error(`Element "${element}" does not exist in module "${module}"`)
  }
}

// Build a React.lazy component that resolves a named export from a lazily
// imported namespace. `load` returns the module namespace promise.
export const lazyFrom = (
  load: () => Promise<any>,
  name: string,
  module: string,
): React.ComponentType<any> =>
  React.lazy(() =>
    load().then(ns => ({
      default: (ns[name] ?? MissingElement(module, name)) as React.ComponentType<any>,
    }))
  )
```
**If Task 2 concluded `chunks: BROKEN`:** replace every `React.lazy(() => import("pkg")...)` in this and later files with eager static imports (`import * as Mui from "@mui/material"` etc.) and make `lazyFrom` a synchronous lookup. The registry keys and behavior stay identical.

- [ ] **Step 4: Write `ElementsLoading.tsx`, `ErrorPanel.tsx`**

`ElementsLoading.tsx`:
```tsx
import { Box, Skeleton } from "@mui/material"

const ElementsLoading = () => (
  <Box sx={{ flex: 1, padding: "0 5px 0 5px" }}>
    <Skeleton height={35} width="100%" animation="wave" />
  </Box>
)

export default ElementsLoading
```

`ErrorPanel.tsx`:
```tsx
const panelStyle: React.CSSProperties = {
  border: "1px solid var(--st-color-red, #d33)",
  borderRadius: "0.5rem",
  padding: "0.75rem 1rem",
  margin: "0.25rem 0",
  color: "var(--st-text-color, inherit)",
  background: "var(--st-secondary-background-color, rgba(221,51,51,0.08))",
  fontFamily: "var(--st-font, sans-serif)",
  fontSize: "0.85rem",
  overflowX: "auto",
}

export type ElementsErrorInfo = {
  message: string
  stack?: string
  componentStack?: string
}

const ErrorPanel = ({ error }: { error: ElementsErrorInfo }) => (
  <div style={panelStyle}>
    <strong>Streamlit Elements — frontend error</strong>
    <div style={{ margin: "0.5rem 0" }}>{error.message}</div>
    {error.componentStack && (
      <details open>
        <summary>Element stack (which element failed)</summary>
        <pre style={{ whiteSpace: "pre-wrap" }}>{error.componentStack.trim()}</pre>
      </details>
    )}
    {error.stack && (
      <details>
        <summary>JS stack</summary>
        <pre style={{ whiteSpace: "pre-wrap" }}>{error.stack}</pre>
      </details>
    )}
    <div style={{ opacity: 0.7, marginTop: "0.5rem" }}>
      This usually means an invalid prop or data value was passed from Python.
    </div>
  </div>
)

export default ErrorPanel
```
Check the exact `--st-*` variable names against the CCv2 theme reference (`~/.claude/skills/developing-with-streamlit/skills/building-streamlit-custom-components-v2/references/theme-css-variables.md`) and adjust the fallbacks if a name differs.

- [ ] **Step 5: Write `ElementsTheme.tsx`**

```tsx
import { useMemo } from "react"
import { ThemeProvider, createTheme } from "@mui/material/styles"

// Build an MUI theme from Streamlit's injected --st-* CSS variables so the
// component follows the app theme (light/dark/custom) without the v1 theme prop.
const readVar = (el: Element, name: string): string | undefined => {
  const v = getComputedStyle(el as HTMLElement).getPropertyValue(name).trim()
  return v || undefined
}

const isDark = (bg: string | undefined): boolean => {
  if (!bg) return false
  const m = bg.match(/#([0-9a-f]{6})/i)
  if (!m) return false
  const n = parseInt(m[1], 16)
  const lum = 0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)
  return lum < 128
}

const ElementsTheme = ({ themeElement, children }: {
  themeElement: Element
  children: React.ReactNode
}) => {
  const theme = useMemo(() => {
    const primary = readVar(themeElement, "--st-primary-color")
    const background = readVar(themeElement, "--st-background-color")
    const paper = readVar(themeElement, "--st-secondary-background-color")
    const text = readVar(themeElement, "--st-text-color")
    const fallback = createTheme()

    return createTheme({
      palette: {
        mode: isDark(background) ? "dark" : "light",
        primary: { main: primary ?? fallback.palette.primary.main },
        secondary: { main: primary ?? fallback.palette.primary.main },
        background: {
          default: background ?? fallback.palette.background.default,
          paper: paper ?? fallback.palette.background.paper,
        },
        text: { primary: text ?? fallback.palette.text.primary },
      },
    })
  }, [themeElement])

  return <ThemeProvider theme={theme}>{children}</ThemeProvider>
}

export default ElementsTheme
```
Same note: verify variable names against the theme reference; `--st-base` (if present) is a better dark/light signal than the luminance heuristic — prefer it if it exists.

- [ ] **Step 6: Write `ElementsApp.tsx`**

```tsx
import React, { Suspense, useMemo } from "react"
import { ErrorBoundary } from "react-error-boundary"
import { jsx } from "@emotion/react"

import ElementsTheme from "./ElementsTheme"
import ElementsLoading from "./ElementsLoading"
import ErrorPanel, { ElementsErrorInfo } from "./ErrorPanel"

import loadGrid from "./modules/dashboard/Grid"
import loadHotkey from "./modules/events/Hotkey"
import loadHtml from "./modules/html/HTML"
import loadInterval from "./modules/events/Interval"
import loadMuiElements from "./modules/mui/Elements"
import loadMuiIcons from "./modules/mui/Icons"
import loadMuiLab from "./modules/mui/Lab"
import loadNivo from "./modules/charts/Nivo"
import loadInnerHTML from "./modules/extras/InnerHTML"

const loaders: ElementsLoaderRecord = {
  chartNivo: loadNivo,
  dashboardGrid: loadGrid,
  html: loadHtml,
  eventHotkey: loadHotkey,
  eventInterval: loadInterval,
  muiElements: loadMuiElements,
  muiIcons: loadMuiIcons,
  muiLab: loadMuiLab,
  extrasInnerHTML: loadInnerHTML,
}

export const getReplacer = () => {
  const seen = new WeakSet()
  return (key: string, value: any) => {
    if (key.startsWith("_") || value instanceof Window) return
    if (value instanceof Object && value !== null) {
      if (seen.has(value)) return
      seen.add(value)
    }
    return value
  }
}

const render = (module: string, element: string, props: any, children: React.ReactNode[]) => {
  if (!loaders.hasOwnProperty(module)) {
    throw new Error(`Module "${module}" does not exist`)
  }
  const loadedElement = loaders[module](element)
  if (loadedElement === undefined) {
    throw new Error(`Element "${element}" does not exist in module "${module}"`)
  }
  if (props.direct) {
    return loadedElement
  }
  return jsx(loadedElement, props, ...children)
}

const toErrorInfo = (error: any, componentStack?: string): ElementsErrorInfo => ({
  message: error?.message ?? String(error),
  stack: error?.stack,
  componentStack,
})

const ElementBoundary = ({ send, frameKey, children }: {
  send: ElementsSend
  frameKey: string
  children: React.ReactNode
}) => (
  <ErrorBoundary
    fallbackRender={({ error }) => <ErrorPanel error={toErrorInfo(error, (error as any).__componentStack)} />}
    onError={(error, info) => {
      ;(error as any).__componentStack = info.componentStack ?? undefined
      console.error(`[streamlit-elements:${frameKey}]`, error, info.componentStack)
      send({ error: toErrorInfo(error, info.componentStack ?? undefined) })
    }}
  >
    {children}
  </ErrorBoundary>
)

const ElementsApp = ({ js, send, frameKey, themeElement }: {
  js: string
  send: ElementsSend
  frameKey: string
  themeElement: Element
}) => {
  window.lazyData = window.lazyData ?? {}

  const { children, evalError } = useMemo(() => {
    try {
      const body = `"use strict";return(${js});`
      const result = new Function("render", "send", "window", body)(render, send, window)
      return { children: [result].flat(), evalError: null as any }
    } catch (error: any) {
      console.error(`[streamlit-elements:${frameKey}] eval error`, error)
      send({ error: toErrorInfo(error) })
      return { children: [] as React.ReactNode[], evalError: error }
    }
  }, [js])  // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <ElementsTheme themeElement={themeElement}>
      <Suspense fallback={<ElementsLoading />}>
        {evalError ? (
          <ErrorPanel error={toErrorInfo(evalError)} />
        ) : (
          children.map((child, i) => (
            <ElementBoundary key={i} send={send} frameKey={frameKey}>
              {child}
            </ElementBoundary>
          ))
        )}
      </Suspense>
    </ElementsTheme>
  )
}

export default ElementsApp
```
Notes for the implementer: `jsx` from `@emotion/react` is used exactly as in the v1 code (it supports the `css` prop). `dequal` memoization from v1 is unnecessary — CCv2 re-invokes only on data/theme change, and `useMemo([js])` prevents re-eval.

- [ ] **Step 7: Write `index.tsx`**

```tsx
import { StrictMode } from "react"
import { createRoot, Root } from "react-dom/client"

import ElementsApp, { getReplacer } from "./ElementsApp"

type Entry = { root: Root; container: HTMLDivElement }
const roots = new WeakMap<any, Entry>()

export default function render(component: any) {
  const { data, key, parentElement, setTriggerValue } = component

  let entry = roots.get(parentElement)
  if (!entry) {
    const container = document.createElement("div")
    container.className = "stelements-root"
    parentElement.appendChild(container)
    entry = { root: createRoot(container), container }
    roots.set(parentElement, entry)
  }

  const send: ElementsSend = payload => {
    setTriggerValue("events", JSON.stringify(payload, getReplacer()))
  }

  entry.root.render(
    <StrictMode>
      <ElementsApp
        js={data?.js ?? "[]"}
        send={send}
        frameKey={key ?? "elements"}
        themeElement={entry.container}
      />
    </StrictMode>
  )

  return () => {
    const e = roots.get(parentElement)
    if (e) {
      e.root.unmount()
      e.container.remove()
      roots.delete(parentElement)
    }
  }
}
```
Delete `src/LazyProbe.tsx`.

- [ ] **Step 8: Write the small module loaders**

`modules/html/HTML.tsx`:
```tsx
const loadHtml: ElementsLoader = element => element

export default loadHtml
```

`modules/events/Hotkey.tsx` (port; page-global now — documented behavior change):
```tsx
import { useEffect } from "react"
import Mousetrap from "mousetrap"
import "mousetrap/plugins/global-bind/mousetrap-global-bind"

const Hotkey = ({ sequence, callback, bindInputs, overrideDefault }: {
  sequence: string
  callback: ElementsFunctionType
  bindInputs: boolean
  overrideDefault: boolean
}) => {
  useEffect(() => {
    const bind = bindInputs ? (Mousetrap as any).bindGlobal : Mousetrap.bind

    bind(sequence, () => {
      callback()
      if (overrideDefault) return false
    })

    return () => {
      Mousetrap.unbind(sequence)
    }
  })

  return null
}

const elements: ElementsRecord = { Hotkey }
const loadHotkey: ElementsLoader = element => elements[element]

export default loadHotkey
```

`modules/events/Interval.tsx`:
```tsx
import { useEffect } from "react"

const Interval = ({ seconds, callback }: { seconds: number; callback: ElementsFunctionType }) => {
  useEffect(() => {
    const interval = setInterval(callback, seconds * 1000)
    return () => clearInterval(interval)
  })

  return null
}

const elements: ElementsRecord = { Interval }
const loadInterval: ElementsLoader = element => elements[element]

export default loadInterval
```

`modules/extras/InnerHTML.tsx` (replaces the `dangerously-set-html-content` dependency; executes embedded scripts like the original):
```tsx
import { useEffect, useRef } from "react"

const InnerHTML = ({ html, ...props }: { html: string } & Record<string, any>) => {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const node = ref.current
    if (!node) return
    node.innerHTML = html
    node.querySelectorAll("script").forEach(old => {
      const script = document.createElement("script")
      Array.from(old.attributes).forEach(attr => script.setAttribute(attr.name, attr.value))
      script.text = old.text
      old.replaceWith(script)
    })
  }, [html])

  return <div ref={ref} {...props} />
}

const elements: ElementsRecord = { InnerHTML }
const loadInnerHTML: ElementsLoader = element => elements[element]

export default loadInnerHTML
```

`modules/mui/Elements.tsx`:
```tsx
import { lazyFrom } from "../../loaderUtils"

// Resolve any @mui/material export by name (Grid, Button, …). The DataGrid
// family comes from @mui/x-data-grid. Namespace-lazy keeps one chunk per lib.
let muiNs: Promise<any> | null = null
const loadMui = () => (muiNs ??= import("@mui/material"))

let gridNs: Promise<any> | null = null
const loadDataGrid = () => (gridNs ??= import("@mui/x-data-grid"))

const DATA_GRID_ELEMENTS = new Set([
  "DataGrid",
  "GridActionsCellItem",
  "GridToolbar",
  "GridToolbarColumnsButton",
  "GridToolbarContainer",
  "GridToolbarDensitySelector",
  "GridToolbarExport",
  "GridToolbarFilterButton",
  "Toolbar",
  "ToolbarButton",
])

const cached: ElementsRecord = {}

const loadMuiElements: ElementsLoader = element => {
  if (!cached[element]) {
    cached[element] = DATA_GRID_ELEMENTS.has(element)
      ? lazyFrom(loadDataGrid, element, "muiElements")
      : lazyFrom(loadMui, element, "muiElements")
  }
  return cached[element]
}

export default loadMuiElements
```
After `npm run build`, check `@mui/x-data-grid` v9 exports: if `GridToolbar` was removed in v9, keep the name in `DATA_GRID_ELEMENTS` (it will surface a descriptive MissingElement panel) and note the rename (`Toolbar`) in the README breaking-changes section (Task 6).

`modules/mui/Icons.tsx`:
```tsx
import { lazyFrom } from "../../loaderUtils"

let iconsNs: Promise<any> | null = null
const loadIcons = () => (iconsNs ??= import("@mui/icons-material"))

const cached: ElementsRecord = {}

const loadMuiIcons: ElementsLoader = element => {
  if (!cached[element]) {
    cached[element] = lazyFrom(loadIcons, element, "muiIcons")
  }
  return cached[element]
}

export default loadMuiIcons
```

`modules/mui/Lab.tsx`:
```tsx
import { lazyFrom } from "../../loaderUtils"

let labNs: Promise<any> | null = null
const loadLab = () => (labNs ??= import("@mui/lab"))

const cached: ElementsRecord = {}

// Anything that left @mui/lab since v5 (pickers, TreeView, LoadingButton…)
// surfaces as a descriptive MissingElement panel rather than silently breaking.
const loadMuiLab: ElementsLoader = element => {
  if (!cached[element]) {
    cached[element] = lazyFrom(loadLab, element, "muiLab")
  }
  return cached[element]
}

export default loadMuiLab
```

Stubs so the build compiles (replaced in Task 5):

`modules/charts/Nivo.tsx`:
```tsx
const loadNivo: ElementsLoader = _element => undefined as any

export default loadNivo
```

`modules/dashboard/Grid.tsx`:
```tsx
const loadGrid: ElementsLoader = _element => undefined as any

export default loadGrid
```

- [ ] **Step 9: Build**

```bash
cd streamlit_elements_fluence/frontend && npm run build
```
Expected: success; `build/index-*.js` (+ chunk files for @mui/material, icons, x-data-grid if `chunks: OK`). Fix TS errors (they will be real API drift — e.g. `react-error-boundary` v6 prop names; consult the installed package's `index.d.ts`, not memory).

- [ ] **Step 10: Quick interactive check + commit**

```bash
cd ../..
SCRATCH=/private/tmp/claude-501/-Users-peterstasiw-Documents-visual-studio-streamlit-elements-fluence/e6ffd659-2e62-458a-a5d1-f3659a8bd60e/scratchpad
.venv/bin/pip install -e . --force-reinstall --quiet
cat > $SCRATCH/elements_t4_check.py <<'EOF'
import streamlit as st
from streamlit_elements_fluence import elements, mui

if "count" not in st.session_state:
    st.session_state.count = 0

def clicked():
    st.session_state.count += 1

with elements("t4"):
    mui.Button("Click me", variant="contained", onClick=clicked)
    mui.Typography(f"Count: {st.session_state.count}")

st.write("python sees count =", st.session_state.count)
EOF
.venv/bin/streamlit run $SCRATCH/elements_t4_check.py --server.headless true --server.port 8599 &
sleep 8
curl -s http://localhost:8599 >/dev/null && echo "server up"
kill %1
```
This is the first full round-trip of the new stack. If possible in the environment, verify a click increments the count in a browser; otherwise defer interactive verification to Task 7's checklist and note it.

```bash
git add -A && git commit -m "Frontend core: CCv2 renderer, theme from --st-* vars, error panels, MUI loaders"
```

---

### Task 5: Frontend charts (all Nivo 0.99 packages) and dashboard grid

**Files:**
- Rewrite: `streamlit_elements_fluence/frontend/src/modules/charts/Nivo.tsx`
- Rewrite: `streamlit_elements_fluence/frontend/src/modules/dashboard/Grid.tsx`
- Modify: `streamlit_elements_fluence/frontend/package.json`

**Interfaces:**
- Consumes: `lazyFrom` from Task 4.
- Produces: `nivo.<ChartName>` availability for every name in the registry below (Python side needs no change — `Nivo.__getattr__` passes any name through).

- [ ] **Step 1: Add Nivo + grid dependencies**

Add to `package.json` dependencies (then `npm install` — allowed: new deps — and commit the lockfile):

```json
"@nivo/bar": "^0.99.0",
"@nivo/boxplot": "^0.99.0",
"@nivo/bullet": "^0.99.0",
"@nivo/bump": "^0.99.0",
"@nivo/calendar": "^0.99.0",
"@nivo/chord": "^0.99.0",
"@nivo/circle-packing": "^0.99.0",
"@nivo/core": "^0.99.0",
"@nivo/funnel": "^0.99.0",
"@nivo/geo": "^0.99.0",
"@nivo/heatmap": "^0.99.0",
"@nivo/icicle": "^0.99.0",
"@nivo/line": "^0.99.0",
"@nivo/marimekko": "^0.99.0",
"@nivo/network": "^0.99.0",
"@nivo/parallel-coordinates": "^0.99.0",
"@nivo/pie": "^0.99.0",
"@nivo/polar-bar": "^0.99.0",
"@nivo/radar": "^0.99.0",
"@nivo/radial-bar": "^0.99.0",
"@nivo/sankey": "^0.99.0",
"@nivo/scatterplot": "^0.99.0",
"@nivo/stream": "^0.99.0",
"@nivo/sunburst": "^0.99.0",
"@nivo/swarmplot": "^0.99.0",
"@nivo/tree": "^0.99.0",
"@nivo/treemap": "^0.99.0",
"@nivo/voronoi": "^0.99.0",
"@nivo/waffle": "^0.99.0"
```

- [ ] **Step 2: Write the Nivo registry**

`modules/charts/Nivo.tsx` — one `lazyFrom` per Responsive export. **Before writing, list the actual exports** of each installed package (`grep -o 'Responsive[A-Za-z]*' node_modules/@nivo/<pkg>/dist/nivo-<pkg>.mjs | sort -u` or read its `.d.ts`) and include every `Responsive*` export. Expected registry (correct against reality, don't trust this list blindly):

```tsx
import { lazyFrom } from "../../loaderUtils"

const ns = (load: () => Promise<any>) => {
  let p: Promise<any> | null = null
  return () => (p ??= load())
}

const bar = ns(() => import("@nivo/bar"))
const boxplot = ns(() => import("@nivo/boxplot"))
const bullet = ns(() => import("@nivo/bullet"))
const bump = ns(() => import("@nivo/bump"))
const calendar = ns(() => import("@nivo/calendar"))
const chord = ns(() => import("@nivo/chord"))
const circlePacking = ns(() => import("@nivo/circle-packing"))
const funnel = ns(() => import("@nivo/funnel"))
const geo = ns(() => import("@nivo/geo"))
const heatmap = ns(() => import("@nivo/heatmap"))
const icicle = ns(() => import("@nivo/icicle"))
const line = ns(() => import("@nivo/line"))
const marimekko = ns(() => import("@nivo/marimekko"))
const network = ns(() => import("@nivo/network"))
const parallel = ns(() => import("@nivo/parallel-coordinates"))
const pie = ns(() => import("@nivo/pie"))
const polarBar = ns(() => import("@nivo/polar-bar"))
const radar = ns(() => import("@nivo/radar"))
const radialBar = ns(() => import("@nivo/radial-bar"))
const sankey = ns(() => import("@nivo/sankey"))
const scatterplot = ns(() => import("@nivo/scatterplot"))
const stream = ns(() => import("@nivo/stream"))
const sunburst = ns(() => import("@nivo/sunburst"))
const swarmplot = ns(() => import("@nivo/swarmplot"))
const tree = ns(() => import("@nivo/tree"))
const treemap = ns(() => import("@nivo/treemap"))
const voronoi = ns(() => import("@nivo/voronoi"))
const waffle = ns(() => import("@nivo/waffle"))

// element name -> [namespace loader, export name]
const registry: Record<string, [() => Promise<any>, string]> = {
  AreaBump: [bump, "ResponsiveAreaBump"],
  Bar: [bar, "ResponsiveBar"],
  BarCanvas: [bar, "ResponsiveBarCanvas"],
  BoxPlot: [boxplot, "ResponsiveBoxPlot"],
  Bullet: [bullet, "ResponsiveBullet"],
  Bump: [bump, "ResponsiveBump"],
  Calendar: [calendar, "ResponsiveCalendar"],
  CalendarCanvas: [calendar, "ResponsiveCalendarCanvas"],
  Chord: [chord, "ResponsiveChord"],
  ChordCanvas: [chord, "ResponsiveChordCanvas"],
  Choropleth: [geo, "ResponsiveChoropleth"],
  ChoroplethCanvas: [geo, "ResponsiveChoroplethCanvas"],
  // Backwards-compat typo aliases from 2.x:
  Chroropleth: [geo, "ResponsiveChoropleth"],
  ChroroplethCanvas: [geo, "ResponsiveChoroplethCanvas"],
  CirclePacking: [circlePacking, "ResponsiveCirclePacking"],
  CirclePackingCanvas: [circlePacking, "ResponsiveCirclePackingCanvas"],
  CirclePackingHtml: [circlePacking, "ResponsiveCirclePackingHtml"],
  Funnel: [funnel, "ResponsiveFunnel"],
  GeoMap: [geo, "ResponsiveGeoMap"],
  GeoMapCanvas: [geo, "ResponsiveGeoMapCanvas"],
  HeatMap: [heatmap, "ResponsiveHeatMap"],
  HeatMapCanvas: [heatmap, "ResponsiveHeatMapCanvas"],
  Icicle: [icicle, "ResponsiveIcicle"],
  Line: [line, "ResponsiveLine"],
  LineCanvas: [line, "ResponsiveLineCanvas"],
  Marimekko: [marimekko, "ResponsiveMarimekko"],
  Network: [network, "ResponsiveNetwork"],
  NetworkCanvas: [network, "ResponsiveNetworkCanvas"],
  ParallelCoordinates: [parallel, "ResponsiveParallelCoordinates"],
  ParallelCoordinatesCanvas: [parallel, "ResponsiveParallelCoordinatesCanvas"],
  Pie: [pie, "ResponsivePie"],
  PieCanvas: [pie, "ResponsivePieCanvas"],
  PolarBar: [polarBar, "ResponsivePolarBar"],
  PolarBarCanvas: [polarBar, "ResponsivePolarBarCanvas"],
  Radar: [radar, "ResponsiveRadar"],
  RadialBar: [radialBar, "ResponsiveRadialBar"],
  Sankey: [sankey, "ResponsiveSankey"],
  ScatterPlot: [scatterplot, "ResponsiveScatterPlot"],
  ScatterPlotCanvas: [scatterplot, "ResponsiveScatterPlotCanvas"],
  Stream: [stream, "ResponsiveStream"],
  Sunburst: [sunburst, "ResponsiveSunburst"],
  SwarmPlot: [swarmplot, "ResponsiveSwarmPlot"],
  SwarmPlotCanvas: [swarmplot, "ResponsiveSwarmPlotCanvas"],
  TimeRange: [calendar, "ResponsiveTimeRange"],
  Tree: [tree, "ResponsiveTree"],
  TreeCanvas: [tree, "ResponsiveTreeCanvas"],
  TreeMap: [treemap, "ResponsiveTreeMap"],
  TreeMapCanvas: [treemap, "ResponsiveTreeMapCanvas"],
  TreeMapHtml: [treemap, "ResponsiveTreeMapHtml"],
  Voronoi: [voronoi, "ResponsiveVoronoi"],
  Waffle: [waffle, "ResponsiveWaffle"],
  WaffleCanvas: [waffle, "ResponsiveWaffleCanvas"],
  WaffleHtml: [waffle, "ResponsiveWaffleHtml"],
}

const cached: ElementsRecord = {}

const loadNivo: ElementsLoader = element => {
  const entry = registry[element]
  if (!entry) return undefined as any
  if (!cached[element]) {
    cached[element] = lazyFrom(entry[0], entry[1], "chartNivo")
  }
  return cached[element]
}

export default loadNivo
```
Add every additional `Responsive*` export you find during the export audit (e.g. `ResponsiveIcicleHtml`, `ResponsiveBoxPlotCanvas` if they exist) with the obvious registry names.

- [ ] **Step 3: Write the dashboard Grid (React 19-safe)**

`modules/dashboard/Grid.tsx` — port; **`child.props` mutation is illegal in React 19**, use `cloneElement`:

```tsx
import React from "react"
import { Global } from "@emotion/react"
import { Responsive, WidthProvider } from "react-grid-layout"
import "react-grid-layout/css/styles.css"
import "react-resizable/css/styles.css"

const ResponsiveGridLayout = WidthProvider(Responsive)

const GridPlaceholderStyle = (
  <Global
    styles={{
      ".react-grid-item.react-grid-placeholder": {
        background: "transparent !important",
        border: "thin dashed grey !important",
        opacity: ".9 !important",
      },
    }}
  />
)

const Grid = ({ children, ...props }: { children: React.ReactNode } & Record<string, any>) => (
  <>
    {GridPlaceholderStyle}
    <ResponsiveGridLayout {...props}>
      {[children].flat().map(child => {
        if (React.isValidElement(child) && child.key != null) {
          const style = {
            ...((child.props as any).style ?? {}),
            height: "100%",
            width: "100%",
            boxSizing: "border-box" as const,
          }
          return (
            <div key={child.key}>
              {React.cloneElement(child as React.ReactElement<any>, { style })}
            </div>
          )
        }
        return child
      })}
    </ResponsiveGridLayout>
  </>
)

const elements: ElementsRecord = { Grid }
const loadGrid: ElementsLoader = element => elements[element]

export default loadGrid
```
react-grid-layout v2 checks: confirm `Responsive` + `WidthProvider` are still exported and the two CSS import paths exist (`ls node_modules/react-grid-layout/css/ node_modules/react-resizable/css/ 2>/dev/null`; RGL v2 may vendor resizable styles — if `react-resizable/css` is absent, check RGL v2's docs/dist for the equivalent and import that instead). If the v2 API is materially different (no WidthProvider), pin `react-grid-layout@^1.5.3` per the spec fallback and record it.

- [ ] **Step 4: Build, reinstall, commit**

```bash
cd streamlit_elements_fluence/frontend && npm run build && cd ../..
.venv/bin/pip install -e . --force-reinstall --quiet
```
Expected: build green. If `index-*.css` now exists (RGL CSS) and Task 3 omitted `css=`, add `css="index-*.css"` to `core/render.py` now.

```bash
git add -A && git commit -m "All Nivo 0.99 charts (incl BoxPlot/Tree/Icicle/PolarBar) + RGL dashboard grid"
```

---

### Task 6: Packaging, Makefile, README

**Files:**
- Modify: `pyproject.toml`, `MANIFEST.in` (verify template already covers assets; adjust only if wheel check fails)
- Create: `Makefile`
- Modify: `README.md`
- Modify: `.gitignore`

**Interfaces:**
- Produces: `make dist` → `dist/streamlit_elements_fluence-3.0.0-py3-none-any.whl` containing `frontend/build/**` and the in-package manifest.

- [ ] **Step 1: Makefile**

```make
.PHONY: frontend dist clean test

frontend:
	cd streamlit_elements_fluence/frontend && npm ci && npm run build

test:
	.venv/bin/pytest tests/ -q

dist: frontend test
	.venv/bin/python -m build

clean:
	rm -rf dist build streamlit_elements_fluence/frontend/build *.egg-info
```
Note `npm ci` — reproducible builds are the point.

- [ ] **Step 2: Build the wheel and verify contents**

```bash
make dist
unzip -l dist/streamlit_elements_fluence-3.0.0-py3-none-any.whl | grep -E "pyproject.toml|frontend/build|index-" | head
```
Expected: the wheel contains `streamlit_elements_fluence/pyproject.toml` AND `streamlit_elements_fluence/frontend/build/index-*.js` (+ chunks). If missing, fix `[tool.setuptools.package-data]`/`MANIFEST.in` following the template's generated versions (they are the reference), rebuild, re-verify.

- [ ] **Step 3: Fresh-venv install test**

```bash
SCRATCH=/private/tmp/claude-501/-Users-peterstasiw-Documents-visual-studio-streamlit-elements-fluence/e6ffd659-2e62-458a-a5d1-f3659a8bd60e/scratchpad
python3 -m venv $SCRATCH/elements_fresh_venv
$SCRATCH/elements_fresh_venv/bin/pip install --quiet dist/streamlit_elements_fluence-3.0.0-py3-none-any.whl streamlit==1.55.0
cat > $SCRATCH/elements_wheel_check.py <<'EOF'
import streamlit as st
from streamlit_elements_fluence import elements, mui

with elements("wheelcheck"):
    mui.Typography("wheel OK")
EOF
$SCRATCH/elements_fresh_venv/bin/streamlit run $SCRATCH/elements_wheel_check.py --server.headless true --server.port 8598 &
sleep 8
curl -s http://localhost:8598 >/dev/null && echo "server up"
kill %1
```
Expected: boots with no manifest/asset errors in server output. This proves an end user can `pip install` the wheel with no Node.

- [ ] **Step 4: README + .gitignore**

README: update the fork-notes section — CCv2 architecture (Streamlit ≥1.55 required, no iframe), build instructions (`make frontend` / `make dist`, `npm ci` warning), 3.0 breaking changes (Grid `size` API since MUI v9, removed `editor`/`media`/SwipeableViews/DataGridPro/`mui_license`, Nivo 0.79→0.99 prop changes: HeatMap data shape `{id, data:[{x,y}]}`, theme fonts under `theme.text`, any `GridToolbar`→`Toolbar` rename found in Task 4), new charts list (BoxPlot, Tree, Icicle, PolarBar, …), error-panel behavior, `event.Hotkey` now page-global.

`.gitignore`: ensure `.venv/`, `streamlit_elements_fluence/frontend/node_modules/` are ignored; ensure `streamlit_elements_fluence/frontend/build/` is **committed** (remove any ignore rule matching it — the template may gitignore it; we ship prebuilt assets in-repo per the spec).

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "Packaging: reproducible make dist, wheel-verified assets, README for 3.0"
```

---

### Task 7: Smoke-test app and full verification

**Files:**
- Create: `smoke_test_app.py`
- Modify: `Example.py` (remove editor/media usage, fix any changed Nivo props)

**Interfaces:**
- Consumes: everything.

- [ ] **Step 1: Write `smoke_test_app.py`**

```python
"""Smoke test for streamlit-elements-fluence 3.0 (CCv2).

Run: streamlit run smoke_test_app.py
Exercises every failure mode from the 0.x era: python callbacks, sync,
JS-only callbacks, DataGrid selection, new Nivo charts, grid drag/resize,
and the descriptive error panel.
"""
import json

import streamlit as st
from streamlit_elements_fluence import (
    JSCallback,
    dashboard,
    elements,
    lazy,
    mui,
    nivo,
    sync,
)

st.set_page_config(layout="wide")
st.title("streamlit-elements-fluence 3.0 smoke test")

if "clicks" not in st.session_state:
    st.session_state.clicks = 0
if "selection" not in st.session_state:
    st.session_state.selection = []

def on_click():
    st.session_state.clicks += 1

def on_selection(selection):
    st.session_state.selection = selection

# --- 1. Python callback round-trip -----------------------------------------
st.header("1. Button callback (Python)")
with elements("buttons"):
    mui.Button("Increment", variant="contained", onClick=on_click)
    mui.Typography(f"Clicked {st.session_state.clicks} times")
st.write("Python sees clicks =", st.session_state.clicks)
st.caption("PASS if two clicks in a row both count (trigger events aren't deduped).")

# --- 2. sync() two-way binding ----------------------------------------------
st.header("2. sync() text field")
with elements("synced"):
    # TextField onChange passes one arg (the event); store it whole, read
    # .target.value on the Python side. lazy() defers until the Flush click.
    mui.TextField(label="Synced", onChange=lazy(sync("typed_event")))
    mui.Button("Flush", onClick=sync())
ev = st.session_state.get("typed_event")
st.write("Python sees typed value =", ev["target"]["value"] if ev else None)

# --- 3. JS-only callback ------------------------------------------------------
st.header("3. JSCallback (no Python round-trip)")
with elements("jscb"):
    mui.Button("JS alert", onClick=JSCallback("alert('JSCallback works')"))

# --- 4. DataGrid selection callback ------------------------------------------
st.header("4. DataGrid row selection")
rows = [{"id": i, "name": f"Row {i}", "value": i * 10} for i in range(5)]
columns = [
    {"field": "id", "width": 70},
    {"field": "name", "width": 150},
    {"field": "value", "width": 100},
]
with elements("grid"):
    with mui.Box(sx={"height": 300}):
        mui.DataGrid(
            rows=rows,
            columns=columns,
            checkboxSelection=True,
            onRowSelectionModelChange=on_selection,
        )
st.write("Python sees selection =", st.session_state.selection)

# --- 5. Nivo charts incl. new types, custom fonts ----------------------------
st.header("5. Nivo charts (Bar, Line, BoxPlot, PolarBar) with theme.text fonts")
NIVO_THEME = {"text": {"fontSize": 14, "fontFamily": "Georgia, serif"}}
bar_data = [{"idx": k, "a": v} for k, v in [("x", 3), ("y", 7), ("z", 5)]]
box_data = [
    {"group": g, "value": v}
    for g in ("alpha", "beta")
    for v in (1.2, 2.1, 2.8, 3.3, 4.9, 2.2, 3.1)
]
polar_data = [{"id": s, "v1": 6, "v2": 3} for s in ("A", "B", "C")]
line_data = [{"id": "s", "data": [{"x": i, "y": i * i} for i in range(6)]}]

with elements("charts"):
    layout = [
        dashboard.Item("bar", 0, 0, 6, 2),
        dashboard.Item("line", 6, 0, 6, 2),
        dashboard.Item("box", 0, 2, 6, 2),
        dashboard.Item("polar", 6, 2, 6, 2),
    ]
    with dashboard.Grid(layout, rowHeight=140):
        with mui.Box(key="bar"):
            nivo.Bar(data=bar_data, keys=["a"], indexBy="idx", theme=NIVO_THEME,
                     margin={"top": 10, "right": 10, "bottom": 30, "left": 30})
        with mui.Box(key="line"):
            nivo.Line(data=line_data, theme=NIVO_THEME,
                      margin={"top": 10, "right": 10, "bottom": 30, "left": 30})
        with mui.Box(key="box"):
            nivo.BoxPlot(data=box_data, groupBy="group", value="value", theme=NIVO_THEME,
                         margin={"top": 10, "right": 10, "bottom": 30, "left": 30})
        with mui.Box(key="polar"):
            nivo.PolarBar(data=polar_data, keys=["v1", "v2"], indexBy="id", theme=NIVO_THEME)
st.caption("PASS if all four render, fonts are Georgia, drag/resize shows correct cursors.")

# --- 6. Descriptive error panel (opt-in: raises ElementsFrontendError) -------
st.header("6. Error panel")
if st.checkbox("Render a broken element (raises ElementsFrontendError)"):
    with elements("broken"):
        mui.Typography("This healthy sibling should still render")
        mui.DefinitelyNotARealComponent123(foo="bar")
```
**DataGrid selection caveat:** MUI X v8+ changed `onRowSelectionModelChange`'s first
argument from a plain id array to a model object `{type, ids}` where `ids` is a JS
`Set`. A `Set` JSON-stringifies to `{}`, so if `st.session_state.selection` arrives
empty, wrap the handler with a JSCallback that converts before sending — e.g.
`onRowSelectionModelChange=JSCallback("(model) => window.__els_sel(Array.from(model.ids))")`
is NOT the pattern; instead extend `getReplacer()` in `ElementsApp.tsx` to serialize
`Set`/`Map` instances as arrays (`if (value instanceof Set) return [...value]`) — that
fixes it for every callback, not just this one. Do that, rebuild, re-verify, and note
the model-object shape (`{type, ids: [...]}`) in the README.

Adjust any prop that Nivo 0.99 rejects (e.g. BoxPlot's exact `groupBy`/`value`/quantile props — check the installed package's TS types) until all four charts render.

- [ ] **Step 2: Update `Example.py`**

Read it; delete/replace any `editor.`, `media.`, `lazy("...")`-era, or Pro-DataGrid usage; fix HeatMap demo data to the 0.99 shape if present (`[{"id": row, "data": [{"x": col, "y": value}, …]}, …]`). Keep the rest.

- [ ] **Step 3: Run the full checklist**

```bash
.venv/bin/pytest tests/ -q                      # unit tests green
.venv/bin/streamlit run smoke_test_app.py       # interactive
```
Manual checklist (user in the loop — this is the point of the rewrite; ask the user to confirm in-browser):
1. Button: two consecutive clicks → count 2 (callbacks alive, no dedup loss).
2. sync(): typing + Flush updates Python value.
3. JS alert fires (JS-only channel).
4. DataGrid: selecting rows updates Python list; column menu opens styled (portal check); no watermark.
5. All 4 charts render, Georgia font visible, BoxPlot + PolarBar exist.
6. Grid drag/resize: correct cursors, no dead click zones after drop (the historical "funny cursor" regression).
7. Error checkbox: panel names `DefinitelyNotARealComponent123`, sibling Typography still visible, terminal shows `ElementsFrontendError` with the element stack.
8. Toggle Streamlit theme (settings → dark) → component follows.

- [ ] **Step 4: Commit**

```bash
git add -A && git commit -m "Smoke test app + Example.py updated for 3.0"
```

---

### Task 8: Update reporting_dashboard and install the new build

`reporting_dashboard/` is the user's gitignored test bed; changes there are not committed to this repo.

**Files:**
- Modify: `reporting_dashboard/src/mui_components.py`, `reporting_dashboard/pages/Evaluation_Results.py`, `reporting_dashboard/pages/Public_Demographics.py`, `reporting_dashboard/pages/Public_Demographics_Compare.py` (wherever the greps below hit)

- [ ] **Step 1: Update the 7 Grid call sites**

```bash
grep -rn "mui.Grid(" reporting_dashboard/ | grep -v ".venvnew"
```
For each: `mui.Grid(item=True, xs=A, md=B, ...)` → `mui.Grid(size={"xs": A, "md": B}, ...)`; container/spacing props unchanged. `xs=True` (grow) → `size="grow"`.

- [ ] **Step 2: Audit Nivo/MUI props in the dashboard**

```bash
grep -rn "nivo\.\|HeatMap\|fontSize\|theme=" reporting_dashboard/src/mui_components.py | head -40
```
Move any Nivo theme font keys under `"text": {...}`; fix HeatMap data shape if used; check `onSelectionModelChange` → `onRowSelectionModelChange` (renamed in MUI X ≥6), adapt to the v8+ selection model object (`{type, ids: [...]}` after the `getReplacer` Set fix from Task 7), and check any `GridToolbar` references per Task 4's audit.

- [ ] **Step 3: Install the wheel into the dashboard venv**

```bash
reporting_dashboard/.venvnew/bin/pip uninstall -y streamlit-elements-fluence
reporting_dashboard/.venvnew/bin/pip install dist/streamlit_elements_fluence-3.0.0-py3-none-any.whl
```
Then tell the user which pages were touched and ask them to run the dashboard themselves (it needs their DB/secrets; do NOT read secrets or run their app).

- [ ] **Step 4: Final commit + summary**

```bash
git add -A && git commit -m "3.0.0: CCv2 rewrite complete" --allow-empty
git log --oneline main..ccv2-rewrite
```
Report: what changed, the manual checklist status, and that merging `ccv2-rewrite` → `main` awaits the user's in-browser verification.
