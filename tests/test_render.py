import pytest


@pytest.fixture(autouse=True)
def reset_registration(monkeypatch):
    import streamlit_elements_fluence.core.render as render
    monkeypatch.setattr(render, "_render_component", None)


def test_component_registered_exactly_once_and_kwargs_delegated(monkeypatch):
    import streamlit_elements_fluence.core.render as render

    calls = {"register": 0, "mounts": []}

    def fake_component(name, **kwargs):
        calls["register"] += 1
        assert name == "streamlit-elements-fluence.streamlit_elements_fluence"
        assert kwargs == {"js": "index-*.js", "css": "index-*.css", "isolate_styles": False}

        def mount(**mount_kwargs):
            calls["mounts"].append(mount_kwargs)
            return "mounted"

        return mount

    monkeypatch.setattr(render, "component", fake_component)

    r1 = render.render_component(data={"js": "[]"}, key="a")
    r2 = render.render_component(data={"js": "[]"}, key="b")

    assert calls["register"] == 1
    assert r1 == r2 == "mounted"
    assert calls["mounts"][0]["key"] == "a"
    assert calls["mounts"][1]["key"] == "b"
