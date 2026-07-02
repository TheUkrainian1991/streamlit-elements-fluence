import { lazyFrom } from "../../loaderUtils"

let iconsNs: Promise<any> | null = null
const loadIcons = () => (iconsNs ??= import("@mui/icons-material"))

const cached: ElementsRecord = {}

const loadMuiIcons: ElementsLoader = element => {
  if (!cached[element]) {
    cached[element] = lazyFrom(loadIcons, element, "muiIcons")
  }
  return cached[element]
}

export default loadMuiIcons
