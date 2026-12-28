import { useState } from "react";
import { Link, useLocation } from "react-router";
import { recover, type AccountWithCode } from "../api/account";
import { Field } from "../parts/Field";
import { SaveCode } from "../parts/SaveCode";
import { useSending } from "../parts/useSending";
import { useUser } from "../parts/UserContext";
import { login } from "../texts/login";
import { Form, LoginPage } from "./LoginPage";
import { SHORTEST_PASSWORD } from "./SignUp";

export function Recover() {
  const { setUser } = useUser();
  const { state } = useLocation();
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [tried, setTried] = useState(false);
  const [recovered, setRecovered] = useState<AccountWithCode | null>(null);
  const { sending, problem, send } = useSending();

  if (recovered) {
    const goOn = () => setUser({ name: recovered.name, email: recovered.email });
    return (
      <LoginPage key="code" title={login.codeTitle} text={login.newCodeText}>
        <SaveCode account={recovered} onSaved={goOn} />
      </LoginPage>
    );
  }
  const enter = () => {
    setTried(true);
    if (!email.trim() || !code.trim() || password.length < SHORTEST_PASSWORD) return;
    void send(async () => setRecovered(await recover(email, code, password)));
  };
  return (
    <LoginPage title={login.recoverTitle} text={login.recoverText}>
      <Form button={login.recover} sending={sending} problem={problem} onSend={enter}>
        <Field
          label={login.email}
          type="email"
          name="email"
          autoComplete="username"
          value={email}
          onValue={setEmail}
          problem={tried && !email.trim() ? login.needEmail : undefined}
        />
        <Field
          label={login.code}
          name="code"
          autoComplete="off"
          autoCapitalize="characters"
          spellCheck={false}
          hint={login.codeHint}
          value={code}
          onValue={setCode}
          problem={tried && !code.trim() ? login.needCode : undefined}
        />
        <Field
          label={login.newPassword}
          type="password"
          name="new-password"
          autoComplete="new-password"
          hint={login.passwordHint}
          value={password}
          onValue={setPassword}
          problem={tried && password.length < SHORTEST_PASSWORD ? login.shortPassword : undefined}
        />
      </Form>
      <p className="other">
        {login.remembered}{" "}
        <Link to="/login" state={state} viewTransition>
          {login.logIn}
        </Link>
      </p>
    </LoginPage>
  );
}
