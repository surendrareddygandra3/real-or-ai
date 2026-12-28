import { screen, waitFor, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { questions } from "../src/texts/questions";
import { MEMBER, openWebsite, VISITOR } from "./tools";

const details = (question: string) => screen.getByText(question).closest("details") as HTMLDetailsElement;

test("a question opens and closes, and others stay as they are", async () => {
  const { person } = openWebsite("/questions", VISITOR);
  expect(screen.getByRole("heading", { level: 1, name: "Questions and answers" })).toBeTruthy();
  expect(details("Which files work?").open).toBe(false);
  await person.click(screen.getByText("Which files work?"));
  await person.click(screen.getByText("Is it free?"));
  expect(details("Which files work?").open).toBe(true);
  expect(details("Is it free?").open).toBe(true);
  await person.click(screen.getByText("Is it free?"));
  expect(details("Is it free?").open).toBe(false);
});

test("the answer about files has the real limits", () => {
  openWebsite("/questions", VISITOR);
  const answer = details("Which files work?").textContent;
  for (const fact of ["JPG", "PNG", "WebP", "HEIC", "25 MB", "256 x 256", "10 photos"]) expect(answer).toContain(fact);
});

test("there are 9 to 12 questions, and their links go to the right screens", () => {
  openWebsite("/questions", VISITOR);
  expect(document.querySelectorAll("details").length).toBe(questions.groups.flatMap((group) => group.questions).length);
  expect(document.querySelectorAll("details").length).toBeGreaterThanOrEqual(9);
  expect(document.querySelectorAll("details").length).toBeLessThanOrEqual(12);
  const goal = (question: string) => details(question).querySelector("a")?.getAttribute("href");
  expect(goal("How sure can I be?")).toBe("/how-it-works");
  expect(goal("I forgot my password. What now?")).toBe("/forgot-password");
  expect(goal("Who sees my photos?")).toBe("/privacy");
  expect(goal("How do I delete everything?")).toBe("/account");
});

test("a link in an answer opens the other screen", async () => {
  const { person, router } = openWebsite("/questions", VISITOR);
  await person.click(screen.getByText("Who sees my photos?"));
  await person.click(screen.getByText("Read what we save and what we do not"));
  await waitFor(() => expect(router.state.location.pathname).toBe("/privacy"));
  expect(await screen.findByRole("heading", { level: 1, name: "Privacy" })).toBeTruthy();
});

test("privacy says what is saved, what is not, and how to delete it", () => {
  openWebsite("/privacy", MEMBER);
  const main = within(screen.getByRole("main"));
  expect(main.getByRole("heading", { name: "What we save" })).toBeTruthy();
  expect(main.getByText(/Argon2id/)).toBeTruthy();
  expect(main.getByText("The original file of your photo")).toBeTruthy();
  expect(main.getByText(/up to 30 days/)).toBeTruthy();
  expect(main.getByRole("link", { name: "Go to your history" }).getAttribute("href")).toBe("/history");
  expect(main.getByRole("link", { name: "Go to your account" }).getAttribute("href")).toBe("/account");
});
