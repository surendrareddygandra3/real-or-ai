import type { Scores } from "../api/scores";

export const MODEL_NAMES: Record<Scores["best_model"], string> = { cnn: "Model 1", hybrid: "Model 2" };

/** Friendly names for the tests of the server. A test that is not in this list shows its own name. */
export const TESTS: Record<string, { name: string; text: string } | undefined> = {
  "Clean images": {
    name: "Familiar pictures",
    text: "New pictures of the same kinds that the models learned from.",
  },
  "Damaged images": {
    name: "Familiar pictures, low quality",
    text: "The same pictures, made worse, like copies from chat apps.",
  },
  "Hidden tool": {
    name: "A hidden AI tool",
    text: "Real photos, and AI pictures from a tool that was never used in the training.",
  },
  "First real-life set": {
    name: "Everyday pictures, first set",
    text: "Phone photos and similar AI pictures. We looked at this set before we trained again.",
  },
  "First real-life set, compressed": {
    name: "Everyday pictures, first set, low quality",
    text: "The same first set, saved again with less quality.",
  },
  "New exam": {
    name: "Everyday pictures, new exam",
    text: "Phone photos, and pictures from three AI tools that were never used in the training. This test decided which models are in the app.",
  },
  "New exam, compressed": {
    name: "Everyday pictures, new exam, low quality",
    text: "The same new exam, saved again with less quality.",
  },
};

export const nameOf = (test: string) => TESTS[test]?.name ?? test;
export const oneDecimal = (value: number) => value.toFixed(1);
const points = (value: number) => `${oneDecimal(value)} ${oneDecimal(value) === "1.0" ? "point" : "points"}`;
const tests = (count: number) => `${count} ${count === 1 ? "test" : "tests"}`;

export const howItWorks = {
  title: "How it works",
  lead: "Two models that we trained look at your photo. You get a clear answer only when they agree. Here is what they do, and how often they are right.",

  stepsTitle: "What happens with your photo",
  steps: {
    middle: {
      title: "The middle is cut out",
      text: "The models see only the middle square of your photo. So the important thing should be in the middle.",
    },
    look: {
      title: "Two models look at it",
      text: "Each model looks at the square and decides alone: a real photo, or made by AI?",
    },
    compare: {
      title: "The answers are compared",
      text: "Do both models say the same? And is the better one sure enough?",
    },
    answer: {
      title: "You get one answer",
      text: "Real photo, AI-generated, or “Not sure”. You can also see what each model said.",
    },
  },

  modelsTitle: "Two models, two ways of looking",
  modelsText: "A model is a program that learned from thousands of example pictures, some real and some made by AI.",
  cnn: {
    caption: "Lines, then shapes, then the whole thing",
    text: "It starts with very small patterns, such as lines and dots. Step by step it puts them together to shapes and bigger things.",
    technical: "Its technical name is EfficientNet-B0. It is a CNN, a common kind of model for pictures.",
  },
  hybrid: {
    caption: "The same start, then each part with all others",
    text: "It starts in the same way. Then it cuts the photo into 100 parts and compares all of them with each other. So it can notice if two parts do not fit together.",
    technical: "Its technical name is EfficientNet-B0 with a Transformer. The Transformer is the part that compares.",
  },

  ruleTitle: "When you get a clear answer",
  rule: (best: string, percent: number | null) =>
    `Both models must say the same, and ${best} must be ${percent === null ? "sure enough" : `at least ${percent}% sure`}. In all other cases the app says “Not sure”.`,
  ruleWhy: (best: string) => `${best} counts more because it is the one we chose as the best after our tests.`,
  ruleReal: "Real",
  ruleAi: "AI",
  ruleSame: (best: string) => `Both say “AI”, and ${best} is sure enough`,
  ruleWeak: (best: string) => `Both say “AI”, but ${best} is not sure enough`,
  ruleDifferent: "One says “Real”, the other says “AI”",

  scoresTitle: "How good are they?",
  scoresText: "We tested both models with pictures that they had never seen in their training. These are the results of the models in the app now, good and bad.",
  loading: "Loading the results",
  tryAgain: "Try again",
  noTests: "There are no results yet.",

  modelsGraphTitle: (average: number, better: string) => {
    if (Math.abs(average) < 1) return "The two models are almost equally good";
    return `${better} is ${Math.abs(average) < 3 ? "a little" : "clearly"} better`;
  },
  average: (average: number, better: string) =>
    average === 0
      ? "On average over all tests, both models have the same score."
      : `On average over all tests, ${better} scored ${points(Math.abs(average))} more.`,
  wins: (first: number, second: number, same: number) =>
    [
      `Model 1 was better in ${tests(first)}, and Model 2 in ${second}.`,
      same > 0 && `In ${tests(same)} they had the same score.`,
    ]
      .filter(Boolean)
      .join(" "),
  biggest: (gap: number, test: string, better: string) =>
    `The biggest difference was ${points(gap)}, for ${better} in “${nameOf(test)}”.`,
  comparingHelped: (average: number) => {
    if (average <= -1) return "So the extra step of Model 2, comparing all parts, helped in these tests.";
    return "We expected Model 2 to win clearly, because it also compares all parts. In these tests it did not.";
  },
  scoreMeaning: "The score goes from 0 to 100. 100 means no mistakes, and about 50 is guessing. Experts call it the F1 score.",
  rangeMeaning: "The thin line shows the range: with other pictures of the same kind, the score would be on this line in 95 of 100 cases. Where the lines of both models overlap, the difference can be luck.",
  guessing: "guessing",
  noMistakes: "no mistakes",
  pictures: (count: number) => `${count.toLocaleString("en")} pictures`,
  range: (low: number, high: number) => `${oneDecimal(low)} to ${oneDecimal(high)}`,
  modelLabel: (name: string, score: number, low: number, high: number) =>
    `${name}: ${oneDecimal(score)}, range ${oneDecimal(low)} to ${oneDecimal(high)}`,

  appGraphTitle: "What you see in the app",
  appGraphText: "The app uses both models together. This is what happened with 100 pictures of each test.",
  appExam: (right: number, notSure: number) =>
    `The new exam has everyday pictures, so it is closest to normal use. When the app gave a clear answer there, it was right ${right} of 100 times. For ${notSure} of 100 pictures it said “Not sure”.`,
  right: "Right",
  notSure: "Not sure",
  wrong: "Wrong",
  wrongCount: (count: number) => `${count} wrong`,
  rightWhenAnswered: "Right, without “Not sure”",
  appLabel: (name: string, right: number, notSure: number, wrong: number) =>
    `${name}: ${oneDecimal(right)}% right, ${oneDecimal(notSure)}% not sure, ${oneDecimal(wrong)}% wrong`,

  showTable: "Show all numbers as a table",
  modelsTable: "Score of each model, with its range",
  appTable: "Answers of the app, in percent of all pictures",
  test: "Test",

  limitsTitle: "What it cannot do",
  limitsText: "Please know these limits before you trust an answer.",
  limits: [
    {
      title: "It can be wrong",
      text: "It misses some AI pictures, and it calls some real photos AI. A model can be very sure and still be wrong.",
    },
    {
      title: "Photos only",
      text: "It does not check videos, sound, text or moving pictures. It did not learn from drawings and cartoons, so it is not made for them.",
    },
    {
      title: "Small edits are not its goal",
      text: "It learned from pictures that were made completely by AI. A real photo where only the face or a small part was changed can look real to it.",
    },
    {
      title: "Quick phone pictures are hard",
      text: "AI pictures that look like quick phone photos are often missed. In our first tests, dark pictures were the hardest. The models are better now, but this is still a weak point.",
    },
    {
      title: "Copies can hide details",
      text: "Copies with less quality got slightly lower scores in most of our tests. We did not test screenshots, or photos sent through a real chat app. If you can, use the original photo.",
    },
    {
      title: "New AI tools appear all the time",
      text: "We tested only some tools. Pictures from a tool that we did not test can be harder.",
    },
  ],
  limitsNumbers: (best: string, missed: number, blamed: number) =>
    `In the new exam, ${best} alone missed ${missed} of 100 AI pictures, and called ${blamed} of 100 real photos AI.`,
  start: "Check your own photo",
  questions: "Read questions and answers",
};
