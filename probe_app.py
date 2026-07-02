"""Temporary probe app for Task 1: verifies the CCv2 template scaffold
(package.pyproject manifest + Vite build) registers and mounts correctly
from this repo. Registers the component directly here since our package's
__init__.py was intentionally NOT replaced with the template's wrapper.

Delete this file once the real component port lands.
"""
import streamlit as st

demo = st.components.v2.component(
    "streamlit-elements-fluence.streamlit_elements_fluence",
    js="index-*.js",
    html='<div class="react-root"></div>',
)

result = demo(
    name="probe",
    key="probe",
    default={"num_clicks": 0},
    data={"name": "probe"},
)
st.write(result)
