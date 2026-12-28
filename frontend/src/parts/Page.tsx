import { useEffect, useRef, type ReactNode } from "react";
import { APP_NAME } from "../texts/common";

/** One screen. Sets the title of the tab, and moves the focus to the top for screen readers. */
export function Page({ title, className, children }: { title?: string; className?: string; children: ReactNode }) {
  const main = useRef<HTMLElement>(null);
  useEffect(() => main.current?.focus({ preventScroll: true }), []);
  return (
    <main id="content" ref={main} tabIndex={-1} className={className}>
      <title>{title ? `${title} | ${APP_NAME}` : APP_NAME}</title>
      {children}
    </main>
  );
}
