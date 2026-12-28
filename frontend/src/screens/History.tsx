import { useCallback, useEffect, useEffectEvent, useRef, useState, type ReactNode, type RefObject } from "react";
import { Link, useSearchParams } from "react-router";
import { photoAddress, type HistoryRow } from "../api/checks";
import { Field } from "../parts/Field";
import { Page } from "../parts/Page";
import { Stamp, type MainAnswer } from "../parts/Pencil";
import { Problem } from "../parts/Problem";
import { useSending } from "../parts/useSending";
import { ANSWER_WORDS, common } from "../texts/common";
import { history } from "../texts/history";
import { friendlyDate } from "./history/friendlyDate";
import { slideAfter } from "./history/slideAfter";
import { useHistoryList } from "./history/useHistoryList";
import "./History.css";

type Filter = MainAnswer | "";
const FILTERS: Filter[] = ["", "ai", "real", "not_sure"];
/** So long after the last letter, the search starts, in milliseconds */
const TYPING_TIME = 300;
const LONGEST_SEARCH = 120;

export function History() {
  const [params, setParams] = useSearchParams();
  const search = (params.get("search") ?? "").trim().slice(0, LONGEST_SEARCH);
  const answer = FILTERS.find((filter) => filter === params.get("answer")) ?? "";
  const list = useHistoryList(search, answer);
  const { rows, total, isSearch, undoable } = list;
  const tools = useRef<HTMLDivElement>(null);
  const grid = useRef<HTMLUListElement>(null);

  const show = useCallback(
    (nextSearch: string, nextAnswer: Filter) => {
      const next = new URLSearchParams();
      if (nextSearch) next.set("search", nextSearch);
      if (nextAnswer) next.set("answer", nextAnswer);
      setParams(next, { replace: true, preventScrollReset: true });
    },
    [setParams],
  );
  const showAll = () => {
    show("", "");
    tools.current?.querySelector("input")?.focus();
  };

  const focusOn = (row?: HistoryRow) => {
    const button = row && grid.current?.querySelector<HTMLElement>(`[data-id="${row.id}"] button`);
    (button || document.getElementById("content"))?.focus();
  };
  const remove = (row: HistoryRow) => {
    const place = rows.indexOf(row);
    const next = rows[place + 1] ?? rows[place - 1];
    slideAfter(grid.current, () => list.remove(row));
    // The button is gone, so the keyboard goes on at the next print
    focusOn(next);
    if (!next && list.hasMore) list.readMore().catch(() => {}); // If this fails, "Show more" is still there
  };
  const undo = () => {
    slideAfter(grid.current, list.undo);
    focusOn(undoable.at(-1));
  };

  const isEmpty = !list.isFirst && !list.isLoading && !list.problem && total === 0;
  const isNew = isEmpty && !isSearch;
  return (
    <Page title={history.title} className="screen history">
      <div className="head">
        <h1>{history.title}</h1>
        <p role="status">
          {list.isFirst && <span className="hidden-text">{common.loading}</span>}
          {!list.isFirst && !list.problem && !isNew && (isSearch ? history.found(total) : history.count(total))}
        </p>
      </div>
      {!isNew && (
        <div ref={tools}>
          <Tools search={search} answer={answer} onShow={show} />
        </div>
      )}

      {list.isFirst && <EmptyPrints />}
      {list.problem && (
        <div className="no-list">
          <Problem>{list.problem}</Problem>
          <button className="line" aria-disabled={list.isLoading} onClick={list.tryAgain}>
            {history.tryAgain}
          </button>
        </div>
      )}
      {isNew && (
        <Message title={history.emptyTitle} text={history.emptyText}>
          <Link className="go" to="/check" viewTransition>
            {history.emptyButton}
          </Link>
        </Message>
      )}
      {isEmpty && isSearch && (
        <Message title={history.nothingTitle} text={history.nothingText}>
          <button className="line" onClick={showAll}>
            {history.showAll}
          </button>
        </Message>
      )}
      {rows.length > 0 && (
        <ul ref={grid} className="shots" aria-busy={list.isLoading}>
          {rows.map((row) => (
            <Shot key={row.id} row={row} onRemove={() => remove(row)} />
          ))}
        </ul>
      )}
      {list.hasMore && !list.isLoading && <More key={`${answer} ${search}`} readMore={list.readMore} grid={grid} />}

      <Notes count={undoable.length} onUndo={undo} problem={list.deleteProblem} onClose={list.closeProblem} />
    </Page>
  );
}

/** The search field and the filter. The search waits until the user stops typing. */
function Tools({ search, answer, onShow }: { search: string; answer: Filter; onShow: (search: string, answer: Filter) => void }) {
  const [text, setText] = useState(search);
  const [seen, setSeen] = useState(search);
  const [sent, setSent] = useState(search);

  // The address changed, but not by typing: for example with "Show all checks" or the menu
  if (search !== seen) {
    setSeen(search);
    if (search !== sent) {
      setText(search);
      setSent(search);
    }
  }

  useEffect(() => {
    const next = text.trim();
    if (next === search) return;
    const timer = setTimeout(() => {
      setSent(next);
      onShow(next, answer);
    }, TYPING_TIME);
    return () => clearTimeout(timer);
  }, [text, search, answer, onShow]);

  return (
    <search className="tools">
      <Field label={history.search} type="search" value={text} onValue={setText} maxLength={LONGEST_SEARCH} autoComplete="off" />
      <fieldset>
        <legend>{history.show}</legend>
        {FILTERS.map((filter) => (
          <label key={filter}>
            <input type="radio" name="answer" checked={filter === answer} onChange={() => onShow(search, filter)} />
            <span>{filter ? ANSWER_WORDS[filter] : history.all}</span>
          </label>
        ))}
      </fieldset>
    </search>
  );
}

/** One checked photo. */
function Shot({ row, onRemove }: { row: HistoryRow; onRemove: () => void }) {
  const { id, file_name, answer, checked_at } = row;
  return (
    <li data-id={id}>
      <Link className="print" to={`/check/${id}`} viewTransition>
        <span className="photo">
          <img src={photoAddress(id)} alt={history.photo(file_name)} loading="lazy" />
          <Stamp answer={answer} />
        </span>
        <strong className={`on-paper is-${answer}`}>{ANSWER_WORDS[answer]}</strong>
        <span className="file" title={file_name}>
          {file_name}
        </span>
        <time dateTime={checked_at}>{friendlyDate(checked_at)}</time>
      </Link>
      <button className="bin" aria-label={history.remove(file_name)} onClick={onRemove}>
        <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M5 7h14M10 7V4.500h4V7M7 7l.8 12.500h8.400L17 7M10.300 11v5M13.700 11v5" />
        </svg>
      </button>
    </li>
  );
}

/** Grey prints with the size of real ones, while the first page is loading. */
function EmptyPrints() {
  return (
    <ul className="shots loading" aria-hidden="true">
      {Array.from({ length: 10 }, (_, i) => (
        <li key={i}>
          <div className="print">
            <span className="photo" />
            <strong>&nbsp;</strong>
            <span className="file">&nbsp;</span>
            <time>&nbsp;</time>
          </div>
        </li>
      ))}
    </ul>
  );
}

/** A blank print with a text, if there is nothing to show. */
function Message({ title, text, children }: { title: string; text: string; children: ReactNode }) {
  return (
    <div className="nothing">
      <div className="print" aria-hidden="true">
        <span className="photo" />
      </div>
      <div>
        <h2>{title}</h2>
        <p>{text}</p>
        {children}
      </div>
    </div>
  );
}

function More({ readMore, grid }: { readMore: () => Promise<HistoryRow | undefined>; grid: RefObject<HTMLUListElement | null> }) {
  const { sending, problem, send } = useSending();
  const read = () =>
    send(async () => {
      const first = await readMore();
      // The keyboard goes on at the first new print
      requestAnimationFrame(() =>
        grid.current?.querySelector<HTMLElement>(`[data-id="${first?.id}"] a`)?.focus({ preventScroll: true }),
      );
    });
  return (
    <div className="more">
      <Problem>{problem}</Problem>
      <button className="line" aria-disabled={sending} onClick={() => void read()}>
        {sending ? common.loading : history.more}
      </button>
    </div>
  );
}

interface NotesProps {
  count: number;
  onUndo: () => void;
  problem: string | null;
  onClose: () => void;
}

/** The messages at the bottom: "Deleted" with Undo, and a delete that did not work. */
function Notes({ count, onUndo, problem, onClose }: NotesProps) {
  const pressed = useEffectEvent((event: KeyboardEvent) => {
    const isTyping = event.target instanceof HTMLInputElement && event.target.type !== "radio";
    if (event.key.toLowerCase() !== "z" || event.shiftKey || !(event.ctrlKey || event.metaKey) || isTyping) return;
    event.preventDefault();
    onUndo();
  });
  const isOpen = count > 0;
  useEffect(() => {
    if (!isOpen) return;
    const listen = (event: KeyboardEvent) => pressed(event);
    document.addEventListener("keydown", listen);
    return () => document.removeEventListener("keydown", listen);
  }, [isOpen]);

  return (
    <div className="notes">
      <div role="alert">
        {problem && (
          <p className="note">
            {problem}
            <button onClick={onClose}>{history.close}</button>
          </p>
        )}
      </div>
      <div role="status">
        {isOpen && (
          <p className="note">
            {history.deleted(count)}
            <button onClick={onUndo} aria-keyshortcuts="Control+Z">
              {history.undo}
            </button>
            <kbd>{history.undoKeys}</kbd>
          </p>
        )}
      </div>
    </div>
  );
}
