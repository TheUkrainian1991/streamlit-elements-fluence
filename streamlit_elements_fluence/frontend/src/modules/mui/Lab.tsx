import { lazyFrom } from "../../loaderUtils"

let labNs: Promise<any> | null = null
const loadLab = () => (labNs ??= import("@mui/lab"))

const cached: ElementsRecord = {}

// Anything that left @mui/lab since v5 (pickers, TreeView, LoadingButton…)
// surfaces as a descriptive MissingElement panel rather than silently breaking.
const loadMuiLab: ElementsLoader = element => {
  if (!cached[element]) {
    cached[element] = lazyFrom(loadLab, element, "muiLab")
  }
  return cached[element]
}

export default loadMuiLab
