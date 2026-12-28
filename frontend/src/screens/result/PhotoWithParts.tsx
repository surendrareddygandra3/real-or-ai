import { useCallback, useEffect, useRef, useState } from "react";
import type { ModelKind, PhotoAreas, PhotoCheck } from "../../api/checks";
import { ServerError } from "../../api/server";
import { common } from "../../texts/common";
import { result as texts } from "../../texts/result";
import { percent } from "./ResultView";

interface PhotoProps {
  photo: string;
  name: string;
  check?: PhotoCheck;
  readAreas?: (model: ModelKind) => Promise<PhotoAreas>;
  onBroken: () => void;
}

const COLOUR = [214, 36, 110]; // the same as in the PDF
const prefersCalm = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? true;

/** The photo. The user can show the parts that mattered for each model, slide them away, and zoom in. */
export function PhotoWithParts({ photo, name, check, readAreas, onBroken }: PhotoProps) {
  const [shown, setShown] = useState<ModelKind | null>(null);
  const [found, setFound] = useState<Partial<Record<ModelKind, PhotoAreas>>>({});
  const [problem, setProblem] = useState<string | null>(null);
  const [share, setShare] = useState(100);
  const [zoomed, setZoomed] = useState(false);
  const [isWide, setIsWide] = useState(false);
  const sweep = useRef(0);
  const wanted = useRef<ModelKind | null>(null);
  const areas = shown ? found[shown] : undefined;

  useEffect(() => () => cancelAnimationFrame(sweep.current), []);

  // The line moves once by itself, to show that it can be dragged
  const startSweep = useCallback(() => {
    cancelAnimationFrame(sweep.current);
    if (prefersCalm()) return setShare(100);
    let start = 0;
    const step = (time: number) => {
      start ||= time;
      const part = Math.min(1, (time - start) / 900);
      setShare((1 - (1 - part) ** 3) * 62);
      if (part < 1) sweep.current = requestAnimationFrame(step);
    };
    sweep.current = requestAnimationFrame(step);
  }, []);

  const show = async (kind: ModelKind | null) => {
    wanted.current = kind;
    setShown(kind);
    setProblem(null);
    if (!kind || !readAreas) return;
    if (found[kind]) return startSweep();
    try {
      const news = await readAreas(kind);
      setFound((all) => ({ ...all, [kind]: news }));
      if (wanted.current === kind) startSweep();
    } catch (error) {
      if (wanted.current !== kind) return;
      setShown(null);
      setProblem(error instanceof ServerError ? error.message : common.notWorked);
    }
  };

  const explain = () => {
    if (problem) return problem;
    if (!shown) return texts.chooseModel;
    const model = check?.answers.find((one) => one.model === shown);
    if (!areas) return texts.measuring(model?.name ?? "");
    const { clear, confidence, confidence_covered, name: title } = areas.areas;
    if (!clear) return texts.noPart(title);
    return confidence_covered < 0.5
      ? texts.changes(title)
      : texts.lower(title, percent(confidence_covered), percent(confidence));
  };

  const square = areas?.square ?? { left: 0, top: 0, width: 1, height: 1 };
  const inside = Math.min(100, Math.max(0, ((share / 100 - square.left) / square.width) * 100));
  return (
    <>
      <figure className="print photo">
        <div className={`view ${areas ? "" : "plain"} ${shown && !areas ? "measuring" : ""}`}>
          <div className="zoom" style={zoomed ? { transform: "scale(2.4)", transformOrigin: findStrongest(areas) } : undefined}>
            <img
              src={photo}
              alt={texts.photoText(name)}
              onError={onBroken}
              onLoad={({ currentTarget: { naturalWidth: w, naturalHeight: h } }) => setIsWide(Math.max(w, h) > Math.min(w, h) * 1.25)}
            />
            {areas && (
              <Parts
                areas={areas}
                style={{
                  left: `${square.left * 100}%`,
                  top: `${square.top * 100}%`,
                  width: `${square.width * 100}%`,
                  height: `${square.height * 100}%`,
                  clipPath: `inset(0 ${100 - inside}% 0 0)`,
                }}
              />
            )}
          </div>
          {areas && (
            <>
              <i className="handle" style={{ left: `${share}%` }} />
              <input
                type="range"
                min={0}
                max={100}
                value={Math.round(share)}
                aria-label={texts.slider}
                onChange={(event) => {
                  cancelAnimationFrame(sweep.current);
                  setShare(Number(event.target.value));
                }}
              />
            </>
          )}
        </div>
        <figcaption className="under">
          <span title={name}>{name}</span>
        </figcaption>
      </figure>
      {check && readAreas && (
        <div className="parts">
          <div className="switch" role="group" aria-label={texts.parts}>
            <button aria-pressed={shown === null} onClick={() => void show(null)}>
              {texts.photo}
            </button>
            {check.answers.map(({ model, name: title }) => (
              <button key={model} aria-pressed={shown === model} onClick={() => void show(model)}>
                {title}
              </button>
            ))}
          </div>
          <button className="line slim" onClick={() => setZoomed(!zoomed)}>
            {zoomed ? texts.zoomOut : texts.zoomIn}
          </button>
          <p role="status">
            {explain()} {isWide && !problem && texts.middle}
          </p>
        </div>
      )}
    </>
  );
}

/** Where to zoom: the middle of the strongest part, or of the photo. */
function findStrongest(areas?: PhotoAreas): string {
  if (!areas) return "50% 50%";
  const { grid } = areas.areas;
  const all = grid.flat();
  const best = all.indexOf(Math.max(...all));
  const columns = grid[0]?.length ?? 1;
  const { left, top, width, height } = areas.square;
  const x = left + (((best % columns) + 0.5) / columns) * width;
  const y = top + ((Math.floor(best / columns) + 0.5) / grid.length) * height;
  return `${x * 100}% ${y * 100}%`;
}

/** The colour over the photo. The browser makes the edges between the cells soft. */
function Parts({ areas, style }: { areas: PhotoAreas; style: React.CSSProperties }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const pen = canvas.current?.getContext("2d");
    const { grid } = areas.areas;
    const rows = grid.length;
    const columns = grid[0]?.length ?? 0;
    if (!pen || !columns) return;
    const pixels = new ImageData(columns, rows);
    grid.flat().forEach((value, i) => pixels.data.set([...COLOUR, value * 185], i * 4));
    const small = document.createElement("canvas");
    small.width = columns;
    small.height = rows;
    small.getContext("2d")?.putImageData(pixels, 0, 0);
    pen.clearRect(0, 0, 320, 320);
    pen.imageSmoothingQuality = "high";
    pen.drawImage(small, 0, 0, 320, 320);
  }, [areas]);
  return <canvas ref={canvas} width={320} height={320} style={style} aria-hidden="true" />;
}
