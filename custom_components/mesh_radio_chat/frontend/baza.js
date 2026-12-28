// Baza nazw przekaźników w zakładce „Przekaźniki”, tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

const CSS = `${W.CSS}${W.PAGE}${W.PARTS_CSS}
.entry{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center;padding:8px 0}.entry b{font-weight:500;overflow-wrap:anywhere}.entry span{display:block}.acts{display:flex;gap:14px}.guard{padding-bottom:12px}
.top{padding:10px 0}.top h3{margin:0;font-size:15px;font-weight:500}.top ol{margin:0;padding-left:22px}.top li::marker{color:var(--secondary-text-color)}
.find{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:8px}.sort{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px;align-items:center}`;

class Base extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  setup(client) {
    this._client = client;
    if (this.isConnected) this._start();
  }

  connectedCallback() { if (this._client) this._start(); }
  disconnectedCallback() { this._stop?.(); this._stop = null; clearTimeout(this._timer); }

  get _settings() { return this._client.state.settings; }

  _start() {
    if (this._stop) return;
    this._stop = this._client.listen((event) => { if (event.type === "relay_book") { this._book = event.status; this._drawSetup(); this._find(); } });
    this._setup = el("section", { class: "card" });
    this._best = el("section", { class: "card" });
    this._guard = el("section", { class: "card" });
    this._error = el("p", { class: "error", role: "alert" });
    this._rows = [];
    this._list = el("div", { class: "lines" });
    this._count = el("p", { class: "muted", role: "status" });
    this._more = el("button", { class: "b", type: "button", hidden: true, onclick: () => this._find(this._rows.length) }, t("rbMore"));
    this._text = el("input", { class: "field", type: "search", placeholder: t("rbFind"), "aria-label": t("rbFind"), oninput: () => { clearTimeout(this._timer); this._timer = setTimeout(() => this._find(), 250); } });
    this._order = "new";
    const sort = el("label", { class: "sort" }, `${t("ctSort")}:`, el("select", { class: "field", onchange: (ev) => { this._order = ev.target.value; this._find(); } }, W.SORTING.map(([id, name]) => el("option", { value: id }, t(name)))));
    this._map = el("section", { class: "card" });
    import(`./siec.js${V}`).then(({ networkBox }) => this._map.replaceChildren(networkBox(this.shadowRoot, this._client, (key) => key in this._settings.watch, (key, on) => this._guarded(key, on))), (err) => { this._error.textContent = W.problem(err); });
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, this._error, (this._parts = W.parts("base", [["map", t("nmTitle"), this._map], ["list", t("ndAll"), el("section", { class: "card" }, el("h2", {}, t("ndAll")), el("div", { class: "find" }, this._text, sort), this._count, this._list, this._more)], ["guard", t("cuTitle"), this._guard], ["best", t("rcTitle"), this._best], ["names", t("rbTitle"), this._setup]])).root));
    this._parts.status("map", t("nmBrief"));
    this._run(async () => { this._book = await this._client.call("relay_book"); this._drawSetup(); await this._watch(); await this._records(); await this._find(); });
  }

  // Pilnowane przekaźniki. Dodaje się je z listy obok
  async _watch() {
    const found = await this._client.call("watch");
    const save = (key, hours) => this._run(async () => { await this._client.call("settings", { settings: { watch: { ...this._settings.watch, [key]: hours } } }); await this._watch(); });
    const span = (value) => (value < 1 ? t("cuOften") : `${Math.round(value)} ${t("hoursShort")}`);
    const line = (row) => {
      const text = (value) => `${t("cuHours")} ${value} ${t("hoursShort")}`, title = el("span", {}, text(row.hours));
      return el("div", { class: "guard" },
        el("div", { class: "entry best" }, el("div", {}, el("b", {}, row.name), el("span", { class: row.quiet ? "error" : "muted" }, `${row.quiet ? `${t("cuQuiet")}, ` : ""}${row.heard ? `${t("rbHeardAt")} ${W.when(row.heard)}` : t("cuNever")}`)), el("button", { class: "link", type: "button", onclick: () => this._guarded(row.key, false) }, t("cuOff"))),
        el("label", { class: "stack" }, title, el("input", { type: "range", min: 6, max: 168, step: 2, value: row.hours, oninput: (ev) => { title.textContent = text(ev.target.value); }, onchange: (ev) => save(row.key, Number(ev.target.value)) })),
        el("div", { class: "row" }, el("span", { class: "muted" }, row.fit ? `${t("cuUsual")} ${span(row.usual)}, ${t("cuLongest")} ${span(row.longest)}` : t("cuLearning")),
          row.fit && row.fit !== row.hours && el("button", { class: "b", type: "button", onclick: () => save(row.key, row.fit) }, `${t("cuFit")} ${row.fit} ${t("hoursShort")}`)));
    };
    this._guard.replaceChildren(...[el("h2", {}, t("cuTitle")), el("p", { class: "muted" }, t("cuHelp")),
      found.length ? el("div", { class: "lines" }, found.map(line)) : el("p", {}, t("cuNone")),
      found.length > 0 && el("p", { class: "muted" }, t("cuHoursHelp"))].filter(Boolean));
    const quiet = found.filter((row) => row.quiet).length;
    this._parts.status("guard", !found.length ? t("ndNone") : quiet ? `${t("cuQuiet")}: ${quiet}` : `${t("ndCount")}: ${found.length}`, found.length ? (quiet ? "bad" : "ok") : "");
  }

  _guarded(key, on) {
    const { [key]: _old, ...watch } = this._settings.watch;
    return this._run(async () => { await this._client.call("settings", { settings: { watch: on ? { ...watch, [key]: 26 } : watch } }); await this._watch(); this._drawRows(); });
  }

  // Najdalsze wiadomości. Kliknięcie pokazuje drogę na mapie
  async _records(clear = false) {
    const found = await this._client.call("records", clear ? { clear: true } : {}), { _settings: settings, _client: client } = this;
    const save = (change) => this._run(async () => { await client.call("settings", { settings: change }); await this._records(); });
    const toggle = (key, label) => el("label", { class: "row" }, el("span", {}, t(label)), el("input", { class: "sw", type: "checkbox", checked: settings[key], onchange: (ev) => save({ [key]: ev.target.checked }) }));
    const open = async (row) => { const { openRoute } = await import(`./trasa.js${V}`); openRoute(this.shadowRoot, client, row.route, `${row.s}, ${W.when(row.t)}`); };
    const channels = client.state.convs.filter((conv) => conv.id.startsWith("mc:c:"));
    this._best.replaceChildren(...[el("h2", {}, t("rcTitle")), el("p", { class: "muted" }, t("rcHelp")), toggle("records", "rcOn"),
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

  _save(change) {
    return this._run(async () => { await this._client.call("settings", { settings: change }); this._book = { ...await this._client.call("relay_book"), ...("relay_map" in change || "relay_km" in change ? { busy: !!this._settings.relay_map } : {}) }; this._drawSetup(); await this._find(); });
  }

  async _forget(what) { await this._run(async () => { this._book = await this._client.call("relay_forget", { what }); this._drawSetup(); await this._find(); }); }

  // Przycisk, który pyta drugi raz
  _sure(label, question, run, kind = "b") {
    let sure = !question;
    return el("button", { class: kind, type: "button", onclick: (ev) => { if (!sure) { sure = true; ev.currentTarget.textContent = question; ev.currentTarget.style.color = "var(--error-color,#c62828)"; return; } run(); } }, label);
  }

  _pick(key, label, options) {
    return el("label", { class: "stack" }, label, el("select", { class: "field", onchange: (ev) => this._save({ [key]: typeof this._settings[key] === "number" ? Number(ev.target.value) : ev.target.value }) }, options.map(([value, name]) => el("option", { value: String(value), selected: value === this._settings[key] }, name))));
  }

  _drawSetup() {
    const { _settings: settings, _book: book } = this;
    const km = el("span", {}, `${t("rbKm")}: ${settings.relay_km} km`);
    const ask = el("div", { hidden: true, class: "stack" }, el("span", {}, t("rbKeepAsk")), el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => this._forget("heard") }, t("rbKeepDrop")), el("button", { class: "b", type: "button", onclick: () => { ask.hidden = true; } }, t("rbKeepStay"))));
    this._setup.replaceChildren(...[el("h2", {}, t("rbTitle")), el("p", { class: "muted" }, t("rbHelp")),
      el("p", {}, `${t("rbHeard")}: ${book.heard}${settings.relay_map ? `, ${t("rbMap").toLowerCase()}: ${book.map}` : ""}`),
      W.part(t("rbHeard"), el("label", { class: "row" }, el("span", {}, t("rbKeep")), el("input", { class: "sw", type: "checkbox", checked: settings.relay_keep, onchange: async (ev) => {
        const on = ev.target.checked;
        await this._save({ relay_keep: on });
        const box = this._setup.querySelector("[data-ask]");
        if (!on && box) box.hidden = false;
      } })), el("p", { class: "muted" }, t("rbKeepHelp")), ask,
      settings.relay_keep && this._pick("relay_days", t("rbDays"), [30, 90, 180, 365, 0].map((days) => [days, days === 0 ? t("rbNever") : days === 365 ? t("rbYear") : `${days} ${t("rbDay")}${days === 180 ? ` (${t("recommended").toLowerCase()})` : ""}`]))),
      W.part(t("rwMap"), this._pick("relay_map", t("rbRange"), ["", "near", "country", "neighbours"].map((id) => [id, t(`rb_${id}`)])),
        settings.relay_map === "near" && el("label", { class: "stack" }, km, el("input", { type: "range", min: 50, max: 500, step: 50, value: settings.relay_km, oninput: (ev) => { km.textContent = `${t("rbKm")}: ${ev.target.value} km`; }, onchange: (ev) => this._save({ relay_km: Number(ev.target.value) }) })),
        settings.relay_map && this._pick("relay_every", t("rbEvery"), ["day", "week", "month", "manual"].map((id) => [id, t(`rbe_${id}`)])),
        el("p", { class: "muted" }, t("rbMapHelp")),
        settings.relay_map && el("div", { class: "row" }, el("span", { class: book.error ? "error" : "muted", role: "status" }, book.busy ? t("rbBusy") : book.error ? t("rbError") : book.at ? `${t("rbAt")}: ${W.when(book.at)}` : ""),
          el("button", { class: "b", type: "button", disabled: book.busy, onclick: () => this._run(async () => { this._book = await this._client.call("relay_book", { download: true }); this._drawSetup(); }) }, t("rbNow")))),
      W.part(null, el("div", {}, this._sure(t("rbClear"), t("rbClearSure"), () => this._forget("all"))), el("p", { class: "muted" }, t("rbClearHelp")))].filter(Boolean));
    ask.dataset.ask = "1";
    this._parts.status("names", `${t("rbHeard").toLowerCase()}: ${book.heard}${settings.relay_map ? `, ${t("rbMap").toLowerCase()}: ${book.map}` : ""}`, book.error ? "warn" : "");
  }

  async _find(start = 0) {
    const turn = (this._turn = (this._turn || 0) + 1);
    let found;
    try { found = await this._client.call("relay_list", { text: this._text.value, start, order: this._order }); } catch (err) { this._error.textContent = W.problem(err); return; }
    if (turn !== this._turn) return;
    this._rows = start ? [...this._rows, ...found.rows] : found.rows;
    this._count.textContent = found.count ? `${this._rows.length} / ${found.count}` : t("rbEmpty");
    if (!this._text.value) this._parts.status("list", `${t("ndCount")}: ${found.count}`);
    this._more.hidden = this._rows.length >= found.count;
    this._drawRows();
  }

  _drawRows() {
    const { watch } = this._settings;
    this._list.replaceChildren(...this._rows.map((row) => el("div", { class: "entry" }, el("div", {}, el("b", {}, row.name), el("span", { class: "muted" }, `${row.key} · ${row.heard ? `${t("rbHeardAt")} ${W.when(row.heard)}` : t("rbOnlyMap")}${row.km === undefined ? "" : ` · ${W.distance(["line", row.km])}`}`)), el("div", { class: "acts" }, !(row.key in watch) && el("button", { class: "link", type: "button", onclick: () => this._guarded(row.key, true) }, t("cuOn")), this._sure(t("rbDrop"), t("sure"), () => this._forget(row.key), "link")))));
  }
}
if (!customElements.get("mesh-radio-chat-relay-base")) customElements.define("mesh-radio-chat-relay-base", Base);
