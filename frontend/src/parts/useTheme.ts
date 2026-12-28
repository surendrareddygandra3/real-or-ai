import { useEffect, useState } from "react";

type Theme = "light" | "dark";
const device = () => (window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light");
const chosen = () => document.documentElement.dataset.theme as Theme | undefined;

/** The colours of the website: those of the device, until the user chooses others. */
export function useTheme(): [Theme, () => void] {
  const [theme, setTheme] = useState<Theme>(() => chosen() ?? device());

  useEffect(() => {
    const query = window.matchMedia?.("(prefers-color-scheme: dark)");
    const follow = () => !chosen() && setTheme(device());
    query?.addEventListener("change", follow);
    return () => query?.removeEventListener("change", follow);
  }, []);

  const change = () => {
    const next = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    setTheme(next);
    try {
      localStorage.setItem("theme", next);
    } catch {
      // The browser does not allow saving. The choice stays until the page is closed
    }
  };
  return [theme, change];
}
