import { t } from "../i18n.js";
import { hasAnswers } from "../profile.js";
import useQuestions from "../useQuestions.js";

/** The one main action on the home page: make the profile, or use it. */
export default function ProfileCard({ lang, profile }) {
  const s = t(lang);
  const { questions } = useQuestions();
  // Shown only where an AI model is set up.
  const about = questions?.about?.available && (
    <a className="btn btn-outline" href="#/about">
      <span aria-hidden="true">🎤&nbsp;</span>
      {s.aboutButton}
    </a>
  );
  if (!hasAnswers(profile)) {
    return (
      <section className="panel panel-cta">
        <h2>{s.makeProfileTitle}</h2>
        <p>{s.makeProfileText}</p>
        <div className="button-stack">
          <a className="btn btn-primary" href="#/profile">{s.makeProfileButton}</a>
          {about}
        </div>
      </section>
    );
  }
  return (
    <section className="panel panel-cta">
      <h2>{s.hello(profile.fields.name?.value)}</h2>
      <div className="button-stack">
        <a className="btn btn-primary" href="#/matches">{s.seeMatches}</a>
        <a className="btn btn-outline" href="#/profile/review">{s.myProfile}</a>
        <a className="btn btn-outline" href="#/profile">{s.continueProfile}</a>
        {about}
      </div>
    </section>
  );
}
