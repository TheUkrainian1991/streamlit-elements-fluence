"""Smoke test for streamlit-elements-fluence 3.0 (CCv2).

Run: streamlit run smoke_test_app.py
Exercises every failure mode from the 0.x era: python callbacks, sync,
JS-only callbacks, DataGrid selection, new Nivo charts, grid drag/resize,
and the descriptive error panel.
"""
import streamlit as st
from streamlit_elements_fluence import (
    JSCallback,
    dashboard,
    elements,
    lazy,
    mui,
    nivo,
    sync,
)

st.set_page_config(layout="wide")
st.title("streamlit-elements-fluence 3.0 smoke test")

if "clicks" not in st.session_state:
    st.session_state.clicks = 0
if "selection" not in st.session_state:
    st.session_state.selection = []

def on_click():
    st.session_state.clicks += 1

def on_selection(selection):
    # MUI X v9's onRowSelectionModelChange sends a model object
    # {"type": "include"|"exclude", "ids": [...]} (the ids Set is converted
    # to an array by getReplacer() in ElementsApp.tsx). Store whatever
    # arrives as-is -- st.write below handles both list and dict shapes.
    st.session_state.selection = selection

# --- 1. Python callback round-trip -----------------------------------------
st.header("1. Button callback (Python)")
with elements("buttons"):
    mui.Button("Increment", variant="contained", onClick=on_click)
    mui.Typography(f"Clicked {st.session_state.clicks} times")
st.write("Python sees clicks =", st.session_state.clicks)
st.caption("PASS if two clicks in a row both count (trigger events aren't deduped).")

# --- 2. sync() two-way binding ----------------------------------------------
st.header("2. sync() text field")
with elements("synced"):
    # TextField onChange passes one arg (the event); store it whole, read
    # .target.value on the Python side. lazy() defers until the Flush click.
    mui.TextField(label="Synced", onChange=lazy(sync("typed_event")))
    mui.Button("Flush", onClick=sync())
ev = st.session_state.get("typed_event")
st.write("Python sees typed value =", ev["target"]["value"] if ev else None)

# --- 3. JS-only callback ------------------------------------------------------
st.header("3. JSCallback (no Python round-trip)")
with elements("jscb"):
    mui.Button("JS alert", onClick=JSCallback("alert('JSCallback works')"))

# --- 4. DataGrid selection callback ------------------------------------------
st.header("4. DataGrid row selection")
rows = [{"id": i, "name": f"Row {i}", "value": i * 10} for i in range(5)]
columns = [
    {"field": "id", "width": 70},
    {"field": "name", "width": 150},
    {"field": "value", "width": 100},
]
with elements("grid"):
    with mui.Box(sx={"height": 300}):
        mui.DataGrid(
            rows=rows,
            columns=columns,
            checkboxSelection=True,
            onRowSelectionModelChange=on_selection,
        )
st.write("Python sees selection =", st.session_state.selection)
st.caption(
    "PASS if selecting rows updates the value above with a "
    "{'type': ..., 'ids': [...]} model (not an empty object)."
)

# --- 5. Nivo charts incl. new types, custom fonts ----------------------------
st.header("5. Nivo charts (Bar, Line, BoxPlot, PolarBar) with theme.text fonts")
NIVO_THEME = {"text": {"fontSize": 14, "fontFamily": "Georgia, serif"}}
bar_data = [{"idx": k, "a": v} for k, v in [("x", 3), ("y", 7), ("z", 5)]]
box_data = [
    {"group": g, "value": v}
    for g in ("alpha", "beta")
    for v in (1.2, 2.1, 2.8, 3.3, 4.9, 2.2, 3.1)
]
polar_data = [{"id": s, "v1": 6, "v2": 3} for s in ("A", "B", "C")]
line_data = [{"id": "s", "data": [{"x": i, "y": i * i} for i in range(6)]}]

with elements("charts"):
    layout = [
        dashboard.Item("bar", 0, 0, 6, 2),
        dashboard.Item("line", 6, 0, 6, 2),
        dashboard.Item("box", 0, 2, 6, 2),
        dashboard.Item("polar", 6, 2, 6, 2),
    ]
    with dashboard.Grid(layout, rowHeight=140):
        with mui.Box(key="bar"):
            nivo.Bar(data=bar_data, keys=["a"], indexBy="idx", theme=NIVO_THEME,
                     margin={"top": 10, "right": 10, "bottom": 30, "left": 30})
        with mui.Box(key="line"):
            nivo.Line(data=line_data, theme=NIVO_THEME,
                      margin={"top": 10, "right": 10, "bottom": 30, "left": 30})
        with mui.Box(key="box"):
            nivo.BoxPlot(data=box_data, groupBy="group", value="value", theme=NIVO_THEME,
                         margin={"top": 10, "right": 10, "bottom": 30, "left": 30})
        with mui.Box(key="polar"):
            nivo.PolarBar(data=polar_data, keys=["v1", "v2"], indexBy="id", theme=NIVO_THEME)
st.caption("PASS if all four render, fonts are Georgia, drag/resize shows correct cursors.")

# --- 6. Descriptive error panel (opt-in: raises ElementsFrontendError) -------
st.header("6. Error panel")
if st.checkbox("Render a broken element (raises ElementsFrontendError)"):
    with elements("broken"):
        mui.Typography("This healthy sibling should still render")
        mui.DefinitelyNotARealComponent123(foo="bar")

# --- 7. Multi-frame isolation -------------------------------------------------
st.header("7. Multi-frame isolation")
st.caption(
    "Regression test for shared `window.lazyData`: frame mf_a stashes lazy "
    "text via its own Flush button, frame mf_b is an unrelated counter. "
    "PASS if clicking mf_b's button does NOT flush or lose mf_a's pending "
    "lazy text, and mf_a's own Flush delivers it to "
    "st.session_state.mf_a_event."
)
if "mf_b_clicks" not in st.session_state:
    st.session_state.mf_b_clicks = 0

def on_mf_b_click():
    st.session_state.mf_b_clicks += 1

with elements("mf_a"):
    mui.TextField(label="A", onChange=lazy(sync("mf_a_event")))
    mui.Button("A: Flush", onClick=sync())

with elements("mf_b"):
    mui.Button("B: increment (should NOT flush A)", onClick=on_mf_b_click)

mf_a_event = st.session_state.get("mf_a_event")
st.write(
    "Python sees mf_a typed value =",
    mf_a_event["target"]["value"] if mf_a_event else None,
)
st.write("Python sees mf_b_clicks =", st.session_state.mf_b_clicks)
