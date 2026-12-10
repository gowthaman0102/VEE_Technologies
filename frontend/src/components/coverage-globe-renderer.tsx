"use client";

import { useEffect, type RefObject } from "react";
import Globe, { type GlobeMethods, type GlobeProps } from "react-globe.gl";

type Props = GlobeProps & {
  instanceRef: RefObject<GlobeMethods | undefined>;
  onMounted: () => void;
};

export default function CoverageGlobeRenderer({ instanceRef, onMounted, ...props }: Props) {
  // Cached textures can finish while the lazy subtree is still being committed.
  // The child's imperative handle is available by the time this effect runs.
  useEffect(onMounted, [onMounted]);
  return <Globe {...props} ref={instanceRef} onGlobeReady={onMounted} />;
}
