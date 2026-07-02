import {
  FrontendRenderer,
  FrontendRendererArgs,
} from "@streamlit/component-v2-lib";
import { lazy, StrictMode, Suspense } from "react";
import { createRoot, Root } from "react-dom/client";

/**
 * Temporary probe entry point for Task 2 (CCv2 chunk-loading go/no-go check).
 *
 * `LazyProbe` is imported via `React.lazy()`/dynamic `import()` so Vite emits
 * it as a separate chunk (verify with `ls build/`). If Streamlit's CCv2 asset
 * route can serve that chunk to the browser, the probe component mounts and
 * fires a trigger back to Python via `setTriggerValue`.
 *
 * Overwritten by the real component port in Task 4.
 */
const LazyProbe = lazy(() => import("./LazyProbe"));

export type ProbeStateShape = {
  events: string;
};

// Handle the possibility of multiple instances of the component to keep track
// of the React roots for each component instance.
const reactRoots: WeakMap<FrontendRendererArgs["parentElement"], Root> =
  new WeakMap();

const ProbeRoot: FrontendRenderer<ProbeStateShape> = (args) => {
  const { parentElement, setTriggerValue } = args;

  // Get the react-root div from the parentElement that we defined in our
  // `st.components.v2.component` call in Python.
  const rootElement = parentElement.querySelector(".react-root");

  if (!rootElement) {
    throw new Error("Unexpected: React root element not found");
  }

  // Check to see if we already have a React root for this component instance.
  let reactRoot = reactRoots.get(parentElement);
  if (!reactRoot) {
    // If we don't, create a new root for the React application using the React
    // DOM API.
    // @see https://react.dev/reference/react-dom/client/createRoot
    reactRoot = createRoot(rootElement);
    reactRoots.set(parentElement, reactRoot);
  }

  // Render/re-render the React application into the root using the React DOM
  // API. `LazyProbe` only mounts once its chunk has been fetched over the
  // network, which is exactly what this probe needs to observe.
  reactRoot.render(
    <StrictMode>
      <Suspense fallback={<div>loading chunk…</div>}>
        <LazyProbe
          onReady={() => setTriggerValue("events", "chunk-loaded")}
        />
      </Suspense>
    </StrictMode>,
  );

  // Return a function to cleanup the React application in the Streamlit
  // component lifecycle.
  return () => {
    const reactRoot = reactRoots.get(parentElement);

    if (reactRoot) {
      reactRoot.unmount();
      reactRoots.delete(parentElement);
    }
  };
};

export default ProbeRoot;
