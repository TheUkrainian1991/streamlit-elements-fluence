import { useEffect, useRef } from "react"

const InnerHTML = ({ html, ...props }: { html: string } & Record<string, any>) => {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const node = ref.current
    if (!node) return
    node.innerHTML = html
    node.querySelectorAll("script").forEach(old => {
      const script = document.createElement("script")
      Array.from(old.attributes).forEach(attr => script.setAttribute(attr.name, attr.value))
      script.text = old.text
      old.replaceWith(script)
    })
  }, [html])

  return <div ref={ref} {...props} />
}

const elements: ElementsRecord = { InnerHTML }
const loadInnerHTML: ElementsLoader = element => elements[element]

export default loadInnerHTML
