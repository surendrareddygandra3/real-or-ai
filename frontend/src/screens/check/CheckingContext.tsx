import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { checkPhoto, readCheck, type PhotoCheck } from "../../api/checks";
import { ServerError } from "../../api/server";
import { useUser } from "../../parts/UserContext";
import { check as texts, MOST_MEGABYTES } from "../../texts/check";
import { common } from "../../texts/common";

export const MOST_PHOTOS = 10;
const MOST_BYTES = MOST_MEGABYTES * 1024 * 1024;

export interface Item {
  key: number;
  file: File;
  /** The photo on this device, to show it before the server has it */
  preview: string;
  state: "waiting" | "working" | "done" | "failed";
  /** How much was sent, from 0 to 1 */
  sent: number;
  check?: PhotoCheck;
  problem?: string;
  canRetry?: boolean;
  /** The user has opened the result */
  seen?: boolean;
}

interface Checking {
  items: Item[];
  /** How many files the user chose, also if that was too many */
  chosen: number;
  /** Some photos are not checked yet */
  isBusy: boolean;
  start: (files: File[]) => void;
  retry: (key: number) => void;
  /** Stop the rest. What is ready stays */
  stop: () => void;
  /** Stop, and forget all photos of this round. The history keeps them */
  clear: () => void;
  /** The user has opened the result of this check */
  see: (id: string) => void;
  /** Take a deleted check out of this round. The others go on */
  remove: (id: string) => void;
  /** The photo of a check cannot be shown. Find out if it was deleted, for example in the history */
  look: (id: string) => void;
}

const CheckingContext = createContext<Checking | null>(null);
let nextKey = 1;

/** Find problems that need no server, so that nobody waits for an upload that cannot work. */
export function findProblem(file: File): string | null {
  const looksLikePhoto = file.type.startsWith("image/") || /\.(heic|heif|avif)$/i.test(file.name);
  if (!looksLikePhoto) return texts.notPhoto;
  if (file.size === 0) return texts.empty;
  return file.size > MOST_BYTES ? texts.tooBig : null;
}

/** Checks the photos one after another. It goes on while the user looks at other screens. */
export function CheckingProvider({ children }: { children: ReactNode }) {
  const { user } = useUser();
  const [items, setItems] = useState<Item[]>([]);
  const [chosen, setChosen] = useState(0);
  const round = useRef(new AbortController());
  const previews = useRef<string[]>([]);

  const change = useCallback((key: number, news: Partial<Item>) => {
    setItems((all) => all.map((item) => (item.key === key ? { ...item, ...news } : item)));
  }, []);

  const work = useCallback(
    async (list: Item[], signal: AbortSignal) => {
      for (const { key, file } of list) {
        if (signal.aborted) return;
        change(key, { state: "working", sent: 0, problem: undefined });
        try {
          const check = await checkPhoto(file, (sent) => !signal.aborted && change(key, { sent }), signal);
          if (!signal.aborted) change(key, { state: "done", check });
        } catch (error) {
          if (signal.aborted) return;
          const known = error instanceof ServerError ? error : null;
          if (known?.status === 401) return; // the login has ended, so the rest cannot work
          const canRetry = !known || known.status === 0 || known.status === 429 || known.status >= 500;
          change(key, { state: "failed", problem: known?.message ?? common.notWorked, canRetry });
        }
      }
    },
    [change],
  );

  const clear = useCallback(() => {
    round.current.abort();
    for (const preview of previews.current) URL.revokeObjectURL(preview);
    previews.current = [];
    setItems([]);
  }, []);

  const start = useCallback(
    (files: File[]) => {
      if (!files.length) return;
      clear();
      const list = files.slice(0, MOST_PHOTOS).map((file): Item => {
        const problem = findProblem(file);
        const preview = problem ? "" : URL.createObjectURL(file);
        if (preview) previews.current.push(preview);
        return { key: nextKey++, file, preview, sent: 0, state: problem ? "failed" : "waiting", problem: problem ?? undefined };
      });
      round.current = new AbortController();
      setChosen(files.length);
      setItems(list);
      void work(list.filter((item) => item.state === "waiting"), round.current.signal);
    },
    [clear, work],
  );

  const stop = useCallback(() => {
    round.current.abort();
    setItems((all) => all.map((item) => (isOpen(item) ? { ...item, state: "failed", problem: texts.stopped, canRetry: true } : item)));
  }, []);

  const retry = useCallback(
    (key: number) => {
      const item = items.find((one) => one.key === key);
      if (!item || item.state !== "failed") return;
      if (round.current.signal.aborted) round.current = new AbortController();
      void work([item], round.current.signal);
    },
    [items, work],
  );

  const see = useCallback((id: string) => {
    setItems((all) => all.map((item) => (item.check?.id === id && !item.seen ? { ...item, seen: true } : item)));
  }, []);

  const remove = useCallback((id: string) => setItems((all) => all.filter((item) => item.check?.id !== id)), []);

  const look = useCallback((id: string) => {
    const gone = { state: "failed", check: undefined, problem: texts.deleted } as const;
    readCheck(id).catch((error: unknown) => {
      if (!(error instanceof ServerError) || error.status !== 404) return;
      setItems((all) => all.map((item) => (item.check?.id === id ? { ...item, ...gone } : item)));
    });
  }, []);

  // The browser asks before the page is closed, because the photos that wait would be lost
  const isBusy = user != null && items.some(isOpen);
  useEffect(() => {
    if (!isBusy) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [isBusy]);

  // Another person may use this browser next, so nothing stays after logging out
  useEffect(() => {
    if (user === null) return clear;
  }, [user, clear]);
  useEffect(() => clear, [clear]);

  const own = user ? items : NOTHING;
  const value = useMemo(
    () => ({ items: own, chosen, isBusy, start, retry, stop, clear, see, remove, look }),
    [own, chosen, isBusy, start, retry, stop, clear, see, remove, look],
  );
  return <CheckingContext value={value}>{children}</CheckingContext>;
}
const NOTHING: Item[] = [];
const isOpen = (item: Item) => item.state === "waiting" || item.state === "working";

export function useChecking(): Checking {
  const checking = useContext(CheckingContext);
  if (!checking) throw new Error("useChecking needs a CheckingProvider");
  return checking;
}
