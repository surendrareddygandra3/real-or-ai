import { useEffect, useRef, useState, type CSSProperties } from "react";
import type { Scores } from "../../api/scores";
import { Stamp, type MainAnswer } from "../../parts/Pencil";
import temple from "../../pictures/temple.webp";
import { ANSWER_WORDS } from "../../texts/common";
import { howItWorks as text, MODEL_NAMES } from "../../texts/howItWorks";

type Model = Scores["best_model"];
const ANSWERS: MainAnswer[] = ["real", "ai", "not_sure"];

/** The sign of a model in all pictures and graphs: a circle for Model 1, a diamond for Model 2. */
export const ModelMark = ({ model }: { model: Model }) => <i className={`model-mark ${model}`} />;

/** What happens with one photo, from the upload to the answer. */
export function Steps() {
  const { middle, look, compare, answer } = text.steps;
  return (
    <section className="band">
      <h2>{text.stepsTitle}</h2>
      <ol className="steps">
        <li>
          <div className="picture" aria-hidden="true">
            <div className="print whole">
              <div>
                <img src={temple} alt="" width={750} height={1000} />
                <i />
              </div>
            </div>
          </div>
          <h3>{middle.title}</h3>
          <p>{middle.text}</p>
        </li>
        <li>
          <div className="picture" aria-hidden="true">
            <Looking />
          </div>
          <h3>{look.title}</h3>
          <p>{look.text}</p>
        </li>
        <li>
          <div className="picture slips" aria-hidden="true">
            {(["cnn", "hybrid"] as const).map((model) => (
              <div key={model} className="print">
                {MODEL_NAMES[model]}
                <b className="is-real on-paper">{ANSWER_WORDS.real}</b>
              </div>
            ))}
          </div>
          <h3>{compare.title}</h3>
          <p>{compare.text}</p>
        </li>
        <li>
          <div className="picture ends" aria-hidden="true">
            {ANSWERS.map((one) => (
              <div key={one}>
                <Stamp answer={one} />
                {ANSWER_WORDS[one]}
              </div>
            ))}
          </div>
          <h3>{answer.title}</h3>
          <p>{answer.text}</p>
        </li>
      </ol>
    </section>
  );
}

/** The middle square of the photo, and the two models that look at it. */
function Looking() {
  const eye = "M-32 0Q0-27 32 0 0 27-32 0Z";
  return (
    <svg viewBox="0 0 210 220" className="drawing">
      <rect x="50" y="2" width="110" height="110" rx="2" fill="#ffffff" />
      <svg x="57" y="9" width="96" height="96" viewBox="64 189 622 622">
        <image href={temple} width="750" height="1000" />
      </svg>
      <path d="M80 122L58 146M130 122L152 146" />
      <g transform="translate(48 172)">
        <path d={eye} />
        <circle r="9" className="full" />
      </g>
      <g transform="translate(162 172)">
        <path d={eye} />
        <path d="M0-11L11 0 0 11-11 0Z" className="full" />
      </g>
      <text x="48" y="214">{MODEL_NAMES.cnn}</text>
      <text x="162" y="214">{MODEL_NAMES.hybrid}</text>
    </svg>
  );
}

const LINES = "M10 78L42 60M8 42L52 42M20 20L38 88M64 26L90 14M60 76L92 84";
const ROOF = "M8 72L32 34H68L92 72ZM30 72V92M70 72V92M42 34V18M58 34V18";
const TEMPLE = "M50 5V15M37 27L43 15H57L63 27ZM43 27V35M57 27V35M28 48L38 35H62L72 48ZM39 48V56M61 48V56M17 71L31 56H69L83 71ZM33 71V83M50 71V83M67 71V83M21 83H79M10 95H90";

/** A square with a small drawing in it. */
function Tile({ x, size, d }: { x: number; size: number; d: string }) {
  return (
    <svg x={x} y={144 - size} width={size} height={size} viewBox="0 0 100 100">
      <rect x="1" y="1" width="98" height="98" rx="3" className="tile" />
      <path d={d} strokeWidth={250 / size} />
    </svg>
  );
}

const Arrow = ({ x }: { x: number }) => <path d={`M${x} 108h18m-6-6l6 6-6 6`} />;

/** The parts of the photo, as a grid of 5 x 5. One part is compared with all others. */
const PARTS = Array.from({ length: 25 }, (_, i) => [12 + (i % 5) * 26, 12 + Math.floor(i / 5) * 26] as const);
const CHOSEN = PARTS[7] ?? [0, 0];

/** How each model looks at a photo. */
export function Models() {
  const box = useRef<HTMLDivElement>(null);
  const [seen, setSeen] = useState(() => typeof IntersectionObserver === "undefined");
  useEffect(() => {
    if (!box.current || typeof IntersectionObserver === "undefined") return;
    const watcher = new IntersectionObserver(([entry]) => entry?.isIntersecting && setSeen(true), { threshold: 0.5 });
    watcher.observe(box.current);
    return () => watcher.disconnect();
  }, []);

  return (
    <section>
      <h2>{text.modelsTitle}</h2>
      <p className="lead">{text.modelsText}</p>
      <div className="models">
        <article>
          <figure className="print">
            <svg viewBox="0 0 312 146" className="drawing" aria-hidden="true">
              <Tile x={2} size={48} d={LINES} />
              <Arrow x={58} />
              <Tile x={84} size={76} d={ROOF} />
              <Arrow x={168} />
              <Tile x={194} size={116} d={TEMPLE} />
            </svg>
            <figcaption className="under">{text.cnn.caption}</figcaption>
          </figure>
          <h3>
            <ModelMark model="cnn" />
            {MODEL_NAMES.cnn}
          </h3>
          <p>{text.cnn.text}</p>
          <p className="small">{text.cnn.technical}</p>
        </article>
        <article>
          <figure className="print" ref={box}>
            <svg viewBox="0 0 312 146" className={`drawing ${seen ? "seen" : ""}`} aria-hidden="true">
              <Tile x={2} size={26} d={LINES} />
              <Tile x={34} size={38} d={ROOF} />
              <Tile x={78} size={54} d={TEMPLE} />
              <Arrow x={140} />
              <svg x="170" y="4" width="140" height="140" viewBox="-7 -7 142 142">
                <rect x="-6" y="-6" width="140" height="140" rx="3" className="tile" />
                <path d={TEMPLE} transform="scale(1.28)" className="faint" />
                <path d="M25 -6V134M51 -6V134M77 -6V134M103 -6V134M-6 25H134M-6 51H134M-6 77H134M-6 103H134" className="grid" />
                {PARTS.map(([x, y], i) => (
                  <path key={i} className="link" pathLength={1} d={`M${CHOSEN[0]} ${CHOSEN[1]}L${x} ${y}`} style={{ "--i": i } as CSSProperties} />
                ))}
                <path d={`M${CHOSEN[0]} ${CHOSEN[1] - 8}l8 8-8 8-8-8Z`} className="chosen" />
              </svg>
            </svg>
            <figcaption className="under">{text.hybrid.caption}</figcaption>
          </figure>
          <h3>
            <ModelMark model="hybrid" />
            {MODEL_NAMES.hybrid}
          </h3>
          <p>{text.hybrid.text}</p>
          <p className="small">{text.hybrid.technical}</p>
        </article>
      </div>
    </section>
  );
}

/** When both answers become one clear answer. The limit comes from the server. */
export function Rule({ scores }: { scores: Scores | null }) {
  const best = scores?.best_model ?? "cnn";
  const other = best === "cnn" ? "hybrid" : "cnn";
  const name = MODEL_NAMES[best];
  const limit = scores ? scores.sure_from * 100 : null;
  // Places on the line from "Real" (0) to "AI" (100), so that the pictures fit every limit
  const at = limit ?? 75;
  const strong = (at + 100) / 2;
  const weak = (at + 50) / 2;
  const rows = [
    { says: text.ruleSame(name), answer: "ai", bestAt: strong, otherAt: strong - 8 },
    { says: text.ruleWeak(name), answer: "not_sure", bestAt: weak, otherAt: strong },
    { says: text.ruleDifferent, answer: "not_sure", bestAt: 100 - strong, otherAt: strong },
  ] as const;
  return (
    <section className="rule">
      <div>
        <h2>{text.ruleTitle}</h2>
        <p className="lead">{text.rule(name, limit === null ? null : Math.round(limit))}</p>
        <p>{text.ruleWhy(name)}</p>
      </div>
      <ul>
        {rows.map(({ says, answer, bestAt, otherAt }) => (
          <li key={says}>
            <div className={`meter ${limit === null ? "unknown" : ""}`} style={{ "--limit": `${at}%` } as CSSProperties} aria-hidden="true">
              <span>{text.ruleReal}</span>
              <div>
                <span style={{ left: `${otherAt}%` }}>
                  <ModelMark model={other} />
                </span>
                <span style={{ left: `${bestAt}%` }}>
                  <ModelMark model={best} />
                </span>
              </div>
              <span>{text.ruleAi}</span>
            </div>
            <p>
              {says}: <b className={`is-${answer}`}>{ANSWER_WORDS[answer]}</b>
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}
