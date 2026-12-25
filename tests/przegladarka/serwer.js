// Serwer na niby: zmyślone rozmowy, nic nie wychodzi w radio.
export const hass = ({ admin = true, empty = false, language = "pl" } = {}) => {
  const now = Date.now() / 1000, me = admin ? "robert" : "ala";
  let id = 0;
  const m = (ago, s, text, more = {}) => ({ i: `m${++id}`, t: now - ago * 60, s, m: text, ...more });
  const data = {
    "mc:c:Rodzina": [m(1500, "WEZEL", "Jadę po chleb, coś jeszcze?", { o: true, u: "robert", n: "Robert", x: { by: [["Wieża Północ", 7.5], ["Komin", 3]], end: true } }), m(47, "WEZEL", "Ala: Masło i mleko", { o: true, u: "ala", n: "Ala", g: "Ala:", x: { by: [], end: true } }), m(5, "WEZEL", "Kuchnia: Śniadanie za 10 minut!", { o: true, u: "tablet", n: "Tablet", g: "Kuchnia:", x: { by: [["Komin", 2]], end: true } })],
    "mc:c:#okolica": [...Array.from({ length: 60 }, (_, i) => m(3000 - i * 30, "Rowerzysta", `Wiadomość ${i + 1}`, { h: 2, d: 4.25, r: ["Komin", "Wieża Północ"] })), m(40, "WEZEL", "Dzień dobry!", { o: true, u: "robert", n: "Robert", x: { by: [], end: true } }), m(9, "Kominiarz", "@[WEZEL] Dzień dobry <b>nie html</b>, mapa: https://example.org/a?b=1.", { h: 1, d: -2.5, r: ["Komin"] })],
    "mc:c:#emergency": [m(20, "Kominiarz", "To tylko próba łączności", { h: 0, d: 9 })],
    "mc:c:#test": Array.from({ length: 12 }, (_, i) => m(60 - i, "Wędrowiec", "test", { h: 6 })),
    "mc:c:Public": [],
    "mc:d:abcdefabcdef": [m(90, "WEZEL", "Jaki masz zasięg?", { o: true, u: "robert", n: "Robert", to: "Kolega", x: { ack: false, end: true } }), m(12, "Kolega", "Spokojnie łapię miasto.", { h: 3, d: 5.5, k: "abcdefabcdef", r: ["Las", "Komin", "Wieża Północ"] })],
  };
  const settings = { accounts: { ala: { channels: ["Rodzina"] }, tablet: { channels: ["Rodzina"], signature: "Kuchnia:" } }, hidden_accounts: [], regions: { "#okolica": "okolica" }, default_region: "", small: ["#test"], alarm: "#emergency", alarm_hours: 24, months: 6, limit: 200, limit_small: 100, limit_direct: 1000, offline: 10 };
  const users = [{ id: "robert", name: "Robert", admin: true }, { id: "ala", name: "Ala" }, { id: "tablet", name: "Tablet" }];
  const prefs = { size: 16, details: true, collapse: true, filter: "all", modes: {}, order: [], colors: {}, icons: "📻 🏡", notify: { direct: true, mention: true, alarm: true, offline: true, convs: {} } };
  const read = Object.fromEntries(Object.keys(data).map((conv) => [conv, now - 30 * 60]));
  const allowed = (conv) => admin || (settings.accounts[me].channels || []).some((name) => conv === `mc:c:${name}`);
  const sign = admin ? "" : "Ala:";
  const unread = (conv) => data[conv].filter((x) => x.t > read[conv] && (!x.o || (x.u && x.u !== me))).length;
  const listeners = new Set(), calls = [];
  const state = () => JSON.parse(JSON.stringify({
    type: "state", phone: admin, user: { id: me, name: admin ? "Robert" : "Ala", admin }, signature: sign,
    node: { name: "WEZEL", online: true, entities: { battery_percentage: "sensor.b", noise_floor: "sensor.n", last_snr: "sensor.s", nb_recv: "sensor.r" } },
    alarm: { channel: settings.alarm, hours: settings.alarm_hours }, prefs, ...(admin ? { settings } : {}),
    convs: empty ? [] : Object.keys(data).filter(allowed).map((conv) => {
      const common = { id: conv, unread: unread(conv), since: read[conv], last: data[conv].at(-1) || null };
      if (conv.startsWith("mc:d:")) return { ...common, name: "Kolega", private: true, writable: true, limit: 160 };
      const name = conv.slice(5);
      return { ...common, name, public: name.startsWith("#") || name === "Public", region: settings.regions[name] || "", small: settings.small.includes(name), writable: true, limit: 153 };
    }),
  }));
  const send = (event) => { for (const listener of listeners) listener(JSON.parse(JSON.stringify(event))); };
  const add = (conv, msg) => { data[conv].push(msg); send({ type: "message", conv, msg }); };
  const commands = {
    messages: ({ conv, before }) => { const end = before ? data[conv].findIndex((x) => x.i === before) : data[conv].length, start = Math.max(0, end - 50); return { messages: data[conv].slice(start, end), more: start > 0 }; },
    search: ({ text, author }) => Object.entries(data).filter(([conv]) => allowed(conv)).flatMap(([conv, list]) => list.filter((x) => (author ? !x.o && x.s === text : x.m.toLowerCase().includes(text.toLowerCase()))).map((msg) => ({ conv, msg }))),
    read: ({ conv }) => { for (const key of conv ? [conv] : Object.keys(data)) read[key] = Date.now() / 1000; send(conv ? { type: "read", conv, since: read[conv] } : state()); },
    prefs: ({ prefs: change }) => { Object.assign(prefs, change); send({ type: "prefs", prefs }); },
    settings: ({ settings: change }) => { Object.assign(settings, change); send(state()); },
    accounts: () => users.map((user) => ({ admin: false, ...user, channels: settings.accounts[user.id]?.channels || [], signature: settings.accounts[user.id]?.signature ?? (user.admin ? "" : `${user.name}:`) })),
    radio: ({ hours }) => [["Wieża Północ", 7], ["Komin", 2.5], ["Las", -4]].map(([name, snr], n) => ({ name, packets: 90 - n, snr, points: Array.from({ length: 12 }, (_, i) => [now - (12 - i) * hours * 300, snr + Math.sin(i + n) * 3]) })),
    phones: () => ["mobile_app_telefon_ali"],
    people: () => [{ key: "abcdefabcdef", name: "Kolega", added: true }, { key: "111111111111", name: "Nowy znajomy", added: false }, { key: "222222222222", name: "Kominiarz", added: false }, { key: "333333333333", name: "Rowerzysta", added: true }, { key: "444444444444", name: "Rowerzysta", added: false }],
    delete: ({ ids }) => { for (const key of Object.keys(data)) data[key] = data[key].filter((x) => !ids.includes(x.i)); send({ type: "delete", ids }); },
    node: ({ action }) => { if (action === "add_channel") throw { code: "no_slot" }; },
    send: async ({ conv, text, again }) => {
      await new Promise((done) => setTimeout(done, 60));
      if (text === "błąd") throw { code: "not_connected" };
      const old = again && data[conv].find((x) => x.i === again);
      const msg = { i: `m${++id}`, t: Date.now() / 1000, s: "WEZEL", m: old ? old.m : sign ? `${sign} ${text}` : text, o: true, u: me, n: admin ? "Robert" : "Ala", ...(sign ? { g: sign } : {}), x: {} };
      add(conv, msg);
      if (old) commands.delete({ ids: [again] });
      setTimeout(() => { msg.x = conv.startsWith("mc:d:") ? { ack: true, end: true } : { by: [["Komin", 4.5], ["Las", null]], end: true }; send({ type: "update", conv, id: msg.i, x: msg.x }); }, 250);
    },
  };
  return {
    language, locale: { language }, calls, add, message: m, states: { "sensor.b": { entity_id: "sensor.b", state: "92 %" }, "sensor.n": { entity_id: "sensor.n", state: "-118 dBm" }, "sensor.s": { entity_id: "sensor.s", state: "5,5 dB" }, "sensor.r": { entity_id: "sensor.r", state: "412" } },
    connection: { addEventListener() {}, subscribeMessage: async (callback) => { listeners.add(callback); callback(state()); return () => listeners.delete(callback); } },
    callWS: async ({ type, ...rest }) => { const name = type.split("/")[1]; calls.push([name, rest]); return JSON.parse(JSON.stringify((await commands[name](rest)) ?? null)); },
  };
};
