import type { ReactNode } from "react";
import type { ModelScore, TestScore } from "../../api/scores";
import { howItWorks as text, MODEL_NAMES, nameOf, oneDecimal, TESTS } from "../../texts/howItWorks";
import { compareModels } from "./compare";
import { ModelMark } from "./Story";

const MODELS = ["cnn", "hybrid"] as const;
const ANSWERS = [
  { kind: "right", name: text.right },
  { kind: "not_sure", name: text.notSure },
  { kind: "wrong", name: text.wrong },
] as const;

/** Name and meaning of one test, beside its line in a graph. */
function About({ test, images, short = false }: { test: string; images: number; short?: boolean }) {
  return (
    <div className="about">
      <h4>{nameOf(test)}</h4>
      {!short && (
        <p className="small">
          {TESTS[test] && `${TESTS[test].text} `}
          <span>{text.pictures(images)}</span>
        </p>
      )}
    </div>
  );
}

/** The same numbers as in the graph, for people who like tables or cannot see the graph. */
function Table({ title, head, rows }: { title: string; head: string[]; rows: { test: string; cells: ReactNode[] }[] }) {
  return (
    <details className="numbers">
      <summary>{text.showTable}</summary>
      <table>
        <caption>{title}</caption>
        <thead>
          <tr>
            {[text.test, ...head].map((name) => (
              <th key={name} scope="col">
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(({ test, cells }) => (
            <tr key={test}>
              <th scope="row">{nameOf(test)}</th>
              {cells.map((cell, i) => (
                <td key={i}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}

/** Both models in all tests: a sign for the score, and a thin line for its range. */
export function ModelGraph({ tests }: { tests: TestScore[] }) {
  const { average, cnnWins, hybridWins, same, biggest } = compareModels(tests);
  const nameOfBetter = (gap: number) => MODEL_NAMES[gap >= 0 ? "cnn" : "hybrid"];

  // The graph starts at 50, which is guessing, or lower if a score is lower
  const lowest = Math.min(...tests.flatMap(({ cnn, hybrid }) => [cnn.f1_low, hybrid.f1_low]));
  const start = Math.min(50, Math.floor(lowest / 10) * 10);
  const place = (value: number) => `${((value - start) / (100 - start)) * 100}%`;
  const ticks: number[] = [];
  for (let tick = start; tick <= 100; tick += 10) ticks.push(tick);
  const axis = (
    <div className="axis" aria-hidden="true">
      <div>
        {ticks.map((tick) => (
          <span key={tick} style={{ left: place(tick) }}>
            {tick}
            {tick === 50 && <small>{text.guessing}</small>}
            {tick === 100 && <small>{text.noMistakes}</small>}
          </span>
        ))}
      </div>
    </div>
  );
  const label = (model: (typeof MODELS)[number], { f1, f1_low, f1_high }: ModelScore) =>
    text.modelLabel(MODEL_NAMES[model], f1, f1_low, f1_high);

  return (
    <div className="graph">
      <h3>{text.modelsGraphTitle(average, nameOfBetter(average))}</h3>
      <p className="story">
        {text.average(average, nameOfBetter(average))} {text.wins(cnnWins, hybridWins, same)}{" "}
        {biggest.gap !== 0 && `${text.biggest(Math.abs(biggest.gap), biggest.test, nameOfBetter(biggest.gap))} `}
        {text.comparingHelped(average)}
      </p>
      <p className="small">{text.scoreMeaning}</p>
      <p className="small">{text.rangeMeaning}</p>
      <ul className="legend">
        {MODELS.map((model) => (
          <li key={model}>
            <ModelMark model={model} />
            {MODEL_NAMES[model]}
          </li>
        ))}
      </ul>
      {axis}
      <ul className="lines">
        {tests.map((score) => (
          <li key={score.test}>
            <About test={score.test} images={score.images} />
            <div className="plot" role="img" tabIndex={0} aria-label={`${nameOf(score.test)}. ${MODELS.map((model) => label(model, score[model])).join(". ")}`}>
              <div className="field-of-plot">
                {ticks.map((tick) => (
                  <i key={tick} className="tick-line" style={{ left: place(tick) }} />
                ))}
                {MODELS.map((model) => {
                  const { f1, f1_low, f1_high } = score[model];
                  const isBetter = f1 >= score[model === "cnn" ? "hybrid" : "cnn"].f1;
                  return (
                    <div key={model} className={`lane ${model}`}>
                      <i className="range" style={{ left: place(f1_low), right: `calc(100% - ${place(f1_high)})` }} />
                      <span className="spot" style={{ left: place(f1) }}>
                        <ModelMark model={model} />
                      </span>
                      {isBetter && (
                        <b className="value" style={{ left: place(f1_high) }}>
                          {oneDecimal(f1)}
                        </b>
                      )}
                    </div>
                  );
                })}
              </div>
              <div className="tip">
                {MODELS.map((model) => (
                  <span key={model}>
                    <ModelMark model={model} />
                    <b>{oneDecimal(score[model].f1)}</b>
                    {MODEL_NAMES[model]}, {text.range(score[model].f1_low, score[model].f1_high)}
                  </span>
                ))}
              </div>
            </div>
          </li>
        ))}
      </ul>
      {axis}
      <Table
        title={text.modelsTable}
        head={MODELS.map((model) => MODEL_NAMES[model])}
        rows={tests.map((score) => ({
          test: score.test,
          cells: MODELS.map((model) => (
            <>
              <b>{oneDecimal(score[model].f1)}</b> <small>{text.range(score[model].f1_low, score[model].f1_high)}</small>
            </>
          )),
        }))}
      />
    </div>
  );
}

/** What the app answered in all tests: right, not sure or wrong. */
export function AppGraph({ tests }: { tests: TestScore[] }) {
  const exam = tests.find(({ test }) => test === "New exam");
  return (
    <div className="graph">
      <h3>{text.appGraphTitle}</h3>
      <p className="story">
        {text.appGraphText} {exam && text.appExam(Math.round(exam.app.right_when_answered), Math.round(exam.app.not_sure))}
      </p>
      <ul className="legend">
        {ANSWERS.map(({ kind, name }) => (
          <li key={kind}>
            <i className={`piece ${kind}`} />
            {name}
          </li>
        ))}
      </ul>
      <ul className="lines">
        {tests.map(({ test, images, app }) => (
          <li key={test}>
            <About test={test} images={images} short />
            <div className="plot bar" role="img" tabIndex={0} aria-label={text.appLabel(nameOf(test), app.right, app.not_sure, app.wrong)}>
              <div className="pieces">
                {ANSWERS.map(
                  ({ kind }) =>
                    app[kind] > 0 && (
                      <i key={kind} className={`piece ${kind}`} style={{ flexGrow: app[kind] }}>
                        {kind !== "wrong" && app[kind] >= 9 && Math.round(app[kind])}
                      </i>
                    ),
                )}
              </div>
              <b className="value">{text.wrongCount(Math.round(app.wrong))}</b>
              <div className="tip">
                {ANSWERS.map(({ kind, name }) => (
                  <span key={kind}>
                    <i className={`piece ${kind}`} />
                    <b>{oneDecimal(app[kind])}%</b>
                    {name}
                  </span>
                ))}
              </div>
            </div>
          </li>
        ))}
      </ul>
      <Table
        title={text.appTable}
        head={[...ANSWERS.map(({ name }) => name), text.rightWhenAnswered]}
        rows={tests.map(({ test, app }) => ({
          test,
          cells: [app.right, app.not_sure, app.wrong, app.right_when_answered].map(oneDecimal),
        }))}
      />
    </div>
  );
}
