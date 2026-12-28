import { useState } from "react";
import { ServerError } from "../api/server";
import { common } from "../texts/common";

/** Runs something that takes time. Keeps the message if it fails, and ignores a second click. */
export function useSending() {
  const [sending, setSending] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const send = async (work: () => Promise<void>) => {
    if (sending) return;
    setSending(true);
    setProblem(null);
    try {
      await work();
    } catch (error) {
      setProblem(error instanceof ServerError ? error.message : common.notWorked);
    } finally {
      setSending(false);
    }
  };
  return { sending, problem, setProblem, send };
}
