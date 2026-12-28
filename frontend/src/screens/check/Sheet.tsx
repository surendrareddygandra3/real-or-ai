import { Link, useViewTransitionState } from "react-router";
import { photoAddress } from "../../api/checks";
import { Page } from "../../parts/Page";
import { Stamp } from "../../parts/Pencil";
import { check as texts } from "../../texts/check";
import { ANSWER_WORDS } from "../../texts/common";
import { MOST_PHOTOS, useChecking, type Item } from "./CheckingContext";
import "./Sheet.css";

/** All photos of one round. Each gets its stamp as soon as it is checked. */
export function Sheet() {
  const { items, chosen, stop, clear } = useChecking();
  const ready = items.filter((item) => item.state === "done" || item.state === "failed").length;
  const isBusy = ready < items.length;
  const count = (answer: string) => items.filter((item) => item.check?.main.answer === answer).length;
  const failed = items.filter((item) => item.state === "failed").length;
  const doneTitle = failed === items.length ? texts.noneTitle : texts.doneTitle;
  const title = isBusy ? texts.manyTitle(items.length) : doneTitle;
  return (
    <Page title={title} className="screen sheet">
      <div className="head">
        <h1>{title}</h1>
        <p role="status">
          {isBusy ? texts.manyText : texts.summary(count("real"), count("ai"), count("not_sure"), failed)}
        </p>
      </div>
      {chosen > MOST_PHOTOS && <p className="small">{texts.tooMany(chosen, MOST_PHOTOS)}</p>}
      <div className="bar" aria-hidden="true">
        <i style={{ transform: `scaleX(${ready / items.length})` }} />
      </div>
      <ol>
        {items.map((item) => (
          <li key={item.key}>
            <SheetPrint item={item} />
          </li>
        ))}
      </ol>
      {isBusy ? (
        <button className="line" onClick={stop}>
          {texts.stop}
        </button>
      ) : (
        <button className="go" onClick={clear}>
          {texts.more}
        </button>
      )}
    </Page>
  );
}

function SheetPrint({ item }: { item: Item }) {
  const { retry, look } = useChecking();
  const { check, file, state } = item;
  const address = `/check/${check?.id ?? ""}`;
  const isMoving = useViewTransitionState(address);
  if (check) {
    const { answer } = check.main;
    return (
      <Link
        className="print"
        to={address}
        viewTransition
        aria-label={texts.open(file.name, ANSWER_WORDS[answer])}
        style={isMoving ? { viewTransitionName: "photo" } : undefined}
      >
        {/* The photo of this device is behind it until the one from the server is there */}
        <img
          src={photoAddress(check.id)}
          alt=""
          style={{ backgroundImage: `url("${item.preview}")` }}
          onError={() => look(check.id)}
        />
        <span className={`under on-paper is-${answer}`}>{ANSWER_WORDS[answer]}</span>
        <Stamp answer={answer} />
      </Link>
    );
  }
  return (
    <div className={`print ${state === "failed" ? "" : "wait"}`}>
      {state === "failed" ? (
        <div className="none">
          <p>
            <strong>{file.name}</strong>
            {item.problem}
          </p>
          {item.canRetry && <button onClick={() => retry(item.key)}>{texts.again}</button>}
        </div>
      ) : (
        <div className="none">
          {/* Some browsers cannot show HEIC. Then only the grey print stays */}
          <img src={item.preview} alt="" onError={(event) => event.currentTarget.remove()} />
        </div>
      )}
      <span className="under">
        {state === "failed" ? texts.notChecked : state === "working" ? texts.working : texts.waiting}
      </span>
    </div>
  );
}
