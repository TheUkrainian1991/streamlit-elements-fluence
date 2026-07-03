const panelStyle: React.CSSProperties = {
  border: "1px solid var(--st-red-color, #d33)",
  borderRadius: "0.5rem",
  padding: "0.75rem 1rem",
  margin: "0.25rem 0",
  color: "var(--st-text-color, inherit)",
  background: "var(--st-red-background-color, rgba(221,51,51,0.08))",
  fontFamily: "var(--st-font, sans-serif)",
  fontSize: "0.85rem",
  overflowX: "auto",
}

export type ElementsErrorInfo = {
  message: string
  stack?: string
  componentStack?: string
}

const ErrorPanel = ({ error }: { error: ElementsErrorInfo }) => (
  <div style={panelStyle}>
    <strong>Streamlit Elements — frontend error</strong>
    <div style={{ margin: "0.5rem 0" }}>{error.message}</div>
    {error.componentStack && (
      <details open>
        <summary>Element stack (which element failed)</summary>
        <pre style={{ whiteSpace: "pre-wrap" }}>{error.componentStack.trim()}</pre>
      </details>
    )}
    {error.stack && (
      <details>
        <summary>JS stack</summary>
        <pre style={{ whiteSpace: "pre-wrap" }}>{error.stack}</pre>
      </details>
    )}
    <div style={{ opacity: 0.7, marginTop: "0.5rem" }}>
      This usually means an invalid prop or data value was passed from Python.
    </div>
  </div>
)

export default ErrorPanel
