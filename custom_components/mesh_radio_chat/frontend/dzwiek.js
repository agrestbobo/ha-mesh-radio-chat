// Dźwięk nowej wiadomości, gdy czat jest otwarty. Ustawienia zostają w tej przeglądarce.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const KEY = "mesh-radio-chat-dzwiek", PAUSE = 3000;
const START = { on: false, volume: 60, mention: true, groups: { mine: true, private: true }, convs: {}, people: [] };
let context = null, last = 0, kept = null;

export const settings = () => {
  if (kept) return kept;
  try { kept = { ...START, ...JSON.parse(localStorage.getItem(KEY)) }; } catch (err) { kept = { ...START }; }
  return kept;
};
export const save = (change) => {
  kept = { ...settings(), ...change };
  try { localStorage.setItem(KEY, JSON.stringify(kept)); } catch (err) { /* tryb prywatny: do zamknięcia strony */ }
};

export const chosen = (state, conv) => { const { convs, groups } = settings(); return convs[conv.id] ?? !!groups[W.groupOf(state, conv)]; };

// Jaki dźwięk: „alarm”, „plain” albo nic
export const wanted = (state, conv, msg) => {
  const { on, mention, people } = settings();
  if (!on || !W.isUnread(msg, state.user.id) || W.isHidden(state, conv.id, msg) || W.modeOf(state.prefs, conv) !== "normal") return "";
  if (!conv.private && conv.name === state.alarm.channel && !msg.o) return "alarm";
  if (chosen(state, conv)) return "plain";
  if (conv.private || msg.o) return "";
  const text = msg.m.toLowerCase();
  if (mention && state.nodes.some(({ name }) => name && text.includes(name.toLowerCase()))) return "plain";
  return people.some((name) => name.toLowerCase() === msg.s.trim().toLowerCase()) ? "plain" : "";
};

const TUNES = { plain: [[880, 0], [1175, 0.12]], alarm: [[988, 0], [740, 0.2], [988, 0.4], [740, 0.6]] };
export const play = async (kind) => {
  context ||= new (window.AudioContext || window.webkitAudioContext)();
  // Przed pierwszym kliknięciem na stronie przeglądarka nie pozwala grać
  if (context.state !== "running") await Promise.race([context.resume(), new Promise((done) => setTimeout(done, 300))]);
  if (context.state !== "running") return false;
  for (const [tone, at] of TUNES[kind]) {
    const start = context.currentTime + at, voice = context.createOscillator(), gain = context.createGain();
    voice.frequency.value = tone;
    gain.gain.setValueAtTime(0.0001, start);
    gain.gain.exponentialRampToValueAtTime(Math.max(0.0002, (settings().volume / 100) ** 2 * 0.6), start + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.18);
    voice.connect(gain).connect(context.destination);
    voice.start(start);
    voice.stop(start + 0.2);
  }
  return true;
};

export const heard = (state, conv, msg) => {
  const kind = wanted(state, conv, msg), now = Date.now();
  if (!kind || now - last < PAUSE) return;
  last = now;
  play(kind).catch(() => {});
};

// Pierwsze kliknięcie odblokowuje dźwięk, zanim przyjdzie wiadomość
addEventListener("pointerdown", () => { if (settings().on) { context ||= new (window.AudioContext || window.webkitAudioContext)(); context.resume().catch(() => {}); } }, { once: true, capture: true });
