// Zakładka „Węzeł”, tylko dla administratora: własny węzeł, kontakty i przekaźniki.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { relayRows } = await import(`./ustawienia.js${V}`);
const { t, el } = W;

const CSS = `${W.CSS}${W.PAGE}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}.save{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}.facts span{display:block}.facts b{font-weight:500;overflow-wrap:anywhere}
.people{max-height:420px;overflow-y:auto;border:1px solid var(--divider-color);border-radius:10px}
.people label{display:grid;grid-template-columns:22px minmax(0,1fr);gap:10px;align-items:start;padding:8px 12px;cursor:pointer}.people label+label{border-top:1px solid var(--divider-color)}
.people input{width:18px;height:18px;margin:3px 0 0;accent-color:var(--primary-color)}.people span{overflow-wrap:anywhere}
h3{margin:8px 0 0;font-size:15px;font-weight:500;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;border-top:1px solid var(--divider-color);padding-top:12px}h3 .muted{font-weight:400}
table{width:100%;border-collapse:collapse;font-size:14px}td{padding:6px 0;border-top:1px solid var(--divider-color)}td:not(:first-child){text-align:right;white-space:nowrap;padding-left:12px}
.which{max-width:1240px;margin:0 auto;padding:16px 16px 0}.danger{color:var(--error-color,#c62828)}.busy{opacity:.55;pointer-events:none}.parts{display:flex;flex-direction:column;gap:14px}.note{position:sticky;top:0;z-index:1;margin:0 -16px;padding:8px 16px;background:var(--ha-card-background,var(--card-background-color))}.note:empty{display:none}.facts .muted::first-letter{text-transform:uppercase}`;

const num = (value, unit = "") => (value === null || value === undefined ? "–" : `${W.decimal(value)}${unit && ` ${unit}`}`);
const span = (sec) => {
  const units = [[86400, "u_d"], [3600, "u_h"], [60, "u_min"]];
  const [size, unit] = units.find(([size]) => sec >= size) || [60, "u_min"];
  const count = Math.max(1, Math.round(sec / size));
  return `${count} ${t(unit === "u_d" && count === 1 ? "u_d1" : unit)}`;
};
const ago = (sec) => `${span(Math.max(0, sec))} ${t("ago")}`.trim();
const stamp = (sec) => `${t("readAt")} ${W.when(sec)}${W.when(sec) === W.clock(sec) ? "" : ` ${W.clock(sec)}`}`;
const TYPES = { 1: "tPerson", 2: "tRelay", 3: "tRoom", 4: "tSensor" };

class Node extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hours = 24;
    this._filter = "all";
    this._find = "";
    this._days = 30;
    this._chosen = new Set();
  }

  setup(client) {
    this._client = client;
    if (this.isConnected) this._start();
  }

  connectedCallback() { if (this._client) this._start(); }
  disconnectedCallback() { this._stop?.(); this._stop = null; }

  _start() {
    if (this._stop) return;
    this._tag = this._client.state.nodes[0].tag;
    this._stop = this._client.listen((event) => { if (event.type === "relay" && event.node === this._tag) { this._relays = event.relays; this._drawRelays(); } });
    this._load();
  }

  _load() {
    const { nodes } = this._client.state;
    [this._info, this._relays, this._relay, this._problem, this._done] = [null, null, null, "", ""];
    this._busy = false;
    this._chosen.clear();
    const card = () => el("section", { class: "card" }, el("p", { class: "muted" }, t("loading")));
    [this._mine, this._signal, this._relayCard, this._contactCard] = [card(), card(), card(), card()];
    this.shadowRoot.replaceChildren(...[el("style", {}, CSS), nodes.length > 1 && el("div", { class: "pills which" }, nodes.map((node) => el("button", { class: "chip", type: "button", "aria-pressed": String(node.tag === this._tag), onclick: () => { this._tag = node.tag; this._load(); } }, node.name))), el("main", {}, el("div", { class: "col" }, this._mine, this._contactCard), el("div", { class: "col" }, this._relayCard, this._signal))].filter(Boolean));
    // Osobno, żeby brak odpowiedzi na jedno pytanie nie zabrał reszty strony
    this._part(this._mine, t("myNode"), async () => { this._info = await this._call("node_info"); this._drawMine(); });
    this._part(this._signal, t("signal"), async () => { this._rows = await this._call("radio", { hours: this._hours }); this._drawSignal(); });
    this._part(this._relayCard, t("relays"), async () => { this._relays = await this._call("relays"); this._drawRelays(); });
    this._part(this._contactCard, t("contacts"), async () => { this._contacts = await this._call("contacts"); this._drawContacts(); });
  }

  // Odpowiedź na pytanie o węzeł, z którego już przełączono, przepada
  async _call(name, data = {}) {
    const tag = this._tag, keep = (run) => (value) => (tag === this._tag ? run(value) : new Promise(() => {}));
    return this._client.call(name, { ...data, node: tag }).then(keep((value) => value), keep((err) => { throw err; }));
  }

  async _part(card, title, load) {
    try { await load(); } catch (err) {
      card.replaceChildren(el("h2", {}, title), el("p", { class: "error" }, W.problem(err)), el("button", { class: "b", type: "button", onclick: () => this._part(card, title, load) }, t("retry")));
    }
  }

  // Przycisk, który pyta drugi raz przed czymś, czego nie da się cofnąć
  _ask(label, run, question, kind = "b") {
    let sure = !question;
    const button = el("button", { class: kind, type: "button", onclick: () => {
      if (!sure) { sure = true; button.textContent = question; button.classList.add("danger"); return; }
      sure = !question;
      button.textContent = label;
      button.classList.remove("danger");
      run();
    } }, label);
    return button;
  }

  _slide(label, value, unit, min, max, save, help) {
    const text = (number) => `${label}: ${number} ${unit}`.trim();
    const title = el("span", {}, text(value ?? "–"));
    return el("div", { class: "stack" }, el("label", { class: "stack" }, title, el("input", { type: "range", min, max, value: value ?? min, oninput: (ev) => { title.textContent = text(ev.target.value); }, onchange: (ev) => save(Number(ev.target.value)) })),
      el("div", { class: "scale muted" }, el("span", {}, `${min} ${unit}`.trim()), el("span"), el("span", {}, `${max} ${unit}`.trim())), help && el("span", { class: "muted" }, help));
  }

  _text(label, value, save, help) {
    const field = el("input", { class: "field", value: value ?? "", maxLength: 31, "aria-label": label });
    return el("div", { class: "stack" }, el("span", {}, label), el("div", { class: "save" }, field, el("button", { class: "b", type: "button", onclick: () => save(field.value.trim()) }, t("save"))), help && el("span", { class: "muted" }, help));
  }

  _place(lat, lon, save, home = true) {
    const field = (value, label) => el("input", { class: "field", inputMode: "decimal", value: value ?? "", "aria-label": label, placeholder: label });
    const [a, b] = [field(lat, t("lat")), field(lon, t("lon"))];
    const read = (input) => Number(input.value.trim().replace(",", "."));
    const { latitude, longitude } = this._client.hass.config || {};
    return el("div", { class: "stack" }, el("span", {}, t("position")), el("div", { class: "pair" }, a, b),
      el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => save({ lat: read(a), lon: read(b) }) }, t("savePosition")),
        home && latitude !== undefined && el("button", { class: "b", type: "button", onclick: () => { a.value = latitude.toFixed(5); b.value = longitude.toFixed(5); } }, t("fromHa"))));
  }

  _pick(label, value, options, save, help) {
    const known = options.some(([id]) => String(id) === String(value));
    return el("div", { class: "stack" }, el("label", { class: "stack" }, el("span", {}, label), el("select", { class: "field", onchange: (ev) => save(ev.target.value) },
      [...(known ? [] : [[value ?? "", value ? String(value) : t("unknown")]]), ...options].map(([id, name]) => el("option", { value: id, selected: String(id) === String(value ?? "") }, name)))), help && el("span", { class: "muted" }, help));
  }

  // ---- mój węzeł ----

  _drawMine() {
    const { _info: info } = this, { settings } = this._client.state;
    const note = el("p", { class: "error", role: "alert" }), done = el("p", { class: "muted", role: "status" });
    const send = async (run) => {
      this._mine.classList.add("busy");
      try { await run(); this._drawMine(); this._mine.querySelector("[role=status]").textContent = `${t("saved")} ✓`; } catch (err) { note.textContent = W.problem(err); }
      this._mine.classList.remove("busy");
    };
    const save = (name, value) => send(async () => { this._info = await this._call("node_set", { name, value }); });
    const order = (action) => send(() => this._call("node", { action }));
    const [freq, bw, sf, cr] = info.radio;
    const offBy = Math.abs(info.drift ?? 0);
    this._mine.replaceChildren(...[
      el("h2", {}, t("myNode")),
      el("div", { class: "facts" }, [[t("model"), info.model || "–"], [t("version"), info.version || "–"], [t("key"), info.key], [t("radioSet"), `${num(freq, "MHz")}, ${num(bw, "kHz")}, SF${sf}, CR 4/${cr}`]].map(([name, value]) => el("span", {}, el("span", { class: "muted" }, name), el("b", {}, value)))),
      el("p", { class: "muted" }, t("radioHelp")),
      this._text(t("nodeName"), info.name, (value) => save("name", value), t("nodeNameHelp")),
      this._slide(t("tx"), info.tx, "dBm", 1, info.tx_max || 22, (value) => save("tx", value), t("txHelp")),
      this._place(info.lat, info.lon, (value) => save("position", value)),
      el("label", { class: "row" }, el("span", {}, t("share"), el("span", { class: "muted" }, el("br"), t("shareHelp"))), el("input", { type: "checkbox", class: "sw", checked: info.share, onchange: (ev) => save("share", ev.target.checked) })),
      this._pick(t("auto"), info.auto, [["all", t("autoAll")], ["people", t("autoPeople")], ["none", t("autoNone")], ...(info.auto === "other" ? [["other", t("autoOther")]] : [])], (value) => value !== "other" && save("auto", value), t("autoHelp")),
      el("div", { class: "row" }, el("span", {}, `${t("clock")}: ${info.drift === null ? "–" : offBy < 5 ? t("clockOk") : `${t("clockOff")} ${offBy < 60 ? `${offBy} s` : span(offBy)}`}`), el("button", { class: "b", type: "button", onclick: () => save("clock") }, t("setClock"))),
      el("div", { class: "pills" }, W.advertButton(this._client, (text) => { note.textContent = text; }, this._tag), this._ask(t("reboot"), () => order("reboot"), t("rebootSure"))),
      el("p", { class: "muted" }, t("advertHelp")),
      settings && this._slide(t("offlineAfter"), settings.offline, "min", 1, 60, (value) => send(() => this._client.call("settings", { settings: { offline: value } }))),
      el("p", { class: "muted" }, t("nodeHelp")), done, note].filter(Boolean));
  }

  _drawSignal() {
    this._signal.replaceChildren(el("h2", {}, t("signal")), el("p", { class: "muted" }, t("snr")),
      el("div", { class: "pills" }, [[24, "h24"], [72, "days3"], [168, "days7"]].map(([hours, key]) => el("button", { class: "chip", type: "button", "aria-pressed": String(hours === this._hours), onclick: () => {
        this._hours = hours;
        this._part(this._signal, t("signal"), async () => { this._rows = await this._call("radio", { hours }); this._drawSignal(); });
      } }, t(key)))), el("div", {}, relayRows(this._rows, this._hours)));
  }

  // ---- kontakty ----

  _drawContacts() {
    const kinds = { all: () => true, people: (item) => item.type === 1, relays: (item) => item.type === 2, other: (item) => ![1, 2].includes(item.type) };
    const count = (id) => this._contacts.filter(kinds[id]).length;
    const now = Date.now() / 1000;
    const rows = this._contacts.filter(kinds[this._filter]).filter((item) => item.name.toLowerCase().includes(this._find.toLowerCase())).sort((a, b) => (a.heard || 0) - (b.heard || 0));
    const list = el("div", { class: "people" });
    const remove = el("div", { class: "pills" });
    const status = el("p", { class: "error", role: "alert" });
    const buttons = () => {
      const size = this._chosen.size;
      remove.replaceChildren(...(size ? [this._ask(`${t("removeChosen")} (${size})`, () => this._remove(status), `${t("removeSure")} (${size})`), el("button", { class: "b", type: "button", onclick: () => { this._chosen.clear(); this._drawContacts(); } }, t("clear"))] : []));
    };
    list.replaceChildren(...rows.map((item) => el("label", {}, el("input", { type: "checkbox", disabled: item.own, checked: this._chosen.has(item.key), onchange: (ev) => { if (ev.target.checked) this._chosen.add(item.key); else this._chosen.delete(item.key); buttons(); } }),
      el("span", {}, item.name, el("br"), el("span", { class: "muted" }, [t(TYPES[item.type] || "tOther"), item.heard ? `${t("heard")} ${ago(now - item.heard)}` : t("neverHeard"), item.hops !== null && (item.hops ? W.hopCount(item.hops) : t("direct")), item.own && t("ownRelay")].filter(Boolean).join(" · "))))));
    buttons();
    const field = el("input", { class: "field", type: "search", value: this._find, placeholder: t("findContact"), "aria-label": t("findContact"), onchange: (ev) => { this._find = ev.target.value.trim(); this._drawContacts(); } });
    const old = () => {
      this._chosen.clear();
      // Osób nie zaznaczamy: ktoś może rzadko nadawać, a kontakt jest potrzebny do rozmowy
      for (const item of rows) if (item.type !== 1 && !item.own && now - (item.heard || 0) > this._days * 86400) this._chosen.add(item.key);
      this._drawContacts();
      if (!this._chosen.size) this._contactCard.querySelector("[role=alert]").textContent = t("noOld");
    };
    this._contactCard.replaceChildren(el("h2", {}, t("contacts")),
      el("p", { class: "muted" }, `${t("inNode")}: ${this._contacts.length}${this._info?.max_contacts ? ` / ${this._info.max_contacts}` : ""}. ${t("contactsHelp")}`),
      el("div", { class: "pills" }, [["all", "all"], ["people", "kPeople"], ["relays", "relays"], ["other", "kOther"]].map(([id, name]) => el("button", { class: "chip", type: "button", "aria-pressed": String(id === this._filter), onclick: () => { this._filter = id; this._chosen.clear(); this._drawContacts(); } }, `${t(name)} ${count(id)}`))),
      field, el("div", { class: "save" }, el("select", { class: "field", "aria-label": t("notHeardFor"), onchange: (ev) => { this._days = Number(ev.target.value); } }, [7, 14, 30, 90].map((days) => el("option", { value: days, selected: days === this._days }, `${t("notHeardFor")} ${days} ${t("u_d")}`))), el("button", { class: "b", type: "button", onclick: old }, t("choose"))),
      el("p", { class: "muted" }, t("chooseHelp")),
      rows.length ? list : el("p", { class: "muted" }, t("empty")), remove, status);
  }

  async _remove(status) {
    const keys = [...this._chosen], total = keys.length;
    let done = 0;
    this._contactCard.classList.add("busy");
    try {
      while (keys.length) {
        status.textContent = `${t("removing")} ${total - keys.length} / ${total}`;
        done += await this._call("contacts_remove", { keys: keys.splice(0, 20) });
      }
      this._chosen.clear();
      this._contacts = await this._call("contacts");
      this._drawContacts();
      this._contactCard.querySelector("[role=alert]").textContent = `${t("removed")}: ${done} / ${total}`;
    } catch (err) { status.textContent = W.problem(err); }
    this._contactCard.classList.remove("busy");
  }

  // ---- przekaźniki ----

  _drawRelays() {
    const card = this._relayCard;
    if (!this._relays.length) {
      card.replaceChildren(el("h2", {}, t("relays")), el("p", {}, t("noRelay")), el("ol", { class: "muted" }, ["add1", "add2", "add3"].map((key) => el("li", {}, t(key)))));
      return;
    }
    // Postęp odczytu nie może skasować wpisywanego tekstu
    if (this.shadowRoot.activeElement?.matches("input:not([type=checkbox]):not([type=range])") && card.contains(this.shadowRoot.activeElement)) return;
    const relay = this._relays.find((item) => item.key === this._relay) || this._relays[0];
    this._relay = relay.key;
    const busy = !!this._busy;
    const run = (action, data = {}) => this._run(relay.key, action, data);
    const set = (name) => (value) => run("set", { name, value });
    const { status, neighbours, settings, regions, version } = relay;
    const values = settings?.v || {};
    const title = (key, part, action, label = part ? "refresh" : "readAll2") => el("h3", {}, el("span", {}, t(key), part && el("span", { class: "muted" }, ` · ${stamp(part.t)}`)), el("button", { class: "b", type: "button", onclick: () => run(action) }, t(label)));
    const body = el("div", { class: `parts${busy ? " busy" : ""}` });
    const add = (...parts) => body.append(...parts.filter(Boolean));

    add(title("state", status, "status"));
    if (status) {
      const s = status.v;
      add(el("div", { class: "facts" }, [[t("battery"), num(s.bat && Math.round(s.bat / 10) / 100, "V")], [t("uptime"), s.uptime ? span(s.uptime) : "–"], [t("noise"), num(s.noise_floor, "dBm")], [t("lastSnr"), num(s.last_snr, "dB")], [t("received"), num(s.nb_recv)], [t("sentCount"), num(s.nb_sent)], [t("airtime"), s.uptime ? `${W.decimal(Math.round((s.airtime / s.uptime) * 1000) / 10)} %` : "–"]].map(([name, value]) => el("span", {}, el("span", { class: "muted" }, name), el("b", {}, value)))));
    }
    add(title("neighbours", neighbours, "neighbours"));
    if (neighbours) add(neighbours.v.length ? el("table", {}, neighbours.v.map((row) => el("tr", {}, el("td", {}, row.name), el("td", {}, num(row.snr, "dB")), el("td", { class: "muted" }, ago(row.ago))))) : el("p", { class: "muted" }, t("noNeighbours")));

    add(title("relaySettings", settings, "read"), el("p", { class: "muted" }, t("readHelp")));
    if (version) add(el("p", { class: "muted" }, `${t("version")}: ${version.v}`));
    const intervals = (list, unit) => [[0, t("off")], ...list.map((value) => [value, `${value} ${t(unit)}`])];
    const has = (name) => values[name] !== undefined;
    add(...[
      has("name") && this._text(t("nodeName"), values.name, set("name")),
      has("tx") && this._slide(t("tx"), Number(values.tx), "dBm", 1, 22, set("tx"), t("txHelp")),
      has("repeat") && el("div", { class: "row" }, el("span", {}, `${t("repeat")}: ${t(values.repeat === "on" ? "on" : "off")}`, el("span", { class: "muted" }, el("br"), t("repeatHelp"))), values.repeat === "on" ? this._ask(t("turnOff"), () => run("set", { name: "repeat", value: "off" }), t("repeatSure")) : el("button", { class: "b", type: "button", onclick: () => run("set", { name: "repeat", value: "on" }) }, t("turnOn"))),
      has("flood.advert.interval") && this._pick(t("floodAdvert"), values["flood.advert.interval"], intervals([12, 24, 47, 72, 168], "u_h"), set("flood.advert.interval"), t("floodAdvertHelp")),
      has("advert.interval") && this._pick(t("nearAdvert"), values["advert.interval"], intervals([60, 120, 180, 240], "u_min"), set("advert.interval")),
      has("flood.max") && this._slide(t("floodMax"), Number(values["flood.max"]), "", 0, 64, set("flood.max"), t("floodMaxHelp")),
      has("flood.max.unscoped") && this._slide(t("floodUnscoped"), Number(values["flood.max.unscoped"]), "", 0, 64, set("flood.max.unscoped"), t("floodUnscopedHelp")),
      has("path.hash.mode") && this._pick(t("hash"), values["path.hash.mode"], [[0, t("hash1")], [1, t("hash2")], [2, t("hash3")]], set("path.hash.mode"), t("hashHelp")),
      has("loop.detect") && this._pick(t("loop"), values["loop.detect"], [["off", t("off")], ["minimal", t("loop1")], ["moderate", t("loop2")], ["strict", t("loop3")]], set("loop.detect"), t("loopHelp")),
      has("lat") && has("lon") && this._place(values.lat, values.lon, async (value) => { if (await run("set", { name: "lat", value: value.lat })) await run("set", { name: "lon", value: value.lon }); }, false),
    ].filter(Boolean));

    if (regions) {
      const name = el("input", { class: "field", placeholder: t("regionName"), "aria-label": t("regionName"), maxLength: 30 });
      const change = (region, value) => run("region", { name: region, value });
      add(el("h3", {}, el("span", {}, t("relayRegions"), el("span", { class: "muted" }, ` · ${stamp(regions.t)}`))), el("p", { class: "muted" }, t("relayRegionsHelp")),
        el("div", { class: "lines" }, regions.v.map((item) => el("div", { class: "row" }, el("span", { style: `padding-left:${Math.min(4, item.level) * 14}px` }, item.name === "*" ? t("unscoped") : item.name),
          el("span", { class: "pills" }, item.name !== "*" && this._ask(t("remove"), () => change(item.name, "remove"), t("sureShort"), "link"), el("input", { type: "checkbox", class: "sw", "aria-label": item.name, checked: item.on, onchange: (ev) => change(item.name, ev.target.checked ? "on" : "off") }))))),
        el("div", { class: "save" }, name, el("button", { class: "b", type: "button", onclick: () => name.value.trim() && change(name.value.trim().replace(/^#/, "").toLowerCase(), "add") }, t("add"))));
    }
    add(el("h3", {}, t("orders")), el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => run("advert") }, t("advert")), el("button", { class: "b", type: "button", onclick: () => run("zerohop") }, t("advertNear")), el("button", { class: "b", type: "button", onclick: () => run("clock") }, t("setClock")), el("button", { class: "b", type: "button", onclick: () => run("login") }, t("login")), this._ask(t("rebootRelay"), () => run("reboot"), t("rebootSure"))), el("p", { class: "muted" }, t("loginHelp")));

    this._note = el("p", { class: `note ${this._problem ? "error" : "muted"}`, role: "alert" }, busy ? t("waitingRelay") : this._problem || this._done || "");
    card.replaceChildren(el("h2", {}, t("relays")),
      this._relays.length > 1 ? el("div", { class: "pills" }, this._relays.map((item) => el("button", { class: "chip", type: "button", "aria-pressed": String(item === relay), onclick: () => { this._relay = item.key; this._problem = this._done = ""; this._drawRelays(); } }, item.name))) : el("p", {}, relay.name),
      el("p", { class: "muted" }, `${t("key")} ${relay.key}, ${relay.hops === null ? t("noRoute") : relay.hops ? W.hopCount(relay.hops) : t("direct")}`), this._note, body);
  }

  async _run(key, action, data) {
    if (this._busy) return false;
    this._busy = true;
    this._problem = this._done = "";
    this.shadowRoot.activeElement?.blur();
    this._drawRelays();
    try {
      this._relays = await this._call("relay", { key, action, ...data });
      this._done = `${t(action === "reboot" ? "rebooting" : "doneOk")} ✓`;
    } catch (err) {
      this._problem = err?.code === "refused" ? `${t("e_refused")} ${err.message || ""}` : W.problem(err);
      this._relays = await this._call("relays").catch(() => this._relays);
    }
    this._busy = false;
    this._drawRelays();
    return !this._problem;
  }
}
if (!customElements.get("mesh-radio-chat-node")) customElements.define("mesh-radio-chat-node", Node);
