import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { HistoryRow } from "../src/api/checks";
import { friendlyDate } from "../src/screens/history/friendlyDate";
import { UNDO_TIME } from "../src/screens/history/useHistoryList";
import { MEMBER, openWebsite, type Reply } from "./tools";

// The fake clock also moves by itself, so that typing and waiting for texts work as always
beforeEach(() => void vi.useFakeTimers({ shouldAdvanceTime: true }));
afterEach(() => void vi.useRealTimers());

const ANSWERS = ["ai", "real", "not_sure"] as const;
const makeRows = (count: number): HistoryRow[] =>
  Array.from({ length: count }, (_, i) => ({
    id: `id${i + 1}`,
    file_name: `photo-${i + 1}.jpg`,
    checked_at: "2026-03-05T10:00:00Z",
    answer: ANSWERS[i % 3]!,
    confidence: 0.9,
  }));

/** A small server with saved checks, which works like the real one. */
function makeServer(count: number) {
  const server = { rows: makeRows(count), deleteReply: null as Reply | null };
  const readPage = (address: string): Reply => {
    const query = new URLSearchParams(address.split("?")[1]);
    const page = Number(query.get("page"));
    const fit = server.rows.filter(
      (row) => row.file_name.includes(query.get("search") ?? "") && (!query.get("answer") || row.answer === query.get("answer")),
    );
    return [200, { checks: fit.slice((page - 1) * 20, page * 20), total: fit.length, page, page_size: 20 }];
  };
  const remove = (id: string): Reply => {
    if (server.deleteReply) return server.deleteReply;
    server.rows = server.rows.filter((row) => row.id !== id);
    return [204];
  };
  const replies = new Proxy(MEMBER, {
    get(target, name) {
      const text = String(name);
      if (text.startsWith("GET /checks?")) return () => readPage(text);
      if (text.startsWith("DELETE /checks/")) return () => remove(text.replace("DELETE /checks/", ""));
      return Reflect.get(target, name) as unknown;
    },
  });
  return { server, replies };
}

function open(count: number, address = "/history") {
  const { server, replies } = makeServer(count);
  return { server, ...openWebsite(address, replies) };
}

const files = () => screen.queryAllByRole("link").flatMap((link) => link.querySelector(".file")?.textContent ?? []);
const bin = (number: number) => screen.findByRole("button", { name: `Delete photo-${number}.jpg` });
const later = (time: number) => act(() => vi.advanceTimersByTimeAsync(time));
const deletesIn = (asked: [string, unknown][]) => asked.map(([name]) => name).filter((name) => name.startsWith("DELETE"));

test("the saved checks are shown as prints that open the check", async () => {
  open(3);
  const link = (await screen.findByAltText("Photo photo-1.jpg")).closest("a")!;
  expect(link.getAttribute("href")).toBe("/check/id1");
  expect(link.textContent).toContain("AI-generated");
  expect(link.textContent).toContain("5 Mar 2026");
  expect(within(link).queryByRole("button")).toBeNull();
  expect(screen.getByText("3 checks")).toBeTruthy();
});

test("dates are easy to read", () => {
  const now = new Date(2026, 2, 1, 15, 0);
  expect(friendlyDate(new Date(2026, 2, 1, 14, 5).toISOString(), now)).toBe("Today, 14:05");
  expect(friendlyDate(new Date(2026, 1, 28, 9, 30).toISOString(), now)).toBe("Yesterday, 09:30");
  expect(friendlyDate(new Date(2025, 11, 26, 9, 30).toISOString(), now)).toBe("26 Dec 2025");
});

test("searching waits until the user stops typing, and is kept in the address", async () => {
  const { person, asked, router } = open(12);
  await bin(1);
  await person.type(screen.getByLabelText("Search by file name"), "photo-1");
  await screen.findByText("4 checks found");
  expect(files()).toEqual(["photo-1.jpg", "photo-10.jpg", "photo-11.jpg", "photo-12.jpg"]);
  expect(router.state.location.search).toBe("?search=photo-1");
  expect(router.state.historyAction).toBe("REPLACE");
  expect(asked.filter(([name]) => name.startsWith("GET /checks")).length).toBeLessThan(5);
});

test("the filter works together with the search from the address", async () => {
  const { person, router } = open(12, "/history?search=photo-1");
  await screen.findByText("4 checks found");
  expect(screen.getByLabelText<HTMLInputElement>("Search by file name").value).toBe("photo-1");
  await person.click(screen.getByLabelText("AI-generated"));
  await screen.findByText("2 checks found");
  expect(files()).toEqual(["photo-1.jpg", "photo-10.jpg"]);
  expect(router.state.location.search).toBe("?search=photo-1&answer=ai");
});

test("if nothing is found, one button shows everything again", async () => {
  const { person, router } = open(2, "/history?search=zebra&answer=real");
  await screen.findByRole("heading", { name: "Nothing found" });
  await person.click(screen.getByRole("button", { name: "Show all checks" }));
  await screen.findByText("2 checks");
  expect(router.state.location.search).toBe("");
  expect(screen.getByLabelText<HTMLInputElement>("Search by file name").value).toBe("");
});

test("an old answer that comes late does not replace the newer one", async () => {
  const { person } = open(12);
  await bin(1);
  const quick = window.fetch;
  let stopped = false;
  // The answer for "AI-generated" never comes, until the website stops asking for it
  vi.stubGlobal("fetch", (url: string, options: RequestInit) => {
    if (!url.includes("answer=ai")) return quick(url, options);
    return new Promise((_, reject) =>
      options.signal?.addEventListener("abort", () => {
        stopped = true;
        reject(new DOMException("Stopped", "AbortError"));
      }),
    );
  });
  await person.click(screen.getByLabelText("AI-generated"));
  await person.click(screen.getByLabelText("Real photo"));
  await screen.findByText("4 checks found");
  expect(stopped).toBe(true);
  expect(files()[0]).toBe("photo-2.jpg");
  expect(screen.queryByText(/did not work|no connection/)).toBeNull();
});

test("show more adds the next page and goes on at the first new print", async () => {
  const { person } = open(45);
  await bin(1);
  expect(files()).toHaveLength(20);
  await person.click(screen.getByRole("button", { name: "Show more" }));
  await bin(40);
  await waitFor(() => expect(document.activeElement?.getAttribute("href")).toBe("/check/id21"));
  await person.click(screen.getByRole("button", { name: "Show more" }));
  await bin(45);
  expect(new Set(files()).size).toBe(45);
  expect(files()).toHaveLength(45);
  expect(screen.queryByRole("button", { name: "Show more" })).toBeNull();
});

test("after a delete, show more does not skip a check", async () => {
  const { person, asked } = open(41);
  await person.click(await bin(3));
  await later(UNDO_TIME);
  await waitFor(() => expect(deletesIn(asked)).toHaveLength(1));
  await person.click(await bin(5)); // This one still waits while the next page is read
  await person.click(screen.getByRole("button", { name: "Show more" }));
  await bin(40);
  const more = screen.queryByRole("button", { name: "Show more" });
  if (more) await person.click(more);
  await bin(41);
  expect(files()).toEqual(makeRows(41).map((row) => row.file_name).filter((name) => !/-(3|5)\.jpg/.test(name)));
  expect(screen.getByText("39 checks")).toBeTruthy();
});

test("a delete can be undone, and then nothing is sent", async () => {
  const { person, asked } = open(3);
  await person.click(await bin(2));
  expect(files()).toEqual(["photo-1.jpg", "photo-3.jpg"]);
  expect(screen.getByText("2 checks")).toBeTruthy();
  expect(screen.getByText("Deleted").closest('[role="status"]')).toBeTruthy();
  expect(document.activeElement).toBe(await bin(3));
  await person.click(screen.getByRole("button", { name: "Undo" }));
  expect(files()).toEqual(["photo-1.jpg", "photo-2.jpg", "photo-3.jpg"]);
  expect(document.activeElement).toBe(await bin(2));
  await later(UNDO_TIME * 2);
  expect(deletesIn(asked)).toEqual([]);
});

test("the keyboard can undo with Ctrl+Z", async () => {
  const { person } = open(3);
  await person.click(await bin(2));
  await person.keyboard("{Control>}z{/Control}");
  expect(files()).toHaveLength(3);
  expect(screen.queryByText("Deleted")).toBeNull();
});

test("several deletes in a row are all sent after the time", async () => {
  const { person, asked } = open(4);
  await person.click(await bin(1));
  await person.click(await bin(2));
  await person.click(await bin(4));
  expect(screen.getByText("3 photos deleted")).toBeTruthy();
  await later(UNDO_TIME - 1000);
  expect(deletesIn(asked)).toEqual([]);
  await later(1500);
  expect(deletesIn(asked)).toEqual(["DELETE /checks/id1", "DELETE /checks/id2", "DELETE /checks/id4"]);
  expect(screen.queryByRole("button", { name: "Undo" })).toBeNull();
  expect(files()).toEqual(["photo-3.jpg"]);
  expect(screen.getByText("1 check")).toBeTruthy();
});

test("if a delete fails, the print comes back with the message of the server", async () => {
  const { person, server } = open(3);
  const text = "The photo could not be deleted. Try again in a moment.";
  server.deleteReply = [503, { detail: text }];
  await person.click(await bin(2));
  await later(UNDO_TIME);
  await bin(2);
  expect(screen.getByText(text).closest('[role="alert"]')).toBeTruthy();
  await person.click(screen.getByRole("button", { name: "Close" }));

  server.deleteReply = [503]; // no text: something between the website and the server has answered
  await person.click(await bin(2));
  await later(UNDO_TIME);
  expect(await screen.findByText(/There is no connection/)).toBeTruthy();
  expect(files()).toHaveLength(3);
});

test("leaving the screen sends the waiting deletes right away, one time", async () => {
  const { person, asked, router } = open(3);
  await person.click(await bin(1));
  await person.click(await bin(2));
  await act(() => router.navigate("/account"));
  await waitFor(() => expect(deletesIn(asked)).toEqual(["DELETE /checks/id1", "DELETE /checks/id2"]));
  await act(() => router.navigate("/history"));
  await bin(3);
  expect(files()).toEqual(["photo-3.jpg"]);
  await later(UNDO_TIME * 2);
  expect(deletesIn(asked)).toHaveLength(2);
});

test("closing the tab sends the waiting deletes in a way that survives it", async () => {
  const { person, asked } = open(3);
  await person.click(await bin(1));
  const send = vi.fn(window.fetch);
  vi.stubGlobal("fetch", send);
  fireEvent(window, new Event("pagehide"));
  expect(send).toHaveBeenCalledWith("/api/checks/id1", { method: "DELETE", keepalive: true });
  await later(UNDO_TIME * 2);
  expect(deletesIn(asked)).toHaveLength(1);
  expect(files()).toHaveLength(2);
});

test("deleting all prints on the screen brings the next ones", async () => {
  const { person, server } = open(21);
  await bin(1);
  for (let number = 1; number <= 20; number++) await person.click(await bin(number));
  await bin(21);
  await later(UNDO_TIME);
  await waitFor(() => expect(server.rows).toHaveLength(1));
  expect(files()).toEqual(["photo-21.jpg"]);
}, 20_000);

test("an empty history invites to the first check", async () => {
  open(0);
  await screen.findByRole("heading", { name: "No photos here yet" });
  expect(screen.getByRole("link", { name: "Check a photo" }).getAttribute("href")).toBe("/check");
  expect(screen.queryByLabelText("Search by file name")).toBeNull();
});

test("without a connection, the user can try again", async () => {
  let works = false;
  const { replies } = makeServer(2);
  const { person } = openWebsite("/history", {
    ...MEMBER,
    "GET /checks?page=1": () => {
      const reply = replies["GET /checks?page=1"];
      return works && typeof reply === "function" ? reply(undefined) : [0];
    },
  });
  await screen.findByText(/There is no connection/);
  expect(screen.queryByText("No photos here yet")).toBeNull();
  works = true;
  await person.click(screen.getByRole("button", { name: "Try again" }));
  await bin(1);
  expect(screen.queryByText(/There is no connection/)).toBeNull();
});
