import type { ModelKind, PhotoAreas, PhotoCheck } from "../../api/checks";
import boats from "../../pictures/boats.webp";
import rickshaw from "../../pictures/rickshaw.webp";
import temple from "../../pictures/temple.webp";
import saved from "./samples.json";

// The real answers of our models for three pictures. They were saved, so visitors need no account
export const EXAMPLES = {
  street: { title: "Street", picture: rickshaw },
  temple: { title: "Temple", picture: temple },
  river: { title: "River", picture: boats },
} as const;
export type ExampleName = keyof typeof EXAMPLES;
const KINDS: ModelKind[] = ["cnn", "hybrid"];

export const isExample = (name: string | undefined): name is ExampleName => name !== undefined && Object.hasOwn(EXAMPLES, name);

export function readExample(name: ExampleName): PhotoCheck {
  const { answer, reason, tip, models } = saved[name];
  return {
    id: name,
    file_name: EXAMPLES[name].title,
    checked_at: "",
    feedback: null,
    main: { answer: answer as PhotoCheck["main"]["answer"], confidence: null, reason, tip },
    answers: models.map((model, i) => ({
      model: KINDS[i]!,
      name: `Model ${i + 1}`,
      answer: model.answer as "ai" | "real",
      confidence: model.sure / 100,
      best_in_our_tests: i === 0,
    })),
  };
}

export function readExampleAreas(name: ExampleName, kind: ModelKind): PhotoAreas {
  const { square, models } = saved[name];
  const [left = 0, top = 0, width = 1, height = 1] = square;
  const i = KINDS.indexOf(kind);
  const { grid, clear, sure, covered } = models[i]!;
  return {
    square: { left, top, width, height },
    areas: { model: kind, name: `Model ${i + 1}`, grid, clear, confidence: sure / 100, confidence_covered: covered / 100 },
  };
}
