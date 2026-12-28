import { useEffect, useRef } from "react";
import { Icon } from "./Icon";

/** A message about something that did not work. It is read out, and scrolls into view. */
export function Problem({ children }: { children: string | null }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (children) box.current?.scrollIntoView?.({ block: "nearest" });
  }, [children]);
  return (
    <div role="alert" ref={box}>
      {children && (
        <p className="problem">
          <Icon name="alert" />
          {children}
        </p>
      )}
    </div>
  );
}
