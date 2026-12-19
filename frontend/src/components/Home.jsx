import { daysUntil, t } from "../i18n.js";
import { hasAnswers, shownName } from "../profile.js";
import useQuestions from "../useQuestions.js";

// The last date of CSSS and Pragati. The line goes away by itself after it.
const SEASON_ENDS = "2026-12-31";

/** One main action: start, or see the schemes. Everything else is small. */
export default function Home({ lang, who, profile, switcher }) {
  const s = t(lang);
  const { questions } = useQuestions();
  const started = hasAnswers(profile);
  // Speaking freely needs an AI model. Without one, start with the first question.
  const parent = who === "parent";
  const speak = !parent && questions?.about?.available;

  const daysLeft = daysUntil(SEASON_ENDS);

  return (
    <section className="home">
      {switcher}
      <h1>
        {started ? (parent ? s.schemesFor : s.hello)(shownName(profile, lang)) : parent ? s.homeTitleParent : s.homeTitle}
      </h1>
      {!started && <p className="intro">{parent ? s.homeTextParent : s.homeText}</p>}
      {!parent && daysLeft >= 0 && (
        <p className="season">
          <span aria-hidden="true">⏰ </span>
          {s.season} <strong>{s.daysLeft(daysLeft)}</strong>
        </p>
      )}
      <a className="btn btn-primary btn-huge" href={started ? "#/matches" : speak ? "#/about" : "#/profile"}>
        {!started && !parent && <span aria-hidden="true">🎤&nbsp;</span>}
        {started ? s.seeMatches : parent ? s.startParent : s.startSpeaking}
      </a>
      <div className="quiet-links">
        {started && <a className="btn btn-quiet" href="#/plan">{s.planOpen}</a>}
        {!started && (
          <>
            {!parent && <a className="btn btn-quiet" href="#/profile">{s.startTyping}</a>}
            <a className="btn btn-quiet" href="#/profile/document">{s.startPhoto}</a>
          </>
        )}
      </div>

      <h2 className="home-browse">{s.browseTitle}</h2>
      <div className="tiles">
        <a className="tile" href="#/schemes/student">
          <span className="tile-icon" aria-hidden="true">🎓</span>
          {s.tileStudent}
        </a>
        <a className="tile" href="#/schemes/old_age">
          <span className="tile-icon" aria-hidden="true">🧓</span>
          {s.tileOldAge}
        </a>
      </div>
    </section>
  );
}
