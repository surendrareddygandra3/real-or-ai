import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { StrictMode } from "react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { vi } from "vitest";
import { UserProvider } from "../src/parts/UserContext";
import { routes } from "../src/routes";

export type Reply = [status: number, body?: unknown];
type Replies = Record<string, Reply | ((body: unknown) => Reply)>;

export const PERSON = { name: "Test Person", email: "test.person@example.com" };
export const VISITOR: Replies = { "GET /account": [401, { detail: "Log in first." }] };
export const MEMBER: Replies = { "GET /account": [200, PERSON] };

/** Open the website at one address. `replies` stands in for the server. Returns what was asked. */
export function openWebsite(address: string, replies: Replies) {
  const asked: [string, unknown][] = [];
  vi.stubGlobal("fetch", async (url: string, options: RequestInit = {}) => {
    const name = `${options.method ?? "GET"} ${url.replace("/api", "")}`;
    const body: unknown = typeof options.body === "string" ? JSON.parse(options.body) : options.body;
    asked.push([name, body]);
    const found = replies[name] ?? [404, { detail: `No reply for ${name}` }];
    const [status, answer] = typeof found === "function" ? found(body) : found;
    if (status === 0) throw new TypeError("Failed to fetch");
    return new Response(status === 204 ? null : JSON.stringify(answer ?? {}), { status });
  });
  const router = createMemoryRouter(routes, { initialEntries: [address] });
  render(
    <StrictMode>
      <UserProvider>
        <RouterProvider router={router} />
      </UserProvider>
    </StrictMode>,
  );
  return { asked, router, person: userEvent.setup() };
}
