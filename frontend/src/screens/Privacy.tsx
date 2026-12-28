import type { ReactNode } from "react";
import { Link } from "react-router";
import { Page } from "../parts/Page";
import { privacy as text } from "../texts/privacy";
import "./Reading.css";

function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section>
      <h2>{title}</h2>
      <div>{children}</div>
    </section>
  );
}

function Facts({ facts, className }: { facts: { what: string; why: string }[]; className?: string }) {
  return (
    <dl className={className}>
      {facts.map(({ what, why }) => (
        <div key={what}>
          <dt>{what}</dt>
          <dd>{why}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Privacy() {
  return (
    <Page title={text.title} className="screen reading">
      <h1>{text.title}</h1>
      <p className="lead">{text.lead}</p>
      <Part title={text.savedTitle}>
        <Facts facts={text.saved} className="print paper" />
      </Part>
      <Part title={text.notSavedTitle}>
        <ul className="plain">
          {text.notSaved.map((thing) => (
            <li key={thing}>{thing}</li>
          ))}
        </ul>
      </Part>
      <Part title={text.neverTitle}>
        <Facts facts={text.never} />
      </Part>
      <Part title={text.whoTitle}>
        <p>{text.who}</p>
      </Part>
      <Part title={text.deleteTitle}>
        <p>{text.deleteText}</p>
        <Facts facts={text.deleting} />
        <p className="links">
          <Link to="/history" viewTransition>
            {text.toHistory}
          </Link>
          <Link to="/account" viewTransition>
            {text.toAccount}
          </Link>
        </p>
      </Part>
      <Part title={text.cookieTitle}>
        <p>{text.cookie}</p>
        <p>{text.theme}</p>
      </Part>
      <Part title={text.serverTitle}>
        <p>{text.server}</p>
      </Part>
      <p className="small project">{text.project}</p>
    </Page>
  );
}
