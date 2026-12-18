import { t } from "../i18n.js";
import { hasAnswers } from "../profile.js";

/** The one main action on the home page: make the profile, or use it. */
export default function ProfileCard({ lang, profile }) {
  const s = t(lang);
  if (!hasAnswers(profile)) {
    return (
      <section className="panel panel-cta">
        <h2>{s.makeProfileTitle}</h2>
        <p>{s.makeProfileText}</p>
        <a className="btn btn-primary btn-wide" href="#/profile">
          {s.makeProfileButton}
        </a>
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
      </div>
    </section>
  );
}
