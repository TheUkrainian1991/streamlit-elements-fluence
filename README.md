# Streamlit Elements with Fluence Enhancements (3.0, CCv2)

This package builds on the elegant and incredibly useful "Streamlit Elements" (<https://github.com/okld/streamlit-elements>). The "enhancements" are not so elegant but have proved to be useful in our application. The enhancements are:

* Call JavaScript callbacks. This can be useful for example when defining a "valueFormatter" for a DataGrid.

* Display a legacy mix of HTML and `<script>` tags using `<InnerHTML>`, see <https://github.com/christo-pr/dangerously-set-html-content-v1>

## 3.0: rewritten on Streamlit's new component protocol (CCv2)

Version 3.0 is a full rewrite of the frontend on Streamlit's **Custom Components v2**
("CCv2") API instead of the legacy `streamlit-component-lib` iframe bridge. There is
no iframe anymore: the component mounts directly into the app's DOM and shares
Streamlit's own theme.

### Requirements

* **`streamlit>=1.55`** — CCv2 (`st.components.v2`) was not available in earlier
  Streamlit releases and this package will not work with them.
* Python `>=3.9`.
* Node.js + npm are only needed if you're building the frontend yourself (see
  below). End users installing the wheel from PyPI need neither Node nor npm —
  the built JS/CSS assets ship inside the wheel.

### Installation

```sh
pip install streamlit-elements-fluence
```

### Building the frontend from source

If you're working on this repo (not just installing it), use the `Makefile`:

```sh
make frontend   # cd streamlit_elements_fluence/frontend && npm ci && npm run build
make test       # .venv/bin/pytest tests/ -q
make dist       # frontend + test, then python -m build -> dist/*.whl, dist/*.tar.gz
make clean      # remove build/, dist/, the frontend build/, and *.egg-info
```

`make frontend` runs `npm ci`, not `npm install` — it installs exactly what's
pinned in `streamlit_elements_fluence/frontend/package-lock.json` for
reproducible builds. If `npm ci` fails, the lockfile is out of sync with
`package.json` and needs to be regenerated (`npm install` once, then commit
the updated lockfile) rather than worked around.

The built assets under `streamlit_elements_fluence/frontend/build/` are
committed to the repository so that `pip install` (from sdist or wheel) never
needs Node/npm — only `streamlit>=1.55` at runtime.

### Breaking changes from 2.x

* **No more iframe / `streamlit-component-lib`.** The component is CCv2-based
  (`st.components.v2`). If you were relying on iframe-specific behavior
  (styling the surrounding `<iframe>`, `window.parent` tricks, etc.) that no
  longer applies.
* **`editor` and `media` modules removed.** The Monaco code/diff editor and
  the `ReactPlayer`-based media player are no longer bundled.
  `from streamlit_elements_fluence import editor` (or `media`) now raises a
  clear `AttributeError` explaining the removal instead of failing silently.
* **`mui.DataGridPro` and `st.session_state.mui_license` removed.** The MUI X
  Pro/licensed data grid is gone; use `mui.DataGrid` (MUI X Community,
  `@mui/x-data-grid` v9) instead. There is no license key to set anymore.
* **`SwipeableViews` removed** along with the other MUI Lab widgets that MUI
  itself has dropped upstream. `mui.lab.*` now only exposes what
  `@mui/lab` v9 actually ships.
* **`GridToolbar` is not renamed.** Both `GridToolbar` (legacy) and the new
  `Toolbar`/`ToolbarButton` components exist side by side in
  `@mui/x-data-grid` v9 — no code changes needed there if you were already
  using `mui.GridToolbar`.
* **DataGrid row-selection callback payload shape changed.** MUI X v9's
  `onRowSelectionModelChange` now passes a selection *model object*, not a
  bare array of IDs. The frontend serializes the underlying JS `Set` as a
  plain array, so your Python callback receives:
  ```python
  {"type": "include", "ids": [1, 2, 3]}
  ```
  (`type` is `"include"` or `"exclude"`, `ids` is a list) — not a bare list of
  IDs as in 2.x. Update any callback signature that consumed the old shape.
* **`dashboard.Grid` layout API is unchanged** for callers. Internally,
  `react-grid-layout` is pinned to `^1.5.x` (v2 of that library dropped the
  `WidthProvider` HOC this component relies on), but `dashboard.Item` /
  `dashboard.Grid` usage in your app code doesn't change.
* **MUI's plain `Grid` layout component (`mui.Grid`, not `dashboard.Grid`)
  uses the new `size` prop.** MUI v9's `<Grid>` replaced the old
  `item xs={6} md={4}` boolean/breakpoint props with a single
  `size={{ xs: 6, md: 4 }}` prop (or `size=6` for a single breakpoint). Update
  any `mui.Grid` usage accordingly — this does not affect `dashboard.Grid`.
* **Nivo upgraded 0.79 → 0.99.** Several chart prop shapes changed upstream,
  most notably:
  * `HeatMap` data is now `[{"id": "row", "data": [{"x": "col", "y": 1}, ...]}]`
    instead of the old flat/matrix shape.
  * Chart `theme.fonts`/label styling moved under `theme.text` (e.g.
    `theme={"text": {"fontSize": 11}}` instead of top-level font keys).
  * Check each chart's `theme`/`data` props against the
    [Nivo 0.99 docs](https://nivo.rocks/) if you're porting a 2.x app —
    the exact shape depends on the chart type.
  * `@nivo/parallel-coordinates@0.99.0` ships without TypeScript type
    declarations upstream (a packaging bug in that release); it still works
    fine at runtime, this only affects type-checking if you're developing the
    frontend itself.
* **Errors now render as in-component panels instead of crashing the app
  or failing silently.** Both eval-time (bad element tree) and render-time
  (a widget throwing) errors are caught on the frontend and displayed as a
  descriptive error panel inside the `elements()` frame that raised them, and
  are also raised on the Python side as `ElementsFrontendError` — with the
  element frame's key and the JS message/stack included — so `except
  ElementsFrontendError:` (or an uncaught traceback, if you don't catch it)
  tells you exactly which `elements(...)` block and what error occurred.
* **`event.Hotkey` is now page-global**, not scoped to the frame it's
  declared in. A hotkey registered inside one `elements()` block will fire
  regardless of which part of the page has focus (subject to the same
  `bindInputs`/`overrideDefault` options as before).

### New Nivo charts

In addition to the charts available in 2.x, this release adds: `BoxPlot`,
`Funnel`, `Icicle` (+ `IcicleHtml`), `Marimekko`, `Network` (+
`NetworkCanvas`), `ParallelCoordinates` (+ `ParallelCoordinatesCanvas`),
`PolarBar`, `Tree` (+ `TreeCanvas`), and `Voronoi` — see `nivo.<ChartName>` for
each.

### Example

```python
import streamlit as st
from streamlit_elements_fluence import elements, mui, JSCallback, extras

columns = [
    {"field": "id", "headerName": "ID", "width": 90},
    {"field": "firstName", "headerName": "First name", "width": 150, "editable": True},
    {
        "field": "lastName",
        "headerName": "Last name",
        "width": 150,
        "editable": True,
        "valueFormatter": JSCallback("""(params) => {return params.value ? params.value.toUpperCase() : ''}"""),
    },
]

rows = [
    {"id": 1, "lastName": "Snow", "firstName": "Jon"},
    {"id": 2, "lastName": "Lannister", "firstName": "Cersei"},
    {"id": 3, "lastName": "Lannister", "firstName": "Jaime"},
]

with elements("an_example"):

    mui.DataGrid(
        columns=columns,
        rows=rows,
        autoHeight=True,
    )

    mui.Typography("Click me!", onClick=JSCallback("""(params) => {alert('Clicked!')}"""))

    extras.InnerHTML(html="""<div onClick="alert('Clicked!')"<b>Click me!</b></div>""")
```

Notes:

* You need to import `extras` for `InnerHTML` and `JSCallback` for JavaScript
  callbacks.

* You can use `JSCallback` to define, for example, a value formatter. This
  formatter changes the lastName value to upper case before display.

* You can also use `JSCallback` to define a click handler (or anything else)
  on an element such as Typography. JSCallback is only really useful if you
  need to return a value from the callback. Otherwise it would be simpler to
  write the callback in Python.

* `InnerHTML` can be used to display anything, do anything given a lump of
  HTML containing embedded JavaScript. This is not clean but can be useful
  for integrating legacy or 3rd party code.

* `Example.py` in this repo has been updated for the 3.0 rewrite: it now uses
  `mui.DataGrid` with `showToolbar=True` (the v9-native replacement for the
  old `components={"Toolbar": ...}` pattern) instead of the removed
  `DataGridPro`/`mui_license` APIs above.

______________________________________________________________________________________________________
Original README follows (describes upstream `streamlit-elements` 2.x; the
"Breaking changes from 2.x" section above documents where this fork's
behavior now differs — most notably `editor`, `media`, `SwipeableViews`, and
`DataGridPro`/`mui_license` mentioned below no longer exist in this fork):
______________________________________________________________________________________________________

✨ Streamlit Elements &nbsp; [![GitHub][github_badge]][github_link] [![PyPI][pypi_badge]][pypi_link]
=====================

Create a draggable and resizable dashboard in Streamlit, featuring Material UI widgets, Monaco editor (Visual Studio Code), Nivo charts, and more!

Demo
----

[![Open in Streamlit][share_badge]][share_link]

[![Preview][share_video]][share_link]

[share_badge]: https://static.streamlit.io/badges/streamlit_badge_black_white.svg
[share_link]: https://share.streamlit.io/okld/streamlit-gallery/main?p=elements
[share_video]: https://github.com/okld/streamlit-elements/raw/main/demo.gif

[github_badge]: https://badgen.net/badge/icon/GitHub?icon=github&color=black&label
[github_link]: https://github.com/okld/streamlit-elements

[pypi_badge]: https://badgen.net/pypi/v/streamlit-elements?icon=pypi&color=black&label
[pypi_link]: https://pypi.org/project/streamlit-elements


Getting started
---------------

### 1. Introduction

Streamlit Elements is a component that gives you the tools to compose beautiful applications with Material UI widgets, Monaco, Nivo charts, and more.
It also includes a feature to create draggable and resizable dashboards.

#### Installation

```sh
pip install streamlit-elements==0.1.*
```

**Caution**: It is recommended to pin the version to `0.1.*`. Future versions might introduce breaking API changes.

#### Available elements and objects

Here is a list of elements and objects you can import in your app:

Element   | Description
:--------:|:-----------
elements  | Create a frame where elements will be displayed.
dashboard | Build a draggable and resizable dashboard.
mui       | Material UI (MUI) widgets and icons.
html      | HTML objects.
nivo      | Nivo chart library.
sync      | Callback to synchronize Streamlit's session state with elements events data.
lazy      | Defer a callback call until another non-lazy callback is called.
extras    | Fork-only additions: `InnerHTML` (fork enhancement, see above).

> **Fork note:** `editor` (Monaco) and `media` (media player) listed in the
> upstream docs below were removed in this fork's 3.0 release — see
> "Breaking changes from 2.x" above.

#### Caution

- A few Material UI widgets may not work as expected (ie. modal dialogs and snackbars).
- Using many element frames can significantly impact your app's performance. Try to gather elements in few frames at most.

---

### 2. Display elements

#### 2.1. Create an element with a child

```python
# First, import the elements you need

from streamlit_elements import elements, mui, html

# Create a frame where Elements widgets will be displayed.
#
# Elements widgets will not render outside of this frame.
# Native Streamlit widgets will not render inside this frame.
#
# elements() takes a key as parameter.
# This key can't be reused by another frame or Streamlit widget.

with elements("new_element"):

    # Let's create a Typography element with "Hello world" as children.
    # The first step is to check Typography's documentation on MUI:
    # https://mui.com/components/typography/
    #
    # Here is how you would write it in React JSX:
    #
    # <Typography>
    #   Hello world
    # </Typography>

    mui.Typography("Hello world")
```
- MUI Typography: https://mui.com/components/typography/

---

#### 2.2. Create an element with multiple children

```python
with elements("multiple_children"):

    # You have access to Material UI icons using: mui.icon.IconNameHere
    #
    # Multiple children can be added in a single element.
    #
    # <Button>
    #   <EmojiPeople />
    #   <DoubleArrow />
    #   Hello world
    # </Button>

    mui.Button(
        mui.icon.EmojiPeople,
        mui.icon.DoubleArrow,
        "Button with multiple children"
    )

    # You can also add children to an element using a 'with' statement.
    #
    # <Button>
    #   <EmojiPeople />
    #   <DoubleArrow />
    #   <Typography>
    #     Hello world
    #   </Typography>
    # </Button>

    with mui.Button:
        mui.icon.EmojiPeople()
        mui.icon.DoubleArrow()
        mui.Typography("Button with multiple children")
```
- MUI button: https://mui.com/components/buttons/
- MUI icons: https://mui.com/components/material-icons/

---

#### 2.3. Create an element with nested children

```python
with elements("nested_children"):

    # You can nest children using multiple 'with' statements.
    #
    # <Paper>
    #   <Typography>
    #     <p>Hello world</p>
    #     <p>Goodbye world</p>
    #   </Typography>
    # </Paper>

    with mui.Paper:
        with mui.Typography:
            html.p("Hello world")
            html.p("Goodbye world")
```
- MUI paper: https://mui.com/components/paper/

---

#### 2.4. Add properties to an element

```python
with elements("properties"):

    # You can add properties to elements with named parameters.
    #
    # To find all available parameters for a given element, you can
    # refer to its related documentation on mui.com for MUI widgets,
    # on https://microsoft.github.io/monaco-editor/ for Monaco editor,
    # and so on.
    #
    # <Paper elevation={3} variant="outlined" square>
    #   <TextField label="My text input" defaultValue="Type here" variant="outlined" />
    # </Paper>

    with mui.Paper(elevation=3, variant="outlined", square=True):
        mui.TextField(
            label="My text input",
            defaultValue="Type here",
            variant="outlined",
        )

    # If you must pass a parameter which is also a Python keyword, you can append an
    # underscore to avoid a syntax error.
    #
    # <Collapse in />

    mui.Collapse(in_=True)

    # mui.collapse(in=True)
    # > Syntax error: 'in' is a Python keyword:
```
- MUI text field: https://mui.com/components/text-fields/

---

#### 2.5. Apply custom CSS styles

##### 2.5.1. Material UI elements

```python
with elements("style_mui_sx"):

    # For Material UI elements, use the 'sx' property.
    #
    # <Box
    #   sx={{
    #     bgcolor: 'background.paper',
    #     boxShadow: 1,
    #     borderRadius: 2,
    #     p: 2,
    #     minWidth: 300,
    #   }}
    # >
    #   Some text in a styled box
    # </Box>

    mui.Box(
        "Some text in a styled box",
        sx={
            "bgcolor": "background.paper",
            "boxShadow": 1,
            "borderRadius": 2,
            "p": 2,
            "minWidth": 300,
        }
    )
```
- MUI's **sx** property: https://mui.com/system/the-sx-prop/

##### 2.5.2. Other elements

```python
with elements("style_elements_css"):

    # For any other element, use the 'css' property.
    #
    # <div
    #   css={{
    #     backgroundColor: 'hotpink',
    #     '&:hover': {
    #         color: 'lightgreen'
    #     }
    #   }}
    # >
    #   This has a hotpink background
    # </div>

    html.div(
        "This has a hotpink background",
        css={
            "backgroundColor": "hotpink",
            "&:hover": {
                "color": "lightgreen"
            }
        }
    )
```
- Emotion's **css** property: https://emotion.sh/docs/css-prop#object-styles

---

### 3. Callbacks

#### 3.1. Retrieve an element's data

```python
import streamlit as st

with elements("callbacks_retrieve_data"):

    # Some element allows executing a callback on specific event.
    #
    # const [name, setName] = React.useState("")
    # const handleChange = (event) => {
    #   // You can see here that a text field value
    #   // is stored in event.target.value
    #   setName(event.target.value)
    # }
    #
    # <TextField
    #   label="Input some text here"
    #   onChange={handleChange}
    # />

    # Initialize a new item in session state called "my_text"
    if "my_text" not in st.session_state:
        st.session_state.my_text = ""

    # When text field changes, this function will be called.
    # To know which parameters are passed to the callback,
    # you can refer to the element's documentation.
    def handle_change(event):
        st.session_state.my_text = event.target.value

    # Here we display what we have typed in our text field
    mui.Typography(st.session_state.my_text)

    # And here we give our 'handle_change' callback to the 'onChange'
    # property of the text field.
    mui.TextField(label="Input some text here", onChange=handle_change)
```
- MUI text field event: https://mui.com/components/text-fields/#uncontrolled-vs-controlled
- MUI text field API: https://mui.com/api/text-field/

---

#### 3.2. Synchronize a session state item with an element event using sync()

```python
with elements("callbacks_sync"):

    # If you just want to store callback parameters into Streamlit's session state
    # like above, you can also use the special function sync().
    #
    # When an onChange event occurs, the callback is called with an event data object
    # as argument. In the example below, we are synchronizing that event data object with
    # the session state item 'my_event'.
    #
    # If an event passes more than one parameter, you can synchronize as many session state item
    # as needed like so:
    # >>> sync("my_first_param", "my_second_param")
    #
    # If you want to ignore the first parameter of an event but keep synchronizing the second,
    # pass None to sync:
    # >>> sync(None, "second_parameter_to_keep")

    from streamlit_elements import sync

    if "my_event" not in st.session_state:
        st.session_state.my_event = None

    if st.session_state.my_event is not None:
        text = st.session_state.my_event.target.value
    else:
        text = ""

    mui.Typography(text)
    mui.TextField(label="Input some text here", onChange=sync("my_event"))
```

---

#### 3.3. Avoid too many reloads with lazy()

```python
with elements("callbacks_lazy"):

    # With the two first examples, each time you input a letter into the text field,
    # the callback is invoked but the whole app is reloaded as well.
    #
    # To avoid reloading the whole app on every input, you can wrap your callback with
    # lazy(). This will defer the callback invocation until another non-lazy callback
    # is invoked. This can be useful to implement forms.

    from streamlit_elements import lazy

    if "first_name" not in st.session_state:
        st.session_state.first_name = None
        st.session_state.last_name = None

    if st.session_state.first_name is not None:
        first_name = st.session_state.first_name.target.value
    else:
        first_name = "John"

    if st.session_state.last_name is not None:
        last_name = st.session_state.last_name.target.value
    else:
        last_name = "Doe"

    def set_last_name(event):
        st.session_state.last_name = event

    # Display first name and last name
    mui.Typography("Your first name: ", first_name)
    mui.Typography("Your last name: ", last_name)

    # Lazily synchronize onChange with first_name and last_name state.
    # Inputting some text won't synchronize the value yet.
    mui.TextField(label="First name", onChange=lazy(sync("first_name")))

    # You can also pass regular python functions to lazy().
    mui.TextField(label="Last name", onChange=lazy(set_last_name))

    # Here we give a non-lazy callback to onClick using sync().
    # We are not interested in getting onClick event data object,
    # so we call sync() with no argument.
    #
    # You can use either sync() or a regular python function.
    # As long as the callback is not wrapped with lazy(), its invocation will
    # also trigger every other defered callbacks.
    mui.Button("Update first namd and last name", onClick=sync())
```

---

#### 3.4. Invoke a callback when a sequence is pressed using event.Hotkey()

> **Fork note (3.0):** `event.Hotkey` is now **page-global** rather than
> scoped to the `elements()` frame it's declared in — it fires no matter
> which part of the page has focus, subject to the same `bindInputs`/
> `overrideDefault` options shown below.

```python
with elements("callbacks_hotkey"):

    # Invoke a callback when a specific hotkey sequence is pressed.
    #
    # For more information regarding sequences syntax and supported keys,
    # go to Mousetrap's project page linked below.
    #
    # /!\ Hotkeys work if you don't have focus on Streamlit Elements's frame /!\
    # /!\ As with other callbacks, this reruns the whole app /!\

    from streamlit_elements import event

    def hotkey_pressed():
        print("Hotkey pressed")

    event.Hotkey("g", hotkey_pressed)

    # If you want your hotkey to work even in text fields, set bind_inputs to True.
    event.Hotkey("h", hotkey_pressed, bindInputs=True)
    mui.TextField(label="Try pressing 'h' while typing some text here.")

    # If you want to override default hotkeys (ie. ctrl+f to search in page),
    # set overrideDefault to True.
    event.Hotkey("ctrl+f", hotkey_pressed, overrideDefault=True)
```
- Mousetrap: https://craig.is/killing/mice
- Github page: https://github.com/ccampbell/mousetrap

---

#### 3.5. Invoke a callback periodically using event.Interval()

```python
with elements("callbacks_interval"):

    # Invoke a callback every n seconds.
    #
    # /!\ As with other callbacks, this reruns the whole app /!\

    def call_every_second():
        print("Hello world")

    event.Interval(1, call_every_second)
```

---

### 4. Draggable and resizable dashboard

```python
with elements("dashboard"):

    # You can create a draggable and resizable dashboard using
    # any element available in Streamlit Elements.

    from streamlit_elements import dashboard

    # First, build a default layout for every element you want to include in your dashboard

    layout = [
        # Parameters: element_identifier, x_pos, y_pos, width, height, [item properties...]
        dashboard.Item("first_item", 0, 0, 2, 2),
        dashboard.Item("second_item", 2, 0, 2, 2, isDraggable=False, moved=False),
        dashboard.Item("third_item", 0, 2, 1, 1, isResizable=False),
    ]

    # Next, create a dashboard layout using the 'with' syntax. It takes the layout
    # as first parameter, plus additional properties you can find in the GitHub links below.

    with dashboard.Grid(layout):
        mui.Paper("First item", key="first_item")
        mui.Paper("Second item (cannot drag)", key="second_item")
        mui.Paper("Third item (cannot resize)", key="third_item")

    # If you want to retrieve updated layout values as the user move or resize dashboard items,
    # you can pass a callback to the onLayoutChange event parameter.

    def handle_layout_change(updated_layout):
        # You can save the layout in a file, or do anything you want with it.
        # You can pass it back to dashboard.Grid() if you want to restore a saved layout.
        print(updated_layout)

    with dashboard.Grid(layout, onLayoutChange=handle_layout_change):
        mui.Paper("First item", key="first_item")
        mui.Paper("Second item (cannot drag)", key="second_item")
        mui.Paper("Third item (cannot resize)", key="third_item")
```
- Dashboard item properties: https://github.com/react-grid-layout/react-grid-layout#grid-item-props
- Dashboard grid properties (Streamlit Elements uses the Responsive grid layout):
  - https://github.com/react-grid-layout/react-grid-layout#grid-layout-props
  - https://github.com/react-grid-layout/react-grid-layout#responsive-grid-layout-props

---

### 5. Other third-party elements

#### 5.1. Monaco code and diff editor

> **Removed in this fork's 3.0 release.** `from streamlit_elements_fluence
> import editor` now raises `AttributeError`. The example below documents the
> upstream `streamlit-elements` 2.x API only.

```python
with elements("monaco_editors"):

    # Streamlit Elements embeds Monaco code and diff editor that powers Visual Studio Code.
    # You can configure editor's behavior and features with the 'options' parameter.
    #
    # Streamlit Elements uses an unofficial React implementation (GitHub links below for
    # documentation).

    from streamlit_elements import editor

    if "content" not in st.session_state:
        st.session_state.content = "Default value"

    mui.Typography("Content: ", st.session_state.content)

    def update_content(value):
        st.session_state.content = value

    editor.Monaco(
        height=300,
        defaultValue=st.session_state.content,
        onChange=lazy(update_content)
    )

    mui.Button("Update content", onClick=sync())

    editor.MonacoDiff(
        original="Happy Streamlit-ing!",
        modified="Happy Streamlit-in' with Elements!",
        height=300,
    )
```
- Monaco examples and properties: https://github.com/suren-atoyan/monaco-react
- Code editor options: https://microsoft.github.io/monaco-editor/api/interfaces/monaco.editor.IStandaloneEditorConstructionOptions.html
- Diff editor options: https://microsoft.github.io/monaco-editor/api/interfaces/monaco.editor.IStandaloneDiffEditorConstructionOptions.html
- Monaco project page: https://microsoft.github.io/monaco-editor/

---

#### 5.2. Nivo charts

```python
with elements("nivo_charts"):

    # Streamlit Elements includes 45 dataviz components powered by Nivo.

    from streamlit_elements import nivo

    DATA = [
        { "taste": "fruity", "chardonay": 93, "carmenere": 61, "syrah": 114 },
        { "taste": "bitter", "chardonay": 91, "carmenere": 37, "syrah": 72 },
        { "taste": "heavy", "chardonay": 56, "carmenere": 95, "syrah": 99 },
        { "taste": "strong", "chardonay": 64, "carmenere": 90, "syrah": 30 },
        { "taste": "sunny", "chardonay": 119, "carmenere": 94, "syrah": 103 },
    ]

    with mui.Box(sx={"height": 500}):
        nivo.Radar(
            data=DATA,
            keys=[ "chardonay", "carmenere", "syrah" ],
            indexBy="taste",
            valueFormat=">-.2f",
            margin={ "top": 70, "right": 80, "bottom": 40, "left": 80 },
            borderColor={ "from": "color" },
            gridLabelOffset=36,
            dotSize=10,
            dotColor={ "theme": "background" },
            dotBorderWidth=2,
            motionConfig="wobbly",
            legends=[
                {
                    "anchor": "top-left",
                    "direction": "column",
                    "translateX": -50,
                    "translateY": -40,
                    "itemWidth": 80,
                    "itemHeight": 20,
                    "itemTextColor": "#999",
                    "symbolSize": 12,
                    "symbolShape": "circle",
                    "effects": [
                        {
                            "on": "hover",
                            "style": {
                                "itemTextColor": "#000"
                            }
                        }
                    ]
                }
            ],
            theme={
                "background": "#FFFFFF",
                "textColor": "#31333F",
                "tooltip": {
                    "container": {
                        "background": "#FFFFFF",
                        "color": "#31333F",
                    }
                }
            }
        )
```
- Nivo charts: https://nivo.rocks/
- Github page: https://github.com/plouc/nivo

---

#### 5.3. Media player

> **Removed in this fork's 3.0 release.** `from streamlit_elements_fluence
> import media` now raises `AttributeError`. The example below documents the
> upstream `streamlit-elements` 2.x API only.

```python
with elements("media_player"):

    # Play video from many third-party sources: YouTube, Facebook, Twitch,
    # SoundCloud, Streamable, Vimeo, Wistia, Mixcloud, DailyMotion and Kaltura.
    #
    # This element is powered by ReactPlayer (GitHub link below).

    from streamlit_elements import media

    media.Player(url="https://www.youtube.com/watch?v=iik25wqIuFo", controls=True)
```
- ReactPlayer properties: https://github.com/cookpete/react-player#props
