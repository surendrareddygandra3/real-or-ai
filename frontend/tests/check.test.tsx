import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { findProblem } from "../src/screens/check/CheckingContext";
import { MEMBER, openWebsite, VISITOR } from "./tools";

/** Stands in for the upload. The test decides when, and with what, the server answers. */
class Upload {
  static all: Upload[] = [];
  upload: { onprogress?: (event: object) => void; onload?: () => void } = {};
  status = 0;
  response: unknown = null;
  isStopped = false;
  name = "";
  onload?: () => void;
  onerror?: () => void;
  onabort?: () => void;
  onloadend?: () => void;
  open() {}
  send(body: FormData) {
    this.name = (body.get("photo") as File).name;
    Upload.all.push(this);
  }
  abort() {
    this.isStopped = true;
    this.onabort?.();
    this.onloadend?.();
  }
  answer(status: number, response: unknown) {
    this.status = status;
    this.response = response;
    if (status) this.onload?.();
    else this.onerror?.();
    this.onloadend?.();
  }
}

const photo = (name = "tree.jpg", type = "image/jpeg") => new File(["photo"], name, { type });
const makeCheck = (id: string, answer = "real") => ({
  id,
  file_name: `${id}.jpg`,
  checked_at: "2026-12-28T10:00:00Z",
  main: { answer, confidence: 0.9, reason: "Both models agree.", tip: null },
  answers: [
    { model: "cnn", name: "Model 1", answer: "real", confidence: 0.9, best_in_our_tests: true },
    { model: "hybrid", name: "Model 2", answer: "real", confidence: 0.8, best_in_our_tests: false },
  ],
  feedback: null,
});
const upload = async (i: number) => {
  await waitFor(() => expect(Upload.all.length).toBeGreaterThan(i));
  return Upload.all[i]!;
};
const answer = async (i: number, status: number, response: unknown) => {
  const one = await upload(i);
  await act(async () => one.answer(status, response));
};
const input = () => screen.findByLabelText<HTMLInputElement>("Choose photos", { selector: "input" });

beforeEach(() => {
  Upload.all = [];
  vi.stubGlobal("XMLHttpRequest", Upload);
  URL.createObjectURL = () => "blob:photo";
  URL.revokeObjectURL = () => {};
});

test("one photo shows its progress and then opens its result", async () => {
  const { person, router } = openWebsite("/check", MEMBER);
  await person.upload(await input(), photo());
  const sending = await upload(0);
  act(() => sending.upload.onprogress?.({ lengthComputable: true, loaded: 40, total: 100 }));
  expect(screen.getByText("Sending your photo, 40%")).toBeTruthy();
  act(() => sending.upload.onload?.());
  expect(screen.getByText("Two models are looking at it.")).toBeTruthy();
  await answer(0, 200, makeCheck("tree"));
  expect(await screen.findByRole("heading", { level: 1, name: "Real photo" })).toBeTruthy();
  expect(router.state.location.pathname).toBe("/check/tree");
  await person.click(screen.getByRole("button", { name: "Check another photo" }));
  expect(await screen.findByRole("heading", { name: "Is it real?" })).toBeTruthy();
});

test("cancel stops the check", async () => {
  const { person } = openWebsite("/check", MEMBER);
  await person.upload(await input(), photo());
  const sending = await upload(0);
  await person.click(screen.getByRole("button", { name: "Cancel" }));
  expect(sending.isStopped).toBe(true);
  expect(screen.getByRole("heading", { name: "Is it real?" })).toBeTruthy();
  expect(screen.getByRole("alert").textContent).toBe("");
});

test("without a connection the same photo can be tried again", async () => {
  const { person } = openWebsite("/check", MEMBER);
  await person.upload(await input(), photo());
  await answer(0, 0, null);
  expect(screen.getByRole("alert").textContent).toMatch(/connection|reach/i);
  await person.click(screen.getByRole("button", { name: "Try again" }));
  expect((await upload(1)).name).toBe("tree.jpg");
});

test("the message of the server is shown, and a wrong photo has no second try", async () => {
  const { person } = openWebsite("/check", MEMBER);
  await person.upload(await input(), photo());
  await answer(0, 422, { detail: "This photo is too small." });
  expect(screen.getByText("This photo is too small.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
});

test("wrong files are found before the upload", () => {
  expect(findProblem(photo())).toBeNull();
  expect(findProblem(photo("phone.HEIC", ""))).toBeNull(); // some browsers do not know this type
  expect(findProblem(photo("notes.pdf", "application/pdf"))).toMatch(/not a photo/);
  expect(findProblem(new File([], "empty.jpg", { type: "image/jpeg" }))).toMatch(/empty/);
  const sized = (size: number) => Object.defineProperty(photo(), "size", { value: size });
  expect(findProblem(sized(25 * 1024 * 1024))).toBeNull();
  expect(findProblem(sized(25 * 1024 * 1024 + 1))).toMatch(/25 MB/);
});

test("several photos are checked one after another, and a wrong file stops nothing", async () => {
  openWebsite("/check", MEMBER);
  const files = [photo("one.jpg"), photo("notes.pdf", "application/pdf"), photo("two.jpg")];
  fireEvent.drop(await screen.findByText("Drop photos here"), { dataTransfer: { files } });
  expect(await screen.findByRole("heading", { name: "Checking 3 files" })).toBeTruthy();
  expect(Upload.all.map(({ name }) => name)).toEqual(["one.jpg"]);
  await answer(0, 200, makeCheck("one"));
  await answer(1, 200, makeCheck("two", "ai"));
  expect(Upload.all.map(({ name }) => name)).toEqual(["one.jpg", "two.jpg"]);
  expect(screen.getByRole("heading", { name: "All done" })).toBeTruthy();
  expect(screen.getByText("1 real, 1 AI-generated, 0 not sure, 1 not checked")).toBeTruthy();
  expect(screen.getByRole("link", { name: /two\.jpg: AI-generated/ }).getAttribute("href")).toBe("/check/two");
});

test("only ten photos are checked at once", async () => {
  openWebsite("/check", MEMBER);
  const files = Array.from({ length: 12 }, (_, i) => photo(`${i}.jpg`));
  fireEvent.drop(await screen.findByText("Drop photos here"), { dataTransfer: { files } });
  expect(await screen.findByText(/You chose 12 files. Only the first 10/)).toBeTruthy();
  expect(screen.getAllByRole("listitem")).toHaveLength(10);
});

test("stop keeps what is ready, and the rest can be tried again", async () => {
  const { person } = openWebsite("/check", MEMBER);
  fireEvent.drop(await screen.findByText("Drop photos here"), {
    dataTransfer: { files: [photo("one.jpg"), photo("two.jpg"), photo("three.jpg")] },
  });
  await answer(0, 200, makeCheck("one"));
  const second = await upload(1);
  await person.click(screen.getByRole("button", { name: "Stop" }));
  expect(second.isStopped).toBe(true);
  expect(Upload.all).toHaveLength(2);
  expect(screen.getByRole("link", { name: /one\.jpg/ })).toBeTruthy();
  await person.click(screen.getAllByRole("button", { name: "Try again" })[1]!);
  expect((await upload(2)).name).toBe("three.jpg");
});

test("a pasted photo is checked", async () => {
  openWebsite("/check", MEMBER);
  await input();
  fireEvent.paste(window, { clipboardData: { files: [photo("pasted.png", "image/png")] } });
  expect((await upload(0)).name).toBe("pasted.png");
});

test("after the login has ended, nothing of the photos stays", async () => {
  const { router } = openWebsite("/check", MEMBER);
  fireEvent.drop(await screen.findByText("Drop photos here"), { dataTransfer: { files: [photo("one.jpg"), photo("two.jpg")] } });
  await answer(0, 401, { detail: "Log in first." });
  await waitFor(() => expect(router.state.location.pathname).toBe("/login"));
  expect(screen.queryByText("one.jpg")).toBeNull();
  expect(Upload.all).toHaveLength(1);
});

test("the camera explains what to do if it is refused or missing", async () => {
  const getUserMedia = vi.fn().mockRejectedValue(new DOMException("", "NotAllowedError"));
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: { getUserMedia } });
  const { person } = openWebsite("/check", MEMBER);
  await person.click(await screen.findByRole("button", { name: "Take a photo" }));
  expect(await screen.findByText(/may not use the camera/)).toBeTruthy();
  getUserMedia.mockRejectedValue(new DOMException("", "NotFoundError"));
  fireEvent.click(screen.getByText("Try again"));
  expect(await screen.findByText(/found no camera/)).toBeTruthy();
});

test("the camera is turned off when its window closes", async () => {
  const stop = vi.fn();
  const track = { stop, getSettings: () => ({ facingMode: "user" }) };
  const stream = { getTracks: () => [track], getVideoTracks: () => [track] };
  const value = { getUserMedia: async () => stream, enumerateDevices: async () => [{ kind: "videoinput" }] };
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value });
  const { person } = openWebsite("/check", MEMBER);
  await person.click(await screen.findByRole("button", { name: "Take a photo" }));
  await waitFor(() => expect(document.querySelector("video")?.className).toBe("mirror"));
  await waitFor(() => expect(screen.queryByText(/found no camera|does not work/)).toBeNull());
  expect(document.querySelector("dialog")?.open).toBe(true);
  stop.mockClear();
  fireEvent.click(screen.getByText("Close"));
  await waitFor(() => expect(stop).toHaveBeenCalled());
  expect(document.querySelector("dialog")).toBeNull();
});

test("visitors log in first", async () => {
  const { router } = openWebsite("/check", VISITOR);
  await waitFor(() => expect(router.state.location.pathname).toBe("/login"));
});
