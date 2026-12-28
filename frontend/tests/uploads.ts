import { act, screen, waitFor } from "@testing-library/react";
import { expect, vi } from "vitest";

/** Stands in for the upload. The test decides when, and with what, the server answers. */
export class Upload {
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

export const photo = (name = "tree.jpg", type = "image/jpeg") => new File(["photo"], name, { type });
export const makeCheck = (id: string, answer = "real") => ({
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
export const upload = async (i: number) => {
  await waitFor(() => expect(Upload.all.length).toBeGreaterThan(i));
  return Upload.all[i]!;
};
export const answer = async (i: number, status: number, response: unknown) => {
  const one = await upload(i);
  await act(async () => one.answer(status, response));
};
export const input = () => screen.findByLabelText<HTMLInputElement>("Choose photos", { selector: "input" });

/** Use it in place of the real upload. */
export function useUploads() {
  Upload.all = [];
  vi.stubGlobal("XMLHttpRequest", Upload);
  URL.createObjectURL = () => "blob:photo";
  URL.revokeObjectURL = () => {};
}
