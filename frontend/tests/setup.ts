import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// Things that the test browser does not have
window.scrollTo = () => {};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});
