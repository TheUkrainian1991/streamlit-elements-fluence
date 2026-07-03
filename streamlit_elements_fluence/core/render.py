import threading

from streamlit.components.v2 import component

_COMPONENT_NAME = "streamlit-elements-fluence.streamlit_elements_fluence"

_render_component = None
_register_lock = threading.Lock()


def render_component(**kwargs):
    """Mount the elements component, registering it on first use.

    Registration needs a live Streamlit runtime (manifest discovery happens
    there), so it can't run at import time — pytest imports this module too.
    """
    global _render_component
    if _render_component is None:
        with _register_lock:
            if _render_component is None:
                _render_component = component(
                    _COMPONENT_NAME,
                    js="index-*.js",
                    css="index-*.css",
                    isolate_styles=False,
                )
    return _render_component(**kwargs)
