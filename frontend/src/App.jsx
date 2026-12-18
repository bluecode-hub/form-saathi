import { useEffect, useState } from "react";
import { t } from "./i18n.js";
import { EMPTY_PROFILE, deleteSavedProfile, loadProfile, persistProfile } from "./profile.js";
import Header from "./components/Header.jsx";
import LanguageChooser from "./components/LanguageChooser.jsx";
import SchemeList from "./components/SchemeList.jsx";
import SchemeDetail from "./components/SchemeDetail.jsx";
import ProfileWizard from "./components/ProfileWizard.jsx";
import ProfileReview from "./components/ProfileReview.jsx";
import Matches from "./components/Matches.jsx";
import DocumentCheck from "./components/DocumentCheck.jsx";
import AboutMe from "./components/AboutMe.jsx";
import FormFill from "./components/FormFill.jsx";
import Practice from "./components/Practice.jsx";

// The language choice is not personal data, so it is kept on the device.
const LANG_KEY = "formSaathi.lang";

function readRoute() {
  const hash = window.location.hash;
  let m;
  if ((m = hash.match(/^#\/scheme\/([a-z0-9-]+)$/))) return { page: "scheme", id: m[1] };
  if ((m = hash.match(/^#\/profile\/edit\/([a-z0-9_.]+)$/))) return { page: "profile", editId: m[1] };
  if (hash === "#/profile") return { page: "profile" };
  if (hash === "#/profile/review") return { page: "review" };
  if (hash === "#/about") return { page: "about" };
  if (hash === "#/profile/document") return { page: "document" };
  if ((m = hash.match(/^#\/apply\/([a-z0-9-]+)(?:\/([a-f0-9]{32}))?$/))) return { page: "apply", id: m[1], formId: m[2] };
  if ((m = hash.match(/^#\/practice\/([a-f0-9]{32})$/))) return { page: "practice", formId: m[1] };
  if (hash === "#/matches") return { page: "matches" };
  return { page: "home" };
}

export default function App() {
  const [lang, setLang] = useState(() => localStorage.getItem(LANG_KEY));
  const [route, setRoute] = useState(readRoute);
  const [profile, setProfile] = useState(loadProfile);
  // Questions skipped in this visit. They are asked again later only if a scheme needs them.
  const [skipped, setSkipped] = useState(() => new Set());

  useEffect(() => {
    const onHash = () => {
      setRoute(readRoute());
      window.scrollTo(0, 0);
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
    if (profile.consent !== null) persistProfile(profile);
  }, [profile]);

  const deleteProfile = () => {
    deleteSavedProfile();
    setProfile(EMPTY_PROFILE);
    setSkipped(new Set());
  };

  if (!lang) {
    return <LanguageChooser onChoose={setLang} />;
  }

  const s = t(lang);
  const shared = { lang, profile, setProfile };
  let page;
  switch (route.page) {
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
      page = <ProfileReview {...shared} onDelete={deleteProfile} />;
      break;
    case "matches":
      page = <Matches lang={lang} profile={profile} />;
      break;
    case "about":
      page = <AboutMe {...shared} />;
      break;
    case "document":
      page = <DocumentCheck {...shared} />;
      break;
    case "apply":
      page = <FormFill key={route.id} {...shared} schemeId={route.id} formId={route.formId} />;
      break;
    case "practice":
      page = <Practice lang={lang} formId={route.formId} />;
      break;
    default:
      page = <SchemeList lang={lang} profile={profile} />;
  }

  return (
    <>
      <Header lang={lang} onSwitch={() => setLang(lang === "hi" ? "en" : "hi")} />
      <main className={route.page === "apply" ? "container container-wide" : "container"}>{page}</main>
      <footer className="footer container">
        <p>{s.notGovt}</p>
      </footer>
    </>
  );
}
