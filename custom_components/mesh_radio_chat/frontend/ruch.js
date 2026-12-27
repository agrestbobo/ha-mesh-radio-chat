// „Ruch w sieci” w zakładce „Przekaźniki”: tłok, rankingi, podgląd na żywo i to, co warto sprawdzić. Tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const HOUR = 3600, DAY = 86400;
const KINDS = ["chat", "advert", "poll", "private", "other"];
const RANKS = ["air", "advert", "poll", "talk", "channel", "again", "way", "work"];

const CSS = `${W.CSS}${W.PAGE}
.level{display:flex;justify-content:space-between;align-items:baseline;gap:8px 16px;flex-wrap:wrap}.level b{font-size:22px;font-weight:500}
.hours{display:flex;align-items:flex-end;gap:3px;height:96px}.hours i{flex:1;min-width:0;min-height:2px;border-radius:2px 2px 0 0;background:var(--c)}
.axis{display:flex;justify-content:space-between}
.rank{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:4px 8px;align-items:baseline;padding:7px 0}.rank .n{text-align:right;font-variant-numeric:tabular-nums}.rank .w{overflow-wrap:anywhere}.rank .w>span{display:block}
.rank i{grid-column:2/4;height:4px;border-radius:2px;background:var(--primary-color)}
.live{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:2px 10px;padding:7px 0;font-size:14px;overflow-wrap:anywhere}.live>span:last-child{text-align:right;white-space:nowrap}
.feed{max-height:440px;overflow-y:auto}.ask{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}
.fact{padding:7px 0;overflow-wrap:anywhere}.fact .muted{display:block}`;

const number = (value, digits = 0) => value.toLocaleString(W.locale(), { maximumFractionDigits: digits });
const span = (sec) => {
  const abs = Math.abs(sec);
  if (abs < 90 * 60) return `${Math.max(1, Math.round(abs / 60))} min`;
  if (abs < 2 * DAY) return `${Math.round(abs / HOUR)} ${t("hoursShort")}`;
  return `${number(Math.round(abs / DAY))} ${t("u_d")}`;
};
const time = (sec) => (sec < 60 ? `${Math.round(sec)} s` : sec < 100 * 60 ? `${number(sec / 60, sec < 600 ? 1 : 0)} min` : `${number(sec / HOUR, 1)} ${t("hoursShort")}`);

// Tylko to, co naprawdę wiadomo: pewny, prawdopodobny albo nieznany
export const who = (row) => {
  if (!row) return "";
  if (row.name) return row.name;
  if (row.maybe) return !row.count ? `${t("tfUnknown")} (${row.code})` : row.count === 1 ? `${t("tfMaybe")} ${row.maybe[0]}` : row.count === 2 ? row.maybe.join(` ${t("tfOr")} `) : `${row.count} ${t("tfPossible")} (${row.code})`;
  return row.code ? `${t("tfUnknown")} (${row.code})` : "";
};
const channel = (value) => (value.startsWith("#:") ? value.slice(2) : `${t("tfNoKey")} (${value.slice(2)})`);
const TYPES = { 0: "tfAsk", 1: "tfAnswer", 2: "tfPrivate", 3: "tfAck", 4: "tfAdvert", 7: "tfLogin", 8: "tfPath", 9: "tfTrace", 11: "tfControl" };
export const line = (row) => {
  const name = who(row.who), near = !name && row.near ? `${t("tfNear")} ${row.near}` : "";
  const to = who(row.to), head = row.channel ? `${t("tfChannel")} ${channel(row.channel)}` : t(TYPES[row.type] || "tfElse");
  return `${head}${name || near ? `: ${name || near}` : ""}${to && name ? ` → ${to}` : ""}`;
};

class Traffic extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }); this._rank = "air"; this._span = "week"; this._kind = "all"; this._rows = []; }

  setup(client) { this._client = client; if (this.isConnected) this._start(); }
  connectedCallback() { if (this._client) this._start(); }
  disconnectedCallback() { clearInterval(this._slow); clearInterval(this._fast); this._slow = null; }

  _start() {
    if (this._slow) return;
    const { nodes } = this._client.state, card = () => el("section", { class: "card" });
    this._node ??= nodes[0]?.tag;
    [this._crowd, this._kinds, this._ranks, this._feed, this._check, this._pair, this._again] = Array.from({ length: 7 }, card);
    this._error = el("p", { class: "error", role: "alert" });
    this._pair.hidden = true;
    const pick = nodes.length > 1 && el("section", { class: "card" }, el("label", { class: "stack" }, t("nmNode"), el("select", { class: "field", onchange: (ev) => { this._node = ev.target.value; this._rows = []; this._load(); this._live(); } }, nodes.map((node) => el("option", { value: node.tag, selected: node.tag === this._node }, node.name)))));
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, el("div", { class: "col" }, pick, this._error, this._crowd, this._kinds, this._ranks), el("div", { class: "col" }, this._feed, this._check, this._pair, this._again)));
    this._crowd.append(el("p", { class: "muted" }, t("loading")));
    for (const part of [this._kinds, this._ranks, this._check, this._again]) part.hidden = true;
    this._drawFeed();
    this._load();
    this._live();
    this._slow = setInterval(() => this._shown() && this._load(), 60000);
    this._fast = setInterval(() => this._shown() && !this._paused && this._live(), 4000);
  }

  _shown() { return document.visibilityState === "visible" && this.isConnected; }

  async _load() {
    const node = this._node;
    try {
      const data = await this._client.call("traffic", node ? { node } : {});
      if (node !== this._node) return;
      this._data = data;
      this._error.textContent = "";
    } catch (err) { this._error.textContent = W.problem(err); return; }
    for (const part of [this._kinds, this._ranks, this._check, this._again]) part.hidden = !this._data.since;
    this._drawCrowd();
    if (!this._data.since) return;
    this._drawKinds();
    // Odświeżenie nie może zamknąć rozwiniętej listy
    if (this.shadowRoot.activeElement?.tagName !== "SELECT") this._drawRanks();
    this._drawCheck();
    this._drawPair();
    this._drawAgain();
  }

  async _live() {
    const node = this._node, after = this._rows[0]?.id || 0;
    try {
      const rows = await this._client.call("traffic_live", { ...(node ? { node } : {}), after });
      if (node !== this._node) return;
      this._rows = [...rows, ...this._rows].slice(0, 200);
      if (rows.length) this._drawRows();
    } catch (err) { if (!this._rows.length) this._error.textContent = W.problem(err); }
  }

  // ---- czy jest tłok ----

  _level(value) { return value >= this._data.limit ? 2 : value >= 12 ? 1 : 0; }

  _drawCrowd() {
    const { busy, hours, since } = this._data, now = Date.now() / 1000, parts = [el("h2", {}, t("tfCrowd"))];
    if (!since) { this._crowd.replaceChildren(...parts, el("p", {}, t("tfNothing"))); return; }
    const COLORS = ["var(--success-color,#43a047)", "var(--warning-color,#fb8c00)", "var(--error-color,#e53935)"];
    const found = new Map(hours.map((row) => [row[0], row[1]])), last = Math.floor(now / HOUR) * HOUR;
    const day = Array.from({ length: 24 }, (_, i) => last - (23 - i) * HOUR).map((at) => [at, found.get(at)]);
    const top = Math.max(10, ...day.map((row) => row[1] || 0)), best = day.reduce((one, two) => ((two[1] || 0) > (one[1] || 0) ? two : one));
    // Zwykła doba: średnia dla każdej godziny zegara, gdy jest z czego
    const clock = new Map();
    for (const [at, value] of hours) if (at < last) { const hour = new Date(at * 1000).getHours(); clock.set(hour, [...(clock.get(hour) || []), value]); }
    const usual = [...clock].filter(([, list]) => list.length >= 3).map(([hour, list]) => [hour, list.reduce((a, b) => a + b, 0) / list.length]).sort((a, b) => a[1] - b[1]);
    const text = (hour) => `${hour}:00–${(hour + 1) % 24}:00`;
    const { settings } = this._client.state;
    this._crowd.replaceChildren(...parts,
      el("div", { class: "level" }, el("b", { style: busy === null ? "" : `color:${COLORS[this._level(busy)]}` }, busy === null ? t("tfListening") : t(`tfLevel${this._level(busy)}`)), el("span", { class: "muted" }, busy === null ? "" : `${t("tfNow")} ${W.decimal(busy)}% ${t("tfOfTime")}`)),
      el("div", { class: "hours", role: "img", "aria-label": `${t("tfDay")}. ${t("tfPeak")} ${W.clock(best[0])}: ${W.decimal(best[1] || 0)}%` }, day.map(([at, value]) => el("i", { title: `${W.clock(at)}: ${value === undefined ? t("tfNoData") : `${W.decimal(value)}%`}`, style: `height:${Math.round(((value || 0) / top) * 100)}%;--c:${value === undefined ? "var(--divider-color)" : COLORS[this._level(value)]}` }))),
      el("div", { class: "axis muted" }, el("span", {}, W.clock(day[0][0])), el("span", {}, `${t("tfPeak")} ${W.clock(best[0])}, ${W.decimal(best[1] || 0)}%`), el("span", {}, t("tfNowShort"))),
      el("p", { class: "muted" }, usual.length >= 12 ? `${t("tfUsual")} ${text(usual[0][0])}. ${t("tfUsualBusy")} ${text(usual.at(-1)[0])}.` : t("tfLearning")),
      el("label", { class: "row" }, el("span", {}, t("tfNotify"), el("span", { class: "muted" }, el("br"), t("tfNotifyHelp"))), el("input", { class: "sw", type: "checkbox", checked: settings.traffic_notify, onchange: (ev) => this._client.call("settings", { settings: { traffic_notify: ev.target.checked } }).catch((err) => { this._error.textContent = W.problem(err); }) })),
      el("p", { class: "muted" }, t("tfHonest")));
  }

  _bars(rows) {
    const top = Math.max(...rows.map((row) => row.value), 0.001);
    return el("div", { class: "lines" }, rows.map(({ name, sub, value, text }, index) => el("div", { class: "rank" }, el("span", { class: "muted" }, String(index + 1)), el("span", { class: "w" }, name, sub && el("span", { class: "muted" }, sub)), el("span", { class: "n" }, text), el("i", { style: `width:${Math.max(1, Math.round((value / top) * 100))}%` }))));
  }

  _drawKinds() {
    const from = Date.now() / 1000 - DAY, rows = this._data.hours.filter((row) => row[0] > from), sums = Object.fromEntries(KINDS.map((kind) => [kind, 0]));
    for (const row of rows) for (const [kind, value] of Object.entries(row[4])) sums[kind] = (sums[kind] || 0) + value;
    const total = KINDS.reduce((sum, kind) => sum + sums[kind], 0) || 1, all = rows.reduce((sum, row) => sum + row[2], 0), again = rows.reduce((sum, row) => sum + row[3], 0);
    this._kinds.replaceChildren(el("h2", {}, t("tfKinds")), el("p", { class: "muted" }, `${t("tfKindsHelp")} ${t("tfPackets")}: ${number(all)}, ${t("tfRepeats")}: ${all ? Math.round((100 * again) / all) : 0}%.`),
      this._bars(KINDS.map((kind) => ({ name: t(`tfk_${kind}`), value: sums[kind], text: `${Math.round((100 * sums[kind]) / total)}%` })).sort((a, b) => b.value - a.value)));
  }

  // ---- rankingi ----

  _drawRanks() {
    const list = this._data.ranks[this._span][this._rank], period = Math.min(this._span === "day" ? DAY : 7 * DAY, Math.max(HOUR, Date.now() / 1000 - this._data.since));
    const area = (row) => `${row.area ? `${t("tfNear")} ` : ""}${row.name}`;
    const rows = list.map((row) => {
      const value = row.v;
      if (this._rank === "channel") return { name: channel(row.channel), value, text: number(value) };
      if (this._rank === "way") return { name: `${area(row.from)} → ${area(row.to)}`, value, text: number(value) };
      if (this._rank === "again") return { name: line(row), sub: `${W.when(row.t)} ${W.clock(row.t)}`, value, text: `${number(value)}×` };
      const every = this._rank === "advert" && value > 1 && `${t("tfEvery")} ${span(period / value)}`;
      return { name: who(row.who), sub: every, value, text: this._rank === "air" ? time(value) : `${number(value)}${this._rank === "talk" ? "" : "×"}` };
    });
    const select = (value, options, change, label) => el("select", { class: "field", "aria-label": label, onchange: (ev) => { change(ev.target.value); this._drawRanks(); } }, options.map(([id, name]) => el("option", { value: id, selected: id === value }, name)));
    this._ranks.replaceChildren(el("h2", {}, t("tfRanks")),
      el("div", { class: "ask" }, select(this._rank, RANKS.map((id) => [id, t(`tfr_${id}`)]), (id) => { this._rank = id; }, t("tfRanks")), select(this._span, [["week", t("tfWeek")], ["day", t("tfOneDay")]], (id) => { this._span = id; }, t("tfPeriod"))),
      el("p", { class: "muted" }, t(`tfh_${this._rank}`)),
      rows.length ? this._bars(rows) : el("p", {}, t("tfNothingYet")));
  }

  // ---- na żywo ----

  _drawFeed() {
    this._list = el("div", { class: "lines feed", tabindex: 0, role: "group", "aria-label": t("tfLive") });
    const chips = el("div", { class: "pills" }, ["all", ...KINDS].map((kind) => el("button", { class: "chip", type: "button", "aria-pressed": String(kind === this._kind), onclick: (ev) => { this._kind = kind; for (const chip of chips.children) chip.setAttribute("aria-pressed", String(chip === ev.currentTarget)); this._drawRows(); } }, t(kind === "all" ? "all" : `tfk_${kind}`))));
    const pause = el("button", { class: "b", type: "button", "aria-pressed": "false", onclick: () => { this._paused = !this._paused; pause.textContent = t(this._paused ? "tfGo" : "tfPause"); pause.setAttribute("aria-pressed", String(!!this._paused)); if (!this._paused) this._live(); } }, t("tfPause"));
    this._feed.replaceChildren(el("div", { class: "row" }, el("h2", {}, t("tfLive")), pause), el("p", { class: "muted" }, t("tfLiveHelp")), chips, this._list);
    this._drawRows();
  }

  _drawRows() {
    const rows = this._rows.filter((row) => this._kind === "all" || row.kind === this._kind);
    this._list.replaceChildren(...(rows.length ? rows.map((row) => el("div", { class: "live" }, el("span", { class: "muted" }, new Date(row.t * 1000).toLocaleTimeString(W.locale())), el("span", {}, line(row), el("span", { class: "muted" }, ` ${row.hops ? W.hopCount(row.hops) : t("direct")}${row.again ? `, ${t("tfAgain")}` : ""}`)), typeof row.snr === "number" ? W.snr(row.snr, this._client.state, this._node) : el("span", {}, "–"))) : [el("p", { class: "muted" }, t("tfWait"))]));
  }

  // ---- warto sprawdzić ----

  _drawCheck() {
    const { clock, clocks, new: fresh, quiet, same } = this._data.check;
    const list = (title, help, rows) => W.part(title, el("p", { class: "muted" }, help), rows.length ? el("div", { class: "lines" }, rows.map(([name, text]) => el("div", { class: "fact" }, name, el("span", { class: "muted" }, text)))) : el("p", {}, t("tfFine")));
    this._check.replaceChildren(el("h2", {}, t("tfCheck")),
      list(`${t("tfClock")}${clocks ? `: ${clocks}` : ""}`, t("tfClockHelp"), clock.map((row) => [row.name, `${t(row.off > 0 ? "tfFast" : "tfSlow")} ${span(row.off)}`])),
      list(t("tfSame"), t("tfSameHelp"), same.map((row) => [row.names.join(", "), `${t("tfCode")} ${row.code.toUpperCase()}`])),
      list(t("tfNew"), t("tfNewHelp"), fresh.map((row) => [row.name, `${t("tfSince")} ${W.when(row.t)}`])),
      list(t("tfQuiet"), t("tfQuietHelp"), quiet.map((row) => [row.name, `${t("rbHeardAt")} ${W.when(row.t)}`])));
  }

  // ---- dwa węzły ----

  _drawPair() {
    const { nodes } = this._client.state, { both, all } = this._data.ranks.week, others = nodes.filter((node) => node.tag !== this._data.node);
    this._pair.hidden = !others.length;
    if (!others.length) return;
    const me = W.nodeName(this._client.state, this._data.node);
    this._pair.replaceChildren(el("h2", {}, t("tfPair")), el("p", { class: "muted" }, t("tfPairHelp")),
      all ? el("div", { class: "lines" }, others.map((node) => { const shared = both[node.tag] || 0; return el("div", { class: "fact" }, `${me} ${t("tfAnd")} ${node.name}: ${Math.round((100 * shared) / all)}% ${t("tfShared")}`, el("span", { class: "muted" }, `${t("tfHeardHere")} ${me}: ${number(all)}, ${t("tfHeardBoth")}: ${number(shared)}`)); })) : el("p", {}, t("tfNothingYet")));
  }

  _drawAgain() {
    const { trails } = this._data;
    this._again.replaceChildren(el("h2", {}, t("tfReplay")), el("p", { class: "muted" }, t("tfReplayHelp")),
      trails ? el("div", {}, el("button", { class: "b", type: "button", onclick: async () => { const { openReplay } = await import(`./odtworz.js${V}`); openReplay(this.shadowRoot, this._client, this._node, trails); } }, t("tfReplayOpen"))) : el("p", {}, t("tfNothingYet")));
  }
}
if (!customElements.get("mesh-radio-chat-traffic")) customElements.define("mesh-radio-chat-traffic", Traffic);
