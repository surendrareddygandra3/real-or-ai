import { useEffect, useRef } from "react";
import { Link } from "react-router";
import type { Scores } from "../api/scores";
import { Icon } from "../parts/Icon";
import { Page } from "../parts/Page";
import { howItWorks as text, MODEL_NAMES } from "../texts/howItWorks";
import { AppGraph, ModelGraph } from "./how/Graphs";
import { Models, Rule, Steps } from "./how/Story";
import { useScores } from "./how/useScores";
import "./HowItWorks.css";

/** Our proof page: what the app does with a photo, and how good it really is. */
export function HowItWorks() {
  const { scores, problem, loading, tries, tryAgain } = useScores();
  return (
    <Page title={text.title} className="screen how">
      <h1>{text.title}</h1>
      <p className="lead">{text.lead}</p>
      <Steps />
      <Models />
      <Rule scores={scores} />
      <section>
        <ScoresTitle moveHere={scores !== null && tries > 1} />
        <p className="lead">{text.scoresText}</p>
        {scores ? (
          <>
            <ModelGraph tests={scores.tests} />
            <AppGraph tests={scores.tests} />
          </>
        ) : (
          <div className={problem ? "no-scores" : "empty-graph"} role="status" aria-busy={loading}>
            {problem ? (
              <>
                <p className="problem">
                  <Icon name="alert" />
                  {problem}
                </p>
                <button className="go" aria-busy={loading} onClick={tryAgain}>
                  {text.tryAgain}
                </button>
              </>
            ) : (
              <span className="hidden-text">{text.loading}</span>
            )}
          </div>
        )}
      </section>
      <Limits scores={scores} />
      <div className="row next">
        <Link className="go" to="/check" viewTransition>
          {text.start}
        </Link>
        <Link className="line" to="/questions" viewTransition>
          {text.questions}
        </Link>
      </div>
    </Page>
  );
}

/** After "Try again" the button is gone, so the focus moves to this title. */
function ScoresTitle({ moveHere }: { moveHere: boolean }) {
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (moveHere) title.current?.focus({ preventScroll: true });
  }, [moveHere]);
  return (
    <h2 ref={title} tabIndex={-1}>
      {text.scoresTitle}
    </h2>
  );
}

function Limits({ scores }: { scores: Scores | null }) {
  const best = scores?.tests.find(({ test }) => test === "New exam")?.[scores.best_model];
  return (
    <section>
      <h2>{text.limitsTitle}</h2>
      <p className="lead">{text.limitsText}</p>
      <dl className="limits">
        {text.limits.map(({ title, text: about }, i) => (
          <div key={title}>
            <dt>{title}</dt>
            <dd>
              {about}
              {i === 0 && scores && best && (
                <> {text.limitsNumbers(MODEL_NAMES[scores.best_model], Math.round(100 - best.ai_found), Math.round(best.real_wrongly_called_ai))}</>
              )}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
