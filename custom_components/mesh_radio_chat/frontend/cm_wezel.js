// Zakładka „Węzły” dla węzła MeshCom. Formularze, dziennik i zestawy są te same co w Meshtastic, a tu jest to, co inne.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { MtNode, spell } = await import(`./mt_wezel.js${V}`);
const { t, el } = W;

const all = (section, ...ids) => ids.map((id) => `${section}.${id}`);
const DEPTS = {
  who: [[["cmAprs", all("who", "setname", "atxt", "symid", "symcd")]], ["who"]],
  groups: [[["cmGroups", all("groups", "setgrc", "nomsgall")], ["cmIgnored", all("groups", "nopmother", "blockcall")]], ["groups"]],
  radio: [[["mtNet", all("radio", "setctry", "maxhop", "mesh")], ["mtSend", all("radio", "txpower", "rxamp")]], ["radio"]],
  gate: [[["cmGate", all("gate", "gateway", "gwsrv", "gwphone")]], ["gate"]],
  place: [[["mtGps", all("place", "gps", "track", "setalt")], ["cmShared", all("place", "posprec", "postime")]], ["place"]],
  safe: [[["cmRemote", all("safe", "rm", "rmstrict")]], ["safe"]],
  link: [[["mtWifi", all("link", "wifi", "setssid", "setpwd", "ble")], ["cmHa", all("link", "extudp", "extudpip", "netconsole", "kiss", "kissauth")]], ["link"]],
  screen: [[["mtScreen", all("screen", "display", "msgwake", "boardled", "led")], ["mtPower", all("screen", "maxv", "volt", "lowpower", "lowbattsleep")]], ["screen"]],
};
const MODULES = [
  ["sensors", "Czujniki", "Sensors", "Temperatura, ciśnienie, prąd i inne czujniki podłączone do płytki.", "Temperature, pressure, current and other sensors wired to the board."],
  ["wind", "Wiatromierz", "Anemometer", "Licznik obrotów na wybranym pinie.", "A pulse counter on a chosen pin."],
  ["analog", "Wejście analogowe", "Analogue input", "Napięcie na wybranym pinie.", "Voltage on a chosen pin."],
  ["beeper", "Brzęczyk", "Beeper", "Dźwięki przy wiadomościach.", "Sounds for messages."],
  ["store", "Skrzynka na wiadomości", "Message store", "Przechowuje prywatne dla wyłączonych stacji.", "Keeps direct messages for stations that are off."],
  ["telemetry", "Własna telemetria APRS", "Own APRS telemetry", "Nazwy i jednostki wysyłanych pomiarów.", "Names and units of the values sent."],
  ["aprs", "Pogoda w APRS-IS", "APRS-IS weather", "Raport pogody przez internet.", "A weather report over the internet."],
  ["update", "Aktualizacja", "Update", "Kiedy węzeł proponuje instalację nowej wersji.", "When the node suggests installing a new version."],
];
const SWITCH = { wind: "wind.wind", analog: "analog.analogcheck", beeper: "beeper.beep", store: "store.store", aprs: "aprs.aprswx" };
const RISKS = [
  ["mtRiskNet", (id) => id === "radio.setctry"],
  ["cmRiskLink", (id, value, link) => ["link.setssid", "link.setpwd", "link.setownip", "link.setownms", "link.setowngw", "link.extudpip"].includes(id) || (["link.wifi", "link.extudp"].includes(id) && !value) || (link === "kiss" && id.startsWith("link.kiss"))],
  ["cmRiskLow", (id, value) => id === "screen.lowpower" && value],
  ["cmRiskOpen", (id, value) => id === "safe.rm" && value],
  ["cmRiskGate", (id, value) => id === "gate.gateway" && value],
];

export class CmNode extends MtNode {
  get depts() { return this.far ? Object.fromEntries(["radio", "gate", "place", "screen"].map((id) => [id, DEPTS[id]])) : DEPTS; }
  get risks() { return RISKS; }
  get modules() { return this.far ? [] : MODULES; }
  get fixedHelp() { return "cmFixedHelp"; }
  get saving() { return this.far ? "cmSavingFar" : "cmSaving"; }
  switchOf(id) { return SWITCH[id] || ""; }
  intro(id) { return { groups: "cmGroupsHelp", radio: "cmRadioHelp", link: "cmLinkHelp", safe: "cmSafeHelp" }[id]; }
  extra(id) { return id === "who" ? W.part(t("cmCall"), el("p", {}, el("b", {}, this.info?.name || "–")), el("p", { class: "muted" }, t("cmCallHelp"))) : id === "place" && !this.far ? this.spot() : null; }
  title(id) { return t({ who: "cmWho", groups: "cmGroups", gate: "cmGate" }[id] || "") || super.title(id); }

  parts(c, mine) {
    for (const id of ["groups", "gate"]) c[id] = el("section", { class: "card" }, el("p", { class: "muted" }, t("loading")));
    const set = ["who", "groups", "radio", "gate", "place", "link", "safe", "screen", "modules"].filter((id) => !this.far || this.depts[id]);
    return W.parts("cm", [["state", t("state"), c.state], ...mine(["measures", t("msTitle"), this.measures.root], ["nodes", t("cmStations"), c.nodes]), ...set.map((id) => [id, this.title(id), c[id]]), ["service", t("mtService"), c.service], ["sets", t("stTitle"), c.sets]], undefined,
      [[t("gView"), ["state", ...mine("measures", "nodes")]], [t("gSet"), [...set, "service"]], [t("gCopies"), ["sets"]]]);
  }

  load() {
    const { page } = this;
    if (this.far) { this.loadFar(); return; }
    this.measures.load();
    this.loadSets();
    page._part(this.cards.state, t("state"), () => this.loadInfo());
    page._part(this.cards.nodes, t("cmStations"), async () => { this.nodes = await this.call("mt_nodes"); this.drawNodes(); });
    this.loadSettings();
  }

  refresh() {
    if (this.far) return;
    this.loadInfo().catch(() => {});
    if (!this.data) this.loadSettings();
  }

  drawAll() {
    for (const id of Object.keys(this.depts)) this.draw(id);
    if (!this.far) this.drawModules();
    this.drawService();
    this.drawSets();
  }

  brief(id, v) {
    const country = this.fields["radio.setctry"]?.options.find((option) => option.id === v("radio.setctry")), known = (name, text) => (v(name) === undefined ? "" : text);
    return { who: () => this.info?.name || "", groups: () => v("groups.setgrc")?.join(", ") || t("mtNoneOn"), radio: () => [country?.texts.pl, known("radio.txpower", `${v("radio.txpower")} dBm`)].filter(Boolean).join(", "), gate: () => t(v("gate.gateway") ? "on" : "off"),
      place: () => (v("place.gps") ? "GPS" : this.info?.place ? t("mtPlaceFixed") : t("ndNoPlace")), safe: () => t(v("safe.rm") ? "cmRemoteOn" : "cmRemoteOff"), link: () => known("link.wifi", `Wi-Fi: ${t(v("link.wifi") ? "on" : "off")}`), screen: () => known("screen.display", t(v("screen.display") ? "cmScreenOn" : "cmScreenOff")) }[id]();
  }

  drawState() {
    const { info, cards: { state: card } } = this, num = (value, unit) => (value === null || value === undefined ? "–" : `${W.decimal(Math.round(value * 100) / 100)} ${unit}`), now = Date.now() / 1000;
    const down = this.client.state.nodes.find((item) => item.tag === this.tag)?.online === false;
    const facts = [[t("cmCall"), info.name], [t("model"), info.model || "–"], [t("version"), info.version || "–"], [t("heard"), info.heard ? (now - info.heard < 60 ? t("nwJust") : `${spell(now - info.heard)} ${t("ago")}`) : "–"], [t("battery"), info.battery === null ? t("mtPowered") : num(info.battery, "%")], [t("mtVoltage"), num(info.voltage, "V")], [t("cmFreq"), info.frequency ? `${W.locale() === "pl" ? String(info.frequency).replace(".", ",") : info.frequency} MHz` : "–"], [t("mtBusy"), num(info.busy, "%")], [t("mtAir"), num(info.air, "%")], [t("uptime"), info.uptime ? spell(info.uptime) || `${info.uptime} s` : "–"], [t("cmServer"), info.server ? t(info.server === "connected" ? "cmYes" : "cmNo") : "–"]];
    card.replaceChildren(...[el("h2", {}, t("state")), down && el("div", { class: "soft" }, el("b", {}, `${t("node1")} ${info.name} ${t("nodeDown")}`)), !info.sending && el("div", { class: "soft" }, t("e_cm_off")), !info.web && el("div", { class: "soft" }, t("e_cm_no_page")),
      ["expiring", "expired"].includes(info.expiry) && el("div", { class: "soft" }, t(info.expiry === "expired" ? "cmExpired" : "cmExpiring").replace("%", info.days_left ?? "–")),
      el("div", { class: "facts" }, facts.map(([name, value]) => el("span", {}, el("span", { class: "muted" }, name), el("b", {}, value)))), el("p", { class: "muted" }, t("cmOpenHelp"))].filter(Boolean));
    this.list.status("state", down ? t("offline") : [info.model, info.version].filter(Boolean).join(", "), down ? "bad" : "ok");
  }

  drawNodes() {
    const { cards: { nodes: card }, nodes } = this, now = Date.now() / 1000, find = this.find.toLowerCase();
    const sorts = { heard: (a, b) => (b.heard || 0) - (a.heard || 0), hops: (a, b) => (a.hops ?? 99) - (b.hops ?? 99), near: (a, b) => (a.km ?? Infinity) - (b.km ?? Infinity), name: (a, b) => a.name.localeCompare(b.name) };
    const rows = nodes.filter((row) => row.key.includes(find) && (this.only !== "direct" || row.hops === 0)).sort((a, b) => sorts[this.sort](a, b) || a.name.localeCompare(b.name));
    const line = (row) => [row.heard ? `${t("heard")} ${now - row.heard < 60 ? t("nwJust") : `${spell(now - row.heard)} ${t("ago")}`}` : t("neverHeard"), row.hops === null || row.hops === undefined ? null : row.hops ? W.hopCount(row.hops) : t("direct"), row.km !== null && W.distance(["line", row.km])].filter(Boolean).join(" · ");
    const facts = (row) => [row.way.length && `${t("cmVia")} ${row.way.join(" → ")}`, row.model, row.version, row.battery !== null && row.battery !== undefined && `${t("battery")} ${row.battery} %`, row.gate && t("cmGate")].filter(Boolean).join(" · ");
    const field = el("input", { class: "field", type: "search", value: this.find, placeholder: t("cmFind"), "aria-label": t("cmFind"), onchange: (ev) => { this.find = ev.target.value.trim(); this.drawNodes(); } });
    const sort = el("label", { class: "sort" }, `${t("ctSort")}:`, el("select", { class: "field", onchange: (ev) => { this.sort = ev.target.value; this.drawNodes(); } }, [["heard", "mtSortHeard"], ["hops", "mtSortHops"], ["near", "mtSortNear"], ["name", "mtSortName"]].map(([id, name]) => el("option", { value: id, selected: id === this.sort }, t(name)))));
    card.replaceChildren(el("h2", {}, t("cmStations")), el("p", { class: "muted" }, t("cmStationsHelp")),
      el("div", { class: "pills" }, [["all", "all", () => true], ["direct", "mtDirect", (row) => row.hops === 0]].map(([id, name, test]) => el("button", { class: "chip", type: "button", "aria-pressed": String(id === this.only), onclick: () => { this.only = id; this.drawNodes(); } }, `${t(name)} ${nodes.filter(test).length}`))),
      el("div", { class: "find" }, field, sort), rows.length ? el("div", { class: "people" }, rows.slice(0, 300).map((row) => el("div", { class: "person" }, el("div", { class: "line heard" }, el("span", {}, row.name, el("br"), el("span", { class: "muted" }, line(row)), facts(row) && el("br"), el("span", { class: "muted" }, facts(row))), row.snr !== null && row.snr !== undefined ? W.snr(row.snr, this.client.state, this.tag, "") : el("span"))))) : el("p", { class: "muted" }, t("empty")));
    this.list.status("nodes", String(nodes.length));
  }

  drawService() {
    const note = el("p", { class: "muted", role: "status" }), error = el("p", { class: "error", role: "alert" });
    const run = async (action) => { error.textContent = note.textContent = ""; try { await this.ask("mt_action", { action }); note.textContent = t("mtDone"); } catch (err) { error.textContent = W.problem(err); } };
    const order = (title, help, action, sure) => W.part(t(title), el("p", { class: "muted" }, t(help)), el("div", { class: "pills" }, this.page._ask(t(title), () => run(action), t(sure))));
    this.cards.service.replaceChildren(...[el("h2", {}, t("mtService")), note, error, order("cmSendPlace", "cmSendPlaceHelp", "sendpos", "sure"), order("reboot", "cmRebootHelp", "reboot", "rebootSure"),
      W.part(t("mtAgain"), ...this.reader(this.far ? ["radio"] : Object.keys(this.data.fields), this.far ? "mtReadHelp" : "cmAgainHelp")), W.part(t("cmOnPage"), el("p", { class: "muted" }, t("cmOnPageHelp")))].filter(Boolean));
    this.list.status("service", t("mtServiceBrief"));
  }

  // Zdalny: nic nie pyta radia, dopóki ktoś nie naciśnie „Odczytaj z węzła”. Jedno pytanie daje wszystko
  unread(sections) { return this.far && !Object.keys(this.data.read).length ? sections.slice(0, 1) : []; }

  async loadFar() {
    const { page, cards } = this;
    page._part(cards.state, t("state"), async () => {
      const row = (await this.call("mt_nodes")).find((item) => item.key === this.far) || { name: this.far.toUpperCase(), heard: null, hops: null }, now = Date.now() / 1000;
      this.info = { ...row, place: row.place, link: "" };
      const facts = [[t("cmCall"), row.name], [t("heard"), row.heard ? `${spell(now - row.heard) || t("nwJust")} ${now - row.heard < 60 ? "" : t("ago")}`.trim() : "–"], [t("mtHops"), row.hops ?? "–"], [t("battery"), row.battery === null || row.battery === undefined ? "–" : `${row.battery} %`]];
      cards.state.replaceChildren(el("h2", {}, t("state")), el("p", { class: "muted" }, `${t("mtFarBy")} ${W.nodeName(this.client.state, this.tag)}. ${t("cmFarHelp")}`), el("div", { class: "facts" }, facts.map(([name, value]) => el("span", {}, el("span", { class: "muted" }, name), el("b", {}, value)))));
      this.list.status("state", row.heard ? `${t("heard")} ${now - row.heard < 60 ? t("nwJust") : `${spell(now - row.heard)} ${t("ago")}`}` : t("neverHeard"), "");
      this.take(await this.ask("mt_settings"));
      this.drawAll();
      this.loadSets();
    });
  }
}
