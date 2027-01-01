// „Ruch w sieci” w zakładce „Przekaźniki”: tłok, rankingi, podgląd na żywo i to, co warto sprawdzić. Tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const { offText } = await import(`./zegar.js${V}`);
const HOUR = 3600, DAY = 86400;
const KINDS = ["chat", "advert", "poll", "private", "other"];
const TINTS = { chat: "#3987e5", advert: "#d9762b", poll: "#9085e9", private: "#1fa87a", other: "#8b929c" };
const RANKS = ["air", "advert", "poll", "talk", "channel", "again", "way", "work"];

const CSS = `${W.CSS}${W.PAGE}${W.PARTS_CSS}
main{max-width:none;padding:0}main>.error:not(:empty){padding:10px 16px}.top{padding:10px 0}.top h3{margin:0;font-size:15px;font-weight:500}.top ol{margin:0;padding-left:22px}.top li::marker{color:var(--secondary-text-color)}.entry{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center;padding:8px 0}.entry b{font-weight:500;overflow-wrap:anywhere}.entry span{display:block}.pick{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;padding:12px 16px;border-bottom:1px solid var(--divider-color)}.pick>.field{flex:1 1 220px;width:auto}.pick>.found{flex:1 0 100%}.found:empty{display:none}.level{display:flex;justify-content:space-between;align-items:baseline;gap:8px 16px;flex-wrap:wrap}.level b{font-size:22px;font-weight:500}
.hours{display:flex;align-items:flex-end;gap:3px;height:96px}.hours i{flex:1;min-width:0;min-height:2px;border-radius:2px 2px 0 0;background:var(--c)}
.hours i.mix{display:flex;flex-direction:column-reverse;overflow:hidden;gap:1px;background:none}.mix u{display:block;background:var(--t);min-height:0}
.hue{display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--t);margin-right:8px}
.hours.days{gap:6px}.hours.month{gap:2px}.names{display:flex;gap:6px}.names span{flex:1;min-width:0;text-align:center}
.axis{display:flex;justify-content:space-between}
.rank{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:4px 8px;align-items:baseline;padding:7px 0}.rank .n{text-align:right;font-variant-numeric:tabular-nums}.rank .w{overflow-wrap:anywhere}.rank .w>span{display:block}
.rank i{grid-column:2/4;height:4px;border-radius:2px;background:var(--primary-color)}
.live{display:grid;grid-template-columns:auto minmax(0,1fr);gap:2px 10px;padding:7px 0;font-size:14px;overflow-wrap:anywhere}
.feed{max-height:440px;overflow-y:auto}
.card>.sec:first-child{border-top:0;padding-top:0;margin-top:0}.target{display:flex;flex-wrap:wrap;gap:8px}.target .field{flex:1 1 180px;width:auto}
.found{display:flex;flex-wrap:wrap;gap:8px}.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px 16px}.facts b{display:block;font-weight:500}
textarea.field{width:100%;box-sizing:border-box;min-height:140px;padding:10px 12px;font:13px/1.4 monospace}
.fact{padding:7px 0;overflow-wrap:anywhere}.fact .muted{display:block}
.note2{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:7px 0;overflow-wrap:anywhere}.note2>span:first-child>span{display:block}.note2>b{flex:none;font-weight:500;max-width:62%;text-align:right}.check .sec{border-top:0;padding-top:0;margin-top:8px}.check .sec>h3{color:var(--primary-text-color);font-size:16px;padding:9px 12px;border-radius:8px;background:color-mix(in srgb,var(--primary-text-color) 12%,transparent)}`;

const number = (value, digits = 0) => value.toLocaleString(W.locale(), { maximumFractionDigits: digits });
const span = (sec) => {
  const abs = Math.abs(sec);
  if (abs < 90 * 60) return `${Math.max(1, Math.round(abs / 60))} min`;
  if (abs < 2 * DAY) return `${Math.round(abs / HOUR)} ${t("hoursShort")}`;
  return `${number(Math.round(abs / DAY))} ${t("u_d")}`;
};
const date = (at) => new Date(at * 1000).toLocaleDateString(W.locale(), { day: "2-digit", month: "2-digit" });
const name = (at) => new Date(at * 1000).toLocaleDateString(W.locale(), { weekday: "short" });
const time = (sec) => (sec < 60 ? `${Math.round(sec)} s` : sec < 100 * 60 ? `${number(sec / 60, sec < 600 ? 1 : 0)} min` : `${number(sec / HOUR, 1)} ${t("hoursShort")}`);

// Tylko to, co naprawdę wiadomo: pewny, prawdopodobny albo nieznany
export const who = (row) => {
  if (!row) return "";
  if (row.name) return row.name;
  if (row.maybe) return !row.count ? `${t("tfUnknown")} (${row.code})` : row.count === 1 ? `${t("tfMaybe")} ${row.maybe[0]}` : row.count === 2 ? row.maybe.join(` ${t("tfOr")} `) : `${t("tfOneOf")} ${row.count} (${row.code})`;
  return row.code ? `${t("tfUnknown")} (${row.code})` : "";
};
const channel = (value) => (value.startsWith("#:") ? value.slice(2) : `${t("tfNoKey")} (${value.slice(2)})`);
const TYPES = { 0: "tfAsk", 1: "tfAnswer", 2: "tfPrivate", 3: "tfAck", 4: "tfAdvert", 7: "tfLogin", 8: "tfPath", 9: "tfTrace", 11: "tfControl" };
export const line = (row) => {
  const name = who(row.who);
  const to = who(row.to), head = row.channel ? `${t("tfChannel")} ${channel(row.channel)}` : t(TYPES[row.type] || "tfElse");
  if (to && name) return `${head}, ${t("tfFrom")}: ${name}, ${t("tfTo")}: ${to}`;
  return `${head}${name ? `: ${name}` : ""}`;
};

class Traffic extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }); this._rank = "air"; this._span = "day"; this._kind = "all"; this._rows = []; this._view = this._kindView = "day"; this._relay = null; this._own = []; this._wide = new Set(); }

  setup(client) { this._client = client; if (this.isConnected) this._start(); }
  connectedCallback() { if (this._client) this._start(); }
  // Węzeł wybiera się kafelkiem nad ramką
  choose(node) {
    if (node === this._node) return;
    const begun = !!this._node;
    Object.assign(this, { _node: node, _rows: [], _own: [] });
    if (!begun || !this._slow) return;
    this._choose(null);
    this._drawRows();
    this._live();
    this._loadOwn();
    this._run(() => this._records());
  }

  disconnectedCallback() { clearInterval(this._slow); clearInterval(this._fast); this._slow = null; }

  _start() {
    if (this._slow) return;
    const card = () => el("section", { class: "card" });
    [this._crowd, this._kinds, this._ranks, this._feed, this._check, this._pair, this._again] = Array.from({ length: 7 }, card);
    this._best = card();
    this._admins = card();
    this._admins.classList.add("do");
    this._error = el("p", { class: "error", role: "alert" });
    this._check.classList.add("check");
    this._pick = el("div", { class: "pick" });
    this._one = card();
    this._parts = W.parts("traffic", [["one", t("ndOne"), this._one], ["crowd", t("tfCrowd"), this._crowd], ["kinds", t("tfKinds"), this._kinds], ["ranks", t("tfRanks"), this._ranks], ["feed", t("tfLive"), this._feed],
      ["check", t("tfCheck"), this._check, this._admins], ["pair", t("tfPair"), this._pair], ["again", t("tfReplay"), this._again], ["best", t("rcTitle"), this._best]]);
    this._parts.status("feed", t("ndLive"));
    this._parts.status("again", t("ndReplay"));
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, this._pick, this._error, this._parts.root));
    this._parts.hide("one", true);
    this._crowd.append(el("p", { class: "muted" }, t("loading")));
    for (const id of ["kinds", "ranks", "check", "pair", "again"]) this._parts.hide(id, true);
    this._drawPick();
    this._drawFeed();
    this._load();
    this._live();
    this._loadOwn();
    this._run(() => this._records());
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
    this._hide();
    if (this._relay) await this._loadRelay();
    this._drawCrowd();
    if (!this._data.since) return;
    this._drawKinds();
    // Odświeżenie nie może zamknąć rozwiniętej listy
    if (this.shadowRoot.activeElement?.tagName !== "SELECT") this._drawRanks();
    // Przygotowany raport albo wybrana rozmowa nie mogą zniknąć przy odświeżeniu
    this._drawCheck();
    if (!this._admins.contains(this.shadowRoot.activeElement)) this._drawAdmins();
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
    // Zwykła doba: średnia dla każdej godziny zegara, gdy jest z czego
    const clock = new Map();
    for (const [at, value] of hours) if (at < last) { const hour = new Date(at * 1000).getHours(); clock.set(hour, [...(clock.get(hour) || []), value]); }
    const usual = [...clock].filter(([, list]) => list.length >= 3).map(([hour, list]) => [hour, list.reduce((a, b) => a + b, 0) / list.length]).sort((a, b) => a[1] - b[1]);
    const text = (hour) => `${hour}:00–${(hour + 1) % 24}:00`;
    const { settings } = this._client.state;
    this._crowd.replaceChildren(...parts,
      el("div", { class: "level" }, el("b", { style: busy === null ? "" : `color:${COLORS[this._level(busy)]}` }, busy === null ? t("tfListening") : t(`tfLevel${this._level(busy)}`)), el("span", { class: "muted" }, busy === null ? "" : `${t("tfNow")} ${W.decimal(busy)}% ${t("tfOfTime")}`)),
      this._chart(found, last, COLORS),
      el("p", { class: "muted" }, usual.length >= 12 ? `${t("tfUsual")} ${text(usual[0][0])}. ${t("tfUsualBusy")} ${text(usual.at(-1)[0])}.` : t("tfLearning")),
      el("label", { class: "row" }, el("span", {}, t("tfNotify"), el("span", { class: "muted" }, el("br"), t("tfNotifyHelp"))), el("input", { class: "sw", type: "checkbox", checked: settings.traffic_notify, onchange: (ev) => this._client.call("settings", { settings: { traffic_notify: ev.target.checked } }).catch((err) => { this._error.textContent = W.problem(err); }) })),
      el("p", { class: "muted" }, t("tfHonest")));
    this._parts.status("crowd", busy === null ? t("tfListening") : `${t(`tfLevel${this._level(busy)}`)}, ${W.decimal(busy)}%`, busy === null ? "" : ["ok", "warn", "bad"][this._level(busy)]);
  }

  // Słupki wykresu: 24 godziny albo 7 lub 30 dni liczonych od północy
  _slots(view, last) {
    if (view === "day") return Array.from({ length: 24 }, (_, i) => ({ at: last - (23 - i) * HOUR, end: last - (22 - i) * HOUR }));
    const midnight = new Date(last * 1000), days = view === "week" ? 7 : 30;
    midnight.setHours(0, 0, 0, 0);
    // Zmiana czasu: dzień miewa 23 albo 25 godzin
    const day = (back) => { const at = new Date(midnight); at.setDate(at.getDate() - back); return at / 1000; };
    return Array.from({ length: days }, (_, i) => ({ at: day(days - 1 - i), end: day(days - 2 - i) }));
  }

  _views(view, change) {
    return el("div", { class: "pills" }, [["day", "tfOneDay"], ["week", "tfOneWeek"], ["month", "tfOneMonth"]].map(([id, key]) => el("button", { class: "chip", type: "button", "aria-pressed": String(id === view), onclick: () => change(id) }, t(key))));
  }

  _plot(view, label, bars, slots) {
    return [el("div", { class: `hours${view === "week" ? " days" : view === "month" ? " month" : ""}`, role: "img", "aria-label": label }, bars),
      view === "week" ? el("div", { class: "names muted" }, slots.map((slot) => el("span", {}, name(slot.at)))) : el("div", { class: "axis muted" }, el("span", {}, view === "day" ? W.clock(slots[0].at) : date(slots[0].at)), el("span", {}, view === "day" ? t("tfNowShort") : t("today")))];
  }

  // Doba: słupek to godzina. Tydzień i miesiąc: słupek to dzień, pełny kolor to średnia, jasny to najgorsza godzina
  _chart(found, last, COLORS) {
    const view = this._view;
    const bars = this._slots(view, last).map(({ at, end }) => {
      const rows = [...found].filter(([hour]) => hour >= at && hour < end);
      if (!rows.length) return { at };
      const worst = rows.reduce((one, two) => (two[1] > one[1] ? two : one));
      return { at, mean: Math.round((rows.reduce((sum, row) => sum + row[1], 0) / rows.length) * 10) / 10, top: worst[1], when: worst[0] };
    });
    const known = bars.filter((bar) => bar.top !== undefined), scale = Math.max(10, ...known.map((bar) => bar.top));
    const best = known.reduce((one, two) => (two.top > one.top ? two : one), known[0] || { top: 0, when: last });
    const moment = (at) => (view === "day" ? W.clock(at) : `${name(at)} ${date(at)}, ${W.clock(at)}`);
    const say = (bar) => (view === "day" ? `${W.clock(bar.at)}: ${bar.top === undefined ? t("tfNoData") : `${W.decimal(bar.top)}%`}` : `${name(bar.at)} ${date(bar.at)}: ${bar.top === undefined ? t("tfNoData") : `${t("tfMean")} ${W.decimal(bar.mean)}%, ${t("tfTop")} ${W.decimal(bar.top)}%`}`);
    const look = (bar) => {
      if (bar.top === undefined) return "height:0;--c:var(--divider-color)";
      const color = COLORS[this._level(bar.mean)], part = Math.round((bar.mean / (bar.top || 1)) * 100);
      return `height:${Math.round((bar.top / scale) * 100)}%;--c:${view === "day" ? color : `linear-gradient(to top,${color} ${part}%,color-mix(in srgb,${color} 35%,transparent) ${part}%)`}`;
    };
    const peak = `${t("tfPeak")} ${moment(best.when)}, ${W.decimal(best.top)}%`;
    return el("div", { class: "stack" },
      this._views(view, (id) => { this._view = id; this._drawCrowd(); }),
      ...this._plot(view, `${t(`tfChart_${view}`)}. ${peak}`, bars.map((bar) => el("i", { title: say(bar), style: look(bar) })), bars),
      el("p", { class: "muted" }, `${peak}.${view === "day" ? "" : ` ${t("tfChartHelp")}`}`));
  }

  // ---- wybór węzła i przekaźnika ----

  _hide() {
    const empty = !this._data?.since, one = !!this._relay;
    const hide = (ids, hidden) => { for (const id of ids) this._parts.hide(id, hidden); };
    hide(["one"], !one);
    hide(["crowd", "feed", "best"], one);
    hide(["kinds", "ranks", "check"], one || empty);
    hide(["again"], empty);
    if (one) this._parts.status("one", this._relay.name);
  }

  // Najdalsze wiadomości. Kliknięcie pokazuje drogę na mapie
  async _records(clear = false) {
    const node = this._node, found = await this._client.call("records", { ...(node ? { node } : {}), ...(clear ? { clear: true } : {}) });
    if (node !== this._node) return;
    const { _client: client } = this, { settings, nodes } = client.state;
    const save = (change) => this._run(async () => { await client.call("settings", { settings: change }); await this._records(); });
    const toggle = (key, label) => el("label", { class: "row" }, el("span", {}, t(label)), el("input", { class: "sw", type: "checkbox", checked: settings[key], onchange: (ev) => save({ [key]: ev.target.checked }) }));
    const open = async (row) => { const { openRoute } = await import(`./trasa.js${V}`); openRoute(this.shadowRoot, client, row.route, `${row.s}, ${W.when(row.t)}`); };
    const channels = client.state.convs.filter((conv) => conv.id.startsWith("mc:c:"));
    this._best.replaceChildren(...[el("h2", {}, t("rcTitle")), el("p", { class: "muted" }, t("rcHelp")), nodes.length > 1 && el("p", { class: "muted" }, t("rcShared")), toggle("records", "rcOn"),
      ...(settings.records ? [el("div", { class: "lines" }, ["day", "month", "best"].map((id) => el("div", { class: "top" }, el("h3", {}, t(`rc_${id}`)), found[id]
          ? el("ol", {}, found[id].map((row) => el("li", {}, el("div", { class: "entry best" }, el("div", {}, el("b", {}, `${Math.round(row.km)} km, ${row.s}`), el("span", { class: "muted" }, `${row.name}, ${W.when(row.t)}`)), el("button", { class: "link", type: "button", "aria-label": `${t("rtShow")}: ${row.s}`, onclick: () => open(row) }, t("rtShow"))))))
          : el("p", { class: "muted" }, t("rcNone"))))),
        toggle("records_notify", "rcNotify"),
        el("div", { class: "stack" }, t("rcCount"), el("div", { class: "pills" }, channels.map((conv) => { const on = !settings.records_skip.includes(conv.id); return el("button", { class: "chip", type: "button", "aria-pressed": String(on), onclick: () => save({ records_skip: on ? [...settings.records_skip, conv.id] : settings.records_skip.filter((id) => id !== conv.id) }) }, conv.name); }))),
        el("div", {}, this._sure(t("rcClear"), t("rcClearSure"), () => this._run(() => this._records(true)))), el("p", { class: "muted" }, t("rcClearHelp"))] : [])].filter(Boolean));
    this._parts.status("best", !settings.records ? t("off") : found.best ? `${Math.round(found.best[0].km)} km, ${found.best[0].s}` : t("rcNone"));
  }

  async _run(run) {
    this._error.textContent = "";
    try { await run(); } catch (err) { this._error.textContent = W.problem(err); }
  }

  // Przycisk, który pyta drugi raz
  _sure(label, question, run, kind = "b") {
    let sure = !question;
    return el("button", { class: kind, type: "button", onclick: (ev) => { if (!sure) { sure = true; ev.currentTarget.textContent = question; ev.currentTarget.style.color = "var(--error-color,#c62828)"; return; } run(); } }, label);
  }

  async _loadOwn() {
    const node = this._node;
    try {
      const rows = await this._client.call("relays", node ? { node } : {});
      if (node !== this._node) return;
      this._own = rows;
      this._drawPick();
    } catch (err) { /* bez własnych zostaje wyszukiwanie */ }
  }

  _choose(relay) {
    this._relay = relay;
    this._detail = null;
    this._find = "";
    this._drawPick();
    this._hide();
    if (relay) { this._drawRelay(); if (!W.isOpen("traffic", "one")) this._parts.show("one"); }
    this._load();
  }

  _drawPick() {
    const relay = this._relay, own = this._own.some((row) => row.key === relay?.key);
    const chip = (name, on, onclick) => el("button", { class: "chip", type: "button", "aria-pressed": String(on), onclick }, name);
    const found = el("div", { class: "found" }), field = el("input", { class: "field", type: "search", placeholder: t("tfFind"), "aria-label": t("tfFind"), oninput: () => {
      clearTimeout(this._typing);
      this._typing = setTimeout(async () => {
        const text = field.value.trim();
        if (text.length < 2) { found.replaceChildren(); return; }
        try {
          const { rows } = await this._client.call("relay_list", { text, start: 0 });
          if (text !== field.value.trim()) return;
          found.replaceChildren(...(rows.length ? rows.slice(0, 8).map((row) => chip(row.name, false, () => this._choose({ key: row.key.slice(0, 12), name: row.name }))) : [el("span", { class: "muted" }, t("empty"))]));
        } catch (err) { found.replaceChildren(el("span", { class: "error" }, W.problem(err))); }
      }, 300);
    } });
    this.style.setProperty("--secs-where", JSON.stringify([W.nodeName(this._client.state, this._node), relay ? relay.name : t("tfAll")].join(" · ")));
    this._pick.replaceChildren(el("span", { class: "muted" }, `${t("tfWhat")}:`), el("div", { class: "pills" }, chip(t("tfAll"), !relay, () => this._choose(null)), this._own.map((row) => chip(row.name, row.key === relay?.key, () => this._choose({ key: row.key, name: row.name }))), relay && !own && chip(relay.name, true, () => {})), field, found);
  }

  // ---- jeden przekaźnik ----

  async _loadRelay() {
    const { key } = this._relay;
    try {
      const detail = await this._client.call("traffic_relay", { ...(this._node ? { node: this._node } : {}), key });
      if (key !== this._relay?.key) return;
      this._detail = detail;
      this._drawRelay();
    } catch (err) { this._error.textContent = W.problem(err); }
  }

  _drawRelay() {
    const data = this._detail, own = this._own.find((row) => row.key === this._relay.key);
    if (!data) { this._one.replaceChildren(el("h2", {}, this._relay.name), el("p", { class: "muted" }, t("loading"))); return; }
    const fact = (name, value) => el("span", {}, el("span", { class: "muted" }, name), el("b", {}, value));
    const total = Object.values(data.kinds).reduce((sum, value) => sum + value, 0) || 1;
    const list = (rows, none) => this._bars(rows.map((row) => ({ name: who(row.who) || none, value: row.v, text: number(row.v) })));
    const { clock } = data, status = own?.status;
    const count = own && W.part(t("tfOwn"), status ? el("div", { class: "facts" }, fact(t("received"), number(status.v.nb_recv ?? 0)), fact(t("sentCount"), number(status.v.nb_sent ?? 0)), fact(t("airtime"), status.v.uptime ? `${number((100 * (status.v.airtime || 0)) / status.v.uptime, 1)}%` : "–")) : el("p", { class: "muted" }, t("notRead")),
      el("div", { class: "row" }, el("span", { class: "muted" }, status ? `${t("tfRead")} ${W.when(status.t)}` : ""), el("button", { class: "b", type: "button", disabled: !!this._asking, onclick: () => this._refresh() }, t(this._asking ? "waitingRelay" : status ? "refresh" : "readAll2"))));
    this._one.replaceChildren(...[el("h2", {}, this._relay.name), el("p", { class: "muted" }, t("tfOneHelp")),
      data.same.length > 0 && el("p", { class: "muted" }, `${t("tfOneSame")} ${data.same.join(", ")}.`),
      el("div", { class: "facts" }, fact(t("tfThrough"), `${number(data.count)} (${data.all ? number((100 * data.count) / data.all, 1) : 0}%)`), fact(t("tfAirTime"), time(data.air)),
        fact(t("zgTitle"), clock ? (Math.abs(clock.off) <= 120 ? t("zgGood") : offText(clock)) : t("tfNoData")), fact(t("tfk_advert"), data.every ? `${t("tfEvery")} ${span(data.every)}` : t("tfNoData"))),
      count,
      ...(data.count ? [W.part(t("tfKinds"), this._bars(KINDS.filter((kind) => data.kinds[kind]).map((kind) => ({ name: t(`tfk_${kind}`), value: data.kinds[kind], text: `${Math.round((100 * data.kinds[kind]) / total)}%` })).sort((a, b) => b.value - a.value))),
        W.part(t("tfBefore"), list(data.before, t("tfDirect"))), W.part(t("tfAfter"), list(data.after, t("tfToMe"))),
        data.people.length > 0 && W.part(t("tfPeople"), list(data.people, ""))] : [el("p", {}, t("tfOneNone"))])].filter(Boolean));
    this._drawAgain();
  }

  async _refresh() {
    const { key } = this._relay;
    this._asking = true;
    this._error.textContent = "";
    this._drawRelay();
    try { this._own = await this._client.call("relay", { ...(this._node ? { node: this._node } : {}), key, action: "status" }); } catch (err) { this._error.textContent = W.problem(err); }
    this._asking = false;
    if (this._relay?.key === key) this._drawRelay();
  }

  _bars(rows) {
    const top = Math.max(...rows.map((row) => row.value), 0.001);
    return el("div", { class: "lines" }, rows.map(({ name, sub, value, text, tint }, index) => el("div", { class: "rank" }, el("span", { class: "muted" }, String(index + 1)), el("span", { class: "w" }, tint && el("span", { class: "hue", style: `--t:${tint};display:inline-block` }), name, sub && el("span", { class: "muted" }, sub)), el("span", { class: "n" }, text), el("i", { style: `width:${Math.max(1, Math.round((value / top) * 100))}%${tint ? `;background:${tint}` : ""}` }))));
  }

  _drawKinds() {
    const view = this._kindView, slots = this._slots(view, Math.floor(Date.now() / 1000 / HOUR) * HOUR);
    const add = (rows) => { const sums = Object.fromEntries(KINDS.map((kind) => [kind, 0])); for (const row of rows) for (const [kind, value] of Object.entries(row[4])) sums[kind] = (sums[kind] || 0) + value; return sums; };
    const share = (sums) => { const all = KINDS.reduce((sum, kind) => sum + sums[kind], 0) || 1; return (kind) => Math.round((100 * sums[kind]) / all); };
    const bars = slots.map(({ at, end }) => {
      const rows = this._data.hours.filter((row) => row[0] >= at && row[0] < end);
      return { at, rows, sums: add(rows), busy: rows.length ? rows.reduce((sum, row) => sum + row[1], 0) / rows.length : 0 };
    });
    const scale = Math.max(10, ...bars.map((bar) => bar.busy)), rows = bars.flatMap((bar) => bar.rows), sums = add(rows), part = share(sums);
    const all = rows.reduce((sum, row) => sum + row[2], 0), again = rows.reduce((sum, row) => sum + row[3], 0);
    const top = KINDS.reduce((one, two) => (sums[two] > sums[one] ? two : one));
    this._parts.status("kinds", `${t("ndMost")}: ${t(`tfk_${top}`).toLowerCase()} ${part(top)}%`);
    const list = (sums) => { const one = share(sums); return KINDS.filter((kind) => sums[kind]).map((kind) => `${t(`tfk_${kind}`)} ${one(kind)}%`).join(", "); };
    const when = (at) => (view === "day" ? W.clock(at) : `${name(at)} ${date(at)}`);
    const draw = (bar) => el("i", { class: bar.rows.length ? "mix" : "", title: `${when(bar.at)}: ${bar.rows.length ? list(bar.sums) : t("tfNoData")}`, style: bar.rows.length ? `height:${Math.round((bar.busy / scale) * 100)}%` : "height:0;--c:var(--divider-color)" }, KINDS.map((kind) => el("u", { style: `flex:${bar.sums[kind]} 1 0;--t:${TINTS[kind]}`, hidden: !bar.sums[kind] })));
    this._kinds.replaceChildren(el("h2", {}, t("tfKinds")),
      el("div", { class: "stack" }, this._views(view, (id) => { this._kindView = id; this._drawKinds(); }), ...this._plot(view, `${t("tfKinds")}. ${list(sums)}`, bars.map(draw), slots)),
      el("p", { class: "muted" }, `${t("tfKindsHelp")} ${t("tfPackets")}: ${number(all)}, ${t("tfRepeats")}: ${all ? Math.round((100 * again) / all) : 0}%.`),
      this._bars(KINDS.map((kind) => ({ name: t(`tfk_${kind}`), sub: t(`tfd_${kind}`), value: sums[kind], text: `${part(kind)}%`, tint: TINTS[kind] })).sort((a, b) => b.value - a.value)));
  }

  // ---- rankingi ----

  _drawRanks() {
    const list = this._data.ranks[this._span][this._rank], { from, heard } = this._data.ranks[this._span], period = Math.max(HOUR, Date.now() / 1000 - from);
    const area = (row) => `${row.area ? `${t("tfNear")} ` : ""}${row.name}`;
    const rows = list.map((row) => {
      const value = row.v;
      if (this._rank === "channel") return { name: channel(row.channel), value, text: number(value) };
      if (this._rank === "way") return { name: `${area(row.from)} → ${area(row.to)}`, value, text: number(value) };
      if (this._rank === "again") return { name: line(row), sub: `${W.when(row.t)} ${W.clock(row.t)}`, value, text: `${number(value)}×` };
      const every = this._rank === "advert" && value > 1 && `${t("tfEvery")} ${span(period / value)}`;
      return { name: who(row.who), sub: every, value, text: this._rank === "air" ? `${heard ? number((100 * value) / heard, 1) : 0}% · ${time(value)}` : `${number(value)}${this._rank === "talk" ? "" : "×"}` };
    });
    this._parts.status("ranks", t(`tfr_${this._rank}`));
    this._ranks.replaceChildren(el("h2", {}, t("tfRanks")), this._views(this._span, (id) => { this._span = id; this._drawRanks(); }),
      el("select", { class: "field", "aria-label": t("tfRanks"), onchange: (ev) => { this._rank = ev.target.value; this._drawRanks(); } }, RANKS.map((id) => el("option", { value: id, selected: id === this._rank }, t(`tfr_${id}`)))),
      el("p", { class: "muted" }, t(`tfh_${this._rank}`)),
      el("p", { class: "muted" }, `${t("tfSinceWhen")} ${W.when(from) === W.clock(from) ? "" : `${W.when(from)}, `}${W.clock(from)}.${this._rank === "air" ? ` ${t("tfHeardAll")} ${time(heard)} ${t("tfWithin")} ${span(Date.now() / 1000 - from)}`.replace(/\.?$/, ".") : ""}`),
      rows.length ? this._bars(rows) : el("p", {}, t("tfNothingYet")));
  }

  // ---- na żywo ----

  _drawFeed() {
    this._list = el("div", { class: "lines feed", tabindex: 0, role: "group", "aria-label": t("tfLive") });
    const about = () => t(this._kind === "all" ? "tfLiveHelp" : `tfd_${this._kind}`), help = el("p", { class: "muted" }, about());
    const chips = el("div", { class: "pills" }, ["all", ...KINDS].map((kind) => el("button", { class: "chip", type: "button", "aria-pressed": String(kind === this._kind), onclick: (ev) => { this._kind = kind; for (const chip of chips.children) chip.setAttribute("aria-pressed", String(chip === ev.currentTarget)); help.textContent = about(); this._drawRows(); } }, t(kind === "all" ? "all" : `tfk_${kind}`))));
    const pause = el("button", { class: "b", type: "button", "aria-pressed": "false", onclick: () => { this._paused = !this._paused; pause.textContent = t(this._paused ? "tfGo" : "tfPause"); pause.setAttribute("aria-pressed", String(!!this._paused)); if (!this._paused) this._live(); } }, t("tfPause"));
    this._feed.replaceChildren(el("div", { class: "row" }, el("h2", {}, t("tfLive")), pause), el("p", { class: "muted" }, t("tfPauseHelp")), chips, help, this._list);
    this._drawRows();
  }

  _drawRows() {
    const rows = this._rows.filter((row) => this._kind === "all" || row.kind === this._kind);
    this._list.replaceChildren(...(rows.length ? rows.map((row) => el("div", { class: "live" }, el("span", { class: "muted" }, new Date(row.t * 1000).toLocaleTimeString(W.locale())), el("span", {}, line(row), el("span", { class: "muted" }, ` ${row.hops ? W.hopCount(row.hops) : t("direct")}${row.again ? `, ${t("tfAgain")}` : ""}`), typeof row.snr === "number" && el("div", {}, `${row.hops ? `${row.hops > 1 ? "… → " : ""}${row.near || t("tfNear1")}` : who(row.who) || t("rtSender")} → `, W.heardAs(row.snr, this._client.state, this._node, W.me(this._client.state, this._node)))))) : [el("p", { class: "muted" }, t("tfWait"))]));
  }

  // ---- warto sprawdzić ----

  _drawCheck() {
    const { counts, clock, often, new: fresh, quiet, same } = this._data.check;
    // Najpierw pięć najważniejszych. Rozwinięta lista zostaje taka także po odświeżeniu
    const list = (id, title, help, rows) => W.part(`${title}: ${counts[id]}`, el("p", { class: "muted" }, help),
      rows.length ? el("div", { class: "lines" }, rows.slice(0, this._wide.has(id) ? rows.length : 5).map(([name, value]) => el("div", { class: "note2" }, el("span", {}, name), el("b", {}, value)))) : el("p", {}, t("tfFine")),
      rows.length > 5 && !this._wide.has(id) && el("div", {}, el("button", { class: "b", type: "button", onclick: () => { this._wide.add(id); this._drawCheck(); } }, `${t("tfShowAll")} (${rows.length})`)));
    this._check.replaceChildren(el("h2", {}, t("tfCheck")),
      list("clock", t("tfClock"), t("tfClockHelp"), clock.map((row) => [row.name, offText(row)])),
      list("often", t("tfOften"), t("tfOftenHelp"), often.map((row) => [row.name, `${t("tfEvery")} ${span(row.every)}`])),
      list("same", t("tfSame"), t("tfSameHelp"), same.map((row) => [row.names.map((name) => el("span", {}, name)), row.code.toUpperCase()])),
      list("new", t("tfNew"), t("tfNewHelp"), fresh.map((row) => [row.name, `${t("tfSince")} ${W.when(row.t)}`])),
      list("quiet", t("tfQuiet"), t("tfQuietHelp"), quiet.map((row) => [row.name, `${t("rbHeardAt")} ${W.when(row.t)}`])));
    const all = Object.values(counts).reduce((sum, count) => sum + count, 0);
    this._parts.status("check", all ? `${t("ndCount")}: ${all}` : t("tfFine"), counts.clock || counts.same ? "warn" : "ok");
  }

  // ---- dla opiekunów przekaźników, pod listą rzeczy do sprawdzenia ----

  _off(row) { return typeof row.reset === "number" ? `(${t("tfShortReset")})` : `${row.off > 0 ? "+" : "−"}${span(row.off)}`; }

  _report() {
    const { clock, often, quiet, same } = this._data.check, name = (row) => `${row.name} (${row.code.toUpperCase()})`;
    const block = (title, rows) => (rows.length ? ["", `${title}:`, ...rows.map((row) => `- ${row}`)] : []);
    const parts = [...block(t("tfClock"), clock.filter((row) => row.relay).map((row) => `${name(row)}: ${offText(row)}`)),
      ...block(t("tfSame"), same.map((row) => `${row.code.toUpperCase()}: ${row.names.join(", ")}`)),
      ...block(t("tfOften"), often.map((row) => `${name(row)}: ${t("tfEvery")} ${span(row.every)}`)),
      ...block(t("tfQuiet"), quiet.map((row) => `${name(row)}: ${t("rbHeardAt")} ${W.when(row.t)}`))];
    return [`${t("tfReportTitle")} ${W.nodeName(this._client.state, this._data.node)}, ${new Date().toLocaleDateString(W.locale())}`, ...(parts.length ? parts : ["", t("tfFine")])].join("\n");
  }

  // Jedna wiadomość: najgorsze zegary i takie same kody, tyle, ile się zmieści
  _short(conv) {
    const { clock, same } = this._data.check, sign = this._client.state.signature;
    const clocks = clock.filter((row) => row.relay).map((row) => `${row.name} ${this._off(row)}`), codes = same.map((row) => `${row.names.join("/")} (${row.code.toUpperCase()})`);
    const text = () => [clocks.length && `${t("tfShortClock")}: ${clocks.join(", ")}.`, codes.length && `${t("tfShortSame")}: ${codes.join(", ")}.`].filter(Boolean).join(" ");
    while (clocks.length + codes.length && W.bytes(sign ? `${sign} ${text()}` : text()) > conv.limit) (codes.length ? codes : clocks).pop();
    return text();
  }

  _drawAdmins() {
    // Kanał Public jest dla wszystkich, więc takich uwag tam nie proponujemy
    const convs = this._client.state.convs.filter((conv) => conv.writable && conv.name.toLowerCase() !== "public");
    const note = el("p", { class: "muted", role: "status" }), place = el("div");
    const copy = el("button", { class: "b", type: "button", onclick: async () => {
      const text = this._report();
      try { await navigator.clipboard.writeText(text); note.textContent = t("tfCopied"); } catch (err) { // aplikacja albo strona bez https
        const field = el("textarea", { class: "field", readOnly: true, value: text, "aria-label": t("tfCopy") });
        note.textContent = t("tfCopySelf");
        place.replaceChildren(field);
        field.focus();
        field.select();
      }
    } }, t("tfCopy"));
    const choose = el("select", { class: "field", "aria-label": t("tfShortWhere"), onchange: (ev) => { this._target = ev.target.value; } }, convs.map((conv) => el("option", { value: conv.id, selected: conv.id === this._target }, conv.name)));
    const write = el("button", { class: "b", type: "button", onclick: () => {
      const conv = convs.find((item) => item.id === choose.value), text = conv && this._short(conv);
      if (!text) { note.textContent = t("tfShortNone"); return; }
      this.dispatchEvent(new CustomEvent("mesh-radio-chat-write", { bubbles: true, composed: true, detail: { conv: conv.id, text } }));
    } }, t("tfShort"));
    this._admins.replaceChildren(...[el("h2", {}, t("tfAdmins")), el("p", { class: "muted" }, t("tfAdminsHelp")), el("div", {}, copy), place, convs.length > 0 && el("div", { class: "target" }, choose, write), note].filter(Boolean));
  }

  // ---- dwa węzły ----

  _drawPair() {
    const nodes = W.coreNodes(this._client.state), { both, all } = this._data.ranks.week, others = nodes.filter((node) => node.tag !== this._data.node);
    this._parts.hide("pair", !others.length || !!this._relay);
    if (!others.length) return;
    const me = W.nodeName(this._client.state, this._data.node);
    this._pair.replaceChildren(el("h2", {}, t("tfPair")), el("p", { class: "muted" }, t("tfPairHelp")),
      all ? el("div", { class: "lines" }, others.map((node) => { const shared = both[node.tag] || 0; return el("div", { class: "fact" }, `${me} ${t("tfAnd")} ${node.name}: ${Math.round((100 * shared) / all)}% ${t("tfShared")}`, el("span", { class: "muted" }, `${t("tfHeardHere")} ${me}: ${number(all)}, ${t("tfHeardBoth")}: ${number(shared)}`)); })) : el("p", {}, t("tfNothingYet")));
  }

  _drawAgain() {
    const { trails } = this._data, relay = this._relay;
    this._again.replaceChildren(el("h2", {}, t("tfReplay")), el("p", { class: "muted" }, t("tfReplayHelp")),
      trails ? el("div", {}, el("button", { class: "b", type: "button", onclick: async () => { const { openReplay } = await import(`./odtworz.js${V}`); openReplay(this.shadowRoot, this._client, this._node, trails, relay); } }, t("tfReplayOpen"))) : el("p", {}, t("tfNothingYet")));
  }
}
if (!customElements.get("mesh-radio-chat-traffic")) customElements.define("mesh-radio-chat-traffic", Traffic);
