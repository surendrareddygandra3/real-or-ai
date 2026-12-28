import { ask } from "./server";

export interface ModelScore {
  f1: number;
  f1_low: number;
  f1_high: number;
  ai_found: number;
  real_wrongly_called_ai: number;
}

export interface TestScore {
  test: string;
  images: number;
  cnn: ModelScore;
  hybrid: ModelScore;
  app: { right: number; not_sure: number; wrong: number; right_when_answered: number };
}

export interface Scores {
  best_model: "cnn" | "hybrid";
  sure_from: number;
  tests: TestScore[];
}

export const readScores = () => ask<Scores>("GET", "/scores");
