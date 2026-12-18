// Speaking and listening.
//
// Speaking: the server sends Polly's audio. If there is none (local mode, or
// Polly is down) the browser's own voice reads the same sentence.
// Listening: the browser's speech recognition. Where it is missing, people type.
import { useCallback, useEffect, useRef, useState } from "react";
import { sayAgain, sayAnswer, sayQuestion } from "./api.js";

const LOCALE = { hi: "hi-IN", en: "en-IN" };
const MAX_LISTEN_MS = 60000;
const FIRST_WORD_MS = 10000; // time to start speaking
// How long a pause means "finished". People pause inside numbers and addresses.
const PATIENCE_MS = { phone: 4000, pin: 4000, date: 3500, amount: 3500, text: 4000 };
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
export const canListen = Boolean(Recognition);

// Once someone uses the voice, later questions are read aloud too, until they
// turn it off. It is never on by itself: others may be listening nearby.
let voiceOn = false;

// ---------------------------------------------------------------- speaking

let player = null;
let turn = 0; // a newer sentence, or stop(), cancels an older one still loading

export function stopSpeaking() {
  turn += 1;
  player?.pause();
  window.speechSynthesis?.cancel();
}

async function speak(load, fallbackText, lang) {
  stopSpeaking();
  const mine = turn;
  let clip;
  try {
    clip = await load();
  } catch {
    clip = { text: fallbackText, audio: null };
  }
  if (mine !== turn) return;
  if (clip.audio) {
    player = player || new Audio();
    player.src = `data:audio/mpeg;base64,${clip.audio}`;
    try {
      await player.play();
      return;
    } catch {
      if (mine !== turn) return; // stopped on purpose
    }
  }
  if (!clip.text || !window.speechSynthesis) return;
  const u = new SpeechSynthesisUtterance(clip.text);
  u.lang = LOCALE[lang];
  window.speechSynthesis.speak(u);
}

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

// ---------------------------------------------------------------- one question

/**
 * Voice for one question. onHeard(text) is called with what was understood.
 * listenLang can differ from lang: some answers must be in English letters.
 */
export default function useVoice({ questionId, type, label, lang, listenLang = lang, onHeard }) {
  const [on, setOn] = useState(voiceOn);
  const [listening, setListening] = useState(false);
  const [soFar, setSoFar] = useState("");
  const [problem, setProblem] = useState(null); // a key in i18n.js
  const session = useRef(null);
  const heard = useRef(onHeard);
  heard.current = onHeard;

  const turnOn = () => {
    voiceOn = true;
    setOn(true);
  };

  const readQuestion = useCallback(
    () => speak(() => sayQuestion(questionId, lang), label, lang),
    [questionId, label, lang]
  );

  // Read each new question aloud, and go quiet when leaving it.
  useEffect(() => {
    if (voiceOn) readQuestion();
    return () => {
      stopSpeaking();
      session.current?.cancel();
      session.current = null;
      setListening(false);
    };
  }, [readQuestion]);

  function listen() {
    if (!Recognition || session.current) return;
    stopSpeaking(); // or it would hear itself
    turnOn();
    setProblem(null);
    setSoFar("");
    session.current = hear({
      locale: LOCALE[listenLang],
      patience: PATIENCE_MS[type] || 2500,
      onWords: setSoFar,
      onDone: (text, failed) => {
        session.current = null;
        setListening(false);
        setSoFar("");
        if (text) heard.current(text);
        else if (failed === "not-allowed" || failed === "service-not-allowed") setProblem("micBlocked");
        else if (failed === "audio-capture") setProblem("micMissing");
        else if (failed && failed !== "no-speech" && failed !== "aborted") setProblem("voiceUnavailable");
        else setProblem("heardNothing");
      },
    });
    setListening(true);
  }

  return {
    on,
    listening,
    soFar,
    problem,
    listen,
    stopListening: () => session.current?.stop(),
    readQuestion: () => {
      turnOn();
      readQuestion();
    },
    readAnswer: (value, shown) => speak(() => sayAnswer(questionId, value, lang), shown, lang),
    askAgain: (shown) => speak(() => sayAgain(lang), shown, lang),
    turnOff: () => {
      voiceOn = false;
      setOn(false);
      stopSpeaking();
    },
    clearProblem: () => setProblem(null),
  };
}
