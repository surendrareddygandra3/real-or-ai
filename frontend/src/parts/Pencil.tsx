import { useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { ANSWER_WORDS } from "../texts/common";
import "./Pencil.css";

export type MainAnswer = keyof typeof ANSWER_WORDS;

// Points of a line drawn by hand, in percent of the width and height
const SHAPES = {
  round: [[30, 3], [62, -4, 98, 2, 99, 38], [101, 78, 84, 100, 48, 99], [14, 99, -2, 82, 1, 46], [4, 14, 26, 0, 74, 7]],
  square: [[40, 1], [70, -2, 100, -3, 101, 22], [103, 60, 103, 98, 80, 101], [50, 103, 10, 103, -1, 94], [-4, 60, -4, 10, 8, 2], [30, -3, 60, -2, 80, 6]],
};
const SIGNS: Record<MainAnswer, string> = {
  real: "M3 18 C6 21 9 25 12 29 C16 19 22 9 30 3",
  ai: "M2 28 L10 4 L18 28 M5 19 L15 19 M27 4 L27 28",
  not_sure: "M8 10 C8 1 25 0 24 10 C23 17 15 15 16 22 M16 29 L16 29.5",
};

/** Two lines, one strong and one thin, look like a wax pencil. */
function Line({ d, width }: { d: string; width: number }) {
  return (
    <>
      <path d={d} pathLength={1} strokeWidth={width} />
      <path d={d} pathLength={1} strokeWidth={width / 2} opacity={0.55} transform={`translate(${width * 0.45} ${width * -0.27})`} />
    </>
  );
}

interface CircleProps {
  answer: MainAnswer;
  shape?: keyof typeof SHAPES;
  room?: number;
  width?: number;
  /** For white prints, which stay white in dark mode */
  onPaper?: boolean;
}

/** A pencil line around its parent. The parent needs `position: relative`. */
export function PencilCircle({ answer, shape = "round", room = 16, width = 6, onPaper = false }: CircleProps) {
  const svg = useRef<SVGSVGElement>(null);
  const [size, setSize] = useState<[number, number] | null>(null);

  useLayoutEffect(() => {
    const host = svg.current?.parentElement;
    if (!host) return;
    const measure = () => setSize([host.offsetWidth + room * 2, host.offsetHeight + room * 2]);
    measure();
    if (typeof ResizeObserver === "undefined") return;
    const watcher = new ResizeObserver(measure);
    watcher.observe(host);
    return () => watcher.disconnect();
  }, [room]);

  const place = (points: number[]) =>
    points.map((value, i) => ((value / 100) * (size?.[i % 2] ?? 0)).toFixed(1)).join(" ");
  const [first = [], ...rest] = SHAPES[shape];
  const style: CSSProperties = { left: -room, top: -room, width: size?.[0], height: size?.[1] };
  return (
    <svg ref={svg} className={`pencil ${onPaper ? "on-paper" : ""} is-${answer}`} style={style} aria-hidden="true">
      {size && <Line d={`M${place(first)}${rest.map((part) => `C${place(part)}`).join("")}`} width={width} />}
    </svg>
  );
}

/** A small round sticker with the sign of an answer, for the corner of a print. */
export function Stamp({ answer }: { answer: MainAnswer }) {
  return (
    <span className={`stamp is-${answer} on-paper`} aria-hidden="true">
      <svg viewBox="0 0 32 32" className="pencil">
        <Line d={SIGNS[answer]} width={4} />
      </svg>
    </span>
  );
}
