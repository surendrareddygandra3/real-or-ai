import { useCallback, useEffect, useRef, useState, type DragEvent } from "react";
import { Page } from "../../parts/Page";
import { Problem } from "../../parts/Problem";
import { check as texts } from "../../texts/check";
import { Examples } from "../result/Examples";
import { Camera } from "./Camera";
import { useChecking } from "./CheckingContext";
import "./Choose.css";

/** Drop, choose, paste or take photos. */
export function Choose({ problem, onAgain }: { problem?: string; onAgain?: () => void }) {
  const { start } = useChecking();
  const [over, setOver] = useState(false);
  const [camera, setCamera] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const closeCamera = useCallback(() => setCamera(false), []);

  useEffect(() => {
    const paste = (event: ClipboardEvent) => {
      const files = [...(event.clipboardData?.files ?? [])];
      if (!files.length || camera) return;
      event.preventDefault();
      start(files);
    };
    window.addEventListener("paste", paste);
    return () => window.removeEventListener("paste", paste);
  }, [start, camera]);

  // The whole screen takes the photos. Otherwise the browser would open a photo that missed the box
  const drag = (event: DragEvent) => {
    event.preventDefault();
    setOver(event.dataTransfer.types.includes("Files"));
  };
  const leave = (event: DragEvent) => {
    if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setOver(false);
  };
  const drop = (event: DragEvent) => {
    event.preventDefault();
    setOver(false);
    start([...event.dataTransfer.files]);
  };
  return (
    <Page title={texts.title} className="screen choose">
      <div onDragEnter={drag} onDragOver={drag} onDragLeave={leave} onDrop={drop}>
        <h1>{texts.title}</h1>
        <Problem>{problem ?? null}</Problem>
        {onAgain && (
          <button className="line again" onClick={onAgain}>
            {texts.again}
          </button>
        )}
        <div className="desk">
          <div className={`print empty ${over ? "over" : ""}`}>
            <div className="inner">
              <svg viewBox="0 0 64 64" aria-hidden="true">
                <rect x="9" y="13" width="46" height="38" rx="2" />
                <path d="M9 43l13-13 11 11 7-7 15 13" />
                <circle cx="41" cy="24" r="4" />
              </svg>
              <p className="big mouse">{over ? texts.dropNow : texts.drop}</p>
              <p className="big touch">{texts.add}</p>
              <div className="row">
                <button className="go" onClick={() => input.current?.click()}>
                  {texts.choose}
                </button>
                <button className="line" onClick={() => setCamera(true)}>
                  {texts.camera}
                </button>
              </div>
            </div>
            <p className="under">{texts.limits}</p>
            <input
              ref={input}
              type="file"
              accept="image/*,.heic,.heif"
              multiple
              hidden
              aria-label={texts.choose}
              onChange={(event) => {
                start([...(event.target.files ?? [])]);
                event.target.value = ""; // so that the same photo can be chosen again
              }}
            />
          </div>
          <div className="aside">
            <h2>{texts.aside}</h2>
            <p>{texts.asideText}</p>
            <Examples />
            <p className="small">{texts.files}</p>
          </div>
        </div>
      </div>
      {camera && <Camera onClose={closeCamera} onPhoto={(photo) => start([photo])} />}
    </Page>
  );
}
