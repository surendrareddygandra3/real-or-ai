import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { useChecking } from "./check/CheckingContext";
import { Choose } from "./check/Choose";
import { Sheet } from "./check/Sheet";
import { ResultView } from "./result/ResultView";
import { Page } from "../parts/Page";
import { check as texts } from "../texts/check";

/** Choose photos, and see them being checked. One photo opens its result, several stay on a sheet. */
export function Check() {
  const { items, clear, retry } = useChecking();
  const navigate = useNavigate();
  const [only, ...others] = items;
  const isOne = only !== undefined && others.length === 0;
  const [openedWith] = useState(only?.key);
  const doneId = isOne ? only.check?.id : undefined;
  // The user came back from the result of one photo, so this is a new start
  const isOld = isOne && only.state === "done" && only.key === openedWith;

  useEffect(() => {
    if (isOld) clear();
    else if (doneId) void navigate(`/check/${doneId}`, { replace: true, state: { fresh: true } });
  }, [isOld, doneId, clear, navigate]);

  if (others.length) return <Sheet />;
  if (!isOne || only.state === "failed" || isOld) {
    const again = only?.canRetry ? () => retry(only.key) : undefined;
    return <Choose problem={isOld ? undefined : only?.problem} onAgain={again} />;
  }
  return (
    <Page title={texts.busyTitle} className="screen">
      <ResultView photo={only.preview} name={only.file.name} sent={only.sent} onCancel={clear} />
    </Page>
  );
}
