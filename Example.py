from streamlit_elements_fluence import elements, mui, JSCallback, extras

columns = [
    {"field": "id", "headerName": "ID", "width": 90},
    {"field": "firstName", "headerName": "First name", "width": 150, "editable": True},
    {
        "field": "lastName",
        "headerName": "Last name",
        "width": 150,
        "editable": True,
        # MUI X v7+ valueFormatter passes the raw cell value first (no more
        # `params.value`); see https://mui.com/x/migration/migration-data-grid-v6/
        "valueFormatter": JSCallback("""(value) => value ? value.toUpperCase() : ''"""),
    },
]

rows = [
    {"id": 1, "lastName": "Snow", "firstName": "Jon"},
    {"id": 2, "lastName": "Lannister", "firstName": "Cersei"},
    {"id": 3, "lastName": "Lannister", "firstName": "Jaime"},
]

with elements("an_example"):

    # DataGridPro requires a commercial MUI X license and the separate
    # @mui/x-data-grid-pro package, neither of which ship with this
    # component; use the community DataGrid with the built-in toolbar
    # instead (showToolbar is the v9-native replacement for the old
    # components={"Toolbar": ...} pattern).
    mui.DataGrid(
        columns=columns,
        rows=rows,
        autoHeight=True,
        showToolbar=True,
    )

    mui.Typography("Click me!", onClick=JSCallback("""(params) => {alert('Clicked!')}"""))

    extras.InnerHTML(html="""<div onClick="alert('Clicked!')"<b>Click me!</b></div>""")
