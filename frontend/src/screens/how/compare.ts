import type { TestScore } from "../../api/scores";

const toTenth = (value: number) => Math.round(value * 10) / 10;

/** Compare both models over all tests. A difference above 0 means that Model 1 is better. */
export function compareModels(tests: TestScore[]) {
  const gaps = tests.map(({ test, cnn, hybrid }) => ({ test, gap: toTenth(cnn.f1 - hybrid.f1) }));
  const biggest = gaps.reduce((one, other) => (Math.abs(other.gap) > Math.abs(one.gap) ? other : one));
  return {
    average: toTenth(gaps.reduce((sum, { gap }) => sum + gap, 0) / gaps.length),
    cnnWins: gaps.filter(({ gap }) => gap > 0).length,
    hybridWins: gaps.filter(({ gap }) => gap < 0).length,
    same: gaps.filter(({ gap }) => gap === 0).length,
    biggest,
  };
}
