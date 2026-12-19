// Speaking and listening.
//
// Speaking: the server sends Polly's audio. If there is none (local mode, or
// Polly is down) the browser's own voice reads the same sentence.
// Listening: the browser's speech recognition. Where it is missing, people type.
import { useCallback, useEffect, useRef, useState } from "react";
import { parseAnswer, sayPhrase } from "./api.js";

const LOCALE = { hi: "hi-IN", en: "en-IN" };
const MAX_LISTEN_MS = 60000;
const FIRST_WORD_MS = 10000; // time to start speaking
// How long a pause means "finished". People pause inside numbers and addresses.
const PATIENCE_MS = { phone: 4000, pin: 4000, date: 3500, amount: 3500, text: 4000 };
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
export const canListen = Boolean(Recognition);

// Once someone uses the voice, it goes on like a phone call: each question is read
// aloud, then we listen, until they turn it off. So someone who cannot read needs
// only the first tap. It is never on by itself: others may be listening nearby.
let voiceOn = false;

// ---------------------------------------------------------------- speaking

let player = null;
let turn = 0; // a newer sentence, or stop(), cancels an older one still loading

export function stopSpeaking() {
  turn += 1;
  player?.pause();
  window.speechSynthesis?.cancel();
}

/** Says one sentence. Gives true when it was said to the end, false if it was stopped. */
async function speak(load, fallbackText, lang) {
  stopSpeaking();
  const mine = turn;
  let clip;
  try {
    clip = await load();
  } catch {
    clip = { text: fallbackText, audio: null };
  }
  if (mine !== turn) return false;
  if (clip.audio) {
    player = player || new Audio();
    player.src = `data:audio/mpeg;base64,${clip.audio}`;
    const ended = new Promise((resolve) => {
      player.onended = resolve;
      player.onerror = resolve;
      player.onpause = resolve;
    });
    try {
      await player.play();
      await ended;
      return mine === turn;
    } catch {
      if (mine !== turn) return false; // stopped on purpose
    }
  }
  if (!clip.text || !window.speechSynthesis) return true;
  await new Promise((resolve) => {
    const u = new SpeechSynthesisUtterance(clip.text);
    u.lang = LOCALE[lang];
    u.onend = resolve;
    u.onerror = resolve;
    // Some browsers have no voice for Hindi and never say they have finished.
    setTimeout(resolve, 3000 + clip.text.length * 110);
    window.speechSynthesis.speak(u);
  });
  return mine === turn;
}

/** Reads out a help text. name is a sentence the server can say; without it the browser's voice is used. */
export const readAloud = (name, text, lang) =>
  speak(() => (name ? sayPhrase(name, lang) : Promise.resolve({ text, audio: null })), text, lang);

// ---------------------------------------------------------------- listening

// On phones a long session repeats words, so short ones are joined instead.
const SHORT_SESSIONS = /Android|iPhone|iPad/i.test(navigator.userAgent);

/**
 * Listens until the person pauses for `patience` ms or taps "I have finished".
 * Browsers stop by themselves at the first short pause. When that happens too
 * early, we start again and join the pieces.
 */
function hear({ locale, patience, onWords, onDone }) {
  let kept = ""; // words from sessions that have ended
  let words = ""; // words in this one
  let rec = null;
  let finishing = false;
  let over = false;
  let failed = null;
  let quiet = null;
  const all = () => `${kept} ${words}`.trim();
  const longest = setTimeout(finish, MAX_LISTEN_MS);
  waitFor(FIRST_WORD_MS);

  function waitFor(ms) {
    clearTimeout(quiet);
    quiet = setTimeout(finish, ms);
  }

  function end(report) {
    if (over) return;
    over = true;
    clearTimeout(quiet);
    clearTimeout(longest);
    if (report) onDone(all(), failed);
  }

  function finish() {
    if (finishing || over) return;
    finishing = true;
    rec.stop(); // the last words may still arrive before onend
    setTimeout(() => end(true), 1500); // in case it never says it has ended
  }

  function begin() {
    rec = new Recognition();
    rec.lang = locale;
    rec.interimResults = true;
    rec.continuous = !SHORT_SESSIONS;
    rec.onresult = (e) => {
      if (over) return;
      const pieces = Array.from(e.results).map((x) => x[0].transcript.trim());
      words = SHORT_SESSIONS ? pieces[pieces.length - 1] : pieces.join(" ").trim();
      onWords(all());
      if (!finishing) waitFor(patience);
    };
    rec.onerror = (e) => {
      console.warn("Speech recognition:", e.error); // only the reason, never the words
      if (e.error !== "no-speech") failed = e.error;
    };
    rec.onend = () => {
      if (over) return;
      kept = all();
      words = "";
      if (finishing || failed) end(true);
      else setTimeout(() => !over && !finishing && begin(), 150); // stopped too early: keep listening
    };
    try {
      rec.start();
    } catch (e) {
      console.warn("Speech recognition did not start:", e.name);
      failed = "not-started";
      setTimeout(() => end(true), 0);
    }
  }

  begin();
  return {
    stop: finish,
    cancel: () => {
      end(false);
      rec.abort();
    },
  };
}

// ---------------------------------------------------------------- a short call

const SKIP_WORDS = /^(skip|next|छोड़ें|छोड़ो|छोड़ दो|छोड़ दें|छोड़ दीजिए|आगे|आगे बढ़ें|chhodo|chhod do|aage)[.।]?$/i;
const TRIES = 2; // then stop asking aloud, and leave it to the buttons

/**
 * The voice on one screen.
 *   id, load, text   what is read aloud first (load fetches the audio, text is the backup)
 *   type             the kind of answer, which decides how long a pause may be
 *   listenLang       can differ from lang: some answers must be in English letters
 *   onHeard(words)   called with what was understood
 *   onSkip           called if they say "skip"
 */
export default function useVoice({ id, load, text, type, lang, listenLang = lang, onHeard, onSkip }) {
  const [on, setOn] = useState(voiceOn);
  const [listening, setListening] = useState(false); // false | "answer" | "yesno"
  const [soFar, setSoFar] = useState("");
  const [problem, setProblem] = useState(null); // a key in i18n.js
  const session = useRef(null);
  const tries = useRef(0);
  const now = useRef({});
  now.current = { load, text, type, lang, listenLang, onHeard, onSkip }; // always the newest

  const turnOn = () => {
    voiceOn = true;
    setOn(true);
  };

  const stopAll = useCallback(() => {
    stopSpeaking();
    session.current?.cancel();
    session.current = null;
    setListening(false);
    setSoFar("");
  }, []);

  const start = useCallback((kind, locale, patience, onWords, onNothing) => {
    if (!Recognition || session.current) return;
    stopSpeaking(); // or it would hear itself
    setProblem(null);
    setSoFar("");
    session.current = hear({
      locale,
      patience,
      onWords: setSoFar,
      onDone: (words, failed) => {
        session.current = null;
        setListening(false);
        setSoFar("");
        if (words) onWords(words);
        else if (failed === "not-allowed" || failed === "service-not-allowed") setProblem("micBlocked");
        else if (failed === "audio-capture") setProblem("micMissing");
        else if (failed && failed !== "no-speech" && failed !== "aborted") setProblem("voiceUnavailable");
        else onNothing();
      },
    });
    setListening(kind);
  }, []);

  const listen = useCallback(() => {
    turnOn();
    const n = now.current;
    start(
      "answer",
      LOCALE[n.listenLang],
      PATIENCE_MS[n.type] || 2500,
      (words) => {
        if (n.onSkip && SKIP_WORDS.test(words.trim())) now.current.onSkip();
        else now.current.onHeard(words);
      },
      () => setProblem("heardNothing")
    );
  }, [start]);

  const say = useCallback((name, backup = "") => {
    const l = now.current.lang;
    return speak(() => sayPhrase(name, l), backup, l);
  }, []);

  /** Reads the question, then listens for the answer. */
  const ask = useCallback(async () => {
    const n = now.current;
    if (await speak(n.load, n.text, n.lang)) if (voiceOn) listen();
  }, [listen]);

  // On each new screen: read it aloud if the voice is on, and go quiet when leaving.
  useEffect(() => {
    tries.current = 0;
    if (voiceOn) ask();
    return stopAll;
  }, [id, lang, ask, stopAll]);

  /** Reads an answer back, then listens for yes or no. Only a clear "yes" saves it. */
  async function confirm({ load: loadAnswer, text: shown, onYes, onNo }) {
    if (!(await speak(loadAnswer, shown, lang)) || !voiceOn) return;
    let left = TRIES;
    const listenForYesNo = () =>
      start(
        "yesno",
        LOCALE[lang],
        1200,
        async (words) => {
          const mine = turn;
          const r = await parseAnswer("is_student", words).catch(() => null); // any yes/no question
          if (mine !== turn || session.current) return; // a button was tapped meanwhile
          if (r?.ok && r.value === "yes") onYes();
          else if (r?.ok && r.value === "no") onNo();
          else again();
        },
        () => again()
      );
    const again = async () => {
      left -= 1;
      if (left > 0 && (await say("yes_no"))) listenForYesNo();
    };
    listenForYesNo();
  }

  return {
    on,
    listening,
    soFar,
    problem,
    listen: () => {
      stopAll();
      listen();
    },
    stopListening: () => session.current?.stop(),
    stopAll,
    confirm,
    readAloud: () => {
      turnOn();
      ask();
    },
    /** Reads out a sentence the server has already sent. */
    play: (clip) => speak(async () => clip, clip.text, lang),
    /** Says "I did not understand" (or name), then listens again, a few times at most. */
    askAgain: async (name = "again", shown = "") => {
      tries.current += 1;
      if ((await say(name, shown)) && voiceOn && tries.current <= TRIES) listen();
    },
    turnOff: () => {
      voiceOn = false;
      setOn(false);
      stopAll();
    },
    clearProblem: () => setProblem(null),
  };
}
