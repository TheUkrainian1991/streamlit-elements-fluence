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


def test_dispatch_ignores_non_dict_payload(fake_session_state):
    from streamlit_elements_fluence.core.callback import ElementsCallbackManager

    got = {}
    mgr = ElementsCallbackManager("k")
    mgr.register(lambda value: got.update(value=value))

    # A literal JSON "null" bypasses object_hook entirely and decodes to
    # None, not a dict -- dispatch must return silently instead of raising.
    fake_session_state["k"] = _component_state(json.dumps(None))
    mgr.dispatch()
    assert got == {}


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
