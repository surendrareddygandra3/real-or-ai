import { Link } from "react-router";
import { Page } from "../parts/Page";
import { common } from "../texts/common";

/** For a link that leads nowhere. */
export function NotFound() {
  return (
    <Page title={common.wrongPageTitle} className="screen">
      <h1>{common.wrongPageTitle}</h1>
      <p className="lead">{common.wrongPageText}</p>
      <Link className="go" to="/" viewTransition>
        {common.toStart}
      </Link>
    </Page>
  );
}

/** For a mistake in our own code, instead of an empty page. */
export function Crash() {
  return (
    <Page title={common.crashTitle} className="screen">
      <h1>{common.crashTitle}</h1>
      <p className="lead">{common.crashText}</p>
      <button className="go" onClick={() => window.location.reload()}>
        {common.loadAgain}
      </button>
    </Page>
  );
}
