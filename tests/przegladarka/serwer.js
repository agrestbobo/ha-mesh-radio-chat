import { settings as hams } from "./meshcom.js";
import "./meshtastic.js";
// Serwer na niby: zmyślone rozmowy, nic nie wychodzi w radio.
export const hass = ({ admin = true, empty = false, language = "pl" } = {}) => {
  const now = Date.now() / 1000, me = admin ? "robert" : "ala";
  let id = 0;
  const nets = location.search.includes("sieci"), ham = location.search.includes("meshcom"), two = location.search.includes("dwa"), three = location.search.includes("trzy");
  const m = (ago, s, text, more = {}) => ({ i: `m${++id}`, t: now - ago * 60, s, m: text, ...more });
  const data = {
    "mc:c:Rodzina": [m(1500, "WEZEL", "Jadę po chleb, coś jeszcze?", { o: true, u: "robert", n: "Robert", x: { by: [["Wieża Północ", 7.5], ["Komin", 3]], end: true } }), m(47, "WEZEL", "Ala: Masło i mleko", { o: true, u: "ala", n: "Ala", g: "Ala:", x: { by: [], end: true } }), m(5, "WEZEL", "Kuchnia: Śniadanie za 10 minut!", { o: true, u: "tablet", n: "Tablet", g: "Kuchnia:", x: { by: [["Komin", 2]], end: true } })],
    "mc:c:#okolica": [...Array.from({ length: 60 }, (_, i) => m(3000 - i * 30, "Rowerzysta", `Wiadomość ${i + 1}`, { h: 2, d: 4.25, r: ["Komin", "Wieża Północ"] })), m(40, "WEZEL", "Dzień dobry!", { o: true, u: "robert", n: "Robert", x: { by: [], end: true } }), m(9, "Kominiarz", "@[WEZEL] Dzień dobry <b>nie html</b>, mapa: https://example.org/a?b=1.", { h: 1, d: -2.5, r: ["Komin"] })],
    "mc:c:#emergency": [m(20, "Kominiarz", "To tylko próba łączności", { h: 0, d: 9 })],
    "mc:c:#test": Array.from({ length: 12 }, (_, i) => m(60 - i, "Wędrowiec", "test", { h: 6, ...(i === 11 ? { off: 1, st: now - 49 * 60 - 1080 } : {}) })),
    "mc:c:Public": [],
    "mc:d:abcdefabcdef": [m(90, "WEZEL", "Jaki masz zasięg?", { o: true, u: "robert", n: "Robert", to: "Kolega", x: { ack: false, end: true, n: 3, of: 3, all: true } }), m(12, "Kolega", "Spokojnie łapię miasto.", { h: 3, d: 5.5, km: ["least", 86.4], k: "abcdefabcdef", r: ["Las", "7c", "a41357", "Komin", "Wieża Północ"] })],
  };
  if (nets) Object.assign(data, {
    "mt:c:LongFast": [m(25, "Ola", "ktoś mnie słyszy?", { w: "dddddd" })],
    "mt:c:Spacer": [m(40, "Ola", "Kto idzie dziś nad jezioro?", { w: "dddddd", e: 7, i: "pyt", h: 2, d: 4.5, rs: -101, rx: [["👍", "Jan", "1"], ["👍", "Ewa", "2"], ["❤️", "Ewa", "2"]] }),
      m(38, "Dom", "Ja idę", { w: "dddddd", e: 8, i: "moja", o: true, n: "Robert", u: "robert", x: { heard: true, end: true }, re: { i: "pyt", s: "Ola", m: "Kto idzie dziś nad jezioro?" } }),
      m(36, "Jan", "To czekam przy moście", { w: "dddddd", e: 9, h: 1, net: 1, re: { i: "moja", s: "Dom", o: 1, m: "Ja idę" } }),
      m(34, "Ewa", "Dołączę później", { w: "dddddd", e: 10, h: 0, v: 1, d: 9, late: 1, re: {} }),
      m(30, "Dom", "Ktoś jeszcze?", { w: "dddddd", e: 11, o: true, n: "Robert", u: "robert", x: { heard: false, end: true, why: "DUTY_CYCLE_LIMIT" } })], "mt:c:Rodzina": [m(33, "Jan", "druga sieć", { w: "dddddd" })],
    "mt:d:!a1b2c3d4": [m(14, "Marek", "hej z Meshtastica", { w: "dddddd", k: "!a1b2c3d4" })],
  });
  if (ham) data["cm:c:260"] = [m(20, "SP3ABC-12", "Dzień dobry grupie", { w: "sq3i-1", h: 0, k: "sp3abc-12" })];
  const onlyCore = ["radio", "node_set", "backup", "node_radio", "sets", "contact_link", "nearby", "contacts", "contacts_remove", "trace", "trace_way", "relays", "relay", "traffic", "traffic_live", "traffic_relay", "traffic_replay", "network", "records"];
  const settings = { accounts: { ala: { channels: ["Rodzina"] }, tablet: { channels: ["Rodzina"], signature: "Kuchnia:" } }, hidden_accounts: [], regions: { "#okolica": "okolica" }, default_region: "", forward: [], queue: { order: ["direct", "channel", "bot", "trial", "forward"], rows: {}, nodes: {}, apart: [] }, small: ["#test"], alarm: "#emergency", relay_map: "", relay_km: 200, relay_every: "week", relay_keep: true, relay_days: 180, records: true, records_skip: [], records_notify: false, watch: {}, guard: {}, relay_news: {}, mains: [], relay_node: {}, traffic_notify: false, clock_relays: [], time_server: "", tries: 3, merge: true, alarm_hours: 24, months: 6, limit: 200, limit_small: 100, limit_direct: 1000, offline: 10 };
  if (location.search.includes("bezalertow")) Object.assign(settings.queue, { order: ["direct", "alarm_gov_pl:p1", "channel", "bot", "trial", "forward"], rows: { "alarm_gov_pl:p1": { open: true, limit: 0 } } });
  const users = [{ id: "robert", name: "Robert", admin: true }, { id: "ala", name: "Ala" }, { id: "tablet", name: "Tablet" }];
  const prefs = { size: 16, details: true, collapse: true, distance: true, signal: true, backdrop: true, map_tiles: false, filter: "all", badge: "all", modes: {}, order: [], test: ["mc:c:#test"], mine: [], groups: ["mine", "private", "public", "test"], sort: {}, closed: ["test"], via: {}, words: [], similar: true, colors: {}, icons: "📻 🏡", notify: { direct: true, mention: true, alarm: true, offline: true, convs: {} } };
  const read = Object.fromEntries(Object.keys(data).map((conv) => [conv, now - 30 * 60]));
  if (location.search.includes("zalegle")) read["mc:c:#okolica"] = now - 2400 * 60 - 1;
  if (location.search.includes("zegar")) data["mc:c:#okolica"].at(-1).z = -10800;
  if (location.search.includes("kuchnia")) settings.accounts.ala.channels.push("#emergency");
  const allowed = (conv) => admin || (settings.accounts[me].channels || []).some((name) => conv === name || conv === `mc:c:${name}`);
  const sign = admin ? "" : "Ala:";
  const hid = (x) => !x.o && prefs.hide?.includes(x.s);
  const unread = (conv) => data[conv].filter((x) => !hid(x)).filter((x) => x.t > read[conv] && (!x.o || (x.u && x.u !== me))).length;
  const about = (conv) => conv.slice(2, 5) === ":c:" && data[conv].some((x) => x.t > read[conv] && !x.o && !hid(x) && [/(?<!\w)wezel(?!\w)/i, ...(prefs.words || []).map((word) => new RegExp(word, "i"))].some((name) => name.test(x.m)));
  const listeners = new Set(), calls = [];
  const state = () => JSON.parse(JSON.stringify({
    type: "state", phone: admin, mentions: ["WEZEL", "Przekaźnik 1"], user: { id: me, name: admin ? "Robert" : "Ala", admin }, signature: sign,
    nodes: [{ tag: "aaaaaa", net: "mc", name: "WEZEL", online: true, sf: 8, mains: settings.mains.includes("aaaaaa"), entities: { battery_percentage: "sensor.b", noise_floor: "sensor.n", last_snr: "sensor.s", nb_recv: "sensor.r" } }, ...(nets ? [{ tag: "dddddd", net: "mt", name: "Dom", online: true, entities: {}, far: (settings.mt_far?.dddddd || []).map((key) => ({ key, name: mesh.nodes.find((row) => row.key === key)?.name || key })) }] : []), ...(ham ? [{ tag: "sq3i-1", net: "cm", name: "SQ3I-1", online: true, entities: {}, far: [{ key: "sq3i-99", name: "SQ3I-99" }] }] : []), ...(two ? [{ tag: "bbbbbb", name: "DZIALKA", online: false, entities: { battery_percentage: "sensor.b" } }, ...(three ? [{ tag: "cccccc", name: "AUTO", online: true, entities: {} }] : [])] : [])],
    alarm: { channel: settings.alarm, hours: settings.alarm_hours }, prefs, ...(admin ? { settings, silent: location.search.includes("milczy") && relay.fails > 0, backup: { nodes: copy.due && copy.remind ? ["aaaaaa"] : [], node: copy.due && copy.remind, relays: relay.copy.due && relay.copy.remind }, firmware: { node: update.fresh, relays: relay.firmware.fresh } } : {}),
    convs: empty ? [] : Object.keys(data).filter(allowed).map((conv) => {
      const other = !conv.startsWith("mc:"), common = { nodes: other ? ["dddddd"] : two && conv === "mc:c:Rodzina" ? ["aaaaaa", "bbbbbb"] : ["aaaaaa"], via: prefs.via[conv] || (other ? "dddddd" : "aaaaaa"), id: conv, unread: unread(conv), since: read[conv], mention: about(conv), last: data[conv].findLast((x) => !hid(x)) || null };
      if (conv.slice(2, 5) === ":d:") return { ...common, name: other ? "Marek" : "Kolega", private: true, writable: true, limit: 160 };
      const name = conv.slice(5);
      if (other) return { ...common, name, ref: conv, public: true, small: settings.small.includes(conv), writable: true, limit: 200 };
      return { ...common, name, ref: name, public: name.startsWith("#") || name === "Public", region: (settings.node_regions?.aaaaaa || { channels: settings.regions }).channels[name] || "", small: settings.small.includes(name), writable: true, limit: 153 };
    }).concat((prefs.pins || []).filter((conv) => !data[conv]?.length).map((conv) => ({ nodes: ["aaaaaa"], via: "aaaaaa", id: conv, unread: 0, since: now, mention: false, last: null, name: "Rowerzysta", private: true, writable: true, limit: 160 }))),
  }));
  const send = (event) => { for (const listener of listeners) listener(JSON.parse(JSON.stringify(event))); };
  const add = (conv, msg) => { data[conv].push(msg); send({ type: "message", conv, msg }); };
  const node = { name: "WEZEL", key: "cccccccccccc", tx: 16, tx_max: 22, lat: 50.06, lon: 19.94, share: false, radio: [869.618, 62.5, 8, 8], model: "Heltec V4", version: "v1.19.0", max_contacts: 350, drift: 2, auto: "all", region: "", hash: 2, acks: 0, telemetry_base: 0, telemetry_loc: 0, telemetry_env: 1, trial: null };
  const line = { kinds: { "poland_alerts:p1": { source: "Ostrzeżenia dla Polski", name: "Alarm P1" }, ...(location.search.includes("bezalertow") && { "alarm_gov_pl:p1": { source: "Alerty", name: "P1" } }) }, gone: location.search.includes("bezalertow") ? ["alarm_gov_pl:p1"] : [], 
    nodes: [{ node: "aaaaaa", rows: [{ id: "q0", kind: "channel", conv: "mc:c:Rodzina", who: "Ala", at: now - 2, state: "sending" }, { id: "q1", kind: "direct", conv: "mc:d:abcdefabcdef", who: "Robert", at: now - 4, state: "waiting" }, { id: "q2", kind: "bot", conv: "mc:c:#okolica", who: "Test łączności", at: now - 1, state: "waiting" }] }, ...(nets ? [{ node: "dddddd", rows: [] }] : [])],
    held: nets ? [{ id: "q3", kind: "poland_alerts:p1", conv: "mt:c:Dom", at: now - 65, state: "node" }] : [],
    recent: [["direct", "mc:d:abcdefabcdef", "Robert", "delivered"], ["channel", "mc:c:Rodzina", "Ala", "repeated", 3], ["bot", "mc:c:#okolica", "Test łączności", "unconfirmed"], ["poland_alerts:p1", "mc:c:#okolica", "Ostrzeżenia dla Polski", "failed", 0, "not_open"], ["trial", "mc:c:#test", "Robert", "expired"], ["channel", "mc:c:Rodzina", "Robert", "sent"], ["direct", "mc:d:abcdefabcdef", "Robert", "unconfirmed"], ["bot", "mc:c:#okolica", "Test łączności", "cancelled"], ["channel", "mc:c:Rodzina", "Ala", "unknown"]].map(([kind, conv, who, state, count, reason = ""], i) => ({ t: now - 60 * i - 30, kind, conv, node: "aaaaaa", who, wait: i % 3, msg: `m${i}`, state, count, ...(count && { by: ["Komin", "Las", "Wieża"].slice(0, count) }), reason })) };
  const slot = (index, more) => ({ index, used: false, main: false, name: "", shown: "", key: "", closed: false, up: false, down: false, precision: 0, ...more });
  const peer = (key, name, short, more) => ({ key, name, short, model: "HELTEC V3", role: "CLIENT", heard: now - 600, hops: 2, snr: null, internet: false, battery: 80, favourite: false, ignored: false, mute: false, secure: true, place: null, km: null, ...more });
  // Węzeł MeshCom i jeden zdalny, dodany w jego integracji
  const com = { data: hams, away: { "radio.txpower": 20, "radio.mesh": true, "place.gps": false }, asked: false,
    info: { net: "cm", name: "SQ3I-1", short: "", key: "sq3i-1", model: "HELTEC V3", version: "4.42a", link: "udp", web: true, sending: true, battery: 90, voltage: 4.1, busy: 12, air: 1, heard: now - 20, uptime: 90000, server: "connected", frequency: 433.175, expiry: "expiring", days_left: 12, place: [52.3, 18] },
    nodes: [{ key: "sp3abc-12", name: "SP3ABC-12", short: "", model: "T-Beam", version: "4.42", heard: now - 300, hops: 0, way: [], snr: 7, gate: true, battery: 80, place: [52.2, 18.1], km: 12.4, favourite: false }, { key: "sq3i-99", name: "SQ3I-99", short: "", model: "", version: "", heard: now - 4000, hops: 2, way: ["SP3ABC-12", "SP3XYZ-1"], snr: null, gate: false, battery: null, place: null, km: null, favourite: true }],
    sets: [{ id: "c1", auto: true, by: "Agnieszka", name: "", at: now - 900, changes: [{ name: "radio.txpower", before: 14, after: 22 }, { name: "groups.setgrc", before: [260], after: [260, 26012] }, { name: "link.setpwd", before: null, after: null }], values: { "radio.txpower": 14 } }] };
  const mesh = {
    data: JSON.parse(JSON.stringify(window.MESHTASTIC)),
    info: { net: "mt", name: "Dom", short: "DOM", key: "a1b2c3d4", model: "HELTEC V4", role: "CLIENT", licensed: false, unmessagable: false, version: "2.7.20", can: { canShutdown: true, hasWifi: true }, link: "tcp", battery: 101, voltage: 4.18, busy: 11.4, air: 0.72, uptime: 200000, nodes: 4, channels: 3, place: [50.06, 19.94], read: now, firmware: null },
    read: {}, away: {}, sets: [{ id: "auto", auto: true, by: "Robert", changes: [{ name: "lora.hop_limit", before: 5, after: 3 }, { name: "device.role", before: "CLIENT_MUTE", after: "CLIENT" }, { name: "owner", before: "Dom (DOM)", after: "Dom Północ (DOMN)" }, { name: "channel:2", before: null, after: null }], name: "", at: now - 3600, values: { "lora.hop_limit": 5, "device.role": "CLIENT_MUTE" } }],
    nodes: [peer("0000beef", "Ola", "OLA", { favourite: true, hops: 0, snr: 6.5, heard: now - 60, place: [50.1, 19.9], km: 4.2 }), peer("0000cafe", "Jan nad jeziorem", "JAN"), peer("12345678", "Wieża", "WIEZ", { role: "ROUTER", hops: 1, heard: now - 7200, battery: 101 }), peer("87654321", "Z internetu", "NET", { internet: true, hops: 3, heard: null, secure: false })],
    slots: [slot(0, { used: true, main: true, shown: "LongFast", key: "default", precision: 13 }), slot(1, { used: true, name: "Rodzina", shown: "Rodzina", key: "own", closed: true }), slot(2, { used: true, name: "Spacer", shown: "Spacer", key: "default", up: true }), ...[3, 4, 5, 6, 7].map((index) => slot(index))],
  };
  const contacts = [...Array.from({ length: 24 }, (_, i) => ({ key: String(i).padStart(12, "0"), name: `Przekaźnik ${i + 1}`, type: 2, heard: now - i * 3 * 86400, hops: i % 4, own: i === 0, added: true, place: null, km: null })), { key: "abcdefabcdef", name: "Kolega", type: 1, heard: now - 90 * 86400, hops: null, own: false, added: true, place: null, km: null }, { key: "eeeeeeeeeeee", name: "Pokój", type: 3, heard: null, hops: null, own: false, added: true, place: null, km: null },
    ...[["aa1100000000", "Wieża Północ", 2, 720, 0, [50.12, 19.9], 7.3], ["bb2200000000", "Komin", 2, 3600, 1, [50.03, 19.75], 14], ["cc3300000000", "Dolina 2", 2, 7200, 2, [50.0, 19.6], 25.3], ["111111111111", "Wędrowiec", 1, 240, 3, null, null], ["222222222222", "Kominiarz", 1, 1500, 1, null, null], ["777777777777", "Stacja pogodowa", 4, 10800, 2, null, null]]
      .map(([key, name, type, ago, hops, place, km]) => ({ key, name, type, heard: now - ago, hops, own: false, added: false, place, km }))];
  const relay = { key: "000000000000", name: "Przekaźnik 1", hops: 0, copy: { at: null, due: true, remind: true } };
  const silent = location.search.includes("milczy");
  const home = { state: "ok", at: now - 3600, off: 0.3, server: "tempus1.gum.gov.pl", tried: now - 3600 };
  const late = { on: false, off: -180, at: now - 7200, did: null, why: "", bad: true, ahead: false, home };
  Object.defineProperty(relay, "guard", { enumerable: true, get: () => ({ hours: settings.guard[relay.key] ?? null, last: now - 1200, heard: deaf ? now - 1500 : silent ? now - 7200 : null, from: silent ? now - 3000 : null, quiet: !!silent, fails: silent ? 3 : 0, news: { quiet: true, clock: true, boot: true, battery: 3.5, repeat: false, ...settings.relay_news[relay.key] } }) });
  const update = { entity: "update.x", own: "1.19.0", new: "1.20.0", fresh: location.search.includes("firmware"), url: "https://example.org/nowe" };
  relay.firmware = { ...update };
  relay.way = location.search.includes("daleko") ? ["Komin", "Las"] : [];
  // Droga ostatniego ogłoszenia i ostatnio nieudane pytanie
  if (location.search.includes("ogloszenie")) relay.came = { at: now - 600, way: ["Komin", "Wieża Północ"], same: false };
  const deaf = location.search.includes("gluchy");
  if (silent) Object.assign(relay, { mute: now - 3000, fails: 3 });
  if (deaf) Object.assign(relay, { mute: now - 900, fails: 2, came: { at: now - 1500, way: ["Komin"], same: false } });
  relay.clock = location.search.includes("spieszy") ? { ...late, off: 172900, ahead: true } : location.search.includes("bezczasu") ? { ...late, home: { state: "unsure", at: null, off: null, server: null, tried: now } } : late;
  const copy = { at: now - 30 * 86400, due: true, remind: true, channels: ["#krakow"], changed: ["tx"], people: ["Kolega", "Wędrowiec"] };
  const fresh = (v) => ({ t: now, v });
  let left = null;
  const sets = { "000000000000": [{ id: "m1", name: "Maszt", at: now - 3600, auto: false, radio: "869.618,62.5,8,8", diff: [{ name: "loop.detect", now: "off", then: "moderate" }, { name: "region:okolica", now: "off", then: "on" }, { name: "repeat", now: "on", then: "off" }, { name: "tx", now: "20", then: "22" }] }, { id: "l1", name: "Przed zmianą", at: now - 600, auto: true, by: "Robert", changes: [{ name: "tx", before: "22", after: "20" }, { name: "repeat", before: "off", after: "on" }, { name: "password", before: null, after: null }], radio: "869.618,62.5,8,8", diff: [{ name: "tx", now: "20", then: "22" }] }] };
  const relayActions = {
    use_way: () => { relay.way = [...relay.came.way].reverse(); relay.came.same = true; },
    radio_try: ({ value }) => { relay.trial = { until: Date.now() / 1000 + 600, new: value.split(",").map(Number) }; },
    radio_keep: ({ value }) => { relay.settings.v.radio = value; },
    status: () => { relay.status = fresh({ bat: 4120, uptime: 200000, noise_floor: -112, last_snr: 7.25, nb_recv: 5120, nb_sent: 3080, airtime: 2600 }); },
    neighbours: () => { relay.neighbours = fresh([{ key: "bb220000", name: "Komin", snr: 8.5, ago: 300 }, { key: "99000000", name: "Las", snr: -6.25, ago: 90000 }]); },
    search: () => { const at = Date.now() / 1000; relay.search = { at, until: at + 2, again: at + 120, state: "waiting" }; setTimeout(() => { relay.neighbours = fresh([{ key: "bb220000", name: "Komin", snr: 8.5, ago: 20 }, { key: "aa110000", name: "Wieża Północ", new: true, snr: 3.25, ago: 18 }]); relay.search.state = "done"; send({ type: "relay", node: "aaaaaa", relays: [relay] }); }, 1500); },
    forget_neighbour: ({ name }) => { relay.neighbours.v = relay.neighbours.v.filter((x) => x.key !== name); },
    access: () => { relay.access = fresh([{ key: "cccccccccccc", name: "WEZEL", level: 3, own: true }, { key: "abcdefabcdef", name: "Kolega", level: 3, own: false }, { key: "121212121212", name: "", level: 1, own: false }]); },
    revoke: ({ name }) => { relay.access.v = relay.access.v.filter((x) => x.key !== name); },
    sensors: () => { relay.sensors = fresh([{ channel: 1, type: "voltage", value: 4.12 }, { channel: 1, type: "temperature", value: 7.5 }, { channel: 2, type: "humidity", value: 81 }]); },
    battery: ({ value }) => { if (value > 6) throw { code: "far_volts" }; relay.settings.v["adc.multiplier"] = value ? "1.731" : "1.752"; },
    clear_stats: () => { relay.status = fresh({ ...relay.status?.v, nb_recv: 0, nb_sent: 0, airtime: 0 }); },
    ota: () => { relay.ota = fresh("OK - mac: AA:BB:CC:00:11:22"); },
    // Pierwszy odczyt przekazywania gubi jedną odpowiedź, a „Dokończ” ją uzupełnia
    read: ({ name, value }) => { relay.parts = fresh({ ...relay.parts?.v, [name]: { t: now, missing: location.search.includes("gubi") && name === "forward" && !value ? ["loop.detect"] : [] } }); relay.version = fresh("v1.19.0 (Build: 1 Dec 2026)"); relay.settings = fresh({ name: "Przekaźnik 1", tx: "20", repeat: "on", "advert.interval": "0", "flood.advert.interval": "47", "flood.max": "64", "flood.max.unscoped": "5", "path.hash.mode": "1", "loop.detect": "off", lat: "50.06", lon: "19.94", "advert.loc": "prefs", ...(name === "device" ? { board: "RAK 4631", "bootloader.ver": "0.9.2", "pwrmgt.source": "battery", "pwrmgt.bootreason": location.search.includes("nieznane") ? "Reset: Not available; Shutdown: Not available" : "Reset: Cold Boot; Shutdown: Low Voltage", "pwrmgt.bootmv": "4074 mV", "adc.multiplier": "1.752", gps: "off" } : {}), ...(name === "advanced" || relay.settings?.v.dutycycle ? { dutycycle: relay.settings?.v.dutycycle || "50", radio: "869.618,62.5,8,8", "radio.rxgain": "on", cad: "off", "int.thresh": "0", "agc.reset.interval": "0", "flood.max.advert": "8", txdelay: "0.5", "direct.txdelay": "0.3", rxdelay: "0", "multi.acks": "0", "owner.info": "", powersaving: "off", "region.home": "okolica", "region.default": "<null>" } : {}) }); relay.regions = fresh([{ name: "*", level: 0, home: false, on: true }, { name: "pl", level: 1, home: false, on: true }, { name: "okolica", level: 2, home: true, on: false }]); },
    set: ({ name, value }) => { if (name === "tx" && value > 21) throw { code: "refused", message: "Error, max 21" }; relay.settings.v[name] = String(value); },
    region: ({ name, value, parent }) => { relay.regions.v = value === "remove" ? relay.regions.v.filter((x) => x.name !== name) : value === "add" ? [...relay.regions.v, { name, level: parent ? 2 : 1, on: true }] : relay.regions.v.map((x) => (x.name === name ? { ...x, on: value === "on" } : x)); },
    login: () => { throw { code: "no_login" }; },
    forget_way: () => { relay.way = null; relay.hops = null; },
    skip_firmware: () => { relay.firmware.fresh = false; send(state()); },
    clock_ask: () => { relay.clock.at = Date.now() / 1000; },
    clock: () => { Object.assign(relay.clock, { off: 0, bad: false, ahead: false, at: Date.now() / 1000 }); },
    clock_repair: () => relayActions.clock(),
  };
  let copies = [{ version: "0.5.0", at: now - 86400 }, { version: "", at: now - 3 * 86400 }];
  const gone = new Set();
  const rest = !location.search.includes("zostalo") ? { talks: [], things: [] } : {
    talks: [{ conv: "mc:d:aaaaaa111111", name: "WEZEL", why: "own", count: 14, last: now - 90000 }, { conv: "mc:c:#stary", name: "#stary", why: "channel", count: 52, last: now - 9e5 }, { conv: "mt:c:Dom", name: "Dom", why: "net", count: 8, last: now - 2e6 }],
    things: [{ kind: "node", id: "bbbbbb", name: "DRUGI", at: now - 90000 }, { kind: "relay", id: "dd4400000000", name: "Stary przekaźnik", at: null }],
  };
  const book = { heard: 412, map: 0, at: null, error: "", busy: false };
  const bot = { on: false, mode: location.search.includes("tryb") ? "full" : "", skip: ["bot", "bocik"], keep: 200, rules: [] }, log = [{ t: now - 900, r: "r1", c: "mc:c:#test", s: "Wędrowiec", h: 6, m: "🤖 @[Wędrowiec] ACK 12:01, 6 hopów" }, { t: now - 800, r: "r1", c: "mc:c:#test", s: "Wędrowiec", h: 6, x: "person" }, ...Array.from({ length: 30 }, (_, i) => ({ t: now - 90000 - i * 600, r: "r1", c: "mc:c:#test", s: `Wieża ${i}`, h: 14, x: "hops" }))].map((x) => ({ ...x, o: x.x ? "skipped" : "done" }));
  const route = { sender: { name: "Kolega", place: null }, relays: [{ name: "Las", place: [50.35, 19.1] }, { name: "7c", place: null }, { name: "Komin", place: [50.2, 19.6] }, { name: "Wieża Północ", place: [50.12, 19.9] }], me: { name: "WEZEL", place: [50.06, 19.94] }, where: { kind: "near", name: "Las", place: [50.35, 19.1], km: 68.1 }, km: ["least", 86.4], snr: -6, node: "aaaaaa" };
  let trials = [{ id: "t1", label: "przy ścianie", conv: "mc:c:#test", name: "#test", t: now - 7200, count: 5, sent: 5, heard: 2, state: "done", relays: [{ name: "Komin", count: 2, snr: -9 }] }];
  const commands = {
    relay_who: ({ code }) => ({ code, ...(code === "Las" ? { count: 1, found: [{ name: "Las", key: "bb3300000000", heard: true, km: 23.4 }] } : code === "7c" ? { count: 11, found: Array.from({ length: 8 }, (_, i) => ({ name: `Szczyt ${i + 1}`, key: `7c${i}`, heard: false })) } : { count: 0, found: [] }) }),
    route: () => ({ ...route, ...(window.whereIs !== undefined ? { where: window.whereIs } : {}) }),
    usage: () => ({ version: "0.11.0", files: 562345, data: 1123456, uptime: 18000, work: 12.3, boot: 3.21, messages: 742, chats: 18, packets: 9400, heard: 398, map: 4754, at: now - 9000, map_size: 61234567, busy: false }),
    backup: ({ action, value, key }) => {
      const item = key ? relay.copy : copy;
      if (action === "remind") item.remind = value;
      if (action === "done") Object.assign(item, { at: now, due: false, ...(key ? {} : { channels: [], changed: [], people: [] }) });
      if (action !== "show") send(state());
      return key ? [relay] : copy;
    },
    network: ({ node: tag = "aaaaaa" }) => (location.search.includes("pusta") ? { node: tag, me: { name: "WEZEL", place: null }, relays: [], links: [], missing: 4 } : {
      node: tag, me: { name: "WEZEL", place: [50.06, 19.94] }, missing: 3, links: [["cc3300000000", "bb2200000000"], ["bb2200000000", ""], ["aa1100000000", ""]],
      relays: [["aa1100000000", "Wieża Północ", 50.12, 19.9, 7.3, 6.5, 120], ["bb2200000000", "Komin", 50.03, 19.75, 14, -4, 360], ["dd4400000000", "Dach przy rynku", 50.09, 20.09, 11.2, -7.5, 900], ["ee5500000000", "Las Południe", 49.98, 20.03, 10.9, -11, 3600], ["cc3300000000", "Bardzo Długa Nazwa Przekaźnika", 50.0, 19.55, 28.6, null, 540], ["ab7700000000", "Za ścianą", 50.0601, 19.9402, 0.1, 9, 60], ["ff6600000000", "Szczyt", 49.85, 19.95, 23.4, null, 3 * 86400]].map(([key, name, lat, lon, km, snr, ago]) => ({ key, name, place: [lat, lon], km, snr, seen: now - ago, direct: snr === null ? 0 : now - ago })),
    }),
    traffic: ({ node: tag = "aaaaaa" }) => {
      const this_ = Math.floor(now / 3600) * 3600, empty = { node: tag, since: 0, busy: null, limit: 25, hours: [], ranks: {}, check: {}, trails: null };
      if (location.search.includes("pusta")) return empty;
      const hours = Array.from({ length: 96 }, (_, i) => { const level = Math.round(120 * (1 + Math.sin(i / 4)) + (i === 80 ? 60 : 5)) / 10; return [this_ - (95 - i) * 3600, level, 300, 90, { chat: 10, advert: 9, poll: 8, private: 5, other: 3 }]; });
      const people = [{ name: "Wieża Północ" }, { name: "Komin" }, { maybe: ["Kolega"], count: 1, code: "a4" }, { maybe: ["Kolega", "Wędrowiec"], count: 2, code: "b7" }, { maybe: ["Ala", "Ola"], count: 5, code: "c1" }, { code: "9f3a00112233" }];
      const list = (top) => people.map((who, i) => ({ who, v: Math.round(top / (i + 1)) }));
      const span = { air: list(2900), advert: list(96), poll: list(310), talk: [{ who: { name: "Ola", signed: true }, v: 74 }], work: list(900), channel: [{ channel: "#:#okolica", v: 210 }, { channel: "?:4c", v: 12 }],
        way: [{ from: { name: "Las Południe", area: true }, to: { name: "Komin", area: false }, v: 88 }], again: [{ t: now - 3600, v: 14, kind: "chat", type: 5, channel: "#:#okolica", who: { name: "Ola", signed: true } }, { t: now - 7200, v: 9, kind: "private", type: 2, who: people[3], near: "Komin" }], both: { bbbbbb: 420 }, all: 1000, from: now - 95 * 3600, heard: 12600 };
      return { node: tag, since: now - 95 * 3600, busy: 9.4, limit: 25, hours, ranks: { week: span, month: { ...span, air: list(9000) }, day: { ...span, air: list(600), talk: [] } }, trails: now - 5000,
        check: { counts: { clock: 9, often: 1, same: 1, new: 1, quiet: 0 }, clock: [{ name: "Las Południe", code: "ee55", off: -82000000, relay: true, reset: 6 * 86400 }, { name: "Komin", code: "bb22", off: 172900, relay: true }, { name: "Szopa", code: "eeee", off: -900, relay: true }, { name: "Telefon Oli", code: "1234", off: 7200, relay: false }, ...[1, 2, 3, 4, 5].map((n) => ({ name: `Szczyt ${n}`, code: `7c0${n}`, off: -600, relay: false }))], often: [{ name: "Las", code: "7c01", every: 7300 }], new: [{ name: "Wieża Nowa", t: now - 90000 }], quiet: [], same: [{ code: "a4b1", names: ["Komin", "Dolina"] }] } };
    },
    traffic_live: ({ after }) => [[5, "advert", 4, { who: { name: "Komin" } }, 7], [4, "private", 2, { who: { maybe: ["Kolega"], count: 1, code: "a4" }, to: { maybe: [], count: 0, code: "ee" } }, -2], [3, "chat", 5, { channel: "#:#okolica", who: { name: "Ola", signed: true }, again: true }, 3.5], [2, "chat", 5, { channel: "?:4c", near: "Las Południe" }, -9], [1, "other", 3, {}, 1]].filter(([n]) => n > after).map(([n, kind, type, more, snr]) => ({ id: n, t: now - 60 + n, kind, type, hops: n - 1, snr, ...more })),
    traffic_relay: ({ key }) => (key === "bb2200000000" ? { name: "Komin", count: 0, all: 8200, air: 0, kinds: {}, before: [], after: [], people: [], same: ["Dolina"], clock: null, every: null }
      : { name: "Przekaźnik 1", count: 1240, all: 8200, air: 610, kinds: { chat: 300, advert: 200, poll: 110 }, before: [{ who: {}, v: 700 }, { who: { name: "Las" }, v: 540 }], after: [{ who: { name: "Komin" }, v: 900 }, { who: {}, v: 340 }], people: [{ who: { name: "Ola", signed: true }, v: 80 }], same: [], clock: { off: -180, t: now - 7200 }, every: 43200 }),
    traffic_replay: ({ start }) => (start < now - 7200 ? { start, me: { name: "WEZEL", place: [50.06, 19.94] }, relays: [], packets: [] } : { start, me: { name: "WEZEL", place: [50.06, 19.94] }, relays: [{ key: "aa1100000000", name: "Wieża Północ", place: [50.12, 19.9] }, { key: "bb2200000000", name: "Komin", place: [50.03, 19.75] }], packets: [[5, ["bb2200000000", "aa1100000000"]], [40, ["aa1100000000"]], [1800, ["bb2200000000"]]] }),
    watch: () => Object.entries(settings.watch).map(([key, hours]) => ({ key, hours, name: key === "bb2200000000" ? "Komin" : "Wieża Północ", heard: now - 100000, quiet: key === "bb2200000000", ...(key === "bb2200000000" ? { usual: 9.4, longest: 31.2, fit: 40 } : {}) })),
    trials: ({ action, conv, label, count, trial }) => {
      if (action === "start") {
        trials = [{ id: "t2", label, conv, name: conv.slice(5), t: now, count, sent: 1, heard: 0, state: "running", relays: [] }, ...trials];
        setTimeout(() => { Object.assign(trials[0], { sent: count, heard: count, state: "done", relays: [{ name: "Wieża Północ", count, snr: 6 }, { name: "Komin", count: 3, snr: -3.5 }] }); send({ type: "trials", trials }); }, 400);
      }
      if (action === "remove") trials = trials.filter((row) => row.id !== trial);
      return trials;
    },
    records: ({ clear }) => (clear ? {} : Object.fromEntries(["month", "best"].map((id) => [id, [[143.2, "Wędrowiec"], [98.6, "Kominiarz"], [71.5, "Kolega"], [44, "Ola"], [12.3, "Telefon Oli"]].map(([km, s], i) => ({ km, s, t: now - 90000 * (i + 1), name: "#okolica", route }))]))),
    relay_book: ({ download }) => { if (download) setTimeout(() => { book.at = Date.now() / 1000; send({ type: "relay_book", status: book }); }, 100); return { ...book, busy: !!download }; },
    relay_list: ({ text, start, order }) => { const all = [{ name: "Wieża Północ", key: "aa1100000000", heard: now - 600, map: true }, { name: "Komin", key: "bb2200000000", heard: now - 3 * 86400, map: false }, ...Array.from({ length: 60 }, (_, i) => ({ name: `Szczyt ${i + 1}`, key: `7c${String(i).padStart(10, "0")}`, heard: null, map: true }))].filter((x) => !gone.has(x.key) && x.name.toLowerCase().includes(text.toLowerCase())); if (order === "name") all.sort((a, b) => a.name.localeCompare(b.name)); if (order === "near") all.unshift({ ...all.splice(1, 1)[0], km: 3.2 }); return { rows: all.slice(start, start + 50), count: all.length }; },
    relay_forget: ({ what }) => { if (what === "all" || what === "heard") book.heard = 0; else gone.add(what); return book; },
    bot: () => ({ settings: bot }),
    bot_log: ({ rule, result, count }) => { const all = log.filter((x) => (!rule || x.r === rule) && (!result || x.o === result)).sort((a, b) => b.t - a.t); return { rows: all.slice(0, count), count: all.length }; },
    copies: () => copies,
    restore: ({ at }) => { copies = [{ version: "0.6.0", at: now }, ...copies.filter((x) => x.at !== at)]; return copies; },
    bot_clear: () => { log.length = 0; return { settings: bot }; },
    bot_set: ({ settings: change }) => { if (change.rules?.some((x) => !x.words.length)) throw { code: "bot_no_words" }; if (change.rules?.some((x) => x.action && /^(lock|script)/.test(x.action.entity) && !x.ack)) throw { code: "bot_control_ack" }; Object.assign(bot, change); bot.rules = bot.rules.map((x, i) => ({ ...x, id: x.id || `r${i + 1}`, code: x.code && "•" })); send({ type: "bot" }); return { settings: bot }; },
    bot_try: async ({ rule }) => { await new Promise((done) => setTimeout(done, 30)); if (!rule.action.entity) throw { code: "bot_action" }; return "włączone"; },
    bot_preview: ({ rule }) => { const text = rule.answer.replace(/\{(\w+)[^}]*\}/g, (_, x) => ({ nadawca: "Wędrowiec", godzina: "12:01", hopy: "3 hopy", trasa: "przez Komin … Wieża Północ", snr: "SNR 5,5 dB", odleglosc: "ok. 86 km trasą", wynik: rule.check ? "potwierdzone: otwarte" : "włączone" })[x] || "21,5 °C"); return { text, size: new TextEncoder().encode(text).length, limit: rule.limits.length, touches: !rule.action ? {} : /^(lock|cover)/.test(rule.action.entity) ? { level: "risk", found: [], clear: true } : rule.action.entity.startsWith("script.") ? { level: "risk", found: ["Drzwi wejściowe"], clear: true } : rule.action.entity.startsWith("automation.") ? { level: "", found: [], clear: true, does: ["disarm", "unlock"], hidden: true } : rule.action.entity.startsWith("switch.") ? { level: "notice", found: [], clear: true } : { level: "", found: [], clear: true }, problem: rule.answer.includes("lock.") ? "secret" : !rule.chats.length && !rule.direct ? "no_chats" : null }; },
    forward: () => (settings.forward[0]?.on ? { [settings.forward[0].id]: { done: 3, lost: 1, why: "limit", hour: 2, at: now } } : {}),
    queue: ({ cancel, add }) => {
      if (cancel === "q2") throw { code: "too_late" };
      if (cancel) { for (const node of line.nodes) node.rows = node.rows.filter((row) => row.id !== cancel); line.held = line.held.filter((row) => row.id !== cancel); }
      if (add) { settings.queue.rows[add] = { open: false, limit: 20, new: true }; settings.queue.order = [add, ...settings.queue.order]; send(state()); }
      return structuredClone(line);
    },
    node_info: ({ node: tag }) => (tag === "sq3i-1" ? { ...com.info } : tag === "dddddd" ? { ...mesh.info } : { ...node, firmware: update }),
    mt_nodes: ({ node: tag }) => (tag === "sq3i-1" ? com : mesh).nodes,
    mt_node: ({ key, action }) => {
      const row = mesh.nodes.find((item) => item.key === key);
      if (action === "remove") mesh.nodes = mesh.nodes.filter((item) => item !== row);
      else if (["favourite", "plain"].includes(action)) row.favourite = action === "favourite";
      else row.ignored = action === "ignore";
      return mesh.nodes;
    },
    mt_channels: ({ index, change, far, read }) => {
      if (far) return read ? [slot(0, { used: true, main: true, shown: "LongFast", key: "default" }), slot(1)] : [];
      if (index === undefined) return mesh.slots;
      const old = mesh.slots[index];
      mesh.slots[index] = change ? { ...old, used: true, ...change, shown: change.name || "LongFast", key: change.key || old.key, closed: change.key ? change.key === "own" : old.closed, secret: undefined } : slot(index);
      return mesh.slots;
    },
    mt_settings: ({ changes, far, read = [], node: tag }) => {
      if (tag === "sq3i-1" && far) {
        if (read.length) com.asked = true;
        Object.assign(com.away, changes);
        const ids = Object.keys(com.away);
        return { fields: Object.fromEntries(Object.entries(com.data.fields).map(([name, rows]) => [name, rows.filter((row) => ids.includes(row.id))]).filter(([, rows]) => rows.length)), values: com.asked ? { ...com.away } : {}, read: com.asked ? { radio: now, place: now } : {} };
      }
      if (tag === "sq3i-1") {
        const { "radio.txpower": power, ...rest } = changes || {};
        Object.assign(com.data.values, rest);
        if (power > 22) throw { code: "cm_refused", message: "radio.txpower" };
        if (power) com.data.values["radio.txpower"] = power;
        return com.data;
      }
      if (far) {
        for (const name of read) mesh.read[name] = now;
        for (const [id, value] of Object.entries(changes || {})) mesh.away[id] = value;
        return { fields: mesh.data.fields, read: { ...mesh.read }, values: Object.fromEntries(Object.entries({ ...mesh.data.values, ...mesh.away }).filter(([id]) => id.split(".")[0] in mesh.read)) };
      }
      if (changes?.["device.tzdef"] === "zła") throw { code: "bad_value", message: "device.tzdef" };
      for (const [id, value] of Object.entries(changes || {})) mesh.data.values[id] = typeof mesh.data.values[id] === "boolean" && typeof value !== "boolean" ? !!value : value;
      return mesh.data;
    },
    mt_owner: ({ owner }) => Object.assign(mesh.info, owner),
    mt_position: () => null,
    mt_text: ({ name, text }) => (text === undefined ? { canned: "Tak|Nie|Zaraz będę", ringtone: "Nokia:d=4,o=5,b=100:8e6" }[name] : text),
    mt_action: () => null,
    mt_trace: ({ key }) => {
      const to = mesh.nodes.find((row) => row.key === key);
      if (to.internet) throw { code: "mt_no_trace" };
      return { there: [{ key: "a", name: "Dom", snr: null }, { key: "b", name: "Wieża", snr: 5 }, { key, name: to.name, snr: -7.5 }], back: [{ key, name: to.name, snr: null }, { key: "a", name: "Dom", snr: null }], at: now };
    },
    mt_sets: ({ action, name, set_id, node: tag, far }) => {
      if (tag === "sq3i-1") return far ? [] : com.sets;
      if (action === "add") mesh.sets.unshift({ id: `z${++id}`, name, at: now, values: { ...mesh.data.values } });
      if (action === "remove") mesh.sets = mesh.sets.filter((row) => row.id !== set_id);
      return mesh.sets;
    },
    node_set: ({ name, value }) => { if (name === "position") Object.assign(node, value); else if (name === "clock") node.drift = 0; else node[name] = value; return node; },
    contacts: () => (window.newcomer ? [...contacts, { key: "999999999999", name: "SQ0XYZ", type: 1, heard: Date.now() / 1000, first: Date.now() / 1000 - 5, hops: 2, own: false, added: false, place: null, km: null }] : contacts),
    contact_link: ({ key }) => `meshcore://${key || "cccc"}00ff`,
    nearby: ({ start }) => { const at = Date.now() / 1000; if (start) window.around = { at, until: at + 1, again: at + 60, rows: [] }; else if (window.around) window.around.rows = [{ key: "bb2200000000", name: "Komin", type: 2, snr: 8.5, back: -2.25 }, { key: "aa1100000000", name: "Wieża Północ", type: 2, snr: 1, back: 4 }]; return window.around || null; },
    contacts_remove: ({ keys }) => { for (const key of keys) { const at = contacts.findIndex((x) => x.key === key); if (at >= 0) contacts.splice(at, 1); } return keys.length; },
    relay_through: ({ key, node: tag }) => { settings.relay_node[key] = tag; },
    relays: ({ node: tag }) => (three ? (tag === "cccccc" ? [] : [{ ...relay, chosen: (settings.relay_node[relay.key] || "bbbbbb") === tag, ways: [{ node: "aaaaaa", added: true, hops: 0 }, { node: "bbbbbb", added: true, hops: 3 }, { node: "cccccc", added: false, hops: null }] }]) : location.search.includes("bezprzekaznika") ? [] : tag === "bbbbbb" ? [{ key: "dddddddddddd", name: "Maszt", hops: 2, status: fresh({ bat: 3980 }) }, { key: "eeeeeeeeeeee", name: "Szopa", hops: null, clock: late }] : [relay]),
    relay: async ({ action, ...rest }) => { await new Promise((done) => setTimeout(done, 60)); relayActions[action]?.(rest); return [action !== "set" ? relay : { ...relay, result: rest.name === "flood.max" ? { state: "other", got: "60", want: String(rest.value) } : { state: "same" } }]; },
    node_radio: ({ action, value }) => { if (action === "back") node.trial = null; else if (action === "keep") node.radio = value.split(",").map(Number); else node.trial = { until: Date.now() / 1000 + 600, old: node.radio, new: value.split(",").map(Number) }; return { ...node, firmware: update }; },
    sets: ({ key = "", action = "list", set_id: ident, name, items }) => {
      const mine = (sets[key] ||= []);
      if (action === "add") { if (mine.some((x) => x.name === name)) throw { code: "set_name" }; mine.push({ id: `z${mine.length + 1}`, name, at: Date.now() / 1000, auto: false, diff: [], radio: [869.618, 62.5, 8, 8] }); }
      const row = mine.find((x) => x.id === ident);
      if (action === "rename") Object.assign(row, { name, auto: false });
      if (action === "remove") mine.splice(mine.indexOf(row), 1);
      if (action === "restore") { row.diff = row.diff.filter((x) => !items.includes(x.name)); if (location.search.includes("przerwa")) { left = { set: row.name, items: [["tx", "22"]], total: items.length, bad: [] }; throw { code: "no_reply" }; } }
      if (action === "finish" || action === "drop") left = null;
      return { rows: mine, left, stale: key ? ["advanced"] : [] };
    },
    messages: ({ conv, before, until, since }) => { if (!data[conv]) return { messages: [{ i: "stara", t: now - 2e6, s: "Kolega", m: "Ostatnia wiadomość na tym kanale" }], more: false }; const end = before ? data[conv].findIndex((x) => x.i === before) : data[conv].length, from = since === undefined ? Infinity : data[conv].findIndex((x) => x.t > since), start = Math.max(0, until ? data[conv].findIndex((x) => x.i === until) - 5 : Math.min(end - 50, from < 0 ? Infinity : from - 5)); return { messages: data[conv].slice(start, end), more: start > 0 }; },
    search: ({ text, author, since = 0, until = Infinity }) => Object.entries(data).filter(([conv]) => allowed(conv)).flatMap(([conv, list]) => list.filter((x) => x.t >= since && x.t < until && !hid(x)).filter((x) => (author ? !x.o && x.s === text : x.m.toLowerCase().includes(text.toLowerCase()))).map((msg) => ({ conv, msg }))),
    find: ({ conv, text }) => { const flat = (x) => x.normalize("NFD").replace(/\p{M}/gu, "").replace(/ł/g, "l").toLowerCase(); return data[conv].filter((x) => !hid(x) && flat(x.m).includes(flat(text))).map((x) => x.i); },
    read: ({ conv, until }) => { for (const key of conv ? [conv] : Object.keys(data)) read[key] = Math.max(read[key], until || Date.now() / 1000); send(conv ? { type: "read", conv, since: read[conv], unread: unread(conv), mention: about(conv) } : state()); },
    prefs: ({ prefs: change }) => { Object.assign(prefs, change); if (change.via || change.hide || change.words || change.pins) send(state()); send({ type: "prefs", prefs }); },
    settings: ({ settings: change }) => { if (change.queue) { const q = { ...settings.queue, ...change.queue }; change = { ...change, queue: { ...q, order: q.order.filter((kind) => !/:|automation/.test(kind) || q.rows[kind]) } }; } Object.assign(settings, { ...change, ...(change.node_regions && { node_regions: { ...settings.node_regions, ...change.node_regions } }) }); send(state()); },
    accounts: () => users.map((user) => ({ admin: false, ...user, nets_off: settings.accounts[user.id]?.nets_off || [], node: settings.accounts[user.id]?.node || "", phone: settings.accounts[user.id]?.phone || "", channels: settings.accounts[user.id]?.channels || [], signature: settings.accounts[user.id]?.signature ?? (user.admin ? "" : `${user.name}:`) })),
    radio: ({ hours }) => [["Wieża Północ", 7], ["Komin", 2.5], ["Las", -4]].map(([name, snr], n) => ({ name, packets: 90 - n, snr, last: n === 2 ? now - 9000 : now - 60, points: Array.from({ length: hours > 24 ? hours : 96 }, (_, i) => [now - hours * 3600 + (i + 0.5) * (hours > 24 ? 3600 : 900), Math.round((snr + Math.sin(i / 7 + n) * 2 + Math.sin(i * 2.3 + n)) * 10) / 10, hours > 24 ? 3600 : 900]).filter(([at]) => n !== 2 || at < now - 9000 && (at < now - 40000 || at > now - 30000)) })),
    measures: ({ key }) => ({ uptime: "sensor.up", groups: [{ id: "power", rows: [{ id: "voltage", entity: "sensor.volt", kind: "gauge" }, { id: "level", entity: "sensor.pct", kind: "gauge" }] }, { id: "radio", rows: [{ id: "noise", entity: "sensor.n", kind: "gauge" }, { id: "snr", entity: "sensor.snr", kind: "gauge" }] },
      { id: "traffic", rows: [{ id: "received", entity: "sensor.recv", kind: "count" }, { id: "sent", entity: "sensor.sent", kind: "count" }, { id: "errors", entity: "sensor.err", with: "sensor.recv", kind: "share" }, { id: "tx_time", entity: "sensor.air", kind: "air" }] }, ...(key ? [{ id: "env", rows: [{ id: "temperature", entity: "sensor.temp", kind: "gauge" }, { id: "humidity", entity: "sensor.hum", kind: "gauge" }] }] : []), { id: "work", rows: [{ id: "uptime", entity: "sensor.up", kind: "gauge" }] }] }),
    // Liczniki rosną równo, a węzeł uruchomił się ponownie 6 godzin temu
    history_during_period: ({ entity_ids: ids, start_time: from }) => {
      const start = new Date(from) / 1000, end = Date.now() / 1000, boot = end - 6 * 3600, PER = { "sensor.recv": 480 / 3600, "sensor.sent": 12 / 3600, "sensor.err": 30 / 3600, "sensor.air": 0.6 / 3600, "sensor.up": 1 / 86400 }, BASE = { "sensor.volt": 4.1, "sensor.pct": 92, "sensor.snr": 5.5, "sensor.temp": 21, "sensor.hum": 48, "sensor.n": -90 };
      return Object.fromEntries(ids.map((id) => [id, Array.from({ length: Math.floor((end - start) / 300) }, (_, i) => { const at = start + i * 300; return { lu: at, s: String(PER[id] ? Math.round((at - (at > boot ? boot : start - 9e5)) * PER[id] * 1e4) / 1e4 : BASE[id] + Math.sin(i / 20) * (id === "sensor.volt" ? 0.05 : 1) + (id === "sensor.n" && at > end - 7200 ? 12 : 0)) }; })]));
    },
    statistics_during_period: ({ statistic_ids: ids, start_time: from, period }) => { const size = period === "day" ? 86400 : 3600, start = new Date(from) / 1000; return Object.fromEntries(ids.map((id) => [id, Array.from({ length: Math.floor((Date.now() / 1000 - start) / size) }, (_, i) => ({ start: (start + i * size) * 1000, mean: -90 + Math.sin(i / 9) * 3, change: (100 * size) / 3600 }))])); },
    phones: () => [{ id: "mobile_app_telefon_ali", name: "Galaxy A56 (Ala)" }],
    people: () => [{ key: "abcdefabcdef", name: "Kolega", added: true, knows: true }, { key: "111111111111", name: "Nowy znajomy", added: false, heard: now - 7200 }, { key: "222222222222", name: "Kominiarz", added: false, heard: now - 600 }, { key: "333333333333", name: "Rowerzysta", added: true }, { key: "444444444444", name: "Rowerzysta", added: false }],
    delete: ({ ids }) => { for (const key of Object.keys(data)) data[key] = data[key].filter((x) => !ids.includes(x.i)); send({ type: "delete", ids }); },
    node: ({ action, name, key, history }) => {
      if (action === "skip_firmware") { update.fresh = false; send(state()); }
      if (action === "add_channel" && name === "#nowy") throw { code: "no_slot" };
      if (action === "add_contact") for (const item of contacts) if (item.key === key) item.added = true;
      if (action === "remove_channel") { if (history) delete data[`mc:c:${name}`]; send(state()); }
    },
    forget: ({ conv }) => { delete data[conv]; rest.talks = rest.talks.filter((row) => row.conv !== conv); send(state()); },
    leftovers: () => structuredClone(rest),
    leftover_drop: ({ kind, ident }) => { rest.things = rest.things.filter((row) => row.kind !== kind || row.id !== ident); return rest; },
    trace_way: ({ key }) => (window.wayTo || { source: "heard", t: now - 720, codes: ["aa11", "bb22"], stops: ["aa1100000000", "bb2200000000"].map((id) => ({ key: id, name: contacts.find((x) => x.key === id).name })) }),
    trace: async ({ key, path }) => {
      await new Promise((done) => setTimeout(done, 60));
      if (path && !path.length) throw { code: "trace_lost" };
      const find = (id) => { const item = contacts.find((x) => x.key === id); return { name: item.name, place: item.place }; };
      const way = (path || ["aa1100000000", "bb2200000000"]).map(find);
      return { stops: [...way, find(key), ...[...way].reverse()], snr: [9.5, -4, -9.5, -8, 2.5, 10].slice(0, 2 * way.length + 2), ms: 2430, t: now, me: { name: "WEZEL", place: [50.06, 19.94] } };
    },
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
    language, locale: { language }, calls, add, message: m, states: { ...Object.fromEntries(["light.salon", "switch.furtka", "script.wychodze", "automation.noc", "lock.dom", "siren.dach", "binary_sensor.brama"].map((id) => [id, { entity_id: id, state: "off", attributes: {} }])), "sensor.b": { entity_id: "sensor.b", state: "92 %" }, "sensor.n": { entity_id: "sensor.n", state: "-118" }, ...Object.fromEntries(Object.entries({ volt: 4.12, pct: 92, snr: 5.5, temp: 21.4, hum: 48, recv: 2880, sent: 72, err: 180, air: 3.6, up: 0.25 }).map(([id, state]) => [`sensor.${id}`, { entity_id: `sensor.${id}`, state: String(state), attributes: id === "up" ? { unit_of_measurement: "d" } : {} }])), "sensor.s": { entity_id: "sensor.s", state: "5,5 dB" }, "sensor.r": { entity_id: "sensor.r", state: "412" } },
    connection: { addEventListener() {}, subscribeMessage: async (callback) => { listeners.add(callback); callback(state()); return () => listeners.delete(callback); } },
    config: { latitude: 50.1, longitude: 20 },
    user: { id: "robert" },
    panels: { dom: { component_name: "lovelace", url_path: "dom", title: "Dom" }, auto: { component_name: "lovelace", url_path: "auto", title: "Przegląd" }, mapa: { component_name: "map", url_path: "mapa", title: "Mapa" } },
    callWS: async function ({ type, ...rest }) { if ("id" in rest) throw { code: "invalid_format", message: "id należy do Home Assistanta" }; if (type === "lovelace/config") return rest.url_path === "dom" ? { views: [{ path: "kamery", title: "Kamery" }, { title: "Pogoda" }, { path: "okno", title: "Podwidok", subview: true }, { path: "obcy", title: "Cudzy", visible: [{ user: "ala" }] }] } : { strategy: {} }; if (type === "map_tiles/access_token") { if (this.oldMaps) throw new Error("unknown_command"); return { token: "t" }; } const name = type.split("/")[1]; calls.push([name, rest]); if (["dddddd", "sq3i-1"].includes(rest.node) && onlyCore.includes(name)) throw { code: "not_here" }; return JSON.parse(JSON.stringify((await commands[name](rest)) ?? null)); },
  };
};
