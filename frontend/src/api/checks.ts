import type { MainAnswer } from "../parts/Pencil";
import { common } from "../texts/common";
import { ask, LOGIN_ENDED, ServerError, toServerError } from "./server";

export type ModelKind = "cnn" | "hybrid";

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
/** The PDF. A link with this address downloads it. */
export const reportAddress = (id: string) =>
  `/api/checks/${id}/report?utc_minutes=${-new Date().getTimezoneOffset()}`;

export const readCheck = (id: string, signal?: AbortSignal) => ask<PhotoCheck>("GET", `/checks/${id}`, undefined, signal);
export const readAreas = (id: string, model: ModelKind, signal?: AbortSignal) =>
  ask<PhotoAreas>("GET", `/checks/${id}/areas/${model}`, undefined, signal);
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
