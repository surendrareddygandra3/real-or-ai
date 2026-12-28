import type { ReactNode } from "react";

/** A photo print with a white border and a line of text under it. */
export function Print({ children, caption, className = "" }: { children: ReactNode; caption?: ReactNode; className?: string }) {
  return (
    <figure className={`print ${className}`}>
      {children}
      <figcaption className="under">{caption}</figcaption>
    </figure>
  );
}
