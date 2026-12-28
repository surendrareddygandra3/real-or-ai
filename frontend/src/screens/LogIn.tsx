import { useState } from "react";
import { Link, useLocation } from "react-router";
import { logIn } from "../api/account";
import { Field } from "../parts/Field";
import { useSending } from "../parts/useSending";
import { useUser } from "../parts/UserContext";
import { common } from "../texts/common";
import { login } from "../texts/login";
import { Form, LoginPage } from "./LoginPage";

export function LogIn() {
  const { setUser, ended, offline } = useUser();
  const { state } = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tried, setTried] = useState(false);
  const { sending, problem, send } = useSending();

  const enter = () => {
    setTried(true);
    if (!email.trim() || !password) return;
    void send(async () => setUser(await logIn(email, password)));
  };
  const before = ended ? common.loggedOut : offline ? common.noConnection : null;
  return (
    <LoginPage title={login.logInTitle}>
      <Form button={login.logIn} sending={sending} problem={problem ?? before} onSend={enter}>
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
          autoComplete="current-password"
          value={password}
          onValue={setPassword}
          problem={tried && !password ? login.needPassword : undefined}
        />
        <Link className="side-link" to="/forgot-password" state={state} viewTransition>
          {login.forgot}
        </Link>
      </Form>
      <p className="other">
        {login.noAccount}{" "}
        <Link to="/sign-up" state={state} viewTransition>
          {login.signUpTitle}
        </Link>
      </p>
    </LoginPage>
  );
}
