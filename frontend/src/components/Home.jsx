import { daysUntil, t } from "../i18n.js";
import { hasAnswers, shownName } from "../profile.js";
import useQuestions from "../useQuestions.js";
import Icon from "./Icon.jsx";
import Scene from "./Scene.jsx";

// The last date of CSSS and Pragati. The line goes away by itself after it.
const SEASON_ENDS = "2026-12-31";

/** One main action: start, or see the schemes. Below it, how the app works. */
export default function Home({ lang, who, profile, switcher, onExample }) {
  const s = t(lang);
  const { questions } = useQuestions();
  const started = hasAnswers(profile);
  // Speaking freely needs an AI model. Without one, start with the first question.
  const parent = who === "parent";
  const speak = !parent && questions?.about?.available;
  const daysLeft = daysUntil(SEASON_ENDS);

  return (
    <div className="home">
      <section className="hero">
        <div className="container container-wide hero-inside">
          <div className="hero-words">
            {switcher}
            <h1>
              {started ? (parent ? s.schemesFor : s.hello)(shownName(profile, lang)) : parent ? s.homeTitleParent : s.homeTitle}
            </h1>
            <p className="intro">{started ? s.homeBack : parent ? s.homeTextParent : s.homeText}</p>
            <a className="btn btn-sun btn-huge" href={started ? "#/matches" : speak ? "#/about" : "#/profile"}>
              {!started && !parent && <><Icon name="mic" size={30} />&nbsp;</>}
              {started ? s.seeMatches : parent ? s.startParent : s.startSpeaking}
            </a>
            {!started && (
              <div className="hero-links">
                {!parent && (
                  <a className="btn btn-ghost" href="#/profile"><Icon name="pencil" size={20} />&nbsp;{s.startTyping}</a>
                )}
                <a className="btn btn-ghost" href="#/profile/document"><Icon name="camera" size={20} />&nbsp;{s.startPhoto}</a>
              </div>
            )}
            {!parent && daysLeft >= 0 && (
              <p className="season">
                <Icon name="clock" size={20} />
                <span>{s.season} <strong>{s.daysLeft(daysLeft)}</strong></span>
              </p>
            )}
          </div>
          <div className="hero-art"><Scene name="check" lang={lang} /></div>
        </div>
      </section>

      <div className="container container-wide">
        {started ? (
          <section className="home-part">
            <h2>{s.homeNext}</h2>
            <div className="tiles tiles-3">
              <Tile href="#/plan" icon="checklist" title={s.planOpen} text={s.tilePlan} />
              <Tile href="#/papers" icon="search" title={s.papersTitle} text={s.tilePapers} />
              <Tile href="#/profile/review" icon="user" title={parent ? s.profileTitleParent : s.myProfile} text={s.tileProfile} />
            </div>
          </section>
        ) : (
          <section className="home-part">
            <h2>{s.howTitle}</h2>
            <ol className="how">
              {s.how.map(([title, text]) => (
                <li key={title}>
                  <strong>{title}</strong>
                  <span>{text}</span>
                </li>
              ))}
            </ol>
            <div className="how-more">
              {onExample && (
                <button type="button" className="btn btn-primary" onClick={onExample}>{s.example}</button>
              )}
              <a className="btn btn-outline" href="#/guide">{s.guideOpen}</a>
            </div>
          </section>
        )}

        <section className="home-part">
          <h2>{s.browseTitle}</h2>
          <div className="tiles">
            <Tile href="#/schemes/student" icon="cap" title={s.tileStudent} text={s.tileStudentText} />
            <Tile href="#/schemes/old_age" icon="elder" title={s.tileOldAge} text={s.tileOldAgeText} />
          </div>
        </section>
      </div>
    </div>
  );
}

function Tile({ href, icon, title, text }) {
  return (
    <a className="tile" href={href}>
      <span className="tile-icon"><Icon name={icon} size={28} /></span>
      <span>
        <strong>{title}</strong>
        <small>{text}</small>
      </span>
    </a>
  );
}
