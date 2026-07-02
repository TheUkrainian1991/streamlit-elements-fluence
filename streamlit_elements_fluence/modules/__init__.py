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
