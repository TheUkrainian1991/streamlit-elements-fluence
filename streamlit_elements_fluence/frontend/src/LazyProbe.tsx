import { FC, ReactElement, useEffect } from "react";

export type LazyProbeProps = {
  onReady: () => void;
};

/**
 * Temporary probe component for Task 2 (CCv2 chunk-loading go/no-go check).
 *
 * This module is dynamically imported from `index.tsx` via `React.lazy()` so
 * that Vite emits it as a separate build chunk. If the chunk loads and
 * mounts, `onReady` fires, which the caller wires to `setTriggerValue` so the
 * Python side can observe that the lazily-loaded chunk actually executed.
 *
 * Deleted once the real component port lands (Task 4).
 */
const LazyProbe: FC<LazyProbeProps> = ({ onReady }): ReactElement => {
  useEffect(() => {
    onReady();
  }, [onReady]);

  return <div data-testid="lazy-probe">LAZY CHUNK LOADED</div>;
};

export default LazyProbe;
