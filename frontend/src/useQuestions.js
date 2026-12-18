import { useCallback, useEffect, useState } from "react";
import { fetchQuestions } from "./api.js";

/** Loads the question list once. Returns { questions, error, retry }. */
export default function useQuestions() {
  const [questions, setQuestions] = useState(null);
  const [error, setError] = useState(false);

  const load = useCallback(() => {
    setError(false);
    fetchQuestions().then(setQuestions).catch(() => setError(true));
  }, []);

  useEffect(load, [load]);
  return { questions, error, retry: load };
}
