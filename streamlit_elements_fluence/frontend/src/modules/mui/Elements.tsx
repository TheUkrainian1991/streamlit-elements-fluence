import { lazyFrom } from "../../loaderUtils"

// Resolve any @mui/material export by name (Grid, Button, …). The DataGrid
// family comes from @mui/x-data-grid. Namespace-lazy keeps one chunk per lib.
let muiNs: Promise<any> | null = null
const loadMui = () => (muiNs ??= import("@mui/material"))

let gridNs: Promise<any> | null = null
const loadDataGrid = () => (gridNs ??= import("@mui/x-data-grid"))

const DATA_GRID_ELEMENTS = new Set([
  "DataGrid",
  "GridActionsCellItem",
  "GridToolbar",
  "GridToolbarColumnsButton",
  "GridToolbarContainer",
  "GridToolbarDensitySelector",
  "GridToolbarExport",
  "GridToolbarFilterButton",
  "Toolbar",
  "ToolbarButton",
])

const cached: ElementsRecord = {}

const loadMuiElements: ElementsLoader = element => {
  if (!cached[element]) {
    cached[element] = DATA_GRID_ELEMENTS.has(element)
      ? lazyFrom(loadDataGrid, element, "muiElements")
      : lazyFrom(loadMui, element, "muiElements")
  }
  return cached[element]
}

export default loadMuiElements
