import { StrictMode } from "react"
import { createRoot, Root } from "react-dom/client"
import { FrontendRenderer, FrontendState } from "@streamlit/component-v2-lib"

import ElementsApp, { getReplacer } from "./ElementsApp"

interface ElementsData {
  js?: string
}

interface ElementsState extends FrontendState {
  events: string
}

type Entry = { root: Root; container: HTMLDivElement }
const roots = new WeakMap<HTMLElement | ShadowRoot, Entry>()

const render: FrontendRenderer<ElementsState, ElementsData> = component => {
  const { data, key, parentElement, setTriggerValue } = component

  let entry = roots.get(parentElement)
  if (!entry) {
    const container = document.createElement("div")
    container.className = "stelements-root"
    parentElement.appendChild(container)
    entry = { root: createRoot(container), container }
    roots.set(parentElement, entry)
  }

  const send: ElementsSend = payload => {
    setTriggerValue("events", JSON.stringify(payload, getReplacer()))
  }

  entry.root.render(
    <StrictMode>
      <ElementsApp
        js={data?.js ?? "[]"}
        send={send}
        frameKey={key ?? "elements"}
        themeElement={entry.container}
      />
    </StrictMode>
  )

  return () => {
    const e = roots.get(parentElement)
    if (e) {
      e.root.unmount()
      e.container.remove()
      roots.delete(parentElement)
    }
  }
}

export default render
