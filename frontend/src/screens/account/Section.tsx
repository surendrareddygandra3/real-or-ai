import { useId, type ReactNode, type Ref } from "react";
import { Icon } from "../../parts/Icon";

interface SectionProps {
  title: string;
  text: string;
  className?: string;
  /** To move the focus to the title when the content changes */
  titleRef?: Ref<HTMLHeadingElement>;
  children: ReactNode;
}

/** One part of the account: what it is on the left, the form on the right. */
export function Section({ title, text, className = "", titleRef, children }: SectionProps) {
  const id = useId();
  return (
    <section className={`part ${className}`} aria-labelledby={id}>
      <div>
        <h2 id={id} ref={titleRef} tabIndex={-1}>
          {title}
        </h2>
        <p>{text}</p>
      </div>
      <div className="work">{children}</div>
    </section>
  );
}

/** A short message that something worked. It is read out. */
export function Done({ children }: { children: string | false }) {
  return (
    <div role="status">
      {children && (
        <p className="done">
          <Icon name="check" />
          {children}
        </p>
      )}
    </div>
  );
}
