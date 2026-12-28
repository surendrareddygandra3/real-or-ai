import { Page } from "../parts/Page";
import { common } from "../texts/common";

/** Stands in for a screen that is not built yet. */
export function NotReady({ title }: { title: string }) {
  return (
    <Page title={title} className="screen">
      <h1>{title}</h1>
      <p className="lead">{common.notReady}</p>
    </Page>
  );
}
