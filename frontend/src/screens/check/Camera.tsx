import { useCallback, useEffect, useRef, useState, type CSSProperties } from "react";
import { Problem } from "../../parts/Problem";
import { camera as texts } from "../../texts/check";
import "./Camera.css";

type Side = "environment" | "user"; // the camera at the back, or at the front

function explain(error: unknown): string {
  const name = error instanceof DOMException ? error.name : "";
  if (name === "NotAllowedError" || name === "SecurityError") return texts.refused;
  if (name === "NotFoundError" || name === "OverconstrainedError") return texts.missing;
  if (name === "NotReadableError" || name === "AbortError") return texts.inUse;
  return texts.unsupported;
}

function photoName(): string {
  const two = (value: number) => String(value).padStart(2, "0");
  const now = new Date();
  const day = [now.getFullYear(), two(now.getMonth() + 1), two(now.getDate())].join("-");
  return `camera ${day} ${two(now.getHours())}-${two(now.getMinutes())}-${two(now.getSeconds())}.jpg`;
}

/** Take a photo with the camera of the laptop or phone. The camera is off again when this closes. */
export function Camera({ onPhoto, onClose }: { onPhoto: (photo: File) => void; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const [side, setSide] = useState<Side>("environment");
  const [mirror, setMirror] = useState(false);
  const [hasOther, setHasOther] = useState(false);
  const [ready, setReady] = useState(false);
  const [shape, setShape] = useState(1); // width divided by height
  const [problem, setProblem] = useState<string | null>(null);
  const [tries, setTries] = useState(0);
  const [taken, setTaken] = useState<{ file: File; address: string } | null>(null);

  useEffect(() => {
    // No close() afterwards: it would send a "close" event to a window that has just opened again
    if (!dialog.current?.open) dialog.current?.showModal();
  }, []);

  useEffect(() => {
    let isOpen = true;
    let stream: MediaStream | null = null;
    const turnOff = () => stream?.getTracks().forEach((track) => track.stop());
    const turnOn = async () => {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error("no camera functions");
      stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: { ideal: side }, width: { ideal: 1920 }, height: { ideal: 1440 } },
      });
      if (!isOpen || !video.current) return turnOff();
      video.current.srcObject = stream;
      // For example, the cable was pulled out
      stream.getVideoTracks()[0]?.addEventListener("ended", () => {
        setReady(false);
        setProblem(texts.ended);
      });
      const facing = stream.getVideoTracks()[0]?.getSettings().facingMode;
      setMirror(facing !== "environment"); // people expect to see themselves as in a mirror
      const devices = await navigator.mediaDevices.enumerateDevices();
      if (isOpen) setHasOther(devices.filter(({ kind }) => kind === "videoinput").length > 1);
    };
    turnOn().catch((error: unknown) => {
      turnOff();
      if (isOpen) setProblem(explain(error));
    });
    return () => {
      isOpen = false;
      turnOff();
    };
  }, [side, tries]);

  useEffect(() => () => void (taken && URL.revokeObjectURL(taken.address)), [taken]);

  const take = useCallback(() => {
    const source = video.current;
    if (!source?.videoWidth) return;
    const canvas = document.createElement("canvas");
    canvas.width = source.videoWidth;
    canvas.height = source.videoHeight;
    canvas.getContext("2d")?.drawImage(source, 0, 0);
    canvas.toBlob(
      (blob) => {
        if (!blob) return setProblem(texts.unsupported);
        setTaken({ file: new File([blob], photoName(), { type: "image/jpeg" }), address: URL.createObjectURL(blob) });
      },
      "image/jpeg",
      0.95,
    );
  }, []);

  const turnOnAgain = (next: Side) => {
    setProblem(null);
    setReady(false);
    setSide(next);
    setTries(tries + 1);
  };
  const use = () => {
    if (!taken) return;
    onPhoto(taken.file);
    onClose();
  };
  return (
    <dialog ref={dialog} className="camera" aria-label={texts.title} onClose={onClose}>
      <div className="lens">
        <video
          ref={video}
          className={mirror ? "mirror" : ""}
          autoPlay
          playsInline
          muted
          hidden={problem !== null}
          onLoadedData={() => setReady(true)}
          onResize={({ currentTarget: { videoWidth, videoHeight } }) => videoHeight && setShape(videoWidth / videoHeight)}
        />
        {taken ? <img src={taken.address} alt="" /> : ready && !problem && <i style={{ "--shape": shape } as CSSProperties} />}
        {!ready && !problem && <p role="status">{texts.waiting}</p>}
        <Problem>{taken ? null : problem}</Problem>
      </div>
      {ready && !problem && <p className="tip">{texts.hint}</p>}
      <div className="controls">
        <button className="line" onClick={() => dialog.current?.close()}>
          {texts.close}
        </button>
        {taken ? (
          <>
            <button className="line" onClick={() => setTaken(null)}>
              {texts.retake}
            </button>
            <button className="go" onClick={use} autoFocus>
              {texts.use}
            </button>
          </>
        ) : problem ? (
          <button className="go" onClick={() => turnOnAgain("environment")}>
            {texts.again}
          </button>
        ) : (
          <>
            {hasOther && (
              <button className="line" onClick={() => turnOnAgain(side === "user" ? "environment" : "user")}>
                {texts.other}
              </button>
            )}
            <button className="go" onClick={take} disabled={!ready}>
              {texts.take}
            </button>
          </>
        )}
      </div>
    </dialog>
  );
}
