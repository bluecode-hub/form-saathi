import { t } from "../i18n.js";
import { hasAnswers, shownName } from "../profile.js";
import useQuestions from "../useQuestions.js";

/** One main action: start, or see the schemes. Everything else is small. */
export default function Home({ lang, profile }) {
  const s = t(lang);
  const { questions } = useQuestions();
  const started = hasAnswers(profile);
  // Speaking freely needs an AI model. Without one, start with the first question.
  const start = questions?.about?.available ? "#/about" : "#/profile";

  return (
    <section className="home">
      <h1>{started ? s.hello(shownName(profile, lang)) : s.homeTitle}</h1>
      {!started && <p className="intro">{s.homeText}</p>}
      <a className="btn btn-primary btn-huge" href={started ? "#/matches" : start}>
        {!started && <span aria-hidden="true">🎤&nbsp;</span>}
        {started ? s.seeMatches : s.startSpeaking}
      </a>
      <div className="quiet-links">
        {!started && (
          <>
            <a className="btn btn-quiet" href="#/profile">{s.startTyping}</a>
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
