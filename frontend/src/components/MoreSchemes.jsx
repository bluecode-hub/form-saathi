import { useEffect, useMemo, useState } from "react";
import { fetchBrowse, sayPhrase } from "../api.js";
import { pick, t } from "../i18n.js";
import { searchSchemes } from "../search.js";
import useVoice from "../voice.js";
import VoiceBar from "./VoiceBar.jsx";

const PAGE = 8;

// The last search for each group, so coming back from a scheme shows the same list.
const kept = {};

/** Search the schemes that are only for reading, by voice, by typing or by state. */
export default function MoreSchemes({ lang, category }) {
  const s = t(lang);
  const [all, setAll] = useState(null);
  const [failed, setFailed] = useState(false);
  const [query, setQuery] = useState(kept[category]?.query ?? "");
  const [state, setState] = useState(kept[category]?.state ?? "");
  const [shown, setShown] = useState(kept[category]?.shown ?? PAGE);

  useEffect(() => {
    kept[category] = { query, state, shown };
  }, [category, query, state, shown]);

  useEffect(() => {
    fetchBrowse().then(setAll).catch(() => setFailed(true));
  }, []);

  const search = (words) => {
    setQuery(words);
    setShown(PAGE);
  };
  const voice = useVoice({
    id: "search",
    load: () => sayPhrase("search", lang),
    text: s.searchTitle,
    type: "name",
    lang,
    onHeard: (words) => {
      setState(""); // they may say another state
      search(words);
    },
  });

  const here = useMemo(() => (all || []).filter((x) => x.category === category), [all, category]);
  const states = useMemo(() => {
    const names = new Map(here.filter((x) => x.state).map((x) => [x.state.en, pick(x.state, lang)]));
    return [...names].sort((a, b) => a[1].localeCompare(b[1], lang));
  }, [here, lang]);

  if (failed) return <p className="error-inline" role="alert">{s.networkError}</p>;
  if (!all) return <p className="status">{s.loading}</p>;

  // A state also shows the schemes for all of India, after its own.
  const inState = state
    ? [...here.filter((x) => x.state?.en === state), ...here.filter((x) => !x.state)]
    : here;
  const found = searchSchemes(inState, query);

  return (
    <section>
      <h2 className="home-browse">{s.searchTitle}</h2>
      <p className="hint">{s.moreNote}</p>
      <VoiceBar voice={voice} lang={lang} speakLabel={s.searchSpeak} compact />
      <label className="sr-only" htmlFor="search">{s.searchType}</label>
      <input
        id="search"
        className="text-input"
        type="search"
        value={query}
        placeholder={s.searchType}
        autoComplete="off"
        onChange={(e) => search(e.target.value)}
      />
      <label className="field-label" htmlFor="state">{s.yourState}</label>
      <select
        id="state"
        className="text-input"
        value={state}
        onChange={(e) => {
          setState(e.target.value);
          setShown(PAGE);
        }}
      >
        <option value="">{s.allStates}</option>
        {states.map(([id, name]) => (
          <option key={id} value={id}>{name}</option>
        ))}
      </select>

      <p className="progress" role="status">{found.length ? s.foundSchemes(found.length) : s.foundNone}</p>
      <ul className="row-list">
        {found.slice(0, shown).map((x) => (
          <li key={x.id}>
            <a className="row-link" href={`#/more/${x.id}`}>
              <span>
                {pick(x.name, lang)}
                <span className="row-state">{x.state ? pick(x.state, lang) : s.allIndia}</span>
              </span>
              <span aria-hidden="true">→</span>
            </a>
          </li>
        ))}
      </ul>
      {found.length > shown && (
        <button type="button" className="btn btn-outline btn-wide" onClick={() => setShown(shown + PAGE)}>
          {s.showMore}
        </button>
      )}
    </section>
  );
}
