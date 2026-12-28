import { startTransition, useRef, useState } from "react";
import { useNavigate } from "react-router";
import {
  changeName,
  changePassword,
  deleteAccount,
  logOut,
  newRecoveryCode,
  type Account as AccountData,
  type AccountWithCode,
} from "../api/account";
import { deleteHistory } from "../api/checks";
import { Field } from "../parts/Field";
import { Page } from "../parts/Page";
import { Problem } from "../parts/Problem";
import { SaveCode } from "../parts/SaveCode";
import { useSending } from "../parts/useSending";
import { useUser } from "../parts/UserContext";
import { account } from "../texts/account";
import { login } from "../texts/login";
import { Confirm } from "./account/Confirm";
import { Done, Section } from "./account/Section";
import { Form } from "./LoginPage";
import "./Account.css";

const SHORTEST_PASSWORD = 8;

export function Account() {
  const { user } = useUser();
  if (!user) return null;
  return (
    <Page title={account.title} className="screen account">
      <div className="who">
        <h1>{account.title}</h1>
        <p className="name-tag">
          <strong>{user.name}</strong>
          <span>{user.email}</span>
        </p>
      </div>
      <NamePart user={user} />
      <PasswordPart />
      <CodePart />
      <ClearPart />
      <LogOutPart />
      <DeletePart />
    </Page>
  );
}

/** Go to the start as a visitor. */
function useLeave() {
  const { setUser } = useUser();
  const navigate = useNavigate();
  return async () => {
    await navigate("/", { replace: true });
    // React draws both changes together. Without the user, this private screen would go to the login
    startTransition(() => setUser(null));
  };
}

function NamePart({ user }: { user: AccountData }) {
  const { setUser } = useUser();
  const [name, setName] = useState(user.name);
  const [tried, setTried] = useState(false);
  const [done, setDone] = useState(false);
  const { sending, problem, send } = useSending();

  const save = () => {
    setTried(true);
    setDone(false);
    if (!name.trim()) return;
    void send(async () => {
      const changed = await changeName(name);
      setUser(changed);
      setName(changed.name);
      setDone(true);
    });
  };
  return (
    <Section title={account.nameTitle} text={account.nameText}>
      <Form button={account.nameButton} sending={sending} problem={problem} onSend={save}>
        <Field
          label={login.name}
          name="name"
          autoComplete="name"
          value={name}
          onValue={(value) => {
            setName(value);
            setDone(false);
          }}
          problem={tried && !name.trim() ? login.needName : undefined}
        />
      </Form>
      <Done>{done && account.nameDone}</Done>
    </Section>
  );
}

function PasswordPart() {
  const [old, setOld] = useState("");
  const [next, setNext] = useState("");
  const [tried, setTried] = useState(false);
  const [done, setDone] = useState(false);
  const { sending, problem, send } = useSending();
  const nextProblem = !next ? account.needNewPassword : next.length < SHORTEST_PASSWORD ? login.shortPassword : undefined;

  const save = () => {
    setTried(true);
    setDone(false);
    if (!old || nextProblem) return;
    void send(async () => {
      await changePassword(old, next);
      setOld("");
      setNext("");
      setTried(false);
      setDone(true);
    });
  };
  return (
    <Section title={account.passwordTitle} text={account.passwordText}>
      <Form button={account.passwordButton} sending={sending} problem={problem} onSend={save}>
        <Field
          label={account.oldPassword}
          type="password"
          name="old-password"
          autoComplete="current-password"
          value={old}
          onValue={setOld}
          problem={tried && !old ? account.needOldPassword : undefined}
        />
        <Field
          label={login.newPassword}
          type="password"
          name="new-password"
          autoComplete="new-password"
          hint={login.passwordHint}
          value={next}
          onValue={setNext}
          problem={tried ? nextProblem : undefined}
        />
      </Form>
      <Done>{done && account.passwordDone}</Done>
    </Section>
  );
}

function CodePart() {
  const [password, setPassword] = useState("");
  const [tried, setTried] = useState(false);
  const [withCode, setWithCode] = useState<AccountWithCode | null>(null);
  const [done, setDone] = useState(false);
  const title = useRef<HTMLHeadingElement>(null);
  const { sending, problem, send } = useSending();

  const getCode = () => {
    setTried(true);
    setDone(false);
    if (!password) return;
    void send(async () => {
      setWithCode(await newRecoveryCode(password));
      setPassword("");
      setTried(false);
      title.current?.focus(); // The form is gone, so read on from the title
    });
  };
  const finish = () => {
    setWithCode(null);
    setDone(true);
    title.current?.focus();
  };
  return (
    <Section title={account.codeTitle} text={withCode ? account.codeShown : account.codeText} titleRef={title}>
      {withCode ? (
        <SaveCode account={withCode} onSaved={finish} />
      ) : (
        <Form button={account.codeButton} sending={sending} problem={problem} onSend={getCode}>
          <Field
            label={account.yourPassword}
            type="password"
            name="password-for-code"
            autoComplete="current-password"
            value={password}
            onValue={setPassword}
            problem={tried && !password ? login.needPassword : undefined}
          />
        </Form>
      )}
      <Done>{done && account.codeDone}</Done>
    </Section>
  );
}

function ClearPart() {
  const [asking, setAsking] = useState(false);
  const [done, setDone] = useState(false);
  const { sending, problem, setProblem, send } = useSending();

  const ask = () => {
    setDone(false);
    setProblem(null);
    setAsking(true);
  };
  const clear = () =>
    void send(async () => {
      await deleteHistory();
      setAsking(false);
      setDone(true);
    });
  return (
    <Section title={account.clearTitle} text={account.clearText}>
      <button className="line" onClick={ask}>
        {account.clearButton}
      </button>
      <Done>{done && account.clearDone}</Done>
      <Confirm
        open={asking}
        title={account.clearAsk}
        warning={account.clearWarning}
        button={account.clearYes}
        sending={sending}
        problem={problem}
        onConfirm={clear}
        onClose={() => setAsking(false)}
      />
    </Section>
  );
}

function LogOutPart() {
  const leave = useLeave();
  const { sending, problem, send } = useSending();
  const end = () =>
    void send(async () => {
      await logOut();
      await leave();
    });
  return (
    <Section title={account.logOutTitle} text={account.logOutText}>
      <Problem>{problem}</Problem>
      <button className="line" aria-disabled={sending} onClick={end}>
        {account.logOutButton}
      </button>
    </Section>
  );
}

function DeletePart() {
  const leave = useLeave();
  const [asking, setAsking] = useState(false);
  const [password, setPassword] = useState("");
  const [tried, setTried] = useState(false);
  const { sending, problem, setProblem, send } = useSending();

  const ask = () => {
    setProblem(null);
    setAsking(true);
  };
  const close = () => {
    setAsking(false);
    setPassword("");
    setTried(false);
  };
  const remove = () => {
    setTried(true);
    if (!password) return;
    void send(async () => {
      await deleteAccount(password);
      await leave();
    });
  };
  return (
    <Section title={account.deleteTitle} text={account.deleteText} className="danger">
      <button className="line" onClick={ask}>
        {account.deleteButton}
      </button>
      <Confirm
        open={asking}
        title={account.deleteAsk}
        warning={account.deleteWarning}
        button={account.deleteYes}
        sending={sending}
        problem={problem}
        onConfirm={remove}
        onClose={close}
      >
        <Field
          label={account.yourPassword}
          type="password"
          name="password-for-delete"
          autoComplete="current-password"
          value={password}
          onValue={setPassword}
          problem={tried && !password ? login.needPassword : undefined}
        />
      </Confirm>
    </Section>
  );
}
