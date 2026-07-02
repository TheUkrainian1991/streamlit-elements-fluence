import { useMemo } from "react"
import { ThemeProvider, createTheme } from "@mui/material/styles"

// Build an MUI theme from Streamlit's injected --st-* CSS variables so the
// component follows the app theme (light/dark/custom) without the v1 theme prop.
//
// Note: the CCv2 theme variable set (see @streamlit/component-v2-lib's
// StreamlitTheme type) has no dedicated dark/light flag (no `--st-base`
// variable exists), so we keep the luminance heuristic on the background
// color to infer MUI's palette mode.
const readVar = (el: Element, name: string): string | undefined => {
  const v = getComputedStyle(el as HTMLElement).getPropertyValue(name).trim()
  return v || undefined
}

const isDark = (bg: string | undefined): boolean => {
  if (!bg) return false
  const m = bg.match(/#([0-9a-f]{6})/i)
  if (!m) return false
  const n = parseInt(m[1], 16)
  const lum = 0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)
  return lum < 128
}

const ElementsTheme = ({ themeElement, children }: {
  themeElement: Element
  children: React.ReactNode
}) => {
  // Read the CSS vars on every render (cheap getComputedStyle calls) so the
  // memo below can key off their actual values instead of the (stable)
  // themeElement ref, which never changes and previously made the theme
  // freeze at first render even when the Streamlit theme was switched live.
  const primary = readVar(themeElement, "--st-primary-color")
  const background = readVar(themeElement, "--st-background-color")
  const paper = readVar(themeElement, "--st-secondary-background-color")
  const text = readVar(themeElement, "--st-text-color")

  const theme = useMemo(() => {
    const fallback = createTheme()

    return createTheme({
      palette: {
        mode: isDark(background) ? "dark" : "light",
        primary: { main: primary ?? fallback.palette.primary.main },
        secondary: { main: primary ?? fallback.palette.primary.main },
        background: {
          default: background ?? fallback.palette.background.default,
          paper: paper ?? fallback.palette.background.paper,
        },
        text: { primary: text ?? fallback.palette.text.primary },
      },
    })
  }, [primary, background, paper, text])

  return <ThemeProvider theme={theme}>{children}</ThemeProvider>
}

export default ElementsTheme
