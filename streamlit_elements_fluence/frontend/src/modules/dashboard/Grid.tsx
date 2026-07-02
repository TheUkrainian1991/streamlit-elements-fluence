import React from "react"
import { Global } from "@emotion/react"
import { Responsive, WidthProvider } from "react-grid-layout"
import "react-grid-layout/css/styles.css"
import "react-resizable/css/styles.css"

// react-grid-layout is pinned to ^1.5.3 (not the 0.99-line's paired ^2.x) —
// v2 drops the `WidthProvider` HOC entirely in favor of a `useContainerWidth`
// hook + explicit `width` prop, a materially different API from the template.
// See task-5-report.md for the full audit; 1.5.3 keeps Responsive +
// WidthProvider and both CSS import paths intact.
const ResponsiveGridLayout = WidthProvider(Responsive)

const GridPlaceholderStyle = (
  <Global
    styles={{
      ".react-grid-item.react-grid-placeholder": {
        background: "transparent !important",
        border: "thin dashed grey !important",
        opacity: ".9 !important",
      },
    }}
  />
)

const Grid = ({ children, ...props }: { children: React.ReactNode } & Record<string, any>) => (
  <>
    {GridPlaceholderStyle}
    <ResponsiveGridLayout {...props}>
      {[children].flat().map(child => {
        if (React.isValidElement(child) && child.key != null) {
          const style = {
            ...((child.props as any).style ?? {}),
            height: "100%",
            width: "100%",
            boxSizing: "border-box" as const,
          }
          return (
            <div key={child.key}>
              {React.cloneElement(child as React.ReactElement<any>, { style })}
            </div>
          )
        }
        return child
      })}
    </ResponsiveGridLayout>
  </>
)

const elements: ElementsRecord = { Grid }
const loadGrid: ElementsLoader = element => elements[element]

export default loadGrid
