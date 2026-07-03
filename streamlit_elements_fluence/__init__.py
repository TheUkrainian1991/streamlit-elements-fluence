from streamlit_elements_fluence.core.frame import new_frame as _new_frame
from streamlit_elements_fluence.core.exceptions import *
from streamlit_elements_fluence.modules import *
from streamlit_elements_fluence.version import __version__
from streamlit_elements_fluence.core.jscallback import JSCallback

_REMOVED_IN_3_0 = {"editor", "media"}


def __getattr__(name: str):
    if name in _REMOVED_IN_3_0:
        raise AttributeError(
            f"'{name}' was removed in streamlit-elements-fluence 3.0 "
            "(Monaco editor and media player are no longer bundled)."
        )
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def elements(key: str) -> None:
    """Create a Streamlit Elements frame."""
    return _new_frame(key)
