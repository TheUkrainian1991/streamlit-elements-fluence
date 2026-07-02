from streamlit.components.v2 import component

# Assets are resolved from the manifest in streamlit_elements_fluence/pyproject.toml
# (asset_dir = "frontend/build").
# NOTE: css= is omitted for now — the current frontend/build/ (from the Task 2
# probe) contains no CSS file, and a glob matching zero files raises. Add
# css="index-*.css" back once react-grid-layout CSS lands (Task 5).
_COMPONENT_NAME = "streamlit-elements-fluence.streamlit_elements_fluence"

_render_component = None


def render_component(**kwargs):
    """Mount the elements component, registering it on first use.

    Registration needs a live Streamlit runtime (manifest discovery happens
    there), so it can't run at import time — pytest imports this module too.
    """
    global _render_component
    if _render_component is None:
        _render_component = component(
            _COMPONENT_NAME,
            js="index-*.js",
            isolate_styles=False,
        )
    return _render_component(**kwargs)
