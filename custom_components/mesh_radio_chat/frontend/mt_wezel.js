// Zakładka „Węzły” dla węzła Meshtastic: stan, węzły w sieci, kanały i wszystkie ustawienia.
// Formularze powstają z opisu, który przysyła serwer, więc nowe ustawienie firmware pojawia się samo.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { named, optionName, optionHelp, MODULES } = await import(`./mt_nazwy.js${V}`);
const { Pomiary } = await import(`./pomiary.js${V}`);
const { finder } = await import(`./slad.js${V}`);
const { t, el } = W;

export const MT_CSS = `
.mt-set{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,auto);gap:4px 16px;align-items:center;padding:11px 0}.mt-set+.mt-set{border-top:1px solid var(--divider-color)}
.mt-set>.ctl{display:flex;align-items:center;gap:8px;justify-content:flex-end;min-width:0}.mt-set .field{min-height:42px;max-width:300px}.mt-set .short{width:110px}.mt-set.wide{grid-template-columns:minmax(0,1fr)}.mt-set.wide>.ctl{justify-content:flex-start;flex-wrap:wrap}.mt-set.wide .field{width:100%;max-width:none}
.mt-set.off{opacity:.55}.mt-new{margin-left:8px;color:var(--primary-color);font-size:13px;white-space:nowrap}
.mt-bar{position:sticky;bottom:8px;z-index:2;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;padding:12px 14px;border:1px solid var(--primary-color);border-radius:12px;background:var(--card-background-color)}.mt-bar.stop{border-color:var(--error-color,#c62828)}.mt-bar>div:first-child{flex:1 1 260px;min-width:0;overflow-wrap:anywhere}
.mt-mod{display:flex;align-items:center;gap:14px;padding:11px 0;border-top:1px solid var(--divider-color)}.mt-mod>button{flex:1;min-width:0;text-align:left;background:none;border:0;padding:4px 0}.mt-mod .arrow{font-size:20px;color:var(--secondary-text-color)}
.mt-slot{border-top:1px solid var(--divider-color);padding:10px 0}.mt-slot:first-child{border:0}.mt-slot>.row{align-items:center}.mt-form{display:flex;flex-direction:column;gap:12px;padding:10px 0 4px}
.mt-way{margin:0;padding-left:22px;display:grid;gap:6px}.mt-pin{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr)) auto;gap:8px;align-items:end;width:100%;padding:8px 0}.mt-pin label{display:flex;flex-direction:column;gap:4px;font-size:13px}
@media (max-width:560px){.mt-set{grid-template-columns:minmax(0,1fr)}.mt-set>.ctl{justify-content:flex-start}.mt-set.flat{grid-template-columns:minmax(0,1fr) auto}.mt-set .field{max-width:none}}
@media (max-width:480px){.mt-log>.row{display:block}.mt-log>.row>:not(:first-child){margin-top:8px}}`;

// [dział, [[tytuł części, ustawienia widoczne od razu]], sekcje protokołu]. Reszta jest pod „Pokaż rzadkie”
const DEPTS = {
  who: [[["mtRole", ["device.role", "device.rebroadcast_mode", "device.node_info_broadcast_secs", "device.tzdef", "device.buzzer_mode", "device.led_heartbeat_disabled"]]], ["device"]],
  radio: [[["mtNet", ["lora.region", "lora.use_preset", "lora.modem_preset", "lora.bandwidth", "lora.spread_factor", "lora.coding_rate", "lora.hop_limit"]], ["mtSend", ["lora.tx_power", "lora.tx_enabled", "lora.sx126x_rx_boosted_gain"]], ["mtOut", ["lora.config_ok_to_mqtt", "lora.ignore_mqtt"]]], ["lora"]],
  place: [[["mtGps", ["position.gps_mode", "position.position_broadcast_secs", "position.position_broadcast_smart_enabled"]]], ["position"]],
  safe: [[["mtKeys", ["security.public_key", "security.private_key", "security.admin_key"]], ["mtAccess", ["security.is_managed", "security.serial_enabled"]]], ["security"]],
  link: [[["mtWifi", ["network.wifi_enabled", "network.wifi_ssid", "network.wifi_psk", "network.eth_enabled"]], ["mtBt", ["bluetooth.enabled", "bluetooth.mode", "bluetooth.fixed_pin"]], ["mtMqtt", ["mqtt.enabled", "mqtt.address", "mqtt.username", "mqtt.password", "mqtt.encryption_enabled", "mqtt.tls_enabled", "mqtt.proxy_to_client_enabled", "mqtt.map_reporting_enabled"]]], ["network", "bluetooth", "mqtt"]],
  screen: [[["mtScreen", ["display.screen_on_secs", "display.auto_screen_carousel_secs", "display.units", "display.flip_screen"]], ["mtPower", ["power.is_power_saving", "power.on_battery_shutdown_after_secs"]]], ["display", "power"]],
};
// Pola, które mają sens tylko przy innym ustawieniu
const NEEDS = {
  "lora.modem_preset": (v) => v("lora.use_preset"), "lora.bandwidth": (v) => !v("lora.use_preset"), "lora.spread_factor": (v) => !v("lora.use_preset"), "lora.coding_rate": (v) => !v("lora.use_preset"),
  "bluetooth.fixed_pin": (v) => v("bluetooth.mode") === "FIXED_PIN",
  "network.ipv4_config.ip": (v) => v("network.address_mode") === "STATIC", "network.ipv4_config.gateway": (v) => v("network.address_mode") === "STATIC", "network.ipv4_config.subnet": (v) => v("network.address_mode") === "STATIC", "network.ipv4_config.dns": (v) => v("network.address_mode") === "STATIC",
};
// Zmiany, po których węzeł może zniknąć z sieci albo z Home Assistanta. link = jak łączy się z nim integracja
const RISKS = [
  ["mtRiskNet", (id) => ["lora.region", "lora.use_preset", "lora.modem_preset", "lora.bandwidth", "lora.spread_factor", "lora.coding_rate", "lora.channel_num", "lora.override_frequency"].includes(id)],
  ["mtRiskTx", (id, value) => id === "lora.tx_enabled" && !value],
  ["mtRiskManaged", (id, value) => id === "security.is_managed" && value],
  ["mtRiskRouter", (id, value) => id === "device.role" && ["ROUTER", "ROUTER_LATE", "ROUTER_CLIENT", "REPEATER"].includes(value)],
  ["mtRiskLink", (id, value, link) => (link === "tcp" && ((["network.wifi_enabled", "network.eth_enabled"].includes(id) && !value) || ["network.wifi_ssid", "network.wifi_psk", "network.address_mode"].includes(id) || id.startsWith("network.ipv4_config."))) || (link === "bluetooth" && ((id === "bluetooth.enabled" && !value) || (["network.wifi_enabled", "network.eth_enabled"].includes(id) && value) || ["bluetooth.mode", "bluetooth.fixed_pin"].includes(id))) || (link === "serial" && ((id === "security.serial_enabled" && !value) || (id === "serial.override_console_serial_port" && value)))],
  ["mtRiskSleep", (id, value) => id === "power.is_power_saving" && value],
];
const PRECISION = [[0, "mtPosNo"], [10, "23 km"], [11, "12 km"], [12, "6 km"], [13, "3 km"], [14, "1,5 km"], [15, "700 m"], [16, "350 m"], [32, "mtPosFull"]];
const same = (one, two) => JSON.stringify(one) === JSON.stringify(two);
const older = (own, need) => { const parts = (text) => String(text).split(".").slice(0, 3).map((part) => parseInt(part, 10) || 0), a = parts(own), b = parts(need); return own && need && (a[0] - b[0] || a[1] - b[1] || a[2] - b[2]) < 0; };
const randomKey = () => btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(32))));
export const spell = (sec) => { for (const [size, unit] of [[86400, "u_d"], [3600, "u_h"], [60, "u_min"]]) if (sec >= (size === 86400 ? 2 * size : size)) return `${W.decimal(Math.round((sec / size) * 10) / 10)} ${t(unit)}`; return ""; };

export class MtNode {
  // page = strona „Węzły”: jej mapa i przyciski z pytaniem
  // far = klucz węzła zarządzanego przez radio, a bez niego własny
  constructor({ client, tag, page, call, far = "" }) {
    Object.assign(this, { client, tag, page, call, far, busy: new Set(), ask: (name, data = {}) => call(name, { ...data, ...(far && { far }) }), changes: {}, rare: new Set(), module: "", info: null, data: null, sort: "heard", find: "", only: "all", slot: null });
    const card = () => el("section", { class: "card" }, el("p", { class: "muted" }, t("loading")));
    this.cards = Object.fromEntries(["state", "nodes", "who", "channels", "radio", "place", "safe", "link", "screen", "modules", "service", "sets", "route"].map((id) => [id, card()]));
    this.measures = new Pomiary({ client, node: tag, mains: () => W.mains(client.state, tag), told: (text) => this.list?.status("measures", text) });
    const c = this.cards;
    this.trial = document.createElement("mesh-radio-chat-trial");
    this.trial.setAttribute("flat", "");
    this.trial.dataset.titled = "";
    const mine = (...rows) => (far ? [] : rows);
    this.list = this.parts(c, mine);
    this.root = this.list.root;
  }

  // Czym różnią się sieci: działy, ostrzeżenia, moduły i to, co jest w środku. Inna sieć podmienia te miejsca
  get depts() { return DEPTS; }
  get risks() { return RISKS; }
  get modules() { return MODULES; }
  switchOf(id) { return `${id}.enabled`; }
  intro(id) { return { radio: "mtRadioHelp", safe: "mtSafeHelp", link: "mtLinkHelp" }[id]; }
  extra(id) { return id === "who" ? this.owner() : id === "place" ? this.spot() : null; }
  parts(c, mine) {
    return W.parts("mt", [["state", t("state"), c.state], ...mine(["measures", t("msTitle"), this.measures.root], ["nodes", t("mtNodes"), c.nodes], ["route", t("drTitle"), c.route], ["trial", t("trTitle"), this.trial]), ["who", t("mtWho"), c.who], ["channels", t("mtChannels"), c.channels], ["radio", t("mtRadio"), c.radio], ["place", t("mtPlace"), c.place], ["safe", t("mtSafe"), c.safe], ["link", t("mtLink"), c.link], ["screen", t("mtScreenPower"), c.screen], ["modules", t("mtModules"), c.modules], ["service", t("mtService"), c.service], ["sets", t("stTitle"), c.sets]], undefined,
      [[t("gView"), ["state", "measures", "nodes"]], [t("gSet"), ["who", "channels", "radio", "place", "safe", "link", "screen", "modules", "service"]], ...mine([t("gTests"), ["route", "trial"]]), [t("gCopies"), ["sets"]]]);
  }

  load() {
    const { page } = this;
    if (this.far) { this.loadFar(); return; }
    this.measures.load();
    this.trial.setup(this.client, this.tag);
    this.list.status("trial", t("mtTrialPick"));
    this.drawRoute();
    this.loadSets();
    page._part(this.cards.state, t("state"), () => this.loadInfo());
    page._part(this.cards.nodes, t("mtNodes"), async () => { this.nodes = await this.call("mt_nodes"); this.drawNodes(); this.drawRoute(); });
    page._part(this.cards.channels, t("mtChannels"), async () => { this.slots = await this.call("mt_channels"); this.drawChannels(); });
    this.loadSettings();
  }

  loadSettings() {
    const { page } = this, all = [...Object.keys(this.depts), "modules"];
    const settings = async () => { const data = await this.call("mt_settings"); this.take(data); };
    settings().then(() => this.drawAll(), (err) => { for (const id of [...all, "service"]) page._part(this.cards[id], this.title(id), async () => { if (!this.data) { if (err) { const wrong = err; err = null; throw wrong; } await settings(); } this.drawAll(); }); });
  }

  // Węzeł wrócił po ponownym uruchomieniu: wartości od nowa, a niezapisane zmiany zostają
  refresh() {
    if (this.far) return;
    this.loadInfo().catch(() => {});
    this.call("mt_settings").then((data) => { this.take(data); this.drawAll(); }).catch(() => {});
    this.call("mt_channels").then((slots) => { this.slots = slots; if (this.slot === null) this.drawChannels(); }).catch(() => {});
  }

  take(data) { this.data = data; this.fields = Object.fromEntries(Object.values(data.fields).flat().map((field) => [field.id, field])); }
  title(id) { return t({ who: "mtWho", radio: "mtRadio", place: "mtPlace", safe: "mtSafe", link: "mtLink", screen: "mtScreenPower", modules: "mtModules", service: "mtService" }[id]); }
  now(id) { return id in this.changes ? this.changes[id] : this.data.values[id]; }

  drawAll() {
    for (const id of Object.keys(this.depts)) this.draw(id);
    this.drawModules();
    this.drawService();
    this.drawSets();
  }

  // ---- węzeł zdalny ----

  // Nic nie pyta radia, dopóki ktoś nie naciśnie „Odczytaj z węzła”
  async loadFar() {
    const { page, cards } = this;
    page._part(cards.state, t("state"), async () => {
      const [nodes, own] = await Promise.all([this.call("mt_nodes"), this.call("mt_settings")]);
      const row = nodes.find((item) => item.key === this.far) || { name: `!${this.far}`, short: "", model: "", role: "", heard: null };
      this.info = { ...row, key: this.far, short: row.short, licensed: false, unmessagable: row.mute, place: row.place, version: "", link: "", can: {} };
      const now = Date.now() / 1000, facts = [[t("model"), row.model || "–"], [t("mtNumber"), `!${this.far}`], [t("mtRoleNow"), row.role || "–"], [t("battery"), row.battery > 100 ? t("mtPowered") : row.battery === null || row.battery === undefined ? "–" : `${row.battery} %`], [t("heard"), row.heard ? `${spell(now - row.heard) || t("nwJust")} ${now - row.heard < 60 ? "" : t("ago")}`.trim() : "–"], [t("mtHops"), row.hops ?? "–"]];
      const key = own.values["security.public_key"];
      cards.state.replaceChildren(el("h2", {}, t("state")), el("p", { class: "muted" }, `${t("mtFarBy")} ${W.nodeName(this.client.state, this.tag)}. ${t("mtFarHelp")}`), el("div", { class: "facts" }, facts.map(([name, value]) => el("span", {}, el("span", { class: "muted" }, name), el("b", {}, value)))),
        W.part(t("mtFarKey"), el("p", { class: "muted" }, t("mtFarKeyHelp")), el("div", { class: "save" }, el("input", { class: "field", readOnly: true, value: key, "aria-label": t("mtFarKey") }), this.copier(key))));
      this.list.status("state", row.heard ? `${t("heard")} ${now - row.heard < 60 ? t("nwJust") : `${spell(now - row.heard)} ${t("ago")}`}` : t("neverHeard"), "");
      this.take(await this.ask("mt_settings"));
      this.slots = await this.ask("mt_channels");
      this.drawAll();
      this.drawChannels();
      this.loadSets();
    });
  }

  copier(text) { return el("button", { class: "b", type: "button", onclick: (ev) => { const button = ev.currentTarget; W.copy(text, button).then(() => setTimeout(() => { button.textContent = t("copyMsg"); }, 2000)); } }, t("copyMsg")); }

  unread(sections) { return this.far ? sections.filter((name) => !(name in this.data.read)) : []; }

  // Działy po kolei, bo każdy to osobne pytanie przez radio
  async read(sections, again, status, problem) {
    if (this.busy.size) return;
    for (const name of sections) this.busy.add(name);
    try {
      for (const [index, name] of sections.entries()) {
        status.textContent = this.far ? `${t("mtReading")} ${index + 1} / ${sections.length}…` : t("loading");
        this.take(await this.ask("mt_settings", { read: [name] }));
      }
      this.busy.clear();
      this.drawAll();
    } catch (err) { this.busy.clear(); problem.textContent = W.problem(err); status.textContent = ""; again?.(); }
  }

  reader(sections, text = "mtReadHelp") {
    const status = el("span", { class: "muted", role: "status" }), problem = el("p", { class: "error", role: "alert" });
    const button = el("button", { class: "go", type: "button", onclick: () => { button.disabled = true; this.read(sections, () => { button.disabled = false; }, status, problem).then(() => { button.disabled = false; }); } }, t("mtRead"));
    return [el("p", { class: "muted" }, t(text)), el("div", { class: "pills" }, button, status), problem];
  }

  // ---- trasa ----

  drawRoute(target = this.goal) {
    const card = this.cards.route, nodes = (this.nodes || []).filter((row) => !row.ignored).sort((a, b) => (b.heard || 0) - (a.heard || 0)), now = Date.now() / 1000;
    this.goal = target;
    const about = (row) => [row.heard ? `${t("heard")} ${spell(now - row.heard) || t("nwJust")}${now - row.heard < 60 ? "" : ` ${t("ago")}`}` : t("neverHeard"), row.hops !== null && row.hops !== undefined && (row.hops ? W.hopCount(row.hops) : t("direct"))].filter(Boolean).join(" · ");
    if (!this.finder || !card.contains(this.finder.root)) {
      this.finder = finder({ label: t("mtRouteTo"), about, pick: (row) => this.drawRoute(row) });
      this.way = el("div", { class: "stack", style: "gap:12px" });
      card.replaceChildren(el("h2", {}, t("drTitle")), el("p", { class: "muted" }, t("mtRouteHelp")), el("span", {}, t("mtRouteTo")), this.finder.root, this.way);
    }
    this.finder.update({ rows: nodes, chosen: target?.key || "" });
    this.list.status("route", target ? target.name : t("mtRoutePick"));
    if (!target) { this.way.replaceChildren(); return; }
    const status = el("span", { class: "muted", role: "status" }), problem = el("p", { class: "error", role: "alert" }), result = el("div", { class: "stack", style: "gap:12px" });
    const line = (title, steps) => W.part(t(title), el("ol", { class: "mt-way" }, steps.map((step, index) => el("li", {}, el("b", {}, step.name), index > 0 && el("span", {}, " ", step.snr === null ? el("span", { class: "muted" }, t("mtNoSignal")) : W.snr(step.snr, this.client.state, this.tag, ""))))));
    const go = el("button", { class: "go", type: "button", onclick: async () => {
      go.disabled = true;
      problem.textContent = "";
      status.textContent = t("mtTracing");
      try {
        const way = await this.call("mt_trace", { key: target.key });
        const legs = [...way.there, ...(way.back || [])].map((step) => step.snr).filter((snr) => snr !== null);
        result.replaceChildren(line("mtThere", way.there), way.back ? line("mtBack", way.back) : el("p", { class: "muted" }, t("mtNoBack")), legs.length > 1 && el("p", {}, `${t("mtWeakest")}: ${W.decimal(Math.min(...legs))} dB`) || "");
      } catch (err) { problem.textContent = W.problem(err); }
      status.textContent = "";
      setTimeout(() => { go.disabled = false; }, 30000);
    } }, t("drTitle"));
    this.way.replaceChildren(el("div", { class: "pills" }, el("b", {}, target.name), go, status), problem, result);
  }

  // ---- zestawy ----

  async loadSets() { try { this.sets = await this.ask("mt_sets"); } catch (err) { this.sets = []; } this.drawSets(); }

  drawSets(problem = "") {
    if (!this.sets || !this.data) return;
    const card = this.cards.sets, name = el("input", { class: "field", maxLength: 40, placeholder: t("mtSetHint"), "aria-label": t("stName") }), error = el("p", { class: "error", role: "alert" }, problem);
    const act = async (data) => { try { this.sets = await this.ask("mt_sets", data); this.drawSets(); } catch (err) { error.textContent = W.problem(err); } };
    const differs = (row) => Object.entries(row.values).filter(([id, value]) => this.fields[id] && id in this.data.values && !same(value, this.data.values[id]));
    const show = (field, value) => (field.many && field.kind === "int" && Array.isArray(value) && value.length < 7 ? value.join(", ") || "–" : field.many || field.kind === "flags" ? (Array.isArray(value) ? String(value.length) : String(value)) : field.kind === "bool" ? t(value ? "on" : "off") : value === "" ? "–" : typeof value === "number" ? W.decimal(value) : value);
    const label = (id) => {
      if (this.fields[id]) return named(this.fields[id], W.locale()).name;
      if (id.startsWith("channel:")) return `${t("lgSlot")} ${Number(id.slice(8)) + 1}`;
      return { owner: t("nodeName"), position: t("sPosition"), "text:canned": t("mtCanned"), "text:ringtone": t("mtRing") }[id] || id;
    };
    const value = (id, now) => (now === null || now === undefined || now === "" ? "–" : this.fields[id] ? show(this.fields[id], now) : Array.isArray(now) ? now.map((part) => Number(part).toFixed(3)).join(", ") : String(now));
    const before = ({ changes = [] }) => W.before(changes.map(({ name: id }) => label(id)));
    const line = (row) => {
      const open = this.openSet === row.id, rows = differs(row), title = row.auto ? before(row) : row.name;
      return el("div", { class: "mt-slot mt-log" }, el("div", { class: "row" }, el("span", {}, el("b", {}, title), el("br"), el("span", { class: "muted" }, `${row.by ? `${row.by}, ` : ""}${W.when(row.at)}${W.sameDay(row.at, Date.now() / 1000) ? "" : ` ${W.clock(row.at)}`} · ${rows.length ? `${t("mtDiffers")}: ${rows.length}` : t("mtSame")}`), row.auto && W.changed(row.changes, label, value)), el("button", { class: "b", type: "button", "aria-expanded": String(open), "aria-label": `${t("mtCompare")}: ${title}`, onclick: () => { this.openSet = open ? "" : row.id; this.drawSets(); } }, t(open ? "close" : "mtCompare"))),
        open && el("div", { class: "mt-form" }, rows.length > 0 && el("table", {}, rows.map(([id, value]) => el("tr", {}, el("td", {}, named(this.fields[id], W.locale()).name, " ", W.raw(id)), el("td", {}, show(this.fields[id], this.data.values[id])), el("td", {}, el("b", {}, show(this.fields[id], value)))))),
          el("div", { class: "pills" }, rows.length > 0 && el("button", { class: "b", type: "button", onclick: () => { for (const [id, value] of rows) if (!this.fields[id].fixed) this.changes[id] = value; this.restoring = true; this.drawAll(); card.scrollIntoView({ block: "nearest" }); } }, t("mtSetBack")), this.page._ask(t("remove"), () => act({ action: "remove", set_id: row.id }), t("sure")))));
    };
    const every = Object.keys(this.data.fields);
    card.replaceChildren(...[el("h2", {}, t("stTitle")), el("p", { class: "muted" }, t("mtSetsHelp")), el("div", { class: "save" }, name, el("button", { class: "b", type: "button", onclick: () => act({ action: "add", name: name.value }) }, t("mtSetSave"))), error,
      el("div", {}, this.sets.filter((row) => !row.auto).map(line)), W.part(t("lgTitle"), el("p", { class: "muted" }, t("lgHelp")), this.sets.some((row) => row.auto) ? el("div", {}, this.sets.filter((row) => row.auto).map(line)) : el("p", { class: "muted" }, t("lgEmpty"))), this.restoring && Object.keys(this.changes).length > 0 && this.bar(every, () => this.drawAll())].filter(Boolean));
    this.list.status("sets", `${t("mtSetsCount")}: ${this.sets.filter((row) => !row.auto).length}`);
  }

  // ---- stan ----

  async loadInfo() { this.info = await this.call("node_info"); this.drawState(); if (this.data) this.draw("who"); }

  drawState() {
    const { info, cards: { state: card } } = this, num = (value, unit = "") => (value === null || value === undefined ? "–" : `${W.decimal(Math.round(value * 100) / 100)}${unit && ` ${unit}`}`);
    const node = this.client.state.nodes.find((item) => item.tag === this.tag), down = node?.online === false, powered = info.battery > 100;
    const facts = [[t("model"), info.model || "–"], [t("version"), info.version || "–"], [t("mtNumber"), `!${info.key}`], [t("mtRoleNow"), info.role], [t("battery"), powered ? t("mtPowered") : num(info.battery, "%")], [t("mtVoltage"), num(info.voltage, "V")], [t("mtBusy"), num(info.busy, "%")], [t("mtAir"), num(info.air, "%")], [t("uptime"), info.uptime ? spell(info.uptime) || `${info.uptime} s` : "–"]];
    card.replaceChildren(...[el("h2", {}, t("state")), down && el("div", { class: "soft" }, el("b", {}, `${t("node1")} ${info.name} ${t("nodeDown")}`)),
      el("div", { class: "facts" }, facts.map(([name, value]) => el("span", {}, el("span", { class: "muted" }, name), el("b", {}, value)))),
      info.busy > 25 && el("div", { class: "soft" }, t("mtBusyHigh")), el("p", { class: "muted" }, t("mtOneClient"))].filter(Boolean));
    this.list.status("state", down ? t("offline") : [info.model, info.version].filter(Boolean).join(", "), down ? "bad" : "ok");
  }

  // ---- węzły w sieci ----

  drawNodes(problem = "") {
    const { cards: { nodes: card }, nodes } = this, now = Date.now() / 1000;
    const only = { all: () => true, favourite: (row) => row.favourite, direct: (row) => row.hops === 0 && !row.internet, ignored: (row) => row.ignored };
    const sorts = { heard: (a, b) => (b.heard || 0) - (a.heard || 0), name: (a, b) => a.name.localeCompare(b.name), hops: (a, b) => (a.hops ?? 99) - (b.hops ?? 99) || (b.heard || 0) - (a.heard || 0), near: (a, b) => (a.km ?? Infinity) - (b.km ?? Infinity) };
    const ago = (sec) => (sec ? `${t("heard")} ${now - sec < 60 ? t("nwJust") : `${spell(now - sec)} ${t("ago")}`}` : t("neverHeard"));
    const find = this.find.toLowerCase(), rows = nodes.filter(only[this.only]).filter((row) => `${row.name} ${row.short} ${row.key}`.toLowerCase().includes(find)).sort((a, b) => b.favourite - a.favourite || sorts[this.sort](a, b));
    const status = el("p", { class: "error", role: "alert" }, problem);
    const act = async (button, row, action) => {
      button.disabled = true;
      try { this.nodes = await this.call("mt_node", { key: row.key, action }); this.drawNodes(); } catch (err) { status.textContent = W.problem(err); button.disabled = false; }
    };
    const button = (row, name, action) => el("button", { class: "b", type: "button", onclick: (ev) => act(ev.currentTarget, row, action) }, t(name));
    const line = (row) => [row.short, ago(row.heard), row.internet ? t("viaNet") : row.hops === null || row.hops === undefined ? null : row.hops ? W.hopCount(row.hops) : t("direct"), row.km !== null && W.distance(["line", row.km]), row.ignored && t("mtIgnored")].filter(Boolean).join(" · ");
    const list = el("div", { class: "people" }, rows.slice(0, 300).map((row) => {
      const open = this.opened === row.key;
      const more = el("button", { class: "more", type: "button", "aria-expanded": String(open), "aria-label": `${t("ctMore")}: ${row.name}`, onclick: () => { const top = list.scrollTop; this.opened = open ? "" : row.key; this.drawNodes(); const fresh = card.querySelector(".people"); if (fresh) fresh.scrollTop = top; } }, open ? "▴" : "▾");
      const drop = this.page._ask(t("mtForget"), () => act(drop, row, "remove"), t("mtForgetSure"));
      const handled = this.client.state.nodes.find((item) => item.tag === this.tag)?.far?.some((item) => item.key === row.key);
      const facts = [`!${row.key}`, row.model, row.role, row.battery !== null && row.battery !== undefined && `${t("battery")} ${row.battery > 100 ? t("mtPowered") : `${row.battery} %`}`, t(row.secure ? "mtSecure" : "mtNotSecure"), row.mute && t("mtMute")].filter(Boolean).join(" · ");
      return el("div", { class: "person" }, el("div", { class: "line heard" }, el("span", {}, row.favourite && "★ ", row.name, el("br"), el("span", { class: "muted" }, line(row))), row.snr !== null ? W.snr(row.snr, this.client.state, this.tag, "") : el("span"), more),
        open && el("div", { class: "about" }, el("p", { class: "muted" }, facts), el("div", { class: "pills" }, button(row, row.favourite ? "mtPlain" : "mtFavourite", row.favourite ? "plain" : "favourite"), button(row, row.ignored ? "mtListen" : "mtIgnore", row.ignored ? "listen" : "ignore"), button(row, "mtAskPlace", "position"), button(row, "mtAskState", "telemetry"), el("button", { class: "b", type: "button", onclick: () => { this.drawRoute(row); this.list.show("route"); } }, t("drTitle")), !handled && el("button", { class: "b", type: "button", onclick: () => this.page._manage(this.tag, row.key, true).catch((err) => { status.textContent = W.problem(err); }) }, t("mtManage")), drop)));
    }));
    const field = el("input", { class: "field", type: "search", value: this.find, placeholder: t("findContact"), "aria-label": t("findContact"), onchange: (ev) => { this.find = ev.target.value.trim(); this.drawNodes(); } });
    const sort = el("label", { class: "sort" }, `${t("ctSort")}:`, el("select", { class: "field", onchange: (ev) => { this.sort = ev.target.value; this.drawNodes(); } }, [["heard", "mtSortHeard"], ["hops", "mtSortHops"], ["near", "mtSortNear"], ["name", "mtSortName"]].map(([id, name]) => el("option", { value: id, selected: id === this.sort }, t(name)))));
    card.replaceChildren(el("h2", {}, t("mtNodes")), el("p", { class: "muted" }, t("mtNodesHelp")),
      el("div", { class: "pills" }, [["all", "all"], ["favourite", "mtFavourites"], ["direct", "mtDirect"], ["ignored", "mtIgnoredMany"]].map(([id, name]) => el("button", { class: "chip", type: "button", "aria-pressed": String(id === this.only), onclick: () => { this.only = id; this.drawNodes(); } }, `${t(name)} ${nodes.filter(only[id]).length}`))),
      el("div", { class: "find" }, field, sort), rows.length ? list : el("p", { class: "muted" }, t("empty")), status);
    this.list.status("nodes", `${nodes.length}, ${t("mtFavourites").toLowerCase()}: ${nodes.filter(only.favourite).length}`);
  }

  // ---- kanały ----

  drawChannels(problem = "", done = "") {
    if (this.far && !this.slots.length) {
      const status = el("span", { class: "muted", role: "status" }), wrong = el("p", { class: "error", role: "alert" });
      const button = el("button", { class: "go", type: "button", onclick: async () => { button.disabled = true; status.textContent = `${t("mtReading")}…`; try { this.slots = await this.ask("mt_channels", { read: true }); this.drawChannels(); } catch (err) { wrong.textContent = W.problem(err); status.textContent = ""; button.disabled = false; } } }, t("mtRead"));
      this.cards.channels.replaceChildren(el("h2", {}, t("mtChannels")), el("p", { class: "muted" }, t("mtReadHelp")), el("div", { class: "pills" }, button, status), wrong);
      this.list.status("channels", t("notRead"));
      return;
    }
    const { cards: { channels: card }, slots } = this, used = slots.filter((slot) => slot.used), free = slots.find((slot) => !slot.used);
    const kind = (slot) => t(slot.closed ? "mtKeyOwn" : slot.key === "none" ? "mtKeyNone" : "mtKeyKnown");
    const flow = (slot) => [kind(slot), slot.main && t("mtMain"), slot.up && t("mtUp"), slot.down && t("mtDown"), slot.precision > 0 && t("mtPosOn")].filter(Boolean).join(" · ");
    const row = (slot) => el("div", { class: "mt-slot" }, el("div", { class: "row" }, el("span", {}, el("b", {}, slot.shown), el("br"), el("span", { class: "muted" }, flow(slot))), el("button", { class: "b", type: "button", "aria-expanded": String(this.slot === slot.index), "aria-label": `${t("mtChange")}: ${slot.shown}`, onclick: () => { this.slot = this.slot === slot.index ? null : slot.index; this.drawChannels(); } }, t(this.slot === slot.index ? "close" : "mtChange"))),
      this.slot === slot.index && this.channelForm(slot));
    const fresh = free && this.slot === free.index;
    card.replaceChildren(el("h2", {}, t("mtChannels")), el("p", { class: "muted" }, t("mtChannelsHelp")), el("div", {}, used.map(row), fresh && el("div", { class: "mt-slot" }, el("b", {}, t("mtNewChannel")), this.channelForm(free))),
      el("div", { class: "pills" }, !fresh && el("button", { class: "b", type: "button", disabled: !free, onclick: () => { this.slot = free.index; this.drawChannels(); } }, free ? t("mtAddChannel") : t("mtNoSlot"))),
      el("p", { class: "muted", role: "status" }, done), el("p", { class: "error", role: "alert" }, problem));
    this.list.status("channels", `${used.length} ${t("ndOf")} ${slots.length} ${t("ndPlaces")}`);
  }

  channelForm(slot) {
    const name = el("input", { class: "field", value: slot.name, maxLength: 11, placeholder: slot.main ? slot.shown : "", "aria-label": t("mtChannelName") });
    const key = el("select", { class: "field", "aria-label": t("mtKey") }, [...(slot.used ? [["", "mtKeyKeep"]] : []), ["own", "mtKeySecret"], ["default", "mtKeyPublic"]].map(([id, text]) => el("option", { value: id }, t(text))));
    const secret = el("input", { class: "field", value: "", autocomplete: "off", spellcheck: false, "aria-label": t("mtKeyField"), placeholder: t("mtKeyField") });
    const box = el("div", { class: "stack" }, el("div", { class: "save" }, secret, el("button", { class: "b", type: "button", onclick: () => { secret.value = randomKey(); } }, t("mtKeyMake"))), el("span", { class: "muted" }, t("mtKeyHelp")));
    const known = el("p", { class: "soft" }, t("mtKeyWarn"));
    const turn = () => { box.hidden = key.value !== "own"; known.hidden = key.value !== "default"; };
    key.addEventListener("change", turn);
    if (!slot.used) secret.value = randomKey();
    turn();
    const flag = (on, label, help) => { const input = el("input", { type: "checkbox", class: "sw", checked: on }); return [input, el("label", { class: "row" }, el("span", {}, t(label), el("span", { class: "muted" }, el("br"), t(help))), input)]; };
    const [up, upRow] = flag(slot.up, "mtUpload", "mtUploadHelp"), [down, downRow] = flag(slot.down, "mtDownload", "mtDownloadHelp");
    const near = PRECISION.some(([bits]) => bits === slot.precision) ? PRECISION : [...PRECISION, [slot.precision, `${slot.precision} bit`]];
    const precision = el("select", { class: "field", "aria-label": t("mtPrecision") }, near.map(([bits, text]) => el("option", { value: bits, selected: bits === slot.precision }, text.startsWith("mt") ? t(text) : `${t("mtPosAbout")} ${text}`)));
    const history = el("input", { type: "checkbox" });
    const send = async (button, data) => {
      button.disabled = true;
      try { this.slots = await this.ask("mt_channels", { index: slot.index, ...data }); this.slot = null; this.drawChannels("", `${t("saved")} ✓`); } catch (err) { this.cards.channels.querySelector("[role=alert]").textContent = W.problem(err); button.disabled = false; }
    };
    const save = el("button", { class: "go", type: "button", onclick: () => send(save, { change: { name: name.value.trim(), up: up.checked, down: down.checked, precision: Number(precision.value), ...(key.value && { key: key.value }), ...(key.value === "own" && { secret: secret.value.trim() }) } }) }, t("mtSaveNode"));
    const drop = slot.used && !slot.main && this.page._ask(t("mtDrop"), () => send(drop, { history: history.checked }), t("mtDropSure"));
    return el("div", { class: "mt-form" }, el("label", { class: "stack" }, el("span", {}, t("mtChannelName")), name, el("span", { class: "muted" }, t(slot.main ? "mtMainName" : "mtChannelNameHelp"))), el("label", { class: "stack" }, el("span", {}, t("mtKey")), key), box, known,
      el("label", { class: "stack" }, el("span", {}, t("mtPrecision")), precision, el("span", { class: "muted" }, t("mtPrecisionHelp"))), upRow, downRow,
      el("div", { class: "pills" }, save, drop), drop && el("label", { class: "row", style: "justify-content:flex-start" }, history, el("span", {}, t("mtDropHistory"))));
  }

  // ---- ustawienia ----

  // Zmiana zostaje w przeglądarce do naciśnięcia „Zapisz w węźle”
  set(id, value, again) {
    const before = this.data.values[id];
    if (same(value, before)) delete this.changes[id]; else this.changes[id] = value;
    again();
  }

  control(field, again) {
    const value = this.now(field.id), { name } = named(field, W.locale()), label = { "aria-label": name };
    const set = (next) => this.set(field.id, next, again);
    if (field.id === "security.private_key") return el("span", { class: "muted" }, t(value ? "mtKeyThere" : "mtKeyGone"));
    if (field.fixed) return el("div", { class: "save", style: "width:100%" }, el("input", { class: "field", readOnly: true, value: value || "–", ...label }), this.copier(value));
    if (field.kind === "rows") return this.rows(field, value, set);
    if (field.many) {
      const hex = field.id === "lora.ignore_incoming", shown = value.map((item) => (hex ? `!${item.toString(16).padStart(8, "0")}` : String(item)));
      return el("textarea", { class: "field", rows: 3, spellcheck: false, value: shown.join("\n"), ...label, onchange: (ev) => set(ev.target.value.split(/[\s,]+/).filter(Boolean).map((item) => (field.kind === "bytes" ? item : hex ? parseInt(item.replace("!", ""), 16) : Number(item)))) });
    }
    if (field.secret) {
      const typed = typeof value !== "boolean";
      return el("div", { class: "save", style: "width:100%" }, el("input", { class: "field", type: "password", autocomplete: "new-password", value: typed ? String(value) : "", placeholder: t(field.texts ? "cmSecret" : value === true ? "mtSecretSet" : "mtSecretNone"), ...label, onchange: (ev) => { const next = field.kind === "int" ? Number(ev.target.value) : ev.target.value; if (ev.target.value) set(next); else { delete this.changes[field.id]; again(); } } }),
        value === true && field.kind === "text" && el("button", { class: "b", type: "button", onclick: () => set("") }, t("mtSecretDrop")));
    }
    if (field.kind === "bool") return el("input", { type: "checkbox", class: "sw", checked: !!value, ...label, onchange: (ev) => set(ev.target.checked) });
    if (field.kind === "flags") return el("div", { class: "pills" }, field.options.map((option) => el("label", { class: "pick" }, el("input", { type: "checkbox", checked: !!(value & option.bit), onchange: (ev) => set(ev.target.checked ? value | option.bit : value & ~option.bit) }), optionName(field, option, W.locale()))));
    if (field.kind === "enum") {
      const options = field.options.filter((option) => !option.old || option.id === value);
      return el("select", { class: "field", ...label, onchange: (ev) => set(ev.target.value) }, options.some((option) => option.id === value) ? null : el("option", { value, selected: true }, value), options.map((option) => el("option", { value: option.id, selected: option.id === value }, optionName(field, option, W.locale()))));
    }
    if (field.kind === "int" || field.kind === "float") return [el("input", { class: "field short", inputMode: "decimal", value: W.locale() === "pl" ? String(value).replace(".", ",") : String(value), ...label, onchange: (ev) => set(Number(ev.target.value.trim().replace(",", "."))) }), field.unit && el("span", {}, field.unit)];
    return el("input", { class: "field", value: value ?? "", maxLength: field.size || 200, spellcheck: false, autocomplete: "off", ...label, onchange: (ev) => set(ev.target.value.trim()) });
  }

  // Lista złożonych pozycji, na przykład pinów płytki
  rows(field, value, set) {
    const blank = Object.fromEntries(field.fields.map((item) => [item.id.split(".").at(-1), item.kind === "enum" ? item.options[0].id : item.kind === "text" ? "" : 0]));
    return el("div", { style: "width:100%" }, value.map((row, index) => el("div", { class: "mt-pin" }, field.fields.map((item) => {
      const key = item.id.split(".").at(-1), { name } = named(item, W.locale()), put = (next) => set(value.map((old, place) => (place === index ? { ...old, [key]: next } : old)));
      return el("label", {}, name, item.kind === "enum" ? el("select", { class: "field", onchange: (ev) => put(ev.target.value) }, item.options.map((option) => el("option", { value: option.id, selected: option.id === row[key] }, optionName(item, option, W.locale())))) : el("input", { class: "field", value: row[key], onchange: (ev) => put(item.kind === "text" ? ev.target.value.trim() : Number(ev.target.value)) }));
    }), el("button", { class: "b", type: "button", "aria-label": `${t("remove")} ${index + 1}`, onclick: () => set(value.filter((_, place) => place !== index)) }, "✕"))),
    value.length < field.many && el("button", { class: "b", type: "button", onclick: () => set([...value, blank]) }, t("mtAddRow")));
  }

  line(field, again) {
    const { name, help } = named(field, W.locale()), value = this.now(field.id), late = older(this.info?.version, field.since);
    const chosen = field.kind === "enum" && field.options.find((option) => option.id === value), about = chosen && optionHelp(field, chosen, W.locale());
    const time = field.unit === "s" && value >= 120 ? `${W.decimal(value)} s = ${spell(value).replace(/\.$/, "")}.` : "", range = field.max !== undefined && field.min !== undefined ? `${t("mtRange")} ${W.decimal(field.min)}–${W.decimal(field.max)}.` : "";
    const wide = field.many || field.secret || field.fixed || field.kind === "rows" || field.kind === "flags" || (field.kind === "text" && !field.secret && field.size > 40);
    return el("div", { class: `mt-set${wide ? " wide" : ""}${field.kind === "bool" ? " flat" : ""}${late ? " off" : ""}` }, el("div", {}, el("b", { class: "nm" }, name), " ", W.raw(field.id.split(".").slice(1).join(".")), field.id in this.changes && el("span", { class: "mt-new" }, `● ${t("mtChanged")}`),
      (help || about || time || range || late) && el("div", { class: "muted" }, [late && `${t("mtSince")} ${field.since}.`, help, about, range, time].filter(Boolean).join(" "))), el("div", { class: "ctl" }, this.control(field, again)));
  }

  // Ustawienia jednego działu: najczęstsze w częściach, reszta pod przyciskiem, a na dole pasek ze zmianami
  form(key, groups, sections, again) {
    const shown = new Set(groups.flatMap(([, ids]) => ids)), fits = (id) => this.fields[id] && (!NEEDS[id] || NEEDS[id]((other) => this.now(other)));
    const rest = sections.flatMap((section) => this.data.fields[section] || []).filter((field) => !shown.has(field.id) && field.id !== "position.fixed_position" && fits(field.id)), open = this.rare.has(key);
    const parts = groups.map(([title, ids]) => [title, ids.filter(fits)]).filter(([, ids]) => ids.length).map(([title, ids]) => W.part(t(title), el("div", {}, ids.map((id) => this.line(this.fields[id], again)))));
    return [...parts, rest.length > 0 && el("button", { class: "link fold", type: "button", style: "align-self:flex-start", "aria-expanded": String(open), onclick: () => { if (open) this.rare.delete(key); else this.rare.add(key); again(); } }, `${t(open ? "mtRareHide" : "mtRare")} (${rest.length})`),
      open && W.part(t("mtRareTitle"), el("div", {}, rest.map((field) => this.line(field, again)))), this.bar(sections, again)].filter(Boolean);
  }

  mine(sections) { return Object.keys(this.changes).filter((id) => sections.includes(id.split(".")[0])); }

  bar(sections, again) {
    const ids = this.mine(sections);
    if (!ids.length) return el("p", { class: "muted", role: "status" }, this.told === sections[0] ? `${t("saved")} ✓` : "");
    const risks = this.risks.filter(([, test]) => ids.some((id) => test(id, this.changes[id], this.info?.link))).map(([text]) => t(text));
    const brief = (id, value) => { const field = this.fields[id]; return field.secret || field.many ? "…" : field.kind === "bool" ? t(value ? "on" : "off") : value === "" ? "–" : field.kind === "flags" ? "…" : typeof value === "number" ? W.decimal(value) : value; };
    const list = ids.map((id) => `${named(this.fields[id], W.locale()).name}: ${brief(id, this.data.values[id])} → ${brief(id, this.changes[id])}`).join("; ");
    const error = el("div", { class: "error", role: "alert" }, this.wrong || "");
    const run = async () => {
      const box = save.closest(".mt-bar");
      box.classList.add("busy");
      for (const button of box.querySelectorAll("button")) button.disabled = true;
      try {
        const sent = Object.fromEntries(ids.map((id) => [id, this.changes[id]]));
        this.take(await this.ask("mt_settings", { changes: sent }));
        for (const id of ids) delete this.changes[id];
        this.restoring = false;
        this.told = sections[0];
        again();
        this.told = "";
        if (!this.far) this.loadInfo().catch(() => {});
        this.loadSets();
      } catch (err) {
        const names = ["bad_value", "cm_refused"].includes(err?.code) ? String(err.message).split(", ").filter((id) => this.fields[id]).map((id) => named(this.fields[id], W.locale()).name).join(", ") : "";
        error.textContent = `${names && `${names}: `}${W.problem(err)}`;
        if (err?.code === "cm_refused") {
          // Pozostałe zmiany węzeł przyjął, więc na pasku zostają tylko odrzucone
          this.wrong = error.textContent;
          const data = await this.ask("mt_settings").catch(() => null);
          if (data) { this.take(data); for (const id of ids) if (same(this.changes[id], data.values[id])) delete this.changes[id]; again(); this.loadSets(); this.wrong = ""; return; }
        }
        box.classList.remove("busy");
        for (const button of box.querySelectorAll("button")) button.disabled = false;
      }
    };
    const save = this.page._ask(t("mtSaveNode"), run, risks.length ? t("mtSaveSure") : undefined, "go");
    return el("div", { class: `mt-bar${risks.length ? " stop" : ""}` }, el("div", {}, el("b", {}, `${t("mtChanges")}: ${ids.length}.`), ` ${list}.`, risks.map((text) => el("div", { class: "danger" }, text)), el("div", { class: "muted" }, t(this.saving || "mtRestart")), error),
      el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => { for (const id of ids) delete this.changes[id]; again(); } }, t("mtUndo")), save));
  }

  // Po zmianie dział rysuje się od nowa, więc kursor wraca do tego samego pola
  redraw(card, build) {
    const root = card.getRootNode(), focus = root.activeElement?.getAttribute?.("aria-label"), here = focus && card.contains(root.activeElement);
    card.replaceChildren(...build().filter(Boolean));
    if (here) [...card.querySelectorAll("[aria-label]")].find((item) => item.getAttribute("aria-label") === focus)?.focus({ preventScroll: true });
  }

  draw(id) {
    const [groups, sections] = this.depts[id], again = () => { this.draw(id); this.drawSets(); }, missing = this.unread(sections);
    if (missing.length) {
      this.cards[id].replaceChildren(el("h2", {}, this.title(id)), id === "who" && this.extra(id) || "", ...this.reader(missing));
      this.list.status(id, t("notRead"));
      return;
    }
    const intro = this.intro(id);
    this.redraw(this.cards[id], () => [el("h2", {}, this.title(id)), intro && el("p", { class: "muted" }, t(intro)), this.extra(id), ...this.form(id, groups, sections, again)]);
    const changed = this.mine(sections).length;
    this.list.status(id, changed ? `${t("mtChanges")}: ${changed}` : this.brief(id, (name) => this.data.values[name]) || "", changed ? "warn" : "");
  }

  brief(id, v) {
    return { who: () => `${this.info?.name || ""}${this.info?.short ? ` (${this.info.short})` : ""}, ${v("device.role")}`, radio: () => `${v("lora.region")}, ${v("lora.use_preset") ? v("lora.modem_preset") : `SF${v("lora.spread_factor")}`}, ${W.hopCount(v("lora.hop_limit"))}`, place: () => t(v("position.fixed_position") ? "mtPlaceFixed" : v("position.gps_mode") === "ENABLED" ? "mtPlaceGps" : "ndNoPlace"), safe: () => `${t("mtAdmins")}: ${v("security.admin_key").length}`, link: () => `Wi-Fi: ${t(v("network.wifi_enabled") ? "on" : "off")}, MQTT: ${t(v("mqtt.enabled") ? "on" : "off")}`, screen: () => t(v("power.is_power_saving") ? "mtSaving" : "mtNoSaving") }[id]();
  }

  owner() {
    const { info } = this;
    if (!info) return null;
    const name = el("input", { class: "field", value: info.name, maxLength: 39, "aria-label": t("mtLong") }), short = el("input", { class: "field", value: info.short, maxLength: 4, "aria-label": t("mtShort") });
    const ham = el("input", { type: "checkbox", class: "sw", checked: info.licensed }), mute = el("input", { type: "checkbox", class: "sw", checked: info.unmessagable }), note = el("span", { class: "muted", role: "status" }), error = el("p", { class: "error", role: "alert" });
    const save = el("button", { class: "b", type: "button", onclick: async () => {
      save.disabled = true;
      error.textContent = note.textContent = "";
      try { const saved = await this.ask("mt_owner", { owner: { name: name.value, short: short.value, licensed: ham.checked, unmessagable: mute.checked } }); if (this.far) Object.assign(this.info, { name: name.value, short: short.value }); else { this.info = saved; this.drawState(); } note.textContent = `${t("saved")} ✓`; } catch (err) { error.textContent = W.problem(err); }
      save.disabled = false;
    } }, t("save"));
    return W.part(t("nodeName"), el("div", { class: "find" }, el("label", { class: "stack" }, t("mtLong"), name), el("label", { class: "stack" }, t("mtShort"), short)),
      el("label", { class: "row" }, el("span", {}, t("mtHam"), el("span", { class: "muted" }, el("br"), t("mtHamHelp"))), ham), el("label", { class: "row" }, el("span", {}, t("mtNoTexts"), el("span", { class: "muted" }, el("br"), t("mtNoTextsHelp"))), mute), el("div", { class: "pills" }, save, note), error);
  }

  spot() {
    const fixed = this.data.values["position.fixed_position"], place = this.info?.place, note = el("p", { class: "muted", role: "status" }), error = el("p", { class: "error", role: "alert" });
    const send = async (value) => {
      error.textContent = "";
      try { await this.ask("mt_position", { place: value }); this.data.values["position.fixed_position"] = !!value; if (this.info && value) this.info.place = [value.lat, value.lon]; this.draw("place"); this.cards.place.querySelector("[role=status]").textContent = `${t("saved")} ✓`; } catch (err) { error.textContent = W.problem(err); }
    };
    return W.part(t("mtFixed"), el("p", { class: "muted" }, t(this.fixedHelp || "mtFixedHelp")), note, this.page._place(place?.[0], place?.[1], send), fixed && el("div", { class: "pills" }, this.page._ask(t("mtUnfix"), () => send(null), t("sure"))), error);
  }

  // ---- moduły ----

  drawModules() {
    const pl = W.locale() === "pl", card = this.cards.modules, again = () => this.drawModules(), found = this.modules.filter(([id]) => this.data.fields[id]);
    const extra = Object.keys(this.data.fields).filter((id) => !this.modules.some(([mine]) => mine === id) && !Object.values(this.depts).some(([, sections]) => sections.includes(id))).map((id) => [id, id.replaceAll("_", " "), id.replaceAll("_", " "), "", ""]);
    const all = [...found, ...extra], open = all.find(([id]) => id === this.module), isOn = (id) => this.fields[this.switchOf(id)] && !["", false, "off"].includes(this.now(this.switchOf(id)));
    const changed = this.mine(all.map(([id]) => id)).length, on = all.filter(([id]) => isOn(id));
    this.list.status("modules", changed ? `${t("mtChanges")}: ${changed}` : this.far && all.every(([id]) => this.unread([id]).length) ? t("notRead") : on.length ? `${t("mtOn")}: ${on.map((row) => row[pl ? 1 : 2].toLowerCase()).join(", ")}` : t("mtNoneOn"), changed ? "warn" : "");
    if (open) {
      const [id, name, english, help, about] = open, fields = this.data.fields[id].map((field) => field.id);
      const missing = this.unread([id]);
      if (missing.length) {
        card.replaceChildren(el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => { this.module = ""; again(); } }, `← ${t("mtModules")}`), el("h2", {}, pl ? name : english), ...this.reader(missing));
        return;
      }
      this.redraw(card, () => [el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => { this.module = ""; again(); } }, `← ${t("mtModules")}`), el("h2", {}, pl ? name : english), el("p", { class: "muted" }, pl ? help : about),
        id === "canned_message" && this.text("canned", "mtCanned", "mtCannedHelp"), id === "external_notification" && this.text("ringtone", "mtRing", "mtRingHelp"), ...this.form(id, [["gSet", fields]], [id], again)]);
      return;
    }
    this.redraw(card, () => [el("h2", {}, t("mtModules")), el("p", { class: "muted" }, t("mtModulesHelp")), el("div", {}, all.map(([id, name, english, help, about]) => {
      const edited = this.mine([id]).length, state = this.unread([id]).length ? t("notRead") : this.fields[this.switchOf(id)] ? t(isOn(id) ? "on" : "off") : "";
      return el("div", { class: "mt-mod" }, el("button", { type: "button", onclick: () => { this.module = id; again(); this.list.root.scrollIntoView({ block: "nearest" }); } }, el("b", { class: "nm" }, pl ? name : english), " ", W.raw(id), edited > 0 && el("span", { class: "mt-new" }, `● ${t("mtChanged")}`), el("div", { class: "muted" }, `${pl ? help : about} ${t("mtCount")}: ${this.data.fields[id].length}.`)),
        state && el("span", { class: `tag${isOn(id) ? " on" : ""}` }, state), el("span", { class: "arrow", "aria-hidden": "true" }, "›"));
    }))]);
  }

  // Teksty, które radio trzyma osobno. Odczyt dopiero po otwarciu modułu
  text(name, title, help) {
    const field = el("textarea", { class: "field", rows: 3, disabled: true, maxLength: name === "canned" ? 200 : 230, "aria-label": t(title) }), note = el("span", { class: "muted", role: "status" }, t("loading")), error = el("p", { class: "error", role: "alert" });
    const shown = (text) => (name === "canned" ? text.split("|").join("\n") : text);
    const save = el("button", { class: "b", type: "button", disabled: true, onclick: async () => {
      error.textContent = note.textContent = "";
      const text = name === "canned" ? field.value.split("\n").map((line) => line.trim()).filter(Boolean).join("|") : field.value.trim();
      try { this.texts[name] = await this.ask("mt_text", { name, text }); note.textContent = `${t("saved")} ✓`; } catch (err) { error.textContent = W.problem(err); }
    } }, t("save"));
    this.texts ??= {};
    const fill = (text) => { this.texts[name] = text; field.value = shown(text); field.disabled = save.disabled = false; note.textContent = ""; };
    if (name in this.texts) fill(this.texts[name]); else this.ask("mt_text", { name }).then(fill, (err) => { note.textContent = ""; error.textContent = W.problem(err); });
    return W.part(t(title), el("p", { class: "muted" }, t(help)), field, el("div", { class: "pills" }, save, note), error);
  }

  // ---- obsługa ----

  drawService() {
    const note = el("p", { class: "muted", role: "status" }), error = el("p", { class: "error", role: "alert" });
    const run = async (action) => { error.textContent = note.textContent = ""; try { await this.ask("mt_action", { action }); note.textContent = t("mtDone"); } catch (err) { error.textContent = W.problem(err); } };
    const order = (title, help, action, sure) => W.part(t(title), el("p", { class: "muted" }, t(help)), el("div", { class: "pills" }, this.page._ask(t(title), () => run(action), t(sure))));
    this.cards.service.replaceChildren(...[el("h2", {}, t("mtService")), note, error, order("reboot", "mtRebootHelp", "reboot", "rebootSure"), this.info?.can?.canShutdown !== false && order("mtOff", "mtOffHelp", "shutdown", "mtOffSure"), order("mtForgetAll", "mtForgetAllHelp", "forget_nodes", "mtForgetAllSure"), order("mtReset", "mtResetHelp", "reset", "mtResetSure"),
      this.far ? W.part(t("mtUnmanage"), el("p", { class: "muted" }, t("mtUnmanageHelp")), el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => this.page._manage(this.tag, this.far, false).catch((err) => { error.textContent = W.problem(err); }) }, t("mtUnmanage")))) : W.part(t("mtAgain"), ...this.reader(Object.keys(this.data.fields), "mtAgainHelp"))].filter(Boolean));
    this.list.status("service", t("mtServiceBrief"));
  }
}
