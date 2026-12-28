import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import {
  deleteCheck,
  downloadReport,
  photoAddress,
  readAreas,
  readCheck,
  sendFeedback,
  type Feedback,
  type PhotoCheck,
} from "../api/checks";
import { ServerError } from "../api/server";
import { Page } from "../parts/Page";
import { Problem } from "../parts/Problem";
import { useSending } from "../parts/useSending";
import { common } from "../texts/common";
import { result as texts } from "../texts/result";
import { useChecking } from "./check/CheckingContext";
import { ResultView } from "./result/ResultView";

/** One saved check. It opens at once if it was made just now, and otherwise comes from the server. */
export function Result() {
  const { id = "" } = useParams();
  return <OpenResult key={id} id={id} />;
}

function OpenResult({ id }: { id: string }) {
  const { items, chosen, see } = useChecking();
  const [check, setCheck] = useState<PhotoCheck | undefined>(() => items.find((item) => item.check?.id === id)?.check);
  const [problem, setProblem] = useState<ServerError | null>(null);
  const [tries, setTries] = useState(0);
  const isKnown = check !== undefined;

  useEffect(() => {
    if (isKnown) return;
    const reading = new AbortController();
    readCheck(id, reading.signal).then(setCheck, (error: unknown) => {
      if (!reading.signal.aborted) setProblem(error instanceof ServerError ? error : new ServerError(common.notWorked, 500));
    });
    return () => reading.abort();
  }, [id, isKnown, tries]);

  useEffect(() => see(id), [id, see]);

  if (problem) {
    const again = () => {
      setProblem(null);
      setTries(tries + 1);
    };
    return (
      <Page title={texts.problem} className="screen">
        <h1>{texts.problem}</h1>
        <p className="lead" role="alert">
          {problem.message}
        </p>
        <div className="row after">
          {problem.status !== 404 && (
            <button className="go" onClick={again}>
              {texts.again}
            </button>
          )}
          <Link className="line" to="/history" viewTransition>
            {texts.toHistory}
          </Link>
        </div>
      </Page>
    );
  }
  if (!check) {
    return (
      <Page title={texts.title} className="screen">
        <p className="hidden-text" role="status">
          {common.loading}
        </p>
        <div className="result">
          <div className="print photo no-photo" />
        </div>
      </Page>
    );
  }
  const isOneOfMany = chosen > 1 && items.some((item) => item.check?.id === id);
  return (
    <Page title={check.file_name} className="screen">
      {isOneOfMany && (
        <Link className="back" to="/check" viewTransition>
          {texts.back}
        </Link>
      )}
      <ResultView photo={photoAddress(id)} name={check.file_name} check={check} readAreas={(model) => readAreas(id, model)}>
        <Actions check={check} next={isOneOfMany && items.length > 1 ? "/check" : "/history"} />
      </ResultView>
    </Page>
  );
}

/** What the user can do with a result. `next` is the screen after a delete. */
function Actions({ check, next }: { check: PhotoCheck; next: string }) {
  const { isBusy, clear, remove: takeOut } = useChecking();
  const navigate = useNavigate();
  const { sending, problem, send } = useSending();
  const removing = useSending();
  const saving = useSending();
  const [feedback, setFeedback] = useState<Feedback | null>(check.feedback);
  const confirm = useRef<HTMLDialogElement>(null);

  const another = () => {
    if (!isBusy) clear(); // never stop photos that are still being checked
    void navigate("/check", { viewTransition: true });
  };
  const give = (choice: Feedback) =>
    void saving.send(async () => {
      await sendFeedback(check.id, choice);
      check.feedback = choice; // also when this photo is opened again from the sheet
      setFeedback(choice);
    });
  const remove = () =>
    void removing.send(async () => {
      await deleteCheck(check.id);
      confirm.current?.close();
      takeOut(check.id);
      await navigate(next, { replace: true, viewTransition: true });
    });
  return (
    <>
      <div className="row">
        <button className="go" onClick={another}>
          {isBusy ? texts.running : texts.another}
        </button>
        <button className="line" aria-disabled={sending} onClick={() => void send(() => downloadReport(check.id))}>
          {sending ? texts.making : texts.download}
        </button>
      </div>
      <Problem>{problem ?? saving.problem}</Problem>
      <div className="feedback" role="group" aria-label={texts.question}>
        <p>{texts.question}</p>
        <button className="line slim" aria-pressed={feedback === "right"} onClick={() => give("right")}>
          {texts.yes}
        </button>
        <button className="line slim" aria-pressed={feedback === "wrong"} onClick={() => give("wrong")}>
          {texts.no}
        </button>
        <span role="status" className="small">
          {feedback ? texts.thanks : texts.why}
        </span>
      </div>
      <button className="plain-link" onClick={() => confirm.current?.showModal()}>
        {texts.delete}
      </button>
      <dialog ref={confirm} className="confirm" aria-labelledby="delete-title">
        <h2 id="delete-title">{texts.deleteTitle}</h2>
        <p>{texts.deleteText}</p>
        <Problem>{removing.problem}</Problem>
        <div className="row">
          <button className="line" autoFocus onClick={() => confirm.current?.close()}>
            {texts.deleteNo}
          </button>
          <button className="go danger" aria-disabled={removing.sending} onClick={remove}>
            {texts.deleteYes}
          </button>
        </div>
      </dialog>
    </>
  );
}
