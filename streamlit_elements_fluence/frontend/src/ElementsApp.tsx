import React, { Suspense, useMemo } from "react"
import { ErrorBoundary } from "react-error-boundary"
import { jsx } from "@emotion/react"

import ElementsTheme from "./ElementsTheme"
import ElementsLoading from "./ElementsLoading"
import ErrorPanel, { ElementsErrorInfo } from "./ErrorPanel"

import loadGrid from "./modules/dashboard/Grid"
import loadHotkey from "./modules/events/Hotkey"
import loadHtml from "./modules/html/HTML"
import loadInterval from "./modules/events/Interval"
import loadMuiElements from "./modules/mui/Elements"
import loadMuiIcons from "./modules/mui/Icons"
import loadMuiLab from "./modules/mui/Lab"
import loadNivo from "./modules/charts/Nivo"
import loadInnerHTML from "./modules/extras/InnerHTML"

const loaders: ElementsLoaderRecord = {
  chartNivo: loadNivo,
  dashboardGrid: loadGrid,
  html: loadHtml,
  eventHotkey: loadHotkey,
  eventInterval: loadInterval,
  muiElements: loadMuiElements,
  muiIcons: loadMuiIcons,
  muiLab: loadMuiLab,
  extrasInnerHTML: loadInnerHTML,
}

export const getReplacer = () => {
  const seen = new WeakSet()
  return (key: string, value: any) => {
    if (key.startsWith("_") || value instanceof Window) return
    if (value instanceof Object && value !== null) {
      if (seen.has(value)) return
      seen.add(value)
    }
    // MUI X v9 selection models (and similar) carry `Set`/`Map` instances that
    // JSON.stringify would otherwise serialize as `{}`.
    if (value instanceof Set) return [...value]
    if (value instanceof Map) return Object.fromEntries(value)
    return value
  }
}

const render = (module: string, element: string, props: any, children: React.ReactNode[]) => {
  if (!loaders.hasOwnProperty(module)) {
    throw new Error(`Module "${module}" does not exist`)
  }
  const loadedElement = loaders[module](element)
  if (loadedElement === undefined) {
    throw new Error(`Element "${element}" does not exist in module "${module}"`)
  }
  if (props.direct) {
    return loadedElement
  }
  return jsx(loadedElement, props, ...children)
}

const toErrorInfo = (error: any, componentStack?: string): ElementsErrorInfo => ({
  message: error?.message ?? String(error),
  stack: error?.stack,
  componentStack,
})

const ElementBoundary = ({ send, frameKey, children }: {
  send: ElementsSend
  frameKey: string
  children: React.ReactNode
}) => (
  <ErrorBoundary
    fallbackRender={({ error }) => <ErrorPanel error={toErrorInfo(error, (error as any)?.__componentStack)} />}
    onError={(error, info) => {
      ;(error as any).__componentStack = info.componentStack ?? undefined
      console.error(`[streamlit-elements:${frameKey}]`, error, info.componentStack)
      send({ error: toErrorInfo(error, info.componentStack ?? undefined) })
    }}
  >
    {children}
  </ErrorBoundary>
)

const ElementsApp = ({ js, send, frameKey, themeElement }: {
  js: string
  send: ElementsSend
  frameKey: string
  themeElement: Element
}) => {
  window.lazyData = window.lazyData ?? {}

  const { children, evalError } = useMemo(() => {
    try {
      const body = `"use strict";return(${js});`
      const result = new Function("render", "send", "window", body)(render, send, window)
      return { children: [result].flat(), evalError: null as any }
    } catch (error: any) {
      console.error(`[streamlit-elements:${frameKey}] eval error`, error)
      send({ error: toErrorInfo(error) })
      return { children: [] as React.ReactNode[], evalError: error }
    }
  }, [js])  // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <ElementsTheme themeElement={themeElement}>
      <Suspense fallback={<ElementsLoading />}>
        {evalError ? (
          <ErrorPanel error={toErrorInfo(evalError)} />
        ) : (
          children.map((child, i) => (
            <ElementBoundary key={i} send={send} frameKey={frameKey}>
              {child}
            </ElementBoundary>
          ))
        )}
      </Suspense>
    </ElementsTheme>
  )
}

export default ElementsApp
