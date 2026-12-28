import { Link, useViewTransitionState } from "react-router";
import { EXAMPLES, type ExampleName } from "./samples";
import "./Examples.css";

/** Three prints that open an example result. */
export function Examples() {
  return (
    <div className="examples">
      {(Object.keys(EXAMPLES) as ExampleName[]).map((name) => (
        <ExamplePrint key={name} name={name} />
      ))}
    </div>
  );
}

function ExamplePrint({ name }: { name: ExampleName }) {
  const { title, picture } = EXAMPLES[name];
  const isMoving = useViewTransitionState(`/example/${name}`);
  return (
    <Link className="print" to={`/example/${name}`} viewTransition style={isMoving ? { viewTransitionName: "photo" } : undefined}>
      <img src={picture} alt="" />
      <span className="under">{title}</span>
    </Link>
  );
}
