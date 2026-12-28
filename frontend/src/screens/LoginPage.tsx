import type { FormEvent, ReactNode } from "react";
import { Page } from "../parts/Page";
import { Stamp } from "../parts/Pencil";
import { Print } from "../parts/Print";
import { Problem } from "../parts/Problem";
import boats from "../pictures/boats.webp";
import rickshaw from "../pictures/rickshaw.webp";
import temple from "../pictures/temple.webp";
import { ANSWER_WORDS } from "../texts/common";
import "./LoginPage.css";

const PRINTS = [
  { picture: temple, answer: "real" },
  { picture: rickshaw, answer: "ai" },
  { picture: boats, answer: "not_sure" },
] as const;

/** The look of all login screens: the form on the left, some checked photos on the right. */
export function LoginPage({ title, text, children }: { title: string; text?: string; children: ReactNode }) {
  return (
    <Page title={title} className="screen login">
      <div className="form-side">
        <h1>{title}</h1>
        {text && <p className="lead">{text}</p>}
        {children}
      </div>
      <div className="prints" aria-hidden="true">
        {PRINTS.map(({ picture, answer }) => (
          <Print key={answer} caption={<span className={`on-paper is-${answer}`}>{ANSWER_WORDS[answer]}</span>}>
            <img src={picture} alt="" />
            <Stamp answer={answer} />
          </Print>
        ))}
      </div>
    </Page>
  );
}

interface FormProps {
  button: string;
  sending: boolean;
  problem: string | null;
  onSend: () => void;
  children: ReactNode;
}

/** A form that shows our own messages, not those of the browser. */
export function Form({ button, sending, problem, onSend, children }: FormProps) {
  const send = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    onSend();
    // After the messages are drawn, go to the first field that needs a change
    requestAnimationFrame(() => form.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus());
  };
  return (
    <form noValidate onSubmit={send}>
      <Problem>{problem}</Problem>
      {children}
      <button className="go" aria-disabled={sending} aria-busy={sending}>
        {button}
      </button>
    </form>
  );
}
