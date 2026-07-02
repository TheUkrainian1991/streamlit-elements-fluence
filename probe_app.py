"""Temporary probe app for Task 2: proves whether a Vite chunk produced by a
`React.lazy()` dynamic import actually resolves when served through
Streamlit's CCv2 component asset route (`/_stcore/bidi-components/...`).

Registers the component directly here since our package's __init__.py was
intentionally NOT replaced with the template's wrapper (see Task 1 findings).

Delete this file once the real component port lands (Task 4).
"""
import streamlit as st

probe = st.components.v2.component(
    "streamlit-elements-fluence.streamlit_elements_fluence",
    js="index-*.js",
    html='<div class="react-root"></div>',
    isolate_styles=False,
)


def on_events_change() -> None:
    st.session_state["chunk_result"] = st.session_state["probe"].events


probe(
    key="probe",
    data={},
    default={"events": None},
    on_events_change=on_events_change,
)
st.write("chunk trigger:", st.session_state.get("chunk_result", "<not fired>"))
