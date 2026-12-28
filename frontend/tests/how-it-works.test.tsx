import { screen, waitFor, within } from "@testing-library/react";
import { expect, test } from "vitest";
import type { Scores, TestScore } from "../src/api/scores";
import { openWebsite, VISITOR, type Reply } from "./tools";

// Invented numbers, so that the tests show that nothing is typed into the page
const model = (f1: number) => ({ f1, f1_low: f1 - 3, f1_high: f1 + 2, ai_found: 61, real_wrongly_called_ai: 7 });
const score = (name: string, cnn: number, hybrid: number): TestScore => ({
  test: name,
  images: 1234,
  cnn: model(cnn),
  hybrid: model(hybrid),
  app: { right: 57.3, not_sure: 31.4, wrong: 11.3, right_when_answered: 83.5 },
});
const makeScores = (tests: TestScore[], more: Partial<Scores> = {}): Scores => ({ best_model: "cnn", sure_from: 0.7, tests, ...more });
const open = (scores: Scores) => openWebsite("/how-it-works", { ...VISITOR, "GET /scores": [200, scores] });

test("the numbers come from the server", async () => {
  open(makeScores([score("Clean images", 88.8, 86.7), score("New exam", 77.7, 75.5)]));
  await screen.findByRole("heading", { name: "Model 1 is a little better" });
  expect(screen.getByText(/On average over all tests, Model 1 scored 2.2 points more/)).toBeTruthy();
  expect(screen.getByText(/Model 1 was better in 2 tests, and Model 2 in 0\./)).toBeTruthy();
  expect(screen.getByText(/biggest difference was 2.2 points, for Model 1 in “Everyday pictures, new exam”/)).toBeTruthy();
  expect(screen.getByText(/right 84 of 100 times. For 31 of 100 pictures/)).toBeTruthy();
  expect(screen.getByText(/Model 1 alone missed 39 of 100 AI pictures, and called 7 of 100 real photos AI/)).toBeTruthy();
  expect(screen.getByRole("img", { name: "Familiar pictures. Model 1: 88.8, range 85.8 to 90.8. Model 2: 86.7, range 83.7 to 88.7" })).toBeTruthy();
  expect(screen.getByRole("img", { name: "Familiar pictures: 57.3% right, 31.4% not sure, 11.3% wrong" })).toBeTruthy();
});

test("the text about the better model follows the numbers", async () => {
  open(makeScores([score("Clean images", 70, 80.4), score("Hidden tool", 81, 81)]));
  await screen.findByRole("heading", { name: "Model 2 is clearly better" });
  expect(screen.getByText(/Model 2 scored 5.2 points more/)).toBeTruthy();
  expect(screen.getByText(/Model 1 was better in 0 tests, and Model 2 in 1. In 1 test they had the same score/)).toBeTruthy();
  expect(screen.getByText(/the extra step of Model 2.*helped/)).toBeTruthy();
});

test("almost the same scores are called almost equal", async () => {
  open(makeScores([score("Clean images", 90.2, 90), score("Hidden tool", 80, 80.2)]));
  await screen.findByRole("heading", { name: "The two models are almost equally good" });
  expect(screen.getByText(/both models have the same score/)).toBeTruthy();
});

test("a test without a friendly name shows its own name, also below 50", async () => {
  open(makeScores([score("Moon photos", 44, 41)]));
  expect(await screen.findAllByRole("heading", { name: "Moon photos" })).toHaveLength(2);
  expect(screen.getAllByText("30").length).toBeGreaterThan(0);
  expect(screen.getAllByText("1,234 pictures").length).toBeGreaterThan(0);
});

test("the limit and the best model of the rule come from the server", async () => {
  open(makeScores([score("New exam", 80, 85)], { sure_from: 0.83, best_model: "hybrid" }));
  expect(await screen.findByText(/Model 2 must be at least 83% sure/)).toBeTruthy();
  expect(screen.getByText(/Model 2 counts more/)).toBeTruthy();
});

test("all numbers are also in tables", async () => {
  const { person } = open(makeScores([score("Clean images", 88.8, 86.7), score("New exam", 77.7, 75.5)]));
  for (const button of await screen.findAllByText("Show all numbers as a table")) await person.click(button);
  const models = screen.getByRole("table", { name: /Score of each model/ });
  expect(within(models).getByRole("row", { name: "Familiar pictures 88.8 85.8 to 90.8 86.7 83.7 to 88.7" })).toBeTruthy();
  const app = screen.getByRole("table", { name: /Answers of the app/ });
  expect(within(app).getByRole("row", { name: "Everyday pictures, new exam 57.3 31.4 11.3 83.5" })).toBeTruthy();
});

test("if the scores fail, the rest still works, and the user can try again", async () => {
  let reply: Reply = [500];
  const { person, asked } = openWebsite("/how-it-works", { ...VISITOR, "GET /scores": () => reply });
  const count = () => asked.filter(([name]) => name === "GET /scores").length;
  const button = await screen.findByRole("button", { name: "Try again" });
  expect(screen.getByRole("heading", { name: "What happens with your photo" })).toBeTruthy();
  expect(screen.getByRole("heading", { name: "What it cannot do" })).toBeTruthy();
  expect(screen.getByText(/Model 1 must be sure enough/)).toBeTruthy();
  const before = count();
  reply = [0];
  await person.click(button);
  await screen.findByText(/There is no connection/);
  reply = [200, makeScores([score("New exam", 80, 75)])];
  await person.click(button);
  await screen.findByRole("heading", { name: "Model 1 is clearly better" });
  expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  await waitFor(() => expect(document.activeElement?.textContent).toBe("How good are they?"));
  expect(count()).toBe(before + 2); // one for each click
});

test("without any tests there is a message", async () => {
  open(makeScores([]));
  expect(await screen.findByText("There are no results yet.")).toBeTruthy();
});

test("the graphs can be reached with the keyboard, and the links are right", async () => {
  open(makeScores([score("New exam", 80, 75)]));
  await screen.findByRole("heading", { name: "What you see in the app" });
  const graphs = screen.getAllByRole("img", { name: /^Everyday pictures, new exam/ });
  expect(graphs.map((graph) => graph.tabIndex)).toEqual([0, 0]);
  expect(screen.getByRole("link", { name: "Check your own photo" }).getAttribute("href")).toBe("/check");
  expect(screen.getByRole("link", { name: "Read questions and answers" }).getAttribute("href")).toBe("/questions");
  expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
});
