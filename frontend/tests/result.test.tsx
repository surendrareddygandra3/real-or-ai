import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { MEMBER, openWebsite, VISITOR, type Reply } from "./tools";

const CHECK = {
  id: "abc",
  file_name: "market.jpg",
  checked_at: "2026-12-28T10:00:00Z",
  main: { answer: "ai", confidence: 0.93, reason: "Both models say AI.", tip: null },
  answers: [
    { model: "cnn", name: "Model 1", answer: "ai", confidence: 0.9399, best_in_our_tests: true },
    { model: "hybrid", name: "Model 2", answer: "real", confidence: 0.61, best_in_our_tests: false },
  ],
  feedback: null,
};
const makeAreas = (covered: number, clear = true) => ({
  square: { left: 0.125, top: 0, width: 0.75, height: 1 },
  areas: { model: "cnn", name: "Model 1", grid: [[0, 1], [0.2, 0]], confidence: 0.93, confidence_covered: covered, clear },
});
const SAVED = { ...MEMBER, "GET /checks/abc": [200, CHECK] as Reply };
const title = () => screen.findByRole("heading", { level: 1, name: "AI-generated" });

beforeEach(() => {
  // The test browser has no canvas
  HTMLCanvasElement.prototype.getContext = () => null;
});

test("a saved check shows the main answer and both models", async () => {
  openWebsite("/check/abc", SAVED);
  await title();
  expect(screen.getByText("Both models say AI.")).toBeTruthy();
  expect(screen.getByText("93% sure")).toBeTruthy(); // never rounded up
  expect(screen.getByText("61% sure")).toBeTruthy();
  expect(screen.getByText("best in our tests")).toBeTruthy();
  expect(screen.getAllByText(/The answer can be wrong/)).toHaveLength(1);
  expect(screen.getByAltText(/market\.jpg/).getAttribute("src")).toBe("/api/checks/abc/photo");
});

test("the important parts are asked for once, and explained", async () => {
  const { asked, person } = openWebsite("/check/abc", { ...SAVED, "GET /checks/abc/areas/cnn": [200, makeAreas(0.31)] });
  await title();
  await person.click(screen.getByRole("button", { name: "Model 1" }));
  expect(await screen.findByText(/Model 1 changes its answer/)).toBeTruthy();
  const slider = screen.getByRole("slider");
  fireEvent.change(slider, { target: { value: "20" } });
  expect((slider as HTMLInputElement).value).toBe("20");
  await person.click(screen.getByRole("button", { name: "Photo" }));
  expect(screen.queryByRole("slider")).toBeNull();
  await person.click(screen.getByRole("button", { name: "Model 1" }));
  expect(screen.getByRole("slider")).toBeTruthy();
  expect(asked.filter(([name]) => name.includes("areas"))).toHaveLength(1);
});

test("the text says it if covering changes little, or no part decided", async () => {
  const { person } = openWebsite("/check/abc", {
    ...SAVED,
    "GET /checks/abc/areas/cnn": [200, makeAreas(0.72)],
    "GET /checks/abc/areas/hybrid": [200, makeAreas(0.93, false)],
  });
  await title();
  await person.click(screen.getByRole("button", { name: "Model 1" }));
  expect(await screen.findByText(/is 72% sure, not 93%/)).toBeTruthy();
  await person.click(screen.getByRole("button", { name: "Model 2" }));
  expect(await screen.findByText(/No single part decided/)).toBeTruthy();
});

test("a problem with the important parts leaves the photo as it is", async () => {
  const { person } = openWebsite("/check/abc", { ...SAVED, "GET /checks/abc/areas/cnn": [0] });
  await title();
  await person.click(screen.getByRole("button", { name: "Model 1" }));
  await waitFor(() => expect(screen.getByRole("button", { name: "Photo" }).getAttribute("aria-pressed")).toBe("true"));
  expect(screen.queryByRole("slider")).toBeNull();
});

test("feedback is saved, and shown when the check is opened again", async () => {
  const { asked, person } = openWebsite("/check/abc", { ...SAVED, "PUT /checks/abc/feedback": [204] });
  await title();
  expect(screen.getByText(/It does not change the result/)).toBeTruthy();
  await person.click(screen.getByRole("button", { name: "No" }));
  expect(await screen.findByText(/Thank you/)).toBeTruthy();
  expect(asked).toContainEqual(["PUT /checks/abc/feedback", { feedback: "wrong" }]);
  expect(screen.getByRole("button", { name: "No" }).getAttribute("aria-pressed")).toBe("true");
});

test("the PDF is saved with its real name, and a problem is shown", async () => {
  const saved: string[] = [];
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
    saved.push(this.download);
  });
  URL.createObjectURL = () => "blob:pdf";
  URL.revokeObjectURL = () => {};
  const { person } = openWebsite("/check/abc", SAVED);
  await title();
  const old = globalThis.fetch;
  const headers = { "Content-Disposition": "attachment; filename=\"report.pdf\"; filename*=UTF-8''market%20%E2%9C%93.pdf" };
  vi.stubGlobal("fetch", async () => new Response("pdf", { headers }));
  await person.click(screen.getByRole("button", { name: "Download PDF" }));
  await waitFor(() => expect(saved).toEqual(["market ✓.pdf"]));
  vi.stubGlobal("fetch", async () => new Response('{"detail":"This check was deleted."}', { status: 404 }));
  await person.click(await screen.findByRole("button", { name: "Download PDF" }));
  expect(await screen.findByText("This check was deleted.")).toBeTruthy();
  vi.stubGlobal("fetch", old);
  vi.restoreAllMocks();
});

test("deleting asks first, and then opens the history", async () => {
  const { asked, person, router } = openWebsite("/check/abc", { ...SAVED, "DELETE /checks/abc": [204] });
  await title();
  await person.click(screen.getByRole("button", { name: "Delete this check" }));
  await person.click(screen.getByRole("button", { name: "Keep it" }));
  expect(asked.some(([name]) => name.startsWith("DELETE"))).toBe(false);
  await person.click(screen.getByRole("button", { name: "Delete this check" }));
  await person.click(screen.getByRole("button", { name: "Delete" }));
  await waitFor(() => expect(router.state.location.pathname).toBe("/history"));
  expect(asked.filter(([name]) => name === "DELETE /checks/abc")).toHaveLength(1);
});

test("a check that does not exist leads to the history", async () => {
  openWebsite("/check/abc", { ...MEMBER, "GET /checks/abc": [404, { detail: "This check does not exist." }] });
  expect(await screen.findByText("This check does not exist.")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Go to your history" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
});

test("without a connection the result can be tried again", async () => {
  let isOnline = false;
  const { person } = openWebsite("/check/abc", { ...MEMBER, "GET /checks/abc": () => (isOnline ? [200, CHECK] : [0]) });
  const again = await screen.findByRole("button", { name: "Try again" });
  isOnline = true;
  await person.click(again);
  await title();
});

test("visitors can open an example, but not a wrong one", async () => {
  const { person, router, asked } = openWebsite("/example/street", VISITOR);
  expect(await screen.findByText(/example with the real answers/)).toBeTruthy();
  await person.click(screen.getByRole("button", { name: "Model 1" }));
  expect(await screen.findByRole("slider")).toBeTruthy();
  expect(asked.every(([name]) => name === "GET /account")).toBe(true);
  await router.navigate("/example/toString");
  await waitFor(() => expect(screen.queryByRole("slider")).toBeNull());
  expect(screen.queryByText(/example with the real answers/)).toBeNull();
});
