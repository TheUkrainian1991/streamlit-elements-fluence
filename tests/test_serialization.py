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
    # Lazy data is namespaced per frame key, not a shared global bucket.
    assert 'window.lazyData["k"]' in repr(el)


def test_lazy_callback_serializes_into_frame_bucket(fake_session_state):
    from streamlit_elements_fluence.core.frame import ElementsFrame
    from streamlit_elements_fluence.core.callback import ElementsCallback

    frame = ElementsFrame("mf_a")
    cb = ElementsCallback(lambda value: None)
    cb.lazy()
    frame._callback_manager.register(cb)
    serialized = repr(cb)

    bucket = 'window.lazyData["mf_a"]'
    assert serialized.startswith("(value)=>{")
    assert f"{bucket}={{...{bucket}," in serialized
    assert "send(" not in serialized


def test_different_frame_managers_use_own_lazy_buckets(fake_session_state):
    from streamlit_elements_fluence.core.callback import ElementsCallbackManager

    mgr_a = ElementsCallbackManager("mf_a")
    mgr_b = ElementsCallbackManager("mf_b")

    cb_a = mgr_a.register(lambda value: None)
    cb_b = mgr_b.register(lambda value: None)

    assert 'window.lazyData["mf_a"]' in repr(cb_a)
    assert 'window.lazyData["mf_b"]' in repr(cb_b)
    # Each callback only references its own frame's bucket.
    assert 'window.lazyData["mf_b"]' not in repr(cb_a)
    assert 'window.lazyData["mf_a"]' not in repr(cb_b)


def test_underscore_props_stripped(fake_session_state):
    from streamlit_elements_fluence.core.frame import ElementsFrame
    from streamlit_elements_fluence.core.element import Element

    frame = ElementsFrame("k")
    el = Element(frame, "muiElements", "Collapse")
    el(in_=True)
    assert '"in":true' in repr(el)
