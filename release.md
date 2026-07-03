# Release 3.0.0

`streamlit-elements-fluence` 3.0.0 is the fork's rewrite from the `original` branch onto Streamlit's Custom Components v2 protocol. The release removes the old iframe bridge, updates the frontend stack, refreshes the supported component set, and packages prebuilt frontend assets so normal Python installs do not need Node.js.

## Highlights

- Rebuilt the frontend on Streamlit CCv2 (`st.components.v2`) instead of the legacy `streamlit-component-lib` iframe bridge.
- Moved the frontend from Next.js to a Vite/React/TypeScript build based on Streamlit's component-template v2 layout.
- Mounted the component directly into the Streamlit app DOM with `isolate_styles=False`, so MUI and Nivo can follow Streamlit theme CSS variables.
- Reworked Python callback dispatch around CCv2 trigger values (`events`) instead of the old widget-registration monkey patch.
- Added frontend error boundaries and Python-side `ElementsFrontendError` messages with frame key, JavaScript message, stack, and component stack where available.
- Added reproducible packaging and build commands through `Makefile`, `pyproject.toml`, and wheel-verified frontend assets.
- Added `smoke_test_app.py` and focused unit coverage for serialization, callback dispatch, component registration, and CCv2 asset wiring.

## Requirements

- Python `>=3.9`
- Streamlit `>=1.55`
- Node.js and npm only when rebuilding the frontend from source

End users installing the wheel do not need Node.js or npm. Built JavaScript and CSS assets are included in the package under `streamlit_elements_fluence/frontend/build/`.

## Install

```sh
pip install streamlit-elements-fluence
```

For repository development:

```sh
make frontend   # npm ci + frontend build
make test       # pytest tests/ -q
make dist       # frontend + tests + python -m build
make clean      # remove build artifacts
```

`make frontend` uses `npm ci`, so the committed `package-lock.json` is the source of truth for frontend dependencies.

## Breaking Changes From 2.x

- The component no longer runs in an iframe. Code that depended on iframe behavior, iframe-specific CSS, or `window.parent` assumptions must be updated.
- `editor` and `media` modules were removed. Monaco editor and ReactPlayer are no longer bundled.
- `mui.DataGridPro` and `st.session_state.mui_license` were removed. Use `mui.DataGrid` from MUI X Community instead.
- MUI X upgraded to v9. `onRowSelectionModelChange` now receives a selection model object, serialized to Python as `{"type": "include"|"exclude", "ids": [...]}`, not a bare list of IDs.
- MUI's plain `mui.Grid` uses the v9 `size` prop, for example `size={"xs": 12, "md": 6}`. This does not affect `dashboard.Grid`.
- `SwipeableViews` and other MUI Lab widgets no longer shipped by upstream MUI Lab were removed.
- Nivo upgraded from 0.79 to 0.99. Some chart data/theme props changed upstream, including HeatMap data shape and global text styling under `theme.text`.
- `event.Hotkey` is now page-global rather than scoped to the individual `elements()` frame.
- Frontend render/evaluation errors now show an in-component error panel and are reported to Python as `ElementsFrontendError`.

## Components And Dependencies

### MUI

The release uses MUI v9 packages, including `@mui/material`, `@mui/icons-material`, `@mui/lab`, and `@mui/x-data-grid`. `GridToolbar` remains available alongside newer MUI X toolbar exports, but `showToolbar=True` is the preferred simple way to show the built-in DataGrid toolbar.

### Dashboard Grid

`dashboard.Grid` and `dashboard.Item` keep the existing Python API. Internally, `react-grid-layout` is pinned to `^1.5.x` because v2 removed the `WidthProvider` API this component uses.

### Nivo

Existing chart modules were upgraded to Nivo 0.99, and this release adds these chart wrappers:

- `BoxPlot`
- `Funnel`
- `Icicle`, `IcicleHtml`
- `Marimekko`
- `Network`, `NetworkCanvas`
- `ParallelCoordinates`, `ParallelCoordinatesCanvas`
- `PolarBar`
- `Tree`, `TreeCanvas`
- `Voronoi`

`@nivo/parallel-coordinates@0.99.0` currently ships without TypeScript declaration files upstream. Runtime usage works, but frontend development has a targeted type suppression for that package.

## Packaging Changes

- Replaced legacy `setup.py` / `setup.cfg` packaging with `pyproject.toml`.
- Added the package-local Streamlit component manifest at `streamlit_elements_fluence/pyproject.toml`.
- Included built frontend assets and the component manifest in wheels and sdists.
- Added `MANIFEST.in` coverage for `frontend/build`.
- Version is now `3.0.0` in root metadata, package manifest, and `streamlit_elements_fluence/version.py`.

The CCv2 component registration name is:

```text
streamlit-elements-fluence.streamlit_elements_fluence
```

Assets are served by Streamlit from:

```text
/_stcore/bidi-components/streamlit-elements-fluence.streamlit_elements_fluence/<asset>
```

## Examples And Smoke Testing

- `Example.py` was updated from `DataGridPro`/license usage to community `mui.DataGrid` with `showToolbar=True`.
- `smoke_test_app.py` exercises Python callbacks, lazy callback flushing, JavaScript callbacks, DataGrid selection, Nivo charts, dashboard drag/resize, error panels, theme following, and multi-frame callback isolation.

Manual browser checks are still recommended for drag/resize behavior, DataGrid popovers, dark-theme switching, JavaScript alerts, and chart rendering because the automated environment did not include browser automation.

## Validation Performed

The rewrite was verified with:

- Frontend typecheck and Vite production build.
- Python unit tests: `11 passed` after the final fix wave.
- Editable reinstall of `streamlit-elements-fluence==3.0.0`.
- `make dist`, producing wheel and sdist artifacts.
- Fresh-venv install of the built wheel with `streamlit==1.55.0`.
- Headless Streamlit boot checks for `smoke_test_app.py` and `Example.py`.
- HTTP 200 checks for the app shell, health endpoint, CCv2 entry chunk, CSS asset, MUI DataGrid chunk, and selected Nivo chunks.

## Known Follow-Ups

- Complete the manual browser checklist in `smoke_test_app.py` before treating interactive behavior as fully signed off.
- The emitted CSS asset is currently named `index-_hash_.css`; it is served correctly through the `index-*.css` glob, but the literal name is a cache-busting cosmetic issue.
- `Example.py` still contains a pre-existing malformed `InnerHTML` snippet. It does not block the CCv2 release but should be cleaned up separately.
