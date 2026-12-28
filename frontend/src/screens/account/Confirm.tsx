import { useEffect, useId, useRef, type ReactNode } from "react";
import { account } from "../../texts/account";
import { Form } from "../LoginPage";

interface ConfirmProps {
  open: boolean;
  title: string;
  warning: string;
  button: string;
  sending: boolean;
  problem: string | null;
  onConfirm: () => void;
  onClose: () => void;
  children?: ReactNode;
}

/** Asks before something is deleted for ever. After closing, the browser moves the focus back to the button. */
export function Confirm({ open, title, warning, button, sending, problem, onConfirm, onClose, children }: ConfirmProps) {
  const id = useId();
  const box = useRef<HTMLDialogElement>(null);
  const cancel = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const dialog = box.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
      // Without a field to fill in, start at the safe button
      if (!dialog.querySelector("input")) cancel.current?.focus();
    } else if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog
      ref={box}
      className="ask-first"
      aria-labelledby={`${id}-title`}
      aria-describedby={`${id}-text`}
      onClose={onClose}
      onCancel={(event) => sending && event.preventDefault()}
    >
      <h2 id={`${id}-title`}>{title}</h2>
      <p id={`${id}-text`}>{warning}</p>
      <Form button={button} sending={sending} problem={problem} onSend={onConfirm}>
        {children}
      </Form>
      <button ref={cancel} className="line" aria-disabled={sending} onClick={() => !sending && onClose()}>
        {account.cancel}
      </button>
    </dialog>
  );
}
