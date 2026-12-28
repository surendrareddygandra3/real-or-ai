import { screen, waitFor, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { MEMBER, openWebsite, VISITOR } from "./tools";

const exam = { test: "New exam", app: { right: 64.2, not_sure: 25.8, wrong: 10, right_when_answered: 86.5 } };
const SCORES = { "GET /scores": [200, { tests: [exam] }] } as const;

test("a right guess shows which face is real", async () => {
  const { person } = openWebsite("/", { ...VISITOR, ...SCORES } as never);
  expect(screen.queryByText("Real photo")).toBeNull();
  await person.click(screen.getByRole("button", { name: /moustache/ }));
  expect(screen.getByText("Real photo")).toBeTruthy();
  expect(screen.getByText("AI-generated")).toBeTruthy();
  expect(screen.getByText(/^Right.*Both our models agree with you/)).toBeTruthy();
});

test("only the first guess counts", async () => {
  const { person } = openWebsite("/", VISITOR);
  await person.click(screen.getByRole("button", { name: /grey hair/ }));
  await person.click(screen.getByRole("button", { name: /moustache/ }));
  expect(screen.getByText(/That one was made by AI/)).toBeTruthy();
});

test("the 100 frames show the scores of the server", async () => {
  openWebsite("/", { ...VISITOR, ...SCORES } as never);
  const frames = await screen.findByRole("img", { name: "100 small frames: 64 right, 26 not sure, 10 wrong" });
  expect(frames.querySelectorAll(".wrong")).toHaveLength(10);
});

test("without the scores the rest of the page still works", async () => {
  openWebsite("/", { ...VISITOR, "GET /scores": [500] });
  await screen.findByRole("link", { name: "Log in" });
  expect(screen.queryByText(/not sure/)).toBeNull();
});

test("the menu is different for visitors and users", async () => {
  openWebsite("/", MEMBER);
  const menu = screen.getByRole("navigation", { name: "Main" });
  await within(menu).findByRole("link", { name: "History" });
  expect(within(menu).queryByRole("link", { name: "Log in" })).toBeNull();
});

test("the choice of colours is saved", async () => {
  const { person } = openWebsite("/", VISITOR);
  await person.click(screen.getByRole("button", { name: "Use dark colours" }));
  expect(document.documentElement.dataset.theme).toBe("dark");
  expect(localStorage.getItem("theme")).toBe("dark");
  await person.click(screen.getByRole("button", { name: "Use light colours" }));
  expect(document.documentElement.dataset.theme).toBe("light");
});

test("a wrong link gets a friendly page, and the tab has its title", async () => {
  openWebsite("/nothing-here", VISITOR);
  await screen.findByRole("heading", { name: "This page does not exist" });
  await waitFor(() => expect(document.title).toBe("This page does not exist | Real or AI"));
});
