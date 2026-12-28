import { useEffect, useRef, useState, type CSSProperties } from "react";
import { Link } from "react-router";
import { readScores } from "../api/scores";
import { Page } from "../parts/Page";
import { PencilCircle } from "../parts/Pencil";
import faceAi from "../pictures/face-ai.webp";
import faceReal from "../pictures/face-real.webp";
import { ANSWER_WORDS } from "../texts/common";
import { result } from "../texts/result";
import { welcome } from "../texts/welcome";
import { Examples } from "./result/Examples";
import "./Welcome.css";

const FACES = [
  { answer: "ai", picture: faceAi, text: welcome.firstFace, size: 900 },
  { answer: "real", picture: faceReal, text: welcome.secondFace, size: 640 },
] as const;

export function Welcome() {
  return (
    <Page className="welcome">
      <Game />
      <Proof />
      <section className="try">
        <h2>{result.examples}</h2>
        <Examples />
      </section>
    </Page>
  );
}

/** Two faces. The visitor guesses which one is real, and then sees the answers of our models. */
function Game() {
  const [guess, setGuess] = useState<"ai" | "real" | null>(null);
  const [seconds, setSeconds] = useState(0);
  const start = useRef(0);
  useEffect(() => {
    start.current = performance.now();
  }, []);

  const choose = (answer: "ai" | "real", time: number) => {
    if (guess) return;
    setSeconds(Math.max(1, Math.round((time - start.current) / 1000)));
    setGuess(answer);
  };
  const text = !guess ? welcome.question : guess === "real" ? welcome.right(seconds) : welcome.wrong;
  return (
    <section className="hero">
      <div>
        <h1>{welcome.title}</h1>
        <p role="status">{text}</p>
        <Link className="go" to="/check" viewTransition>
          {welcome.start}
        </Link>
      </div>
      <div className={`pair ${guess ? "done" : ""}`}>
        {FACES.map(({ answer, picture, text: description, size }) => (
          <button key={answer} className={`print face-${answer}`} aria-disabled={guess !== null} onClick={(event) => choose(answer, event.timeStamp)}>
            <img src={picture} alt={description} width={size} height={size} fetchPriority="high" />
            <span className={`under on-paper is-${answer}`}>{guess && ANSWER_WORDS[answer]}</span>
            {guess && answer === "real" && <PencilCircle answer="real" shape="square" room={13} width={9} onPaper />}
          </button>
        ))}
      </div>
    </section>
  );
}

/** The result of our hardest test as 100 small frames. The numbers come from the server. */
function Proof() {
  const [share, setShare] = useState<{ right: number; notSure: number; wrong: number } | null>(null);
  const [seen, setSeen] = useState(() => typeof IntersectionObserver === "undefined");
  const frames = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let isOpen = true;
    readScores().then(
      ({ tests }) => {
        const exam = tests.find(({ test }) => test === "New exam");
        if (!isOpen || !exam) return;
        const right = Math.round(exam.app.right);
        const notSure = Math.round(exam.app.not_sure);
        setShare({ right, notSure, wrong: 100 - right - notSure });
      },
      () => {}, // Without the server this part is not shown
    );
    return () => {
      isOpen = false;
    };
  }, []);

  useEffect(() => {
    if (!share || !frames.current || typeof IntersectionObserver === "undefined") return;
    const watcher = new IntersectionObserver(([entry]) => entry?.isIntersecting && setSeen(true), { threshold: 0.4 });
    watcher.observe(frames.current);
    return () => watcher.disconnect();
  }, [share]);

  if (!share) return null;
  const { right, notSure, wrong } = share;
  const kind = (i: number) => (i < right ? "right" : i < right + notSure ? "unsure" : "wrong");
  const rows = [
    ["right", welcome.proofRight, right],
    ["unsure", welcome.proofNotSure, notSure],
    ["wrong", welcome.proofWrong, wrong],
  ] as const;
  return (
    <section className="proof">
      <div>
        <h2>{welcome.proofTitle}</h2>
        <p>{welcome.proofText}</p>
        <dl>
          {rows.map(([name, text, count]) => (
            <div key={name}>
              <dt>
                <i className={`cell ${name}`} />
                {text}
              </dt>
              <dd>{count}</dd>
            </div>
          ))}
        </dl>
      </div>
      <div ref={frames} className={`hundred ${seen ? "seen" : ""}`} role="img" aria-label={welcome.proofPicture(right, notSure, wrong)}>
        {Array.from({ length: 100 }, (_, i) => (
          <i key={i} className={`cell ${kind(i)}`} style={{ "--i": i } as CSSProperties} />
        ))}
      </div>
    </section>
  );
}
