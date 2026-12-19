import { useEffect, useState } from "react";
import { t } from "./i18n.js";
import { go, noteMove, scrollToPlace, startHistory } from "./nav.js";
import { EMPTY_PROFILE, deleteSavedProfile, hasAnswers, loadProfile, persistProfile } from "./profile.js";
import Header from "./components/Header.jsx";
import LanguageChooser from "./components/LanguageChooser.jsx";
import MoreDetail from "./components/MoreDetail.jsx";
import Home from "./components/Home.jsx";
import SchemeList from "./components/SchemeList.jsx";
import SchemeDetail from "./components/SchemeDetail.jsx";
import ProfileWizard from "./components/ProfileWizard.jsx";
import ProfileReview from "./components/ProfileReview.jsx";
import Matches from "./components/Matches.jsx";
import DocumentCheck from "./components/DocumentCheck.jsx";
import AboutMe from "./components/AboutMe.jsx";
import FormFill, { forgetFormAnswers } from "./components/FormFill.jsx";
import { exampleProfile } from "./example.js";
import PersonTabs, { PersonNote } from "./components/PersonTabs.jsx";
import Papers, { forgetPapers } from "./components/Papers.jsx";
import Guide from "./components/Guide.jsx";
import Plan from "./components/Plan.jsx";
import Practice from "./components/Practice.jsx";

// The language choice is not personal data, so it is kept on the device.
const LANG_KEY = "formSaathi.lang";

function readRoute() {
  const hash = window.location.hash;
  let m;
  if ((m = hash.match(/^#\/scheme\/([a-z0-9-]+)$/))) return { page: "scheme", id: m[1] };
  if ((m = hash.match(/^#\/profile\/edit\/([a-z0-9_.]+)$/))) return { page: "profile", editId: m[1] };
  if ((m = hash.match(/^#\/schemes(?:\/(student|old_age))?$/))) return { page: "list", category: m[1] };
  if ((m = hash.match(/^#\/more\/([a-z0-9-]+)$/))) return { page: "more", id: m[1] };
  if (hash === "#/profile") return { page: "profile" };
  if (hash === "#/profile/review") return { page: "review" };
  if (hash === "#/about") return { page: "about" };
  if (hash === "#/profile/document") return { page: "document" };
  if ((m = hash.match(/^#\/apply\/([a-z0-9-]+)(?:\/([a-f0-9]{32}))?$/))) return { page: "apply", id: m[1], formId: m[2] };
  if ((m = hash.match(/^#\/practice\/([a-f0-9]{32})$/))) return { page: "practice", formId: m[1] };
  if ((m = hash.match(/^#\/papers(?:\/([a-z0-9-]+))?$/))) return { page: "papers", id: m[1] };
  if (hash === "#/guide") return { page: "guide" };
  if (hash === "#/plan") return { page: "plan" };
  if (hash === "#/matches") return { page: "matches" };
  return { page: "home" };
}

/** Which schemes to open first. Both are always one tap away. */
function likelyCategory(profile) {
  const { is_student: student, dob } = profile.fields;
  if (student?.value === "yes") return "student";
  const age = dob ? new Date().getFullYear() - Number(dob.value.slice(0, 4)) : 0;
  return age >= 60 ? "old_age" : "student";
}

export default function App() {
  const [lang, setLang] = useState(() => localStorage.getItem(LANG_KEY));
  const [route, setRoute] = useState(readRoute);
  const [who, setWho] = useState("me"); // whose profile is open: "me" | "parent"
  const [profiles, setProfiles] = useState(() => ({ me: loadProfile("me"), parent: loadProfile("parent") }));
  const profile = profiles[who];
  const setProfile = (change) =>
    setProfiles((all) => ({ ...all, [who]: typeof change === "function" ? change(all[who]) : change }));
  // Questions skipped in this visit. They are asked again later only if a scheme needs them.
  const [skipped, setSkipped] = useState(() => new Set());

  useEffect(() => {
    startHistory();
    const onHash = () => {
      const place = noteMove();
      setRoute(readRoute());
      scrollToPlace(place);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang || "en";
    document.title = t(lang || "en").appName;
    if (lang) localStorage.setItem(LANG_KEY, lang);
  }, [lang]);

  // Save on the device only with consent; otherwise remove anything saved.
  useEffect(() => {
    for (const [id, p] of Object.entries(profiles)) if (p.consent !== null) persistProfile(id, p);
  }, [profiles]);

  const deleteProfile = () => {
    deleteSavedProfile(who);
    setProfile(EMPTY_PROFILE);
    setSkipped(new Set());
    forgetFormAnswers(who);
    forgetPapers(who);
  };

  const switchTo = (id) => {
    if (id === who) return;
    setWho(id);
    setSkipped(new Set());
    // A page about one person must not stay open for the other.
    if (!["home", "matches", "review", "plan"].includes(route.page)) go("#/");
  };

  if (!lang) {
    const choose = (id) => {
      setLang(id);
      // A new person sees the guide first. Someone who opened a shared link goes straight there.
      if (!window.location.hash.slice(2)) go("#/guide");
    };
    return <LanguageChooser onChoose={choose} />;
  }

  const s = t(lang);
  // Only someone with no answers yet can open the example, so it never replaces a real profile.
  const showExample = () => {
    setWho("me");
    setProfiles((all) => ({ ...all, me: exampleProfile() }));
    go("#/matches");
  };
  const onExample = hasAnswers(profiles.me) ? null : showExample;
  const shared = { lang, who, profile, setProfile };
  const switcher = <PersonTabs lang={lang} who={who} onSwitch={switchTo} />;
  let page;
  switch (route.page) {
    case "list":
      page = <SchemeList lang={lang} category={route.category || (who === "parent" ? "old_age" : likelyCategory(profile))} />;
      break;
    case "more":
      page = <MoreDetail key={route.id} id={route.id} lang={lang} />;
      break;
    case "scheme":
      page = <SchemeDetail id={route.id} lang={lang} />;
      break;
    case "profile":
      page = (
        <ProfileWizard
          key={route.editId || "all"}
          {...shared}
          editId={route.editId}
          skipped={skipped}
          setSkipped={setSkipped}
        />
      );
      break;
    case "review":
      page = <ProfileReview {...shared} switcher={switcher} onDelete={deleteProfile} />;
      break;
    case "matches":
      page = <Matches lang={lang} who={who} profile={profile} switcher={switcher} />;
      break;
    case "plan":
      page = <Plan {...shared} switcher={switcher} />;
      break;
    case "guide":
      page = <Guide lang={lang} onExample={onExample} />;
      break;
    case "papers":
      page = <Papers key={route.id || "all"} {...shared} schemeId={route.id} />;
      break;
    case "about":
      page = <AboutMe {...shared} />;
      break;
    case "document":
      page = <DocumentCheck {...shared} />;
      break;
    case "apply":
      page = <FormFill key={route.id} {...shared} onSwitch={switchTo} schemeId={route.id} formId={route.formId} />;
      break;
    case "practice":
      page = <Practice lang={lang} formId={route.formId} />;
      break;
    default:
      page = <Home lang={lang} who={who} profile={profile} switcher={switcher} onExample={onExample} />;
  }

  return (
    <>
      <Header lang={lang} page={route.page} onSwitch={() => setLang(lang === "hi" ? "en" : "hi")} />
      <main className={route.page === "home" ? "" : ["apply", "matches", "list"].includes(route.page) ? "container container-wide" : "container"}>
        {profile.example && route.page !== "guide" && (
          <div className={route.page === "home" ? "container container-wide" : undefined}>
            <p className="example-note">
              <span>{s.exampleNote}</span>
              <button type="button" className="btn btn-small" onClick={() => { deleteProfile(); go("#/"); }}>{s.exampleEnd}</button>
            </p>
          </div>
        )}
        {who === "parent" && ["profile", "document", "apply", "papers", "practice"].includes(route.page) && (
          <PersonNote lang={lang} profile={profile} />
        )}
        <div key={who}>{page}</div>
      </main>
      <footer className="footer container container-wide">
        <p>{s.notGovt}</p>
        <p><a href="#/guide">{s.guideOpen}</a></p>
      </footer>
    </>
  );
}
