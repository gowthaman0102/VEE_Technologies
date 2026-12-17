"use client";
import { useEffect, useRef } from "react";

const dialogs: HTMLElement[] = [];
let originalOverflow = "";

export function useDialogFocus<T extends HTMLElement>(open: boolean) {
  const ref = useRef<T>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (!open || !dialog) return;
    const opener = document.activeElement;
    if (dialogs.length === 0) originalOverflow = document.body.style.overflow;
    dialogs.push(dialog);
    document.body.style.overflow = "hidden";
    const controls = () => Array.from(dialog.querySelectorAll<HTMLElement>(
      'button:enabled, a[href], input:enabled, textarea:enabled, select:enabled, [tabindex="0"]'
    )).filter(node => node.getClientRects().length && node.tabIndex >= 0);
    const first = controls()[0] ?? dialog;
    first.focus({ preventScroll: true });
    function trap(event: KeyboardEvent) {
      if (event.key !== "Tab" || dialogs.at(-1) !== dialog) return;
      const nodes = controls();
      const first = nodes[0] ?? dialog!;
      const last = nodes.at(-1) ?? first;
      if (!dialog!.contains(document.activeElement) ||
          document.activeElement === (event.shiftKey ? first : last)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      }
    }
    document.addEventListener("keydown", trap);
    return () => {
      document.removeEventListener("keydown", trap);
      const wasTop = dialogs.at(-1) === dialog;
      dialogs.splice(dialogs.indexOf(dialog), 1);
      if (!dialogs.length) document.body.style.overflow = originalOverflow;
      if (wasTop && opener instanceof HTMLElement && opener.isConnected) opener.focus({ preventScroll: true });
    };
  }, [open]);
  return ref;
}
