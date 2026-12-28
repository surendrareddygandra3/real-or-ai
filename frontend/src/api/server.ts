import { common } from "../texts/common";

/** A problem with a text that the user can read. `status` is 0 if there was no connection. */
export class ServerError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

/** This event tells the website that the login has ended. */
export const LOGIN_ENDED = "login-ended";

/** Read the message of the server from an answer that was not good. */
export function toServerError(status: number, result: unknown): ServerError {
  const detail = (result as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return new ServerError(detail, status);
  // Without a text of our server, the answer came from something in between
  if (status >= 502 && status <= 504) return new ServerError(common.noConnection, 0);
  return new ServerError(common.notWorked, status);
}

/** Send something to the server. Returns its answer, or throws a ServerError. */
export async function ask<Answer>(method: string, address: string, body?: object, signal?: AbortSignal): Promise<Answer> {
  let reply: Response;
  try {
    reply = await fetch(`/api${address}`, {
      method,
      signal,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ServerError(common.noConnection, 0);
  }
  const result: unknown = reply.status === 204 ? null : await reply.json().catch(() => null);
  if (reply.ok) return result as Answer;
  const error = toServerError(reply.status, result);
  // Only for functions that need a login. A wrong password at the login is something else
  if (reply.status === 401 && address !== "/login" && address !== "/recover") {
    window.dispatchEvent(new Event(LOGIN_ENDED));
  }
  throw error;
}
