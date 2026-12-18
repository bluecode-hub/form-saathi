// Screen text in the two supported languages.
// Scheme and question text comes from the backend, also in both languages.
// Please have a native Hindi speaker check the "hi" text.

export const LANGS = ["hi", "en"];

const STRINGS = {
  en: {
    appName: "Form Saathi",
    tagline: "Tell us once, apply to many.",
    chooseLanguage: "Choose your language",
    switchTo: "हिन्दी",
    switchToLabel: "Change language to Hindi",
    schemesTitle: "Schemes you can apply for",
    schemesIntro: "Tap a scheme to read what it gives and who can apply.",
    forStudents: "For students",
    forOldAge: "For people aged 60 or above",
    benefit: "What you get",
    whoCanApply: "Who can apply",
    goodToKnow: "Good to know",
    howToApply: "How to apply",
    lastDate: "Last date",
    daysLeft: (n) => (n === 0 ? "Today is the last day" : n === 1 ? "1 day left" : `${n} days left`),
    closed: "Closed",
    checkedOn: (d) => `Details checked on ${d}`,
    readMore: "Read more",
    back: "Back to all schemes",
    openOfficial: "Open the official page",
    openApply: "Open the website to apply",
    needHelp: "Need help?",
    helpDesk: "Open the scholarship help desk",
    notGovt: "Form Saathi is not a government website. Please confirm details on the official page.",
    opensNewTab: "(opens in a new tab)",
    loading: "Loading…",
    loadError: "We could not load the schemes. Check that the app is running, then try again.",
    notFound: "We could not find this scheme. Go back and choose another one.",
    tryAgain: "Try again",
    networkError: "We could not reach the app. Check your internet, then try again.",

    // Profile card on the home page
    makeProfileTitle: "Make your profile once",
    makeProfileText: "About 10 short questions. Then we show which schemes may match you, and fill forms for you.",
    makeProfileButton: "Make my profile",
    continueProfile: "Continue my profile",
    hello: (name) => (name ? `Hello, ${name}` : "Your profile"),
    seeMatches: "See schemes for me",
    myProfile: "My profile",

    // Saving on the device
    consentTitle: "Save your profile on this phone?",
    consentText: "Your answers stay only on this device. Form Saathi does not keep them. You can delete them at any time.",
    consentShared: "On a shared phone or at a cyber cafe, choose “No”.",
    consentYes: "Yes, save on this device",
    consentNo: "No, do not save",

    // Questions
    questionOf: (i, n) => `Question ${i} of ${n}`,
    typeHere: "Type your answer here",
    next: "Next",
    skip: "Skip",
    backButton: "Back",
    checking: "Checking…",
    isThisRight: "Is this right?",
    weUnderstood: "We understood:",
    yesSave: "Yes, save",
    noChange: "No, change it",
    youWrote: "You wrote:",
    englishSpelling: "In English letters, as on your documents. Please correct it if needed:",
    save: "Save",

    // Review
    profileTitle: "My profile",
    savedHere: "Saved only on this device.",
    notSaved: "Not saved. It will be gone when you close this page.",
    stopSaving: "Stop saving on this device",
    startSaving: "Save on this device",
    notAnswered: "Not answered",
    typedOn: (d) => `Typed by you on ${d}`,
    change: "Change",
    answer: "Answer",
    staleTitle: "Please check these again",
    staleText: "Saved more than 6 months ago. They may have changed:",
    deleteProfile: "Delete my profile",
    deleteConfirm: "Delete your whole profile from this device? This cannot be undone.",
    deleteYes: "Yes, delete it",
    deleteNo: "No, keep it",
    deleted: "Your profile has been deleted.",
    emptyProfile: "You have not answered any questions yet.",

    // Matches
    matchesTitle: "Schemes for you",
    matchHeadline: (a, n) => `You may be eligible for ${a} of ${n} schemes.`,
    matchMore: (b) => (b === 1 ? "1 more may match. A few questions are left." : `${b} more may match. A few questions are left.`),
    statusEligible: "You may be eligible",
    statusMayMatch: "May match, a few questions left",
    statusNo: "Does not match",
    questionsLeft: (n) => (n === 1 ? "1 question left" : `${n} questions left`),
    schemeQuestionsLater: "The scheme's own questions come when you fill its form.",
    answerNow: "Answer now",
    matchNote: "Form Saathi checks fixed rules only. The official office makes the final decision.",
    needProfileFirst: "Make your profile first, then we can check the schemes for you.",
    checkPass: "Meets this rule",
    checkFail: "Does not meet this rule",
    checkUnknown: "Not known yet",

    // Where a value came from
    docKinds: { income_certificate: "income certificate", marksheet: "marksheet", bpl_card: "BPL card" },
    fromDocument: (doc, d) => `From your ${doc}, ${d}`,
    fromForm: (d) => `Added from a form, ${d}`,
    srcProfile: "From your profile",
    srcEarlier: "You answered this earlier",
    srcForm: "Answered for this form",

    // Documents and the mismatch check
    checkWithDocument: "Check my answers with a document",
    documentTitle: "Check with a document",
    documentIntro: "We read the details on your document and compare them with your answers. You decide what is right.",
    takePhoto: "Take a photo",
    choosePhoto: "Choose a saved photo",
    photoTips: "Lay the paper flat, in good light, with all four corners showing. Cover any Aadhaar or bank number.",
    photoPrivacy: "The photo is read once by a computer (AI) and then deleted. You check every detail.",
    photoSamplesOnly: "Use made-up SAMPLE documents only. Do not add a real one. Photos are read by Google's AI, and Google may keep them.",
    photoLocalOnly: "Test mode: only the SAMPLE photos can be read now.",
    orSample: "Or try a SAMPLE document",
    photoUnreadable: "We could not read this photo. Take it again in good light, hold the phone still, or type your answers instead.",
    photoWrongType: "We cannot open this file. Please choose a photo (JPG, PNG or WebP).",
    photoTooLarge: "This photo is too large. Please choose one smaller than 4 MB.",
    photoUnavailable: "Photo reading is not working right now. Please try again later, or type your answers.",
    useDocument: (title) => `Use the ${title}`,
    reading: "Reading the document…",
    documentFound: (title) => `Details from the ${title}`,
    sameAsYours: "Matches your answer",
    addFromDocument: "Your profile does not have this yet. Add it?",
    yesAdd: "Yes, add it",
    noThanks: "No",
    mismatchQuestion: (mine, doc, theirs) => `You said ${mine}, but your ${doc} says ${theirs}. Which is right?`,
    keepMine: (v) => `${v} (what I said)`,
    useDocValue: (v) => `${v} (from the document)`,
    neither: "Neither. I will type it.",
    chosen: "Saved",
    keptYours: "Kept your answer",
    notAdded: "Not added",
    unresolved: (n) => (n === 1 ? "1 difference is not decided yet. Nothing was changed for it." : `${n} differences are not decided yet. Nothing was changed for them.`),
    doneButton: "Done",
    noDocumentDetails: "We could not read any details we can use from this document.",

    // Filling a form
    fillForm: "Fill this form with my profile",
    fillFormShort: "Fill this form",
    formTitle: (name) => `Form: ${name}`,
    haveDetails: (have, total) => `I have ${have} of ${total} details.`,
    needMore: (n) => (n === 1 ? "I need 1 more." : `I need ${n} more.`),
    allDetails: "I have all the details.",
    englishNote: "The official form is in English. Please write this in English letters.",
    formPreview: "Your form",
    needed: "Needed",
    skippedForNow: "Skipped",
    reviewTitle: "Check your answers",
    reviewIntro: "Tap an answer to change it.",
    addToProfileTitle: "Use these answers again?",
    addToProfileText: "You gave new answers that other forms also need. Add them to your profile so you are not asked again?",
    addToProfileYes: "Yes, add to my profile",
    addToProfileNo: "No, only for this form",
    addedToProfile: "Added to your profile.",
    downloadPdf: "Download the answer sheet (PDF)",
    pdfNote: "The answer sheet is not an official form. Copy these answers into the official application.",
    tryPractice: "Try the practice application (demo)",
    anotherScheme: "Choose another scheme",
    formExpired: "This form was closed after 24 hours. We have started it again from your profile.",
    ruleCheck: "Rule check",
    backToReview: "Back to the answers",

    // Practice application
    demoBanner: "DEMO. Nothing is sent.",
    practiceTitle: "Practice application",
    practiceIntro: "Practise here before you apply on the official website. This page is only a demo.",
    practiceSubmit: "Submit practice application",
    practiceDone: "Practice complete",
    practiceReference: "Practice reference number:",
    practiceNothingSent: "Nothing was sent to anyone. To really apply, use the official website.",
    practiceMissing: "Some answers are still empty. You can still practise.",
    practiceExpired: "This form has closed. Please fill it again.",
  },
  hi: {
    appName: "फ़ॉर्म साथी",
    tagline: "एक बार बताइए, कई जगह आवेदन कीजिए।",
    chooseLanguage: "अपनी भाषा चुनें",
    switchTo: "English",
    switchToLabel: "भाषा अंग्रेज़ी में बदलें",
    schemesTitle: "योजनाएँ जिनके लिए आप आवेदन कर सकते हैं",
    schemesIntro: "किसी योजना पर टैप करें और पढ़ें कि उसमें क्या मिलता है और कौन आवेदन कर सकता है।",
    forStudents: "छात्रों के लिए",
    forOldAge: "60 साल या उससे ज़्यादा उम्र के लोगों के लिए",
    benefit: "क्या मिलता है",
    whoCanApply: "कौन आवेदन कर सकता है",
    goodToKnow: "ध्यान दें",
    howToApply: "आवेदन कैसे करें",
    lastDate: "आख़िरी तारीख़",
    daysLeft: (n) => (n === 0 ? "आज आख़िरी दिन है" : `${n} दिन बाकी`),
    closed: "बंद हो गई",
    checkedOn: (d) => `जानकारी ${d} को जाँची गई`,
    readMore: "और पढ़ें",
    back: "सभी योजनाओं पर वापस जाएँ",
    openOfficial: "आधिकारिक पेज खोलें",
    openApply: "आवेदन की वेबसाइट खोलें",
    needHelp: "मदद चाहिए?",
    helpDesk: "छात्रवृत्ति हेल्पडेस्क खोलें",
    notGovt: "फ़ॉर्म साथी सरकारी वेबसाइट नहीं है। कृपया आधिकारिक पेज पर जानकारी की पुष्टि करें।",
    opensNewTab: "(नए टैब में खुलेगा)",
    loading: "लोड हो रहा है…",
    loadError: "योजनाएँ लोड नहीं हो पाईं। देखें कि ऐप चल रहा है, फिर दोबारा कोशिश करें।",
    notFound: "यह योजना नहीं मिली। वापस जाकर दूसरी योजना चुनें।",
    tryAgain: "दोबारा कोशिश करें",
    networkError: "ऐप से जुड़ नहीं पाए। अपना इंटरनेट देखें, फिर दोबारा कोशिश करें।",

    makeProfileTitle: "एक बार अपनी प्रोफ़ाइल बनाइए",
    makeProfileText: "लगभग 10 छोटे सवाल। फिर हम बताएँगे कि कौन-सी योजनाएँ आपसे मेल खा सकती हैं, और आपके फ़ॉर्म भरेंगे।",
    makeProfileButton: "मेरी प्रोफ़ाइल बनाएँ",
    continueProfile: "प्रोफ़ाइल आगे भरें",
    hello: (name) => (name ? `नमस्ते, ${name}` : "आपकी प्रोफ़ाइल"),
    seeMatches: "मेरे लिए योजनाएँ देखें",
    myProfile: "मेरी प्रोफ़ाइल",

    consentTitle: "क्या अपनी प्रोफ़ाइल इस फ़ोन पर सेव करें?",
    consentText: "आपके जवाब सिर्फ़ इसी डिवाइस पर रहेंगे। फ़ॉर्म साथी उन्हें अपने पास नहीं रखता। आप उन्हें कभी भी मिटा सकते हैं।",
    consentShared: "अगर फ़ोन किसी और का है या आप साइबर कैफ़े में हैं, तो “नहीं” चुनें।",
    consentYes: "हाँ, इस डिवाइस पर सेव करें",
    consentNo: "नहीं, सेव न करें",

    questionOf: (i, n) => `सवाल ${i} / ${n}`,
    typeHere: "अपना जवाब यहाँ लिखें",
    next: "आगे",
    skip: "छोड़ें",
    backButton: "पीछे",
    checking: "जाँच हो रही है…",
    isThisRight: "क्या यह सही है?",
    weUnderstood: "हमने समझा:",
    yesSave: "हाँ, सेव करें",
    noChange: "नहीं, बदलें",
    youWrote: "आपने लिखा:",
    englishSpelling: "अंग्रेज़ी अक्षरों में, जैसा आपके दस्तावेज़ों पर है। ज़रूरत हो तो ठीक करें:",
    save: "सेव करें",

    profileTitle: "मेरी प्रोफ़ाइल",
    savedHere: "सिर्फ़ इसी डिवाइस पर सेव है।",
    notSaved: "सेव नहीं है। यह पेज बंद करने पर मिट जाएगी।",
    stopSaving: "इस डिवाइस पर सेव करना बंद करें",
    startSaving: "इस डिवाइस पर सेव करें",
    notAnswered: "जवाब नहीं दिया",
    typedOn: (d) => `आपने ${d} को लिखा`,
    change: "बदलें",
    answer: "जवाब दें",
    staleTitle: "कृपया इन्हें फिर से जाँचें",
    staleText: "ये 6 महीने से ज़्यादा पहले सेव किए गए थे। शायद बदल गए हों:",
    deleteProfile: "मेरी प्रोफ़ाइल मिटाएँ",
    deleteConfirm: "क्या इस डिवाइस से अपनी पूरी प्रोफ़ाइल मिटा दें? इसे वापस नहीं लाया जा सकता।",
    deleteYes: "हाँ, मिटा दें",
    deleteNo: "नहीं, रहने दें",
    deleted: "आपकी प्रोफ़ाइल मिटा दी गई है।",
    emptyProfile: "आपने अभी तक किसी सवाल का जवाब नहीं दिया है।",

    matchesTitle: "आपके लिए योजनाएँ",
    matchHeadline: (a, n) => `आप ${n} में से ${a} योजनाओं के लिए पात्र हो सकते हैं।`,
    matchMore: (b) => `${b} और योजनाएँ मेल खा सकती हैं। कुछ सवाल बाकी हैं।`,
    statusEligible: "आप पात्र हो सकते हैं",
    statusMayMatch: "मेल खा सकती है, कुछ सवाल बाकी",
    statusNo: "मेल नहीं खाती",
    questionsLeft: (n) => `${n} सवाल बाकी`,
    schemeQuestionsLater: "योजना के अपने सवाल उसका फ़ॉर्म भरते समय पूछे जाएँगे।",
    answerNow: "अभी जवाब दें",
    matchNote: "फ़ॉर्म साथी सिर्फ़ तय नियम जाँचता है। आख़िरी फ़ैसला आधिकारिक कार्यालय करता है।",
    needProfileFirst: "पहले अपनी प्रोफ़ाइल बनाइए, फिर हम आपके लिए योजनाएँ जाँच सकते हैं।",
    checkPass: "यह नियम पूरा होता है",
    checkFail: "यह नियम पूरा नहीं होता",
    checkUnknown: "अभी पता नहीं",

    docKinds: { income_certificate: "आय प्रमाण पत्र", marksheet: "मार्कशीट", bpl_card: "BPL कार्ड" },
    fromDocument: (doc, d) => `आपके ${doc} से, ${d}`,
    fromForm: (d) => `एक फ़ॉर्म से जोड़ा गया, ${d}`,
    srcProfile: "आपकी प्रोफ़ाइल से",
    srcEarlier: "आपने यह पहले बताया था",
    srcForm: "इस फ़ॉर्म के लिए बताया",

    checkWithDocument: "दस्तावेज़ से अपने जवाब जाँचें",
    documentTitle: "दस्तावेज़ से जाँचें",
    documentIntro: "हम आपके दस्तावेज़ की जानकारी पढ़कर आपके जवाबों से मिलाते हैं। क्या सही है, यह आप तय करते हैं।",
    takePhoto: "फ़ोटो खींचें",
    choosePhoto: "सेव की हुई फ़ोटो चुनें",
    photoTips: "काग़ज़ को अच्छी रोशनी में सीधा रखें और चारों कोने दिखने दें। आधार या बैंक नंबर ढक दें।",
    photoPrivacy: "फ़ोटो को कंप्यूटर (AI) एक बार पढ़ता है, फिर उसे मिटा दिया जाता है। हर जानकारी आप खुद जाँचते हैं।",
    photoSamplesOnly: "सिर्फ़ बनावटी SAMPLE दस्तावेज़ इस्तेमाल करें। असली दस्तावेज़ न डालें। फ़ोटो Google का AI पढ़ता है, और Google उसे अपने पास रख सकता है।",
    photoLocalOnly: "टेस्ट मोड: अभी सिर्फ़ SAMPLE फ़ोटो पढ़ी जा सकती हैं।",
    orSample: "या कोई SAMPLE दस्तावेज़ आज़माएँ",
    photoUnreadable: "यह फ़ोटो पढ़ी नहीं जा सकी। अच्छी रोशनी में फ़ोन स्थिर रखकर दोबारा फ़ोटो लें, या अपने जवाब लिखें।",
    photoWrongType: "यह फ़ाइल नहीं खुल रही। कृपया फ़ोटो चुनें (JPG, PNG या WebP)।",
    photoTooLarge: "यह फ़ोटो बहुत बड़ी है। कृपया 4 MB से छोटी फ़ोटो चुनें।",
    photoUnavailable: "फ़ोटो पढ़ना अभी काम नहीं कर रहा। कृपया बाद में कोशिश करें, या अपने जवाब लिखें।",
    useDocument: (title) => `${title} इस्तेमाल करें`,
    reading: "दस्तावेज़ पढ़ा जा रहा है…",
    documentFound: (title) => `${title} की जानकारी`,
    sameAsYours: "आपके जवाब से मेल खाता है",
    addFromDocument: "यह आपकी प्रोफ़ाइल में अभी नहीं है। जोड़ें?",
    yesAdd: "हाँ, जोड़ें",
    noThanks: "नहीं",
    mismatchQuestion: (mine, doc, theirs) => `आपने ${mine} बताया, लेकिन आपके ${doc} में ${theirs} लिखा है। कौन-सा सही है?`,
    keepMine: (v) => `${v} (जो मैंने बताया)`,
    useDocValue: (v) => `${v} (दस्तावेज़ से)`,
    neither: "दोनों नहीं, सही जवाब लिखें",
    chosen: "सेव हो गया",
    keptYours: "आपका जवाब रखा गया",
    notAdded: "नहीं जोड़ा",
    unresolved: (n) => `${n} अंतर पर अभी फ़ैसला नहीं हुआ। उनके लिए कुछ नहीं बदला गया।`,
    doneButton: "हो गया",
    noDocumentDetails: "इस दस्तावेज़ से काम की कोई जानकारी नहीं पढ़ी जा सकी।",

    fillForm: "मेरी प्रोफ़ाइल से यह फ़ॉर्म भरें",
    fillFormShort: "यह फ़ॉर्म भरें",
    formTitle: (name) => `फ़ॉर्म: ${name}`,
    haveDetails: (have, total) => `मेरे पास ${total} में से ${have} जानकारियाँ हैं।`,
    needMore: (n) => `${n} और चाहिए।`,
    allDetails: "मेरे पास सारी जानकारी है।",
    englishNote: "आधिकारिक फ़ॉर्म अंग्रेज़ी में है। कृपया इसे अंग्रेज़ी अक्षरों में लिखें।",
    formPreview: "आपका फ़ॉर्म",
    needed: "चाहिए",
    skippedForNow: "छोड़ा गया",
    reviewTitle: "अपने जवाब जाँचें",
    reviewIntro: "किसी जवाब को बदलने के लिए उस पर टैप करें।",
    addToProfileTitle: "क्या ये जवाब फिर से काम आएँ?",
    addToProfileText: "आपने कुछ नए जवाब दिए हैं जो दूसरे फ़ॉर्म में भी लगते हैं। इन्हें प्रोफ़ाइल में जोड़ें ताकि दोबारा न पूछा जाए?",
    addToProfileYes: "हाँ, प्रोफ़ाइल में जोड़ें",
    addToProfileNo: "नहीं, सिर्फ़ इस फ़ॉर्म के लिए",
    addedToProfile: "आपकी प्रोफ़ाइल में जोड़ दिया गया।",
    downloadPdf: "उत्तर पत्र डाउनलोड करें (PDF)",
    pdfNote: "उत्तर पत्र आधिकारिक फ़ॉर्म नहीं है। इन जवाबों को आधिकारिक आवेदन में खुद भरें।",
    tryPractice: "अभ्यास आवेदन आज़माएँ (डेमो)",
    anotherScheme: "दूसरी योजना चुनें",
    formExpired: "यह फ़ॉर्म 24 घंटे बाद बंद हो गया था। हमने इसे आपकी प्रोफ़ाइल से फिर से शुरू किया है।",
    ruleCheck: "नियमों की जाँच",
    backToReview: "जवाबों पर वापस जाएँ",

    demoBanner: "डेमो। कुछ भी नहीं भेजा जाता।",
    practiceTitle: "अभ्यास आवेदन",
    practiceIntro: "आधिकारिक वेबसाइट पर आवेदन करने से पहले यहाँ अभ्यास करें। यह पेज सिर्फ़ डेमो है।",
    practiceSubmit: "अभ्यास आवेदन जमा करें",
    practiceDone: "अभ्यास पूरा हुआ",
    practiceReference: "अभ्यास संदर्भ नंबर:",
    practiceNothingSent: "किसी को कुछ नहीं भेजा गया। असली आवेदन के लिए आधिकारिक वेबसाइट इस्तेमाल करें।",
    practiceMissing: "कुछ जवाब अभी खाली हैं। फिर भी आप अभ्यास कर सकते हैं।",
    practiceExpired: "यह फ़ॉर्म बंद हो गया है। कृपया इसे फिर से भरें।",
  },
};

export function t(lang) {
  return STRINGS[lang] ?? STRINGS.en;
}

/** Pick the right language from a {en, hi} object from the backend. */
export function pick(text, lang) {
  if (!text) return "";
  return text[lang] ?? text.en;
}

const LOCALES = { en: "en-IN", hi: "hi-IN" };

function formatLocalDate(d, lang) {
  return new Intl.DateTimeFormat(LOCALES[lang], {
    day: "numeric",
    month: "long",
    year: "numeric",
    numberingSystem: "latn",
  }).format(d);
}

/** "2026-12-31" -> "31 December 2026" or "31 दिसंबर 2026". */
export function formatDate(iso, lang) {
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return formatLocalDate(new Date(y, m - 1, d), lang);
}

/** A saved timestamp (ISO with time) shown as a local date. */
export function formatTimestamp(iso, lang) {
  return formatLocalDate(new Date(iso), lang);
}

/** 250000 -> "Rs 2,50,000" or "2,50,000 रुपये". */
export function formatAmount(n, lang) {
  const inr = new Intl.NumberFormat("en-IN").format(n);
  return lang === "hi" ? `${inr} रुपये` : `Rs ${inr}`;
}

/** Whole days from today until an ISO date. Negative once it has passed. */
export function daysUntil(iso, today = new Date()) {
  const [y, m, d] = iso.split("-").map(Number);
  const end = new Date(y, m - 1, d);
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.round((end - start) / 86400000);
}
