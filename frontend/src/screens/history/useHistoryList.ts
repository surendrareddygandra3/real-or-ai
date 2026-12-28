import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { deleteCheck, readHistory, type HistoryPage, type HistoryRow } from "../../api/checks";
import { ServerError } from "../../api/server";
import type { MainAnswer } from "../../parts/Pencil";
import { common } from "../../texts/common";

/** How long the user can undo a delete, in milliseconds */
export const UNDO_TIME = 6000;

interface Request {
  search: string;
  answer: MainAnswer | "";
}

interface Result {
  request: Request;
  /** Everything we have read and that is still on the server, also prints that wait for their delete */
  rows: HistoryRow[];
  total: number;
  pageSize: number;
  hasMore: boolean;
  problem: string | null;
}

// Reading and deleting go one after another. So no page is read while a delete moves the pages.
// It is outside of the hook, because the last deletes run after the user has left the screen
let line: Promise<unknown> = Promise.resolve();
function inLine<Value>(work: () => Promise<Value>): Promise<Value> {
  const result = line.then(work);
  line = result.catch(() => {});
  return result;
}

const toText = (error: unknown) => (error instanceof ServerError ? error.message : common.notWorked);
const without = (rows: HistoryRow[], gone: HistoryRow[]) => rows.filter(({ id }) => !gone.some((row) => row.id === id));
const fits = (row: HistoryRow, { search, answer }: Request) =>
  row.file_name.toLowerCase().includes(search.toLowerCase()) && (!answer || row.answer === answer);

/** A state that timers can also read, always with its newest value. */
function useNewest<Value>(first: Value) {
  const [value, setValue] = useState(first);
  const newest = useRef(first);
  const change = useCallback((next: Value) => {
    newest.current = next;
    setValue(next);
  }, []);
  return [value, newest, change] as const;
}

/** The prints for one search, page after page, and deleting with undo. */
export function useHistoryList(search: string, answer: MainAnswer | "") {
  const [attempt, setAttempt] = useState(0);
  const [result, resultRef, setResult] = useNewest<Result | null>(null);
  const [undoable, undoableRef, setUndoable] = useNewest<HistoryRow[]>([]);
  const [sending, sendingRef, setSending] = useNewest<HistoryRow[]>([]);
  const [deleteProblem, setDeleteProblem] = useState<string | null>(null);
  const timer = useRef<number>(undefined);
  const reading = useRef<AbortController>(null);

  // A new attempt is a new request, also if the search is the same
  const request = useMemo<Request & { attempt: number }>(() => ({ search, answer, attempt }), [search, answer, attempt]);

  useEffect(() => {
    const stop = new AbortController();
    reading.current = stop;
    inLine(async () => {
      if (stop.signal.aborted) return;
      const { checks, total, page_size } = await readHistory(request.search, request.answer, 1, stop.signal);
      if (stop.signal.aborted) return;
      setResult({ request, rows: checks, total, pageSize: page_size, hasMore: total > page_size, problem: null });
    }).catch((error: unknown) => {
      if (stop.signal.aborted) return;
      setResult({ request, rows: [], total: 0, pageSize: 1, hasMore: false, problem: toText(error) });
    });
    return () => stop.abort();
  }, [request, setResult]);

  /** Read the next page. Returns the first new print. */
  const readMore = () => {
    const signal = reading.current?.signal;
    return inLine(async () => {
      const before = resultRef.current;
      if (!before || !signal || signal.aborted) return;
      const rows = [...before.rows];
      let page = Math.floor(rows.length / before.pageSize) + 1;
      let next: HistoryPage;
      // After deletes, the next page starts with prints that we have. If it has few new ones, read one more
      do {
        next = await readHistory(before.request.search, before.request.answer, page, signal);
        if (signal.aborted) return;
        rows.push(...without(next.checks, rows));
        page += 1;
      } while (next.page * next.page_size < next.total && rows.length - before.rows.length < next.page_size / 2);
      setResult({ ...before, rows, total: next.total, hasMore: next.page * next.page_size < next.total });
      return rows[before.rows.length];
    });
  };

  const forget = useCallback(
    (row: HistoryRow) => {
      const now = resultRef.current;
      if (now) {
        setResult({ ...now, rows: without(now.rows, [row]), total: now.total - (fits(row, now.request) ? 1 : 0) });
      }
      setSending(without(sendingRef.current, [row]));
    },
    [resultRef, sendingRef, setResult, setSending],
  );

  /** The time to undo is over: now really delete. */
  const sendDeletes = useCallback(() => {
    window.clearTimeout(timer.current);
    const rows = undoableRef.current;
    if (!rows.length) return;
    setUndoable([]);
    setSending([...sendingRef.current, ...rows]);
    const send = async (row: HistoryRow) => {
      try {
        await deleteCheck(row.id);
      } catch (error) {
        // 404: it is already deleted, for example in another tab
        if (!(error instanceof ServerError && error.status === 404)) {
          setSending(without(sendingRef.current, [row]));
          setDeleteProblem(toText(error));
          return;
        }
      }
      forget(row);
    };
    void inLine(() => Promise.all(rows.map(send)));
  }, [forget, sendingRef, undoableRef, setSending, setUndoable]);

  // Leaving the screen, or closing the tab, ends the time to undo
  useEffect(() => {
    const closeTab = () => {
      window.clearTimeout(timer.current);
      const rows = undoableRef.current;
      setUndoable([]);
      for (const row of rows) {
        // keepalive: the browser sends this also after the tab is closed
        void fetch(`/api/checks/${row.id}`, { method: "DELETE", keepalive: true }).catch(() => {});
        forget(row);
      }
    };
    window.addEventListener("pagehide", closeTab);
    return () => {
      window.removeEventListener("pagehide", closeTab);
      sendDeletes();
    };
  }, [forget, undoableRef, sendDeletes, setUndoable]);

  const remove = (row: HistoryRow) => {
    setDeleteProblem(null);
    setUndoable([...undoableRef.current, row]);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(sendDeletes, UNDO_TIME);
  };
  const undo = () => {
    window.clearTimeout(timer.current);
    setUndoable([]);
  };

  const hidden = [...undoable, ...sending];
  return {
    request,
    isLoading: result?.request !== request,
    isFirst: result === null,
    problem: result?.problem ?? null,
    rows: without(result?.rows ?? [], hidden),
    total: result ? result.total - hidden.filter((row) => fits(row, result.request)).length : 0,
    hasMore: result?.hasMore ?? false,
    isSearch: Boolean(result?.request.search || result?.request.answer),
    undoable,
    deleteProblem,
    closeProblem: () => setDeleteProblem(null),
    tryAgain: () => setAttempt(attempt + 1),
    readMore,
    remove,
    undo,
  };
}
