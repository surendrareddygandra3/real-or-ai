import { useId, useState, type InputHTMLAttributes } from "react";
import { login } from "../texts/login";

interface FieldProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "onChange"> {
  label: string;
  hint?: string;
  problem?: string;
  onValue: (value: string) => void;
}

/** A text field with its label, a hint, and a message if something is wrong. */
export function Field({ label, hint, problem, onValue, type = "text", ...rest }: FieldProps) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const isPassword = type === "password";
  const text = problem ?? hint;
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="box">
        <input
          {...rest}
          id={id}
          type={isPassword && visible ? "text" : type}
          aria-invalid={Boolean(problem)}
          aria-describedby={text ? `${id}-text` : undefined}
          onChange={(event) => onValue(event.target.value)}
        />
        {isPassword && (
          <button type="button" aria-pressed={visible} aria-label={login.showPassword} onClick={() => setVisible(!visible)}>
            {visible ? login.hide : login.show}
          </button>
        )}
      </div>
      {text && (
        <p id={`${id}-text`} className={problem ? "wrong" : "hint"}>
          {text}
        </p>
      )}
    </div>
  );
}
