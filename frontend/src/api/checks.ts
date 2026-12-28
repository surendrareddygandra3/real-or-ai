import type { MainAnswer } from "../parts/Pencil";
import { saveFile } from "../parts/saveFile";
import { common } from "../texts/common";
import { ask, LOGIN_ENDED, ServerError, toServerError } from "./server";

export type ModelKind = "cnn" | "hybrid";
/** What the user says about the main answer */
export type Feedback = "right" | "wrong";

export interface ModelAnswer {
  model: ModelKind;
  name: string;
  answer: "ai" | "real";
  /** From 0.5 to 1 */
  confidence: number;
  best_in_our_tests: boolean;
}

/** One saved check, as the server sends it. */
export interface PhotoCheck {
  id: string;
  file_name: string;
  checked_at: string;
  main: { answer: MainAnswer; confidence: number | null; reason: string; tip: string | null };
  answers: ModelAnswer[];
  feedback: Feedback | null;
}

export interface PhotoAreas {
  /** The part of the photo that the models see, as shares of its width and height */
  square: { left: number; top: number; width: number; height: number };
  areas: { model: ModelKind; name: string; grid: number[][]; confidence: number; confidence_covered: number; clear: boolean };
}

export interface HistoryRow {
  id: string;
  file_name: string;
  checked_at: string;
  answer: MainAnswer;
  confidence: number | null;
}

export interface HistoryPage {
  checks: HistoryRow[];
  /** How many checks fit the search, on all pages together */
  total: number;
  page: number;
  page_size: number;
}

export const photoAddress = (id: string) => `/api/checks/${id}/photo`;

/** Get the PDF and save it on this device. The first time it takes some seconds. */
export async function downloadReport(id: string): Promise<void> {
  let reply: Response;
  let file: Blob;
  try {
    reply = await fetch(`/api/checks/${id}/report?utc_minutes=${-new Date().getTimezoneOffset()}`);
    file = await reply.blob();
  } catch {
    throw new ServerError(common.noConnection, 0);
  }
  if (!reply.ok) {
    if (reply.status === 401) window.dispatchEvent(new Event(LOGIN_ENDED));
    throw toServerError(reply.status, await file.text().then(JSON.parse).catch(() => null));
  }
  const name = /filename\*=UTF-8''([^;]+)/i.exec(reply.headers.get("content-disposition") ?? "")?.[1];
  saveFile(file, name ? decodeURIComponent(name) : "report.pdf");
}

export const readCheck = (id: string, signal?: AbortSignal) => ask<PhotoCheck>("GET", `/checks/${id}`, undefined, signal);
export const readAreas = (id: string, model: ModelKind, signal?: AbortSignal) =>
  ask<PhotoAreas>("GET", `/checks/${id}/areas/${model}`, undefined, signal);
export const sendFeedback = (id: string, feedback: Feedback) => ask<null>("PUT", `/checks/${id}/feedback`, { feedback });
export const deleteCheck = (id: string) => ask<null>("DELETE", `/checks/${id}`);
export const deleteHistory = () => ask<null>("DELETE", "/checks");

export function readHistory(search: string, answer: MainAnswer | "", page: number, signal?: AbortSignal) {
  const query = new URLSearchParams({ page: String(page) });
  if (search.trim()) query.set("search", search.trim());
  if (answer) query.set("answer", answer);
  return ask<HistoryPage>("GET", `/checks?${query}`, undefined, signal);
}

/** Send one photo and get the result. `onSent` tells how much has arrived, from 0 to 1. */
export function checkPhoto(photo: File, onSent: (share: number) => void, signal: AbortSignal): Promise<PhotoCheck> {
  return new Promise((resolve, reject) => {
    // XMLHttpRequest, because fetch cannot tell how much was sent
    const request = new XMLHttpRequest();
    const stop = () => request.abort();
    const body = new FormData();
    body.append("photo", photo);
    request.open("POST", "/api/checks");
    request.responseType = "json";
    request.upload.onprogress = (event) => event.lengthComputable && onSent(event.loaded / event.total);
    request.upload.onload = () => onSent(1);
    request.onload = () => {
      if (request.status < 300) return resolve(request.response as PhotoCheck);
      if (request.status === 401) window.dispatchEvent(new Event(LOGIN_ENDED));
      reject(toServerError(request.status, request.response));
    };
    request.onerror = () => reject(new ServerError(common.noConnection, 0));
    request.onabort = () => reject(new DOMException("Stopped by the user", "AbortError"));
    request.onloadend = () => signal.removeEventListener("abort", stop);
    if (signal.aborted) return reject(new DOMException("Stopped by the user", "AbortError"));
    signal.addEventListener("abort", stop);
    request.send(body);
  });
}
