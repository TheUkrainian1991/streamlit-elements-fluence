from streamlit.components.v2 import component
from streamlit.errors import StreamlitAPIException

# Registered once at import time. Assets are resolved from the manifest in
# streamlit_elements_fluence/pyproject.toml (asset_dir = "frontend/build").
# NOTE: css= is omitted for now — the current frontend/build/ (from the Task 2
# probe) contains no CSS file, and a glob matching zero files raises. Add
# css="index-*.css" back once react-grid-layout CSS lands (Task 5).
try:
    render_component = component(
        "streamlit-elements-fluence.streamlit_elements_fluence",
        js="index-*.js",
        isolate_styles=False,
    )
except StreamlitAPIException:
    # `st.components.v2.component()` resolves file-backed js/css assets through
    # `get_bidi_component_manager()`. That function returns the Runtime's
    # singleton manager ONLY when a Streamlit Runtime is active; otherwise it
    # returns a brand-new, unregistered `BidiComponentManager` on every call
    # (see streamlit/components/v2/get_bidi_component_manager.py). Manifest
    # discovery (which reads asset_dir from pyproject.toml) only ever runs
    # against the Runtime's singleton, so outside a real `streamlit run`
    # process (e.g. under bare `pytest`) this registration always raises
    # StreamlitAPIException — there is no asset root to resolve the glob
    # against. This is a structural property of CCv2, not an ordering bug we
    # can fix by importing things differently.
    #
    # We swallow it here so that the pure-Python modules (core.callback,
    # core.frame, core.element) — which import this module transitively via
    # core.frame — stay importable under plain pytest. Under `streamlit run`,
    # a Runtime always exists before user code is imported, so registration
    # succeeds there and `render_component` is set normally.
    render_component = None
