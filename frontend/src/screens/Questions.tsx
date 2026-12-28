import { Link } from "react-router";
import { Page } from "../parts/Page";
import { questions as text } from "../texts/questions";
import "./Reading.css";

export function Questions() {
  return (
    <Page title={text.title} className="screen reading">
      <h1>{text.title}</h1>
      <p className="lead">{text.lead}</p>
      {text.groups.map(({ title, questions }) => (
        <section key={title}>
          <h2>{title}</h2>
          <div>
            {questions.map(({ question, answer, link }) => (
              <details key={question}>
                <summary>{question}</summary>
                <div className="answer-text">
                  {answer.map((part) => (
                    <p key={part}>{part}</p>
                  ))}
                  {link && (
                    <Link to={link.to} viewTransition>
                      {link.text}
                    </Link>
                  )}
                </div>
              </details>
            ))}
          </div>
        </section>
      ))}
    </Page>
  );
}
