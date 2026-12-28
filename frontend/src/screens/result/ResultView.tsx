import { useState, type CSSProperties, type ReactNode } from "react";
import type { ModelAnswer, ModelKind, PhotoAreas, PhotoCheck } from "../../api/checks";
import { PencilCircle } from "../../parts/Pencil";
import { check as checkTexts } from "../../texts/check";
import { ANSWER_WORDS, common } from "../../texts/common";
import { result as texts } from "../../texts/result";
import { PhotoWithParts } from "./PhotoWithParts";
import "./ResultView.css";

export const percent = (confidence: number) => Math.floor(confidence * 100 + 1e-6);

interface ResultViewProps {
  photo: string;
  name: string;
  /** Missing while the photo is being checked */
  check?: PhotoCheck;
  /** How much was sent, from 0 to 1, while the photo is being checked */
  sent?: number;
  readAreas?: (model: ModelKind) => Promise<PhotoAreas>;
  onCancel?: () => void;
  children?: ReactNode;
}

/** One photo with its answer. The same screen shows the photo while it is checked. */
export function ResultView({ photo, name, check, sent = 0, readAreas, onCancel, children }: ResultViewProps) {
  const [showPhoto, setShowPhoto] = useState(true);
  const answer = check?.main.answer;
  const state = check ? "is-done" : sent < 1 ? "is-busy" : "is-busy half";
  return (
    <div className={`result ${state}`}>
      <div className="left">
        {showPhoto && photo ? (
          <PhotoWithParts photo={photo} name={name} check={check} readAreas={readAreas} onBroken={() => setShowPhoto(false)} />
        ) : (
          <figure className="print photo">
            <p className="no-preview">{checkTexts.unknownPreview}</p>
            <figcaption className="under">{name}</figcaption>
          </figure>
        )}
      </div>
      <div className="right">
        <h1>
          <span className={`verdict ${answer ? `is-${answer}` : ""}`}>
            {answer ? ANSWER_WORDS[answer] : checkTexts.busyTitle}
            {answer && <PencilCircle answer={answer} />}
          </span>
        </h1>
        <p className="reason" role="status">
          {check ? [check.main.reason, check.main.tip].filter(Boolean).join(" ") : checkTexts.sending(Math.round(sent * 100))}
        </p>
        <Scale answers={check?.answers} />
        {check && (
          <ul className="models">
            {check.answers.map((model) => (
              <li key={model.model}>
                <span>
                  <strong>{model.name}</strong> {model.best_in_our_tests && <em>{texts.best}</em>}
                </span>
                <span>
                  {ANSWER_WORDS[model.answer]}, <strong>{texts.sure(percent(model.confidence))}</strong>
                </span>
              </li>
            ))}
          </ul>
        )}
        <div className="after">
          {check ? (
            <>
              {children}
              <p className="small">{common.canBeWrong}</p>
            </>
          ) : (
            onCancel && (
              <button className="line" onClick={onCancel}>
                {checkTexts.cancel}
              </button>
            )
          )}
        </div>
      </div>
    </div>
  );
}

/** A line from real to AI, with a mark for each model. While checking, the marks move in the middle. */
function Scale({ answers }: { answers?: ModelAnswer[] }) {
  const models: (ModelAnswer | undefined)[] = answers ?? [undefined, undefined];
  return (
    <div className="scale" aria-hidden="true">
      <div className="track">
        <i />
      </div>
      {models.map((model, i) => {
        const sure = model ? percent(model.confidence) : 50;
        const place = model?.answer === "real" ? 100 - sure : sure;
        return (
          <div key={i} className={`mark ${i ? "two" : "one"}`} style={{ "--p": place } as CSSProperties}>
            <b>
              {texts.model(i + 1)}{model && `: ${sure}%`}
            </b>
          </div>
        );
      })}
      <div className="ends">
        <span>{texts.real}</span>
        <span>{texts.close}</span>
        <span>{texts.ai}</span>
      </div>
    </div>
  );
}
