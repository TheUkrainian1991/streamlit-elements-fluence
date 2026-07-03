import inspect
import json
import re

from streamlit import session_state
from typing import Callable

from streamlit_elements_fluence.core.exceptions import ElementsFrontendError

CALLBACK_KEY = f"{__name__}.elements_callback_manager"
FORBIDDEN_PARAM_CHAR_RE = re.compile("\\W+")


class ElementsCallbackManager:
    __slots__ = ("_callbacks", "_key")

    def __init__(self, key):
        self._callbacks = {}
        self._key = key

        # Initialize callbacks store.
        if CALLBACK_KEY not in session_state:
            session_state[CALLBACK_KEY] = {}

        # Register a callback for a given element_key.
        session_state[CALLBACK_KEY][key] = self

    def register(self, callback):
        if isinstance(callback, Callable):
            callback = ElementsCallback(callback)

        # Callback IDs are composed of the frame's key and their index
        # in the callbacks dictionary. The index is padded make sure
        # every callback ID has the same length. This is used to order
        # for call ordering.
        callback_id = f"{self._key}{len(self._callbacks):08}"
        self._callbacks[callback_id] = callback.callback
        callback.serialize(callback_id, self._key)

        return callback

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

        # json.loads uses object_hook, so any JSON *object* comes back as an
        # ElementsCallbackData (a dict subclass) and isinstance(..., dict) is
        # still True. A top-level non-object payload (e.g. "null" or "42")
        # bypasses object_hook entirely and arrives as None/int/etc; ignore it.
        if not isinstance(frontend_data, dict):
            return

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


class ElementsCallback:
    __slots__ = ("_callback", "_serialized", "_lazy", "_params")

    def __init__(self, callback, params=None):
        self._callback = callback
        self._serialized = "()=>{}"
        self._lazy = False

        if params is not None:
            self._params = params
        else:
            # If no params specified, get them from callback's signature
            self._params = _get_parameters(callback)

        # Make sure params don't contain forbidden characters.
        self._params = tuple(FORBIDDEN_PARAM_CHAR_RE.sub("", key) for key in self._params)

    @property
    def callback(self):
        return self._callback

    def lazy(self):
        self._lazy = True

    def serialize(self, callback_id, frame_key):
        params = ",".join(self._params)
        data = f"{json.dumps(callback_id)}:{{{params}}}"

        # Lazy data is namespaced per frame so that flushing one frame's
        # pending lazy data (e.g. a "Flush" button click) can never pick up
        # -- or silently drop -- another frame's unrelated lazy data sitting
        # in a shared bucket.
        bucket = f"window.lazyData[{json.dumps(frame_key)}]"

        if self._lazy:
            # When widget changes, store data in this frame's bucket.
            self._serialized = f"({params})=>{{{bucket}={{...{bucket},{data}}};}}"
        else:
            # When widget changes, send data and this frame's lazy data to
            # Streamlit. Lazy data is cleared once sent.
            self._serialized = f"({params})=>{{send({{...{bucket},{data}}});{bucket}={{}};}}"

    def __repr__(self):
        return self._serialized


class ElementsCallbackData(dict):
    __slots__ = ()

    def __getattr__(self, value):
        return self.__getitem__(value)


def _get_parameters(function):
    return (
        name
        for name, parameter in inspect.signature(function).parameters.items()
        if parameter.kind == parameter.POSITIONAL_OR_KEYWORD
    )
