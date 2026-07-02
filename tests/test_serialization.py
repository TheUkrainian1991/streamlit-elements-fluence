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
