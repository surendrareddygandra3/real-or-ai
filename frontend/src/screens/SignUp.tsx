import { useState } from "react";
import { Link, useLocation } from "react-router";
import { createAccount, type AccountWithCode } from "../api/account";
import { Field } from "../parts/Field";
import { SaveCode } from "../parts/SaveCode";
import { useSending } from "../parts/useSending";
import { useUser } from "../parts/UserContext";
import { login } from "../texts/login";
import { Form, LoginPage } from "./LoginPage";

export const SHORTEST_PASSWORD = 8;

export function SignUp() {
  const { setUser } = useUser();
  const { state } = useLocation();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tried, setTried] = useState(false);
  const [created, setCreated] = useState<AccountWithCode | null>(null);
  const { sending, problem, send } = useSending();

  if (created) {
    // The user counts as logged in only after the code is saved. Before that, we would leave this screen
    const goOn = () => setUser({ name: created.name, email: created.email });
    return (
      <LoginPage key="code" title={login.codeTitle} text={login.codeText}>
        <SaveCode account={created} onSaved={goOn} />
      </LoginPage>
    );
  }
  const enter = () => {
    setTried(true);
    if (!name.trim() || !email.trim() || password.length < SHORTEST_PASSWORD) return;
    void send(async () => setCreated(await createAccount(name, email, password)));
  };
  return (
    <LoginPage title={login.signUpTitle} text={login.signUpText}>
      <Form button={login.signUp} sending={sending} problem={problem} onSend={enter}>
        <Field
          label={login.name}
          name="name"
          autoComplete="name"
          maxLength={60}
          value={name}
          onValue={setName}
          problem={tried && !name.trim() ? login.needName : undefined}
        />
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
          label={login.password}
          type="password"
          name="password"
          autoComplete="new-password"
          hint={login.passwordHint}
          value={password}
          onValue={setPassword}
          problem={tried && password.length < SHORTEST_PASSWORD ? login.shortPassword : undefined}
        />
      </Form>
      <p className="other">
        {login.hasAccount}{" "}
        <Link to="/login" state={state} viewTransition>
          {login.logIn}
        </Link>
      </p>
    </LoginPage>
  );
}
