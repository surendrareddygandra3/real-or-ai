import { useEffect, useState } from "react";
import type { AccountWithCode } from "../api/account";
import { APP_NAME } from "../texts/common";
import { login } from "../texts/login";
import { saveFile } from "./saveFile";
import "./SaveCode.css";

/** Shows a recovery code one time. The user can go on after saying that it is saved. */
export function SaveCode({ account, onSaved }: { account: AccountWithCode; onSaved: () => void }) {
  const [saved, setSaved] = useState(false);
  const [copied, setCopied] = useState<boolean | null>(null);
  const code = account.recovery_code;

  // The browser asks before the page is closed, because the code would be lost
  useEffect(() => {
    if (saved) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [saved]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code); // some browsers have no clipboard for websites
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };
  const save = () =>
    saveFile(new Blob([login.fileText(APP_NAME, account.email, code)], { type: "text/plain" }), "recovery-code.txt");
  return (
    <div className="save-code">
      <output className="code">{code}</output>
      <div className="row">
        <button className="line" onClick={() => void copy()}>
          {copied ? login.copied : login.copy}
        </button>
        <button className="line" onClick={save}>
          {login.saveFile}
        </button>
      </div>
      <p role="status" className="hint">
        {copied === false && login.notCopied}
      </p>
      <label className="tick">
        <input type="checkbox" checked={saved} onChange={(event) => setSaved(event.target.checked)} />
        {login.saved}
      </label>
      <button className="go" disabled={!saved} onClick={onSaved}>
        {login.goOn}
      </button>
    </div>
  );
}
