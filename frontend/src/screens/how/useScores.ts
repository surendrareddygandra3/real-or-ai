import { useEffect, useState } from "react";
import { readScores, type Scores } from "../../api/scores";
import { ServerError } from "../../api/server";
import { common } from "../../texts/common";
import { howItWorks } from "../../texts/howItWorks";

/** The scores of the server. `problem` is a message if they could not be loaded. */
export function useScores() {
  const [scores, setScores] = useState<Scores | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tries, setTries] = useState(1);

  useEffect(() => {
    let isOpen = true;
    readScores().then(
      (result) => {
        if (!isOpen) return;
        setLoading(false);
        if (result.tests.length === 0) return setProblem(howItWorks.noTests);
        setProblem(null);
        setScores(result);
      },
      (error: unknown) => {
        if (!isOpen) return;
        setLoading(false);
        setProblem(error instanceof ServerError ? error.message : common.notWorked);
      },
    );
    return () => {
      isOpen = false;
    };
  }, [tries]);

  const tryAgain = () => {
    if (loading) return;
    setLoading(true);
    setTries(tries + 1);
  };
  return { scores, problem, loading, tries, tryAgain };
}
