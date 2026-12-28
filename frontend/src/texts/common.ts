// The name of the app is only here. index.html has it once more, for the first moment of loading
export const APP_NAME = "Real or AI";

export const ANSWER_WORDS = { ai: "AI-generated", real: "Real photo", not_sure: "Not sure" } as const;

export const common = {
  check: "Check",
  history: "History",
  howItWorks: "How it works",
  account: "Account",
  logIn: "Log in",
  mainMenu: "Main",
  questions: "Questions and answers",
  privacy: "Privacy",
  moreMenu: "More",
  skip: "Skip to the content",
  toDark: "Use dark colours",
  toLight: "Use light colours",
  canBeWrong: "The answer can be wrong. Don’t use it as the only proof.",
  loading: "Loading",
  noConnection: "There is no connection to the app. Check your internet, then try again.",
  notWorked: "This did not work. Try again.",
  loggedOut: "Your login has ended. Log in again to go on.",
  notReady: "This screen is built in the next step.",
  wrongPageTitle: "This page does not exist",
  wrongPageText: "The link may be old, or it has a typing mistake.",
  toStart: "Go to the start",
  crashTitle: "Something went wrong here",
  crashText: "Your saved checks are safe. Load the page again to go on.",
  loadAgain: "Load again",
};
