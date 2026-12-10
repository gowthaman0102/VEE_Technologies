"use client";

import { useEffect, useRef } from "react";

/** Replay a scoped CSS entrance only when the caller accepts a new value. */
export function useArrival<T extends HTMLElement>(token: string | number | null, playOnMount = false) {
  const element = useRef<T>(null);
  const previous = useRef<string | number | null>(playOnMount ? null : token);
  useEffect(() => {
    const node = element.current;
    if (previous.current !== token && node && token !== null) {
      node.removeAttribute("data-arrived");
      void node.offsetWidth;
      node.setAttribute("data-arrived", "");
    }
    previous.current = token;
  }, [token]);
  return element;
}
