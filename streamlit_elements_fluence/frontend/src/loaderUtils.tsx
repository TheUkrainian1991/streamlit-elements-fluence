import React from "react"

// A render-time throw so missing elements surface in the ErrorPanel with a
// precise message instead of a blank component.
export const MissingElement = (module: string, element: string): React.ComponentType<any> => {
  return () => {
    throw new Error(`Element "${element}" does not exist in module "${module}"`)
  }
}

// Build a React.lazy component that resolves a named export from a lazily
// imported namespace. `load` returns the module namespace promise.
export const lazyFrom = (
  load: () => Promise<any>,
  name: string,
  module: string,
): React.ComponentType<any> =>
  React.lazy(() =>
    load().then(ns => ({
      default: (ns[name] ?? MissingElement(module, name)) as React.ComponentType<any>,
    }))
  )
