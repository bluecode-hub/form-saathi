// All calls to the backend go through here.
// VITE_API_BASE is empty locally (Vite passes /api on to FastAPI)
// and will be the API Gateway address once the app is online.
const API_BASE = import.meta.env.VITE_API_BASE ?? "";

async function request(path, options) {
  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, options);
  } catch {
    const err = new Error("network");
    err.network = true;
    throw err;
  }
  if (!res.ok) {
    const err = new Error(`HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

// Answers go in the body of a POST, never in the address.
const post = (path, body) =>
  request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const fetchSchemes = () => request("/api/schemes").then((d) => d.schemes);
export const fetchScheme = (id) => request(`/api/schemes/${encodeURIComponent(id)}`);

let browsePromise = null; // the list does not change while someone uses the app
export function fetchBrowse() {
  browsePromise ??= request("/api/browse")
    .then((d) => d.schemes)
    .catch((e) => {
      browsePromise = null; // allow a retry
      throw e;
    });
  return browsePromise;
}
export const fetchBrowseScheme = (id) => request(`/api/browse/${encodeURIComponent(id)}`);

let questionsPromise = null;
export function fetchQuestions() {
  if (!questionsPromise) {
    questionsPromise = request("/api/questions").catch((e) => {
      questionsPromise = null; // allow a retry
      throw e;
    });
  }
  return questionsPromise;
}

export const parseAnswer = (questionId, text, englishOnly = false) =>
  post("/api/parse", { question_id: questionId, text, english_only: englishOnly });

// Each returns { text, audio }. audio is null when the browser should read the text.
export const sayQuestion = (questionId, lang, who = "me") =>
  request(`/api/speech/questions/${encodeURIComponent(questionId)}?lang=${lang}&who=${who}`);
export const sayPhrase = (name, lang) => request(`/api/speech/${name}?lang=${lang}`);
export const sayAnswers = (answers, lang) => post("/api/speech/answers", { answers, lang });
export const sayAnswer = (questionId, value, lang) =>
  post("/api/speech/answer", { question_id: questionId, value, lang });

export const matchProfile = (profile, schemeAnswers = {}) =>
  post("/api/match", { profile, scheme_answers: schemeAnswers });

export const fetchSampleDocuments = () => request("/api/documents/samples");

/** Uploads the photo, then has it read and compared. The photo is deleted when it is read. */
export async function checkPhoto(photo, profile) {
  const { upload_id, url, fields } = await post("/api/uploads", {});
  if (fields) {
    // On AWS the photo goes straight to S3. S3 wants the file last.
    const form = new FormData();
    Object.entries(fields).forEach(([k, v]) => form.append(k, v));
    form.append("file", photo);
    const res = await fetch(url, { method: "POST", body: form });
    if (!res.ok) throw new Error(`upload ${res.status}`);
  } else {
    await request(url, {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream" },
      body: photo,
    });
  }
  return post("/api/documents/check", { upload_id, profile });
}
export const checkDocument = (documentId, profile) =>
  post("/api/documents/check", { document_id: documentId, profile });

/** Papers that were already read, against each other, the answers and the scheme's rules. Nothing is saved. */
export const checkPapers = (papers, profile, schemeId, schemeAnswers) =>
  post("/api/papers/check", { papers, profile, scheme_id: schemeId, scheme_answers: schemeAnswers });

/** Finds details in someone's own words. Nothing is saved by the server. */
export const tellAbout = (text, profile) => post("/api/about", { text, profile });

/** Answered only from this scheme's saved details. The question is not saved. */
export const askScheme = (schemeId, question, lang, aloud) =>
  post("/api/ask", { scheme_id: schemeId, question, lang, aloud });

export const createForm = (schemeId, profile, schemeAnswers) =>
  post("/api/forms", { scheme_id: schemeId, profile, scheme_answers: schemeAnswers });
export const fetchForm = (formId) => request(`/api/forms/${encodeURIComponent(formId)}`);
export const saveFormAnswer = (formId, fieldId, value) =>
  request(`/api/forms/${encodeURIComponent(formId)}/answers`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ field_id: fieldId, value }),
  });
export const pdfUrl = (formId) => `${API_BASE}/api/forms/${encodeURIComponent(formId)}/pdf`;
export const submitPractice = (formId) => post(`/api/forms/${encodeURIComponent(formId)}/practice`, {});
