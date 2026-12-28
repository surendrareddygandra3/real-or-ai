import { Link, useParams } from "react-router";
import type { ModelKind } from "../api/checks";
import { Page } from "../parts/Page";
import { result as texts } from "../texts/result";
import { NotFound } from "./Lost";
import { EXAMPLES, isExample, readExample, readExampleAreas } from "./result/samples";
import { ResultView } from "./result/ResultView";

/** A saved result that everybody can open, also without an account. */
export function Example() {
  const { name } = useParams();
  if (!isExample(name)) return <NotFound />;
  const areas = (kind: ModelKind) => Promise.resolve(readExampleAreas(name, kind));
  return (
    <Page key={name} title={EXAMPLES[name].title} className="screen">
      <ResultView photo={EXAMPLES[name].picture} name={EXAMPLES[name].title} check={readExample(name)} readAreas={areas}>
        <div className="row">
          <Link className="go" to="/check" viewTransition>
            {texts.tryOwn}
          </Link>
        </div>
        <p className="small">{texts.exampleNote}</p>
      </ResultView>
    </Page>
  );
}
