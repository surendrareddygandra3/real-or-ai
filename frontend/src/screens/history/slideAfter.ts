import { flushSync } from "react-dom";

const readPlaces = (grid: HTMLElement | null) =>
  new Map(
    [...(grid?.children ?? [])].map((child) => {
      const { dataset, offsetLeft, offsetTop } = child as HTMLElement;
      return [dataset.id, { left: offsetLeft, top: offsetTop }];
    }),
  );

/** Change the grid at once, and let the other prints slide to their new places. */
export function slideAfter(grid: HTMLElement | null, change: () => void) {
  const before = readPlaces(grid);
  flushSync(change);
  if (!grid || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
  for (const child of grid.children) {
    const print = child as HTMLElement;
    const old = before.get(print.dataset.id);
    if (!old) continue;
    const x = old.left - print.offsetLeft;
    const y = old.top - print.offsetTop;
    if (x || y) {
      print.animate?.([{ transform: `translate(${x}px, ${y}px)` }, { transform: "none" }], {
        duration: 320,
        easing: "cubic-bezier(.2, .8, .2, 1)",
      });
    }
  }
}
