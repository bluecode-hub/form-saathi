// Finds schemes by the words in their name and state, in Hindi or English.

const IGNORE = new Set(
  ("scheme schemes yojana the a an of for in to and i want need show me my please find which " +
    "योजना योजनाएं योजनाओं की के का को में से है हैं और मुझे मेरे मेरा मेरी लिए चाहिए दिखाओ दिखाइए बताओ बताइए कौन सी कोई वाली वाला").split(" ")
);
// The same thing is written or said in several ways.
const SAME = [
  ["scholarship", "छात्रवृत्ति", "स्कॉलरशिप", "वजीफा"], ["pension", "पेंशन"], ["merit", "मेरिट"],
  ["sc", "एससी", "scheduled caste", "अनुसूचित जाति"], ["st", "एसटी", "scheduled tribe", "अनुसूचित जनजाति"],
  ["obc", "ओबीसी", "other backward", "पिछड़ा"], ["girl", "girls", "female", "लड़की", "लड़कियों", "बालिका", "छात्राओं"],
  ["disabled", "disability", "disabilities", "divyang", "दिव्यांग", "विकलांग"], ["old age", "senior citizen", "वृद्ध", "बुजुर्ग", "वरिष्ठ"],
  ["delhi", "दिल्ली"], ["up", "यूपी", "uttar pradesh", "उत्तर प्रदेश"], ["mp", "एमपी", "madhya pradesh", "मध्य प्रदेश"],
];

/** Small letters, no nukta or chandrabindu differences, no punctuation. */
function plain(text) {
  return ` ${text
    .normalize("NFD")
    .replace(/\u093c/g, "")
    .replace(/\u0901/g, "\u0902")
    .toLowerCase()
    .replace(/[^\p{L}\p{M}\p{N}]+/gu, " ")
    .trim()} `;
}
const GROUPS = SAME.map((group) => group.map((w) => plain(w).trim()));

/** Schemes that match the most words, best first. Without any useful word, all of them. */
export function searchSchemes(schemes, query) {
  let left = plain(query);
  const wanted = []; // each is a list of words that mean the same
  for (const group of GROUPS) {
    const said = group.filter((w) => left.includes(` ${w} `));
    if (said.length === 0) continue;
    for (const w of said) left = left.replace(` ${w} `, " ");
    wanted.push(group);
  }
  for (const w of left.split(" ")) if (w.length > 1 && !IGNORE.has(w)) wanted.push([w]);
  if (wanted.length === 0) return schemes;

  return schemes
    .map((scheme) => {
      const text = plain([scheme.name.en, scheme.name.hi, scheme.state?.en, scheme.state?.hi].filter(Boolean).join(" "));
      // Short words must match whole ("st" is in "state"). Longer ones may be the start of a word.
      const hits = wanted.filter((group) => group.some((w) => text.includes(w.length < 4 ? ` ${w} ` : ` ${w}`))).length;
      return { scheme, hits };
    })
    .filter((x) => x.hits > 0)
    .sort((a, b) => b.hits - a.hits)
    .filter((x, _, all) => x.hits === all[0].hits) // only the best matches
    .map((x) => x.scheme);
}
