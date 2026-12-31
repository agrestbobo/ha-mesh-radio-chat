// Czy w wiadomości jest nazwa węzła, przekaźnika albo własne słowo konta. Te same reguły ma wzmianka.py.
export const MIN_WORD = 3, MAX_WORDS = 10;
const GAP = "[ \\-_./]?";
// Litery cyrylicy, które wyglądają jak łacińskie
const LOOKS = { a: "аА", b: "В", c: "сС", e: "еЕ", h: "Н", i: "іІ", k: "кК", m: "М", o: "оО", p: "рР", s: "ѕЅ", t: "Т", x: "хХ", y: "уУ" };
const LETTER = /[\p{L}\p{N}_]/u;
const safe = (text) => text.replace(/[\\^$.*+?()[\]{}|/-]/g, "\\$&");

// Bez polskich znaków, znak w znak, żeby miejsca się nie przesunęły
export const plain = (text) => (/^[\x00-\x7f]*$/.test(text) ? text : [...text].map((char) => {
  if (char === "ł" || char === "Ł") return char === "ł" ? "l" : "L";
  const base = char.normalize("NFD").replace(/\p{M}/gu, "");
  return base.length === char.length ? base : char;
}).join(""));

// Czy wszystkie litery poza małym „l” są wielkie, więc „l” może być wielkim I
const raised = (text) => {
  const letters = [...text].filter((char) => /\p{L}/u.test(char) && char !== "l");
  return letters.length > 0 && letters.every((char) => char === char.toUpperCase() && char !== char.toLowerCase());
};
const many = (text) => text.split("l").length - 1;

const sign = (char, up) => {
  const low = char.toLowerCase();
  if ("i1".includes(low) || (char === "l" && up)) return `[iI1l${LOOKS.i}]`;
  if ("o0ø".includes(low)) return `[oO0øØ${LOOKS.o}]`;
  return `[${safe(low)}${safe(char.toUpperCase())}${LOOKS[low] || ""}]`;
};

const known = new Map();
const pattern = (given, similar) => {
  const key = `${similar ? 1 : 0}${given}`;
  if (known.has(key)) return known.get(key);
  const word = plain(given.trim());
  let made = null;
  // Podobne znaki tylko w nazwach z cyfrą, w zwykłych słowach dałyby pomyłki
  if (similar && /[0-9]/.test(word)) {
    const chars = [...word].filter((char) => !" -_./".includes(char)), up = raised(chars.join(""));
    if (chars.length >= MIN_WORD) made = [chars.map((char) => sign(char, up)).join(GAP), "g", up ? 0 : many(chars.join(""))];
  } else if ([...word].length >= MIN_WORD) made = [safe(word), "gi", word.length];
  if (known.size > 200) known.clear();
  known.set(key, made);
  return made;
};

// Wszystkie miejsca, w których jest słowo. whole = tylko jako osobne słowo
const spots = (text, word, similar, whole) => {
  const made = pattern(word, similar), found = [];
  if (!made) return found;
  for (const match of text.matchAll(new RegExp(made[0], made[1]))) {
    const start = match.index, end = start + match[0].length;
    if (whole && (LETTER.test(text[start - 1] || " ") || LETTER.test(text[end] || " "))) continue;
    if (many(match[0]) > made[2] && !raised(match[0])) continue;
    found.push([start, end]);
  }
  return found;
};

// Miejsca do podświetlenia, po kolei i bez nakładania
export const marks = (given, { names = [], words = [], similar = true } = {}) => {
  const text = plain(given);
  const all = [...names.flatMap((name) => spots(text, name, similar, true)), ...words.flatMap((word) => spots(text, word, similar, false))].sort((a, b) => a[0] - b[0] || b[1] - a[1]);
  return all.reduce((kept, one) => (kept.length && one[0] < kept.at(-1)[1] ? kept : [...kept, one]), []);
};
