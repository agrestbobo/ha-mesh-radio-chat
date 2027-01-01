// Zakładki „Węzeł” i „Przekaźniki”, tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { copyParts, copyBrief } = await import(`./kopia.js${V}`);
const { clockParts, offText } = await import(`./zegar.js${V}`);
const { powerBox, bandFor } = await import(`./moc.js${V}`);
const { radioBox, relayAdvanced, nodeAdvanced, line: setLine, NASTAWY_CSS } = await import(`./nastawy.js${V}`);
const { Pomiary, POMIARY_CSS } = await import(`./pomiary.js${V}`);
const { Zestawy, ZESTAWY_CSS, nameOf } = await import(`./zestawy.js${V}`);
const { Kanaly, KANALY_CSS } = await import(`./kanaly.js${V}`);
await import(`./baza.js${V}`);
await import(`./ruch.js${V}`);
const { deviceParts, accessParts, PLYTKA_CSS } = await import(`./plytka.js${V}`);
await import(`./proba.js${V}`);
const { TraceCard, SLAD_CSS, finder } = await import(`./slad.js${V}`);
const { HELPER_CSS } = await import(`./podrecznik.js${V}`);
const { relayRows, noiseOf } = await import(`./ustawienia.js${V}`);
const { MtNode, MT_CSS } = await import(`./mt_wezel.js${V}`);
const { CmNode } = await import(`./cm_wezel.js${V}`);
const { t, el } = W;

// Kafelki urządzeń i ramka, w którą przechodzi wybrany kafelek. Rząd jest jeden i przesuwa się w bok,
// więc wybrany zawsze dotyka ramki
export const FRAME_CSS = `
.tiles{display:flex;gap:10px;overflow-x:auto;scrollbar-width:none;position:relative;z-index:1;margin-bottom:-2px}
.tile{flex:0 0 auto;min-width:200px;max-width:min(340px,72vw);margin-bottom:12px;text-align:left;display:flex;flex-direction:column;gap:2px;padding:10px 14px;border-radius:12px;border:2px solid var(--divider-color);background:var(--ha-card-background,var(--card-background-color));overflow-wrap:anywhere}.tile:focus-visible{outline-offset:-5px}
.tile[aria-pressed=true],.tile.lit{margin-bottom:0;padding-bottom:22px;border-color:var(--primary-color);border-bottom:0;border-radius:12px 12px 0 0}.tile b{display:flex;align-items:center;gap:8px;font-weight:500}.tile .muted{font-size:13px}
.tile.new{min-width:0;flex-direction:row;align-items:center;gap:10px;border-style:dashed;border-color:color-mix(in srgb,var(--primary-text-color) 35%,transparent);background:none;font-weight:500}.tile.new span{font-size:24px;line-height:1;color:color-mix(in srgb,var(--primary-color) 75%,var(--primary-text-color))}
.frame{border:2px solid var(--primary-color);border-radius:0 12px 12px 12px;background:var(--ha-card-background,var(--card-background-color));--secs-edge:0;--secs-face:none;--secs-round:0;--secs-drop:22px}.frame.free{border-radius:12px}.frame>.card{border:0;background:none}
.steps{display:grid;gap:16px;margin:0;padding:6px 20px 22px;list-style:none;counter-reset:step}.steps li{counter-increment:step;display:grid;grid-template-columns:30px minmax(0,1fr);gap:4px 14px;line-height:1.45}.steps li::before{content:counter(step);display:grid;place-items:center;width:30px;height:30px;border-radius:50%;background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff));font-weight:700}.steps .pills{grid-column:2;margin-top:6px}`;

const CSS = `${W.CSS}${W.PAGE}${W.PARTS_CSS}${FRAME_CSS}${HELPER_CSS}${SLAD_CSS}${NASTAWY_CSS}${ZESTAWY_CSS}${KANALY_CSS}${POMIARY_CSS}${PLYTKA_CSS}${MT_CSS}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}.save{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}.facts span{display:block}.facts b{font-weight:500;overflow-wrap:anywhere}
.people{max-height:min(520px,65vh);overflow-y:auto;border:1px solid var(--divider-color);border-radius:10px}
.person+.person{border-top:1px solid var(--divider-color)}.person .line{display:grid;grid-template-columns:22px minmax(0,1fr) auto;gap:10px;align-items:center;padding:6px 4px 6px 12px}.person .line.heard{grid-template-columns:minmax(0,1fr) auto auto;gap:4px}.person label{cursor:pointer;padding:4px 0}
.people input{width:18px;height:18px;margin:0;accent-color:var(--primary-color)}.people span{overflow-wrap:anywhere}.person .more{background:none;border:0;min-width:44px;min-height:44px;color:var(--secondary-text-color)}.person .about{display:flex;flex-direction:column;gap:10px;padding:4px 12px 12px}
.find{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:8px}.seg{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--divider-color);border-radius:10px;overflow:hidden}.seg button{background:none;border:0;min-height:44px}.seg button+button{border-left:1px solid var(--divider-color)}.seg [aria-pressed=true]{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff));font-weight:500}
h3{margin:0;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}h3 .muted{font-weight:400}
table{width:100%;border-collapse:collapse;font-size:14px}td{padding:6px 0;border-top:1px solid var(--divider-color)}td:not(:first-child){text-align:right;white-space:nowrap;padding-left:12px}
.erp b{font-weight:500}.over{color:var(--st-bad)}summary{cursor:pointer;padding:10px 0;color:var(--primary-color)}
.tidy{border-top:1px solid var(--divider-color)}.tidy>div{display:flex;flex-direction:column;gap:10px}.sort{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px;align-items:center}
.fresh{color:var(--st-warn);font-weight:500}
.how{margin:0;padding-left:22px;display:grid;gap:6px;line-height:1.45}
.dot{flex:none;width:10px;height:10px;border-radius:50%;background:var(--error-color,#c62828)}.dot.on{background:var(--success-color,#43a047)}
.secs i.gone{background:#7b8f85}.old b{font-weight:400;color:var(--secondary-text-color)}.alarm{border:1px solid var(--error-color,#c62828);background:color-mix(in srgb,var(--error-color,#c62828) 18%,transparent);border-radius:10px;padding:12px 14px;line-height:1.45}.soft{border:1px solid #fb8c00;background:color-mix(in srgb,#fb8c00 16%,transparent);border-radius:10px;padding:12px 14px;line-height:1.45}.soft .pills{margin-top:10px}.way{display:flex;align-items:center;gap:12px;flex-wrap:wrap;border:1px solid var(--divider-color);border-radius:10px;padding:10px 14px}.way>span{flex:1 1 200px;overflow-wrap:anywhere}.pop{border:1px solid var(--primary-color);border-radius:10px;padding:8px 8px 8px 14px;display:flex;align-items:center;gap:8px}.pop>span{flex:1;min-width:0;overflow-wrap:anywhere}.pop .more{background:none;border:0;min-width:44px;min-height:44px;color:var(--secondary-text-color)}h2 .b,h3 .b{font-size:15px;font-weight:400}.soft .pills{align-items:center}.soft .link{font-size:15px}
.missing{padding:10px 14px;border:1px solid var(--warning-color,#fb8c00);border-radius:10px}
.bar{position:sticky;bottom:0;max-width:1240px;margin:0 auto;padding:0 16px 16px}.bar .note{margin:0;padding:12px 16px;border:1px solid var(--divider-color);border-radius:12px;box-shadow:0 4px 16px rgba(0,0,0,.35);background:linear-gradient(var(--ha-card-background,var(--card-background-color)),var(--ha-card-background,var(--card-background-color))),var(--primary-background-color)}.danger{color:var(--st-bad)}.busy{opacity:.55;pointer-events:none}.parts{display:flex;flex-direction:column;gap:14px}.note{position:sticky;top:0;z-index:1;margin:0 -16px;padding:8px 16px;background:var(--ha-card-background,var(--card-background-color))}.note:empty{display:none}.facts .muted::first-letter{text-transform:uppercase}`;

const num = (value, unit = "") => (value === null || value === undefined ? "–" : `${W.decimal(value)}${unit && ` ${unit}`}`);
const span = (sec) => {
  const units = [[86400, "u_d"], [3600, "u_h"], [60, "u_min"]];
  const [size, unit] = units.find(([size]) => sec >= size) || [60, "u_min"];
  const count = Math.max(1, Math.round(sec / size));
  return `${count} ${t(unit === "u_d" && count === 1 ? "u_d1" : unit)}`;
};
const ago = (sec) => `${span(Math.max(0, sec))} ${t("ago")}`.trim();
const stamp = (sec) => `${t("readAt")} ${W.when(sec)}${W.when(sec) === W.clock(sec) ? "" : ` ${W.clock(sec)}`}`;
const KINDS = { all: () => true, people: (item) => item.type === 1, relays: (item) => item.type === 2, other: (item) => ![1, 2].includes(item.type) };
const SORTS = { new: (a, b) => (b.heard || 0) - (a.heard || 0), old: (a, b) => (a.heard || 0) - (b.heard || 0), name: (a, b) => a.name.localeCompare(b.name), near: (a, b) => (a.km ?? Infinity) - (b.km ?? Infinity) || a.name.localeCompare(b.name) };
const TYPES = { 1: "tPerson", 2: "tRelay", 3: "tRoom", 4: "tSensor" };

export class Page extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  setup(client) {
    this._client = client;
    if (this.isConnected) this._start();
  }

  connectedCallback() { if (this._client) this._start(); }
  disconnectedCallback() { this._stop?.(); this._stop = null; }

  // Kafelki urządzeń, a za nimi kafelek dodawania
  _tiles(items, chosen, choose, add) {
    this._which.replaceChildren(...items.map(({ id, name, net, on, todo, lines }) => el("button", { class: "tile", type: "button", "aria-pressed": String(id === chosen), onclick: () => choose(id) },
      el("b", {}, (on !== undefined || todo) && el("span", { class: `dot${on && !todo ? " on" : ""}`, ...(todo && { role: "img", "aria-label": todo, title: todo }) }), name, net && W.many(this._client.state) && el("span", { class: `net ${net}` }, W.NETS[net])), el("span", { class: "muted" }, lines.filter(Boolean).join(" · ")))), add);
    this._frame.classList.toggle("free", items[0]?.id !== chosen);
    // Kafelek wybrany poza ekranem trzeba przysunąć, ale tylko przy zmianie wyboru
    if (this._seenTile !== chosen) { this._seenTile = chosen; requestAnimationFrame(() => { const tile = this._which.querySelector("[aria-pressed=true]"); if (tile) this._which.scrollLeft = tile.offsetLeft - 40; }); }
  }

  // Dodawanie jest poza czatem, więc okienko mówi, co i gdzie kliknąć. steps: [[opis, [[przycisk, integracja]]]]
  _adder(name, steps) {
    return el("button", { class: "tile new", type: "button", onclick: () => {
      const box = el("dialog", { class: "asked", "aria-label": name, onclose: () => box.remove(), onclick: (ev) => { if (ev.target === box) box.close(); } },
        el("header", {}, el("b", {}, name), el("button", { class: "x", type: "button", title: t("close"), "aria-label": t("close"), onclick: () => box.close() }, "✕")),
        el("ol", { class: "steps" }, steps.map(([text, buttons = []]) => el("li", {}, el("span", {}, text), buttons.length > 0 && el("span", { class: "pills" }, buttons.map(([button, to]) => el("button", { class: "b", type: "button", onclick: () => { box.close(); W.goTo(`/config/integrations/integration/${to}`); } }, button)))))));
      this.shadowRoot.append(box);
      box.showModal();
    } }, el("span", { "aria-hidden": "true" }, "+"), name);
  }

  // Podzakładki z drugiego paska. Strona, która sama przechodzi na inną, mówi o tym panelowi
  _tell(view) { this.show(view); this.dispatchEvent(new CustomEvent("mesh-radio-chat-view", { bubbles: true, composed: true, detail: view })); }

  // Czyje są działy poniżej: mała nazwa nad tytułem
  _whose(name) { this._frame.style.setProperty("--secs-where", JSON.stringify(name)); }

  async _part(card, title, load) {
    try { await load(); } catch (err) {
      card.replaceChildren(el("h2", {}, title), el("p", { class: "error" }, W.problem(err)), el("button", { class: "b", type: "button", onclick: () => this._part(card, title, load) }, t("retry")));
    }
  }

  // Nowe firmware albo jedno słowo, że jest najnowsze. Czat niczego nie wgrywa
  _firmware(item, skip) {
    if (!item?.fresh) return null;
    const link = /^https:\/\//.test(item.url) && el("a", { class: "link", href: item.url, target: "_blank", rel: "noopener noreferrer" }, `${t("fwWhat")} ↗`);
    return el("div", { class: "soft" }, el("b", {}, `${t("fwNew")} ${item.new}`), el("div", { class: "muted" }, `${t("fwOwn")} ${item.own}.`), el("div", { class: "pills" }, link, el("button", { class: "b", type: "button", onclick: skip }, t("fwSkip"))));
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

  _slide(label, value, unit, min, max, save, help, live, raw) {
    const text = (number) => `${label}: ${number} ${unit}`.trim();
    const title = el("span", { class: "nm" }, text(value ?? "–"));
    return el("div", { class: "stack" }, el("label", { class: "stack" }, el("span", {}, title, raw && " ", raw && W.raw(raw)), el("input", { type: "range", min, max, value: value ?? min, oninput: (ev) => { title.textContent = text(ev.target.value); live?.(Number(ev.target.value)); }, onchange: (ev) => save(Number(ev.target.value)) })),
      el("div", { class: "scale muted" }, el("span", {}, `${min} ${unit}`.trim()), el("span"), el("span", {}, `${max} ${unit}`.trim())), help && el("span", { class: "muted" }, help));
  }

  _text(label, value, save, help) {
    // Nazwą pola jest nagłówek części
    const field = el("input", { class: "field", value: value ?? "", maxLength: 31, "aria-label": label });
    return el("div", { class: "stack" }, el("div", { class: "save" }, field, el("button", { class: "b", type: "button", onclick: () => save(field.value.trim()) }, t("save"))), help && el("span", { class: "muted" }, help));
  }

  // Mapka od razu, z zapisaną pozycją. Do węzła idzie dopiero „Zapisz pozycję”
  _place(lat, lon, save) {
    const field = (value, label) => el("input", { class: "field", inputMode: "decimal", value: value ?? "", "aria-label": label, placeholder: label, oninput: () => moved() });
    const [a, b] = [field(lat, t("lat")), field(lon, t("lon"))];
    const read = (input) => Number(input.value.trim().replace(",", "."));
    const { hass } = this._client, { latitude, longitude } = hass.config || {}, saved = [read(a), read(b)], set = saved.some(Boolean);
    const map = el("div"), state = el("span", { class: "muted", role: "status" }), trouble = el("span", { class: "error", role: "alert" });
    let picker;
    const now = () => (read(a) || read(b) ? { latitude: read(a), longitude: read(b) } : { latitude, longitude });
    const moved = () => {
      const [x, y] = [read(a), read(b)], fresh = x !== saved[0] || y !== saved[1];
      state.textContent = fresh ? t("placeFresh") : t(set ? "placeSaved" : "placeNone");
      state.className = fresh ? "fresh" : "muted";
      if (picker && Number.isFinite(x) && Number.isFinite(y)) picker.value = now();
    };
    const fill = (value) => { a.value = Number(value.latitude).toFixed(5); b.value = Number(value.longitude).toFixed(5); moved(); };
    const open = async () => {
      if (!await W.mapPicker()) { trouble.textContent = t("noMap"); return; }
      picker = document.createElement("ha-selector");
      picker.hass = hass;
      picker.selector = { location: { radius: false } };
      // Zero oznacza węzeł bez ustawionej pozycji, wtedy zaczynamy od domu
      picker.value = now();
      picker.addEventListener("value-changed", (ev) => { ev.stopPropagation(); fill(ev.detail.value); });
      map.replaceChildren(el("p", { class: "muted" }, t("mapHelp")), picker);
    };
    // Mapa wczytuje się dopiero w otwartym dziale
    const seen = new IntersectionObserver((items) => { if (items.some((item) => item.isIntersecting)) { seen.disconnect(); open().catch(() => { trouble.textContent = t("noMap"); }); } });
    seen.observe(map);
    map.style.minHeight = "1px";
    moved();
    return el("div", { class: "stack" }, el("div", { class: "pair" }, a, b), state,
      el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => save({ lat: read(a), lon: read(b) }) }, t("savePosition")),
        latitude !== undefined && el("button", { class: "b", type: "button", onclick: () => fill({ latitude, longitude }) }, t("fromHa"))), trouble, map);
  }

  _pick(label, value, options, save, help, raw) {
    const known = options.some(([id]) => String(id) === String(value));
    return el("div", { class: "stack" }, el("label", { class: "stack" }, el("span", {}, el("span", { class: "nm" }, label), raw && " ", raw && W.raw(raw)), el("select", { class: "field", "aria-label": label, onchange: (ev) => save(ev.target.value) },
      [...(known ? [] : [[value ?? "", value ? String(value) : t("unknown")]]), ...options].map(([id, name]) => el("option", { value: id, selected: String(id) === String(value ?? "") }, name)))), help && el("span", { class: "muted" }, help));
  }
}

class Node extends Page {
  constructor() {
    super();
    this._hours = 24;
    this._filter = "all";
    this._find = "";
    this._days = 30;
    this._chosen = new Set();
    this._view = "saved";
    this._sort = { saved: "old", heard: "new" };
  }

  disconnectedCallback() { super.disconnectedCallback(); this._tracing?.stop(); clearInterval(this._timer); clearTimeout(this._asking); }

  _start() {
    if (this._stop) return;
    this._tag = this._client.state.nodes[0].tag;
    this._far = "";
    const seen = () => JSON.stringify([this._client.state.backup, this._client.state.convs.map((conv) => conv.id)]);
    this._stop = this._client.listen((event) => { if (event.type === "state") { this._choice(); if (this._mesh) { this._back(); return; } this._channels?.refresh(); if (seen() !== this._seen) { this._seen = seen(); this._loadCopy().catch(() => {}); } } });
    this._seen = seen();
    this._hidden = new Set();
    // Nowa osoba ma się pokazać sama, bez odświeżania strony
    clearInterval(this._timer);
    this._timer = setInterval(() => { if (document.visibilityState === "visible" && !this._mesh && W.isOpen("node", "contacts") && this._contacts) this._look().catch(() => {}); }, 20000);
    this._load();
  }

  // Tylko osoby, których węzeł wcześniej nie znał, i tylko z ostatnich 15 minut
  _newcomers() {
    const now = Date.now() / 1000;
    return (this._contacts || []).filter((item) => item.type === 1 && !item.added && item.first && now - item.first < 900 && !this._hidden.has(item.key)).sort((a, b) => b.first - a.first).slice(0, 3);
  }

  async _look() {
    const known = () => this._newcomers().map((item) => item.key).join(), before = known(), list = await this._call("contacts");
    const old = this._contacts;
    this._contacts = list;
    if (known() === before || this.shadowRoot.activeElement?.matches("input,select")) { this._contacts = known() === before ? list : old; return; }
    this._drawContacts();
  }

  _choice() {
    const { nodes } = this._client.state, { states } = this._client.hass;
    this._tiles(nodes.flatMap((node, index) => {
      const battery = states?.[node.entities.battery_percentage];
      const tile = { id: node.tag, name: node.name, net: node.net, on: node.online, todo: this._client.state.backup?.nodes?.includes(node.tag) && t("kpNode"), lines: [t(node.online ? "online" : "offline"), this._client.state.backup?.nodes?.includes(node.tag) && t("kpNode"), battery && !node.mains && !isNaN(battery.state) && `${t("battery")}: ${Math.round(battery.state)} %`, !index && t("firstNode")] };
      // Węzły zarządzane przez radio stoją zaraz za tym, przez który czat się z nimi łączy
      return [tile, ...(node.far || []).map((far) => ({ id: `${node.tag}>${far.key}`, name: far.name, net: node.net, lines: [`${t("mtFarTile")} ${node.name}`] }))];
    }), this._far ? `${this._tag}>${this._far}` : this._tag, (id) => { const [tag, far = ""] = id.split(">"); if (tag === this._tag && far === this._far) return; this._tag = tag; this._far = far; this._load(); }, this._adder(t("adNode"), [[t("adNode1"), Object.values(W.NETS).map((net) => [`${t("adOpen")} ${net}`, net.toLowerCase()])], [t("adNode2"), [[t("adOpenChat"), "mesh_radio_chat"]]]]));
    const far = nodes.find((node) => node.tag === this._tag)?.far?.find((item) => item.key === this._far);
    this._whose(far ? far.name : W.nodeName(this._client.state, this._tag));
  }

  // Dodaj węzeł do zarządzanych przez radio albo go z nich usuń
  async _manage(tag, key, on) {
    const all = this._client.state.settings.mt_far || {}, old = all[tag] || [];
    await this._client.call("settings", { settings: { mt_far: { ...all, [tag]: on ? [...old.filter((item) => item !== key), key] : old.filter((item) => item !== key) } } });
    this._far = on ? key : "";
    this._load();
  }

  get _net() { return this._client.state.nodes.find((node) => node.tag === this._tag)?.net || "mc"; }

  // Węzeł Meshtastic wrócił, na przykład po ponownym uruchomieniu: mógł się zmienić
  _back() {
    const on = this._client.state.nodes.find((node) => node.tag === this._tag)?.online;
    if (on !== this._was) { this._was = on; this._mesh.refresh(); }
  }

  // mine: stan i ustawienia węzła, traffic: co ten węzeł słyszy
  show(view) {
    this._shown = view;
    if (!this._frame) return;
    if (view === "traffic" && this._net !== "mc") { this._frame.replaceChildren(el("section", { class: "card" }, el("h2", {}, t("tfTab")), el("p", { class: "muted" }, t("tfOnlyMc")))); return; }
    if (view === "traffic" && !this._traffic) { this._traffic = document.createElement("mesh-radio-chat-traffic"); this._traffic.setup(this._client); }
    if (view === "traffic") this._traffic.choose(this._tag);
    // Ponowne wstawienie tego samego zaczynałoby pytania od nowa
    const part = view === "traffic" ? this._traffic : this._list.root;
    if (this._frame.firstChild !== part) this._frame.replaceChildren(part);
  }

  _load() {
    this._info = null;
    this._chosen.clear();
    this._tracing?.stop();
    this._opened = null;
    const card = () => el("section", { class: "card" }, el("p", { class: "muted" }, t("loading")));
    this._which ??= el("div", { class: "tiles", role: "group" });
    this._frame ??= el("div", { class: "frame" });
    this._mesh = null;
    if (this._net !== "mc") {
      this._was = this._client.state.nodes.find((node) => node.tag === this._tag)?.online;
      this._mesh = new (this._net === "cm" ? CmNode : MtNode)({ client: this._client, tag: this._tag, far: this._far, page: this, call: (name, data) => this._call(name, data) });
      this._list = this._mesh.list;
      if (!this._frame.isConnected) this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, this._which, this._frame));
      this.show(this._shown || "mine");
      this._choice();
      this._mesh.load();
      return;
    }
    [this._mine, this._powerCard, this._spot, this._auto, this._gone, this._signal, this._contactCard, this._copy, this._advanced] = Array.from({ length: 9 }, card);
    this._traceBox = el("div", { class: "trace" });
    this._around = el("section", { class: "card" }, el("h2", {}, t("nbNode")));
    this._trial = document.createElement("mesh-radio-chat-trial");
    this._trial.setAttribute("flat", "");
    const { settings } = this._client.state, tag = this._tag;
    this._sets = new Zestawy({ call: (data) => this._client.call("sets", { ...data, node: tag }), relay: false, told: (...told) => this._list.status("sets", ...told),
      after: async () => { this._info = await this._call("node_info"); this._drawMine(); } });
    this._measures = new Pomiary({ client: this._client, node: tag, mains: () => W.mains(this._client.state, tag), told: (text) => this._list.status("measures", text) });
    let told = "";
    this._channels = new Kanaly({ client: this._client, tag, told: (text) => { told = text; this._list?.status("channels", text); } });
    this._list = W.parts("node", [["state", t("ndState"), this._mine], ["contacts", t("contacts"), this._contactCard, this._auto], ["measures", t("msTitle"), this._measures.root], ["signal", t("signal"), this._signal],
      ["route", t("drTitle"), this._traceBox], ["near", t("nbNode"), this._around], ["trial", t("trTitle"), this._trial], ["power", t("sPower"), this._powerCard], ["channels", t("secNodeChannels"), this._channels.root], ["position", t("ndNamePlace"), this._spot], ["advanced", t("ndAdvanced"), this._advanced], ["sets", t("stTitle"), this._sets.root], ["copy", t("kpTitle"), this._copy],
      ...(settings ? [["missing", t("gdTitle"), this._gone]] : [])], undefined,
    [[t("gView"), ["state", "measures", "signal", "contacts"]], [t("gSet"), ["channels", "position", "power", "missing", "advanced"]], [t("gTests"), ["route", "near", "trial"]], [t("gCopies"), ["sets", "copy"]]]);
    this._list.status("trial", t("ndTrial"));
    this._list.status("near", t("nbBrief"));
    this._list.status("channels", told);
    if (!this._frame.isConnected) this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, this._which, this._frame));
    this.show(this._shown || "mine");
    this._trial.dataset.titled = "";
    this._trial.setup(this._client, this._client.state.nodes.length > 1 ? this._tag : undefined);
    this._choice();
    this._drawTrace();
    // Osobno, żeby brak odpowiedzi na jedno pytanie nie zabrał reszty strony
    this._part(this._copy, t("kpTitle"), () => this._loadCopy());
    this._sets.load();
    this._measures.load();
    this._part(this._mine, t("ndState"), async () => { this._info = await this._call("node_info"); this._drawMine(); if (this._contacts) this._drawContacts(); });
    this._part(this._signal, t("signal"), () => this._loadSignal(this._hours));
    this._nearby().catch(() => {});
    this._part(this._contactCard, t("contacts"), async () => { this._contacts = await this._call("contacts"); this._drawContacts(); this._drawTrace(); });
  }

  // Odpowiedź na pytanie o węzeł, z którego już przełączono, przepada
  async _call(name, data = {}) {
    const tag = this._tag, keep = (run) => (value) => (tag === this._tag ? run(value) : new Promise(() => {}));
    return this._client.call(name, { ...data, node: tag }).then(keep((value) => value), keep((err) => { throw err; }));
  }

  async _loadCopy(action = "show", value = true) {
    const copy = await this._call("backup", { action, value });
    this._copy.replaceChildren(...copyParts(copy, (...data) => this._loadCopy(...data)));
    this._list.status("copy", copyBrief(copy), copy.due ? (copy.remind ? "bad" : "") : "ok");
  }

  // ---- mój węzeł ----

  // Każdy dział ma własny napis „zapisane” albo powód, dla którego się nie udało
  _drawMine() {
    const { _info: info, _list: list } = this, { settings } = this._client.state;
    const send = async (card, run) => {
      card.classList.add("busy");
      try { await run(); this._drawMine(); card.querySelector("[role=status].done").textContent = `${t("saved")} ✓`; } catch (err) { card.querySelector("[role=alert].fail").textContent = W.problem(err); }
      card.classList.remove("busy");
    };
    const save = (card, name, value) => send(card, async () => { this._info = await this._call("node_set", { name, value }); this._sets.load(); });
    const fill = (card, ...parts) => card.replaceChildren(...[...parts, el("p", { class: "muted done", role: "status" }), el("p", { class: "error fail", role: "alert" })].filter(Boolean));
    const [mine, power, spot, auto, gone] = [this._mine, this._powerCard, this._spot, this._auto, this._gone];
    const [freq, bw, sf, cr] = info.radio;
    const offBy = Math.abs(info.drift ?? 0), clock = info.drift === null ? "–" : offBy < 5 ? t("clockOk") : `${t("clockOff")} ${offBy < 60 ? `${offBy} s` : span(offBy)}`;
    const node = this._client.state.nodes.find((item) => item.tag === this._tag);
    const skip = () => send(mine, async () => { await this._call("node", { action: "skip_firmware" }); this._info = await this._call("node_info"); });
    fill(mine, el("h2", {}, t("ndState")), this._firmware(info.firmware, skip),
      el("div", { class: "facts" }, [[t("model"), info.model || "–"], [t("version"), `${info.version || "–"}${info.firmware && !info.firmware.fresh && info.firmware.own === info.firmware.new ? ` (${t("fwLatest")})` : ""}`], [t("key"), info.key], [t("radioSet"), `${num(freq, "MHz")}, ${num(bw, "kHz")}, SF${sf}, CR 4/${cr}`]].map(([name, value]) => el("span", {}, el("span", { class: "muted" }, name), el("b", {}, value)))),
      el("p", { class: "muted" }, t("oneClient")),
      W.part(t("sClock"), el("div", { class: "row" }, el("span", {}, `${t("clock")}: ${clock}`), el("button", { class: "b", type: "button", onclick: () => save(mine, "clock") }, t("setClock"))),
      el("div", { class: "pills" }, W.advertButton(this._client, (text) => { mine.querySelector(".fail").textContent = text; }, this._tag), this._ask(t("reboot"), () => send(mine, () => this._call("node", { action: "reboot" })), t("rebootSure"))),
      el("p", { class: "muted" }, t("advertHelp"))),
      settings && W.part(t("msg_power"), W.mainsRow(this._client, this._tag, "pwNode", (wrong) => { mine.querySelector(".fail").textContent = wrong || ""; this._choice(); this._measures.redraw(); })),
      W.part(t("ctMine"), el("p", { class: "muted" }, t("ctMineHelp")), this._linkButton(t("ctMineLink"))),
      );
    list.status("state", node?.online === false ? t("offline") : `${info.name}${info.drift === null ? "" : `, ${t("clock").toLowerCase()}: ${clock}`}`, node?.online === false ? "bad" : info.drift !== null && offBy >= 60 ? "warn" : "ok");

    const box = powerBox({ client: this._client, id: this._tag, model: info.model, radio: info.radio, tx: info.tx, max: info.tx_max || 22, told: ({ over, known }) => list.status("power", `${this._info.tx} dBm${known ? `, ${t(over ? "ndOver" : "ndFits")}` : ""}`, over ? "bad" : known ? "ok" : "") });
    fill(power, el("h2", {}, t("sPower")), this._slide(t("tx"), info.tx, "dBm", 1, info.tx_max || 22, (value) => save(power, "tx", value), t("txHelp"), box.update, "tx"), box.box);

    fill(spot, el("h2", {}, t("ndNamePlace")), W.part([t("nodeName"), W.raw("name")], this._text(t("nodeName"), info.name, (value) => save(spot, "name", value), t("nodeNameHelp"))),
      W.part(t("sPosition"), this._place(info.lat, info.lon, (value) => save(spot, "position", value)), el("label", { class: "row" }, el("span", {}, t("share"), el("span", { class: "muted" }, el("br"), t("shareHelp"))), el("input", { type: "checkbox", class: "sw", checked: info.share, onchange: (ev) => save(spot, "share", ev.target.checked) }))));
    list.status("position", info.lat || info.lon ? t(info.share ? "ndShared" : "ndHidden") : t("ndNoPlace"));

    const KINDS_ALL = ["people", "relays", "rooms", "sensors"], own = !["all", "people", "none"].includes(info.auto), kinds = own ? info.auto.split("+") : [];
    fill(auto, this._pick(t("auto"), own ? "own" : info.auto, [["all", t("autoAll")], ["people", t("autoPeople")], ["own", t("autoOwn")], ["none", t("autoNone")]], (value) => save(auto, "auto", value === "own" ? KINDS_ALL.join("+") : value), t("autoHelp")),
      own && el("div", { class: "pills" }, KINDS_ALL.map((kind) => el("label", { class: "pick" }, el("input", { type: "checkbox", checked: kinds.includes(kind), onchange: (ev) => save(auto, "auto", KINDS_ALL.filter((item) => (item === kind ? ev.target.checked : kinds.includes(item))).join("+") || "none") }), t(`auk_${kind}`)))));

    const country = this._client.hass.config?.country, radio = info.radio.every((value) => value !== null && value !== undefined);
    const change = (action, value) => send(this._advanced, async () => { this._info = await this._call("node_radio", { action, ...(value && { value }) }); this._sets.load(); });
    fill(this._advanced, el("h2", {}, t("ndAdvanced")), ...nodeAdvanced(info, (name, value) => save(this._advanced, name, value)),
      radio && W.part([t("raTitle"), W.raw("radio")], ...radioBox({ radio: info.radio, trial: info.trial, name: info.name, node: true, country, act: change })));
    this._list.status("advanced", info.trial ? `${t("raTrial").toLowerCase()} ${W.clock(info.trial.until)}` : radio ? `${W.decimal(info.radio[0])} MHz` : "", info.trial ? "warn" : "");

    if (!settings) return;
    fill(gone, el("h2", {}, t("gdTitle")), W.part(t("sMissing"), this._slide(t("offlineAfter"), settings.offline, "min", 1, 60, (value) => send(gone, () => this._client.call("settings", { settings: { offline: value } })))));
    list.status("missing", `${t("ndMissing")}: ${t("ndAfter")} ${settings.offline} min`);
  }

  // Odnośnik meshcore:// do schowka. Bez klucza to nasz węzeł
  _linkButton(name, key) {
    const note = el("span", { class: "muted", role: "status" });
    return el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: async () => {
      try { await W.copy(await this._call("contact_link", key ? { key } : {}), note); } catch (err) { note.textContent = W.problem(err); }
    } }, name), note);
  }

  async _loadSignal(hours) {
    const tag = this._tag, [rows, noise] = await Promise.all([this._call("radio", { hours }), noiseOf(this._client, tag, hours)]);
    if (hours !== this._hours) return;
    [this._rows, this._noise] = [rows, noise];
    this._drawSignal();
  }

  _drawSignal() {
    this._signal.replaceChildren(el("h2", {}, t("signal")), el("p", { class: "muted" }, `${t("snr")}. ${t("snrNodeHears")} ${W.nodeName(this._client.state, this._tag)}.`),
      el("div", { class: "pills" }, [[24, "h24"], [72, "days3"], [168, "days7"]].map(([hours, key]) => el("button", { class: "chip", type: "button", "aria-pressed": String(hours === this._hours), onclick: () => {
        this._hours = hours;
        this._part(this._signal, t("signal"), () => this._loadSignal(hours));
      } }, t(key)))), el("div", {}, relayRows(this._rows, this._hours, this._client.state, this._tag, this._noise)));
    const best = this._rows.length && this._rows.reduce((one, two) => (two.snr > one.snr ? two : one));
    this._list.status("signal", best ? `${t("ndBest")}: ${W.decimal(Math.round(best.snr * 10) / 10)} dB` : t("noRelays"));
  }

  // Kto odpowiada wprost: jedno pytanie, potem przez kilkanaście sekund zbieranie odpowiedzi
  async _nearby(start = false) {
    clearTimeout(this._asking);
    const problem = el("p", { class: "error", role: "alert" });
    let found = null;
    try { found = await this._call("nearby", { start }); } catch (err) {
      if (!start) return;
      problem.textContent = W.problem(err);
      found = await this._call("nearby", {}).catch(() => null);
    }
    const now = Date.now() / 1000, busy = found && now < found.until, db = (value) => (typeof value === "number" ? W.snr(value, this._client.state, this._tag, "") : "–");
    if (found && !busy) this._list.status("near", `${t("nbFound")}: ${found.rows.length}`);
    this._around.replaceChildren(...[el("h2", {}, t("nbNode")), el("p", { class: "muted" }, t("nbNodeHelp")),
      el("div", { class: "pills" }, el("button", { class: "b", type: "button", disabled: !!found && now < found.again, onclick: (ev) => { ev.currentTarget.disabled = true; this._nearby(true); } }, t("nbNodeGo")), el("span", { class: "muted", role: "status" }, busy ? t("nbAsking") : found ? `${t("nbFound")}: ${found.rows.length} · ${W.clock(found.at)}` : "")), problem,
      found?.rows.length > 0 && el("table", {}, el("tr", {}, el("td"), el("td", { class: "muted" }, t("nbIn")), el("td", { class: "muted" }, t("nbOut"))), found.rows.map((row) => el("tr", {}, el("td", {}, row.name), el("td", {}, db(row.snr)), el("td", {}, db(row.back))))),
      found && !busy && !found.rows.length && el("p", { class: "muted" }, t("nbNobody"))].filter(Boolean));
    if (found && now < found.again) this._asking = setTimeout(() => this._nearby().catch(() => {}), busy ? 2500 : (found.again - now) * 1000 + 300);
  }

  // ---- kontakty ----

  _drawContacts() {
    const all = this._contacts, heard = this._view === "heard", count = (rows, id) => rows.filter(KINDS[id]).length;
    const mine = all.filter((item) => item.added !== heard), now = Date.now() / 1000;
    const rows = mine.filter(KINDS[this._filter]).filter((item) => item.name.toLowerCase().includes(this._find.toLowerCase())).sort(SORTS[this._sort[this._view]]);
    const list = el("div", { class: "people" }), remove = el("div", { class: "pills" });
    const status = el("p", { class: "error", role: "alert" });
    const buttons = () => {
      const size = this._chosen.size;
      remove.replaceChildren(...(size ? [this._ask(`${t("removeChosen")} (${size})`, () => this._remove(status), `${t("removeSure")} (${size})`), el("button", { class: "b", type: "button", onclick: () => { this._chosen.clear(); this._drawContacts(); } }, t("clear"))] : []));
    };
    const add = async (item, button) => {
      button.disabled = true;
      status.textContent = "";
      try {
        await this._call("node", { action: "add_contact", key: item.key });
        this._contacts = await this._call("contacts");
        this._drawContacts();
      } catch (err) { status.textContent = W.problem(err); button.disabled = false; }
    };
    const line = (item) => [t(TYPES[item.type] || "tOther"), item.heard ? `${t("heard")} ${ago(now - item.heard)}` : t("neverHeard"), item.hops !== null && (item.hops ? W.hopCount(item.hops) : t("direct")), item.km !== null && W.distance(["line", item.km]), item.own && t("ownRelay")].filter(Boolean).join(" · ");
    const map = async (item) => { const { openRoute } = await import(`./trasa.js${V}`); openRoute(this.shadowRoot, this._client, { sender: { name: item.name, place: item.place, goal: true }, relays: [], me: { name: this._info?.name || t("myNode"), place: this._info && (this._info.lat || this._info.lon) ? [this._info.lat, this._info.lon] : null }, km: item.km === null ? null : ["line", item.km] }, item.name); };
    const row = (item) => {
      const open = this._opened === item.key, id = `c-${item.key}`;
      const text = el("span", {}, item.name, el("br"), el("span", { class: "muted" }, line(item)));
      const more = el("button", { class: "more", type: "button", "aria-expanded": String(open), "aria-label": `${t("ctMore")}: ${item.name}`, onclick: () => { this._opened = open ? null : item.key; const top = list.scrollTop; this._drawContacts(); const now = this._contactCard.querySelector(".people"); now.scrollTop = top; now.querySelector(".about")?.scrollIntoView({ block: "nearest" }); } }, open ? "▴" : "▾");
      const box = heard ? null : el("input", { id, type: "checkbox", disabled: item.own, checked: this._chosen.has(item.key), onchange: (ev) => { if (ev.target.checked) this._chosen.add(item.key); else this._chosen.delete(item.key); buttons(); } });
      return el("div", { class: "person" }, el("div", { class: `line${heard ? " heard" : ""}` }, box, heard ? text : el("label", { for: id }, text), heard && el("button", { class: "b", type: "button", "aria-label": `${t("ctAdd")}: ${item.name}`, onclick: (ev) => add(item, ev.currentTarget) }, t("ctAdd")), more),
        open && el("div", { class: "about" }, el("p", { class: "muted" }, `${t("key")}: ${item.key.match(/.{4}/g).join(" ")}${item.place ? "" : ` · ${t("ctNoPlace")}`}`),
          el("div", { class: "pills" }, item.type === 2 && el("button", { class: "b", type: "button", onclick: () => this._trace(item) }, t("drTitle")),
            item.place && el("button", { class: "b", type: "button", onclick: () => map(item).catch(() => {}) }, t("rtShow")),
            !heard && el("button", { class: "b", type: "button", onclick: async (ev) => { const button = ev.currentTarget; button.disabled = true; try { await this._call("node", { action: "share_contact", key: item.key }); status.textContent = ""; button.textContent = `${t("ctShare")} ✓`; } catch (err) { status.textContent = W.problem(err); button.disabled = false; } } }, t("ctShare")),
            !heard && !item.own && this._ask(t("cdDrop"), () => { this._chosen = new Set([item.key]); return this._remove(status); }, t("cdSure"))), !heard && this._linkButton(t("ctLink"), item.key)));
    };
    list.replaceChildren(...rows.map(row));
    buttons();
    const field = el("input", { class: "field", type: "search", value: this._find, placeholder: t("findContact"), "aria-label": t("findContact"), onchange: (ev) => { this._find = ev.target.value.trim(); this._drawContacts(); } });
    const sort = el("label", { class: "sort" }, `${t("ctSort")}:`, el("select", { class: "field", onchange: (ev) => { this._sort[this._view] = ev.target.value; this._drawContacts(); } }, W.SORTING.map(([id, name]) => el("option", { value: id, selected: id === this._sort[this._view] }, t(name)))));
    const old = () => {
      this._chosen.clear();
      // Osób nie zaznaczamy: ktoś może rzadko nadawać, a kontakt jest potrzebny do rozmowy
      for (const item of rows) if (item.type !== 1 && !item.own && now - (item.heard || 0) > this._days * 86400) this._chosen.add(item.key);
      this._drawContacts();
      if (!this._chosen.size) this._contactCard.querySelector("[role=alert]").textContent = t("noOld");
    };
    const view = (id, name) => el("button", { type: "button", "aria-pressed": String(this._view === id), onclick: () => { this._view = id; this._filter = "all"; this._chosen.clear(); this._drawContacts(); } }, `${t(name)} ${all.filter((item) => item.added === (id === "saved")).length}`);
    const fresh = this._newcomers().map((item) => el("div", { class: "pop" }, el("span", {}, el("b", {}, `${t("nwNew")}: ${item.name}`), el("br"), el("span", { class: "muted" }, `${t("nwHeard")} ${now - item.first < 90 ? t("nwJust") : ago(now - item.first)}${item.hops === null ? "" : `, ${item.hops ? W.hopCount(item.hops) : t("direct")}`}`)),
      el("button", { class: "go", type: "button", "aria-label": `${t("ctAdd")}: ${item.name}`, onclick: (ev) => add(item, ev.currentTarget) }, t("ctAdd")), el("button", { class: "more", type: "button", "aria-label": `${t("nwHide")}: ${item.name}`, title: t("nwHide"), onclick: () => { this._hidden.add(item.key); this._drawContacts(); } }, "✕")));
    this._contactCard.replaceChildren(...[el("h2", {}, t("contacts")), ...fresh, el("div", { class: "seg" }, view("saved", "ctSaved"), view("heard", "ctHeard")),
      el("p", { class: "muted" }, heard ? t("ctHeardHelp") : `${t("inNode")}: ${mine.length}${this._info?.max_contacts ? ` / ${this._info.max_contacts}` : ""}. ${t("contactsHelp")}`),
      el("div", { class: "pills" }, [["all", "all"], ["people", "kPeople"], ["relays", "relays"], ["other", "kOther"]].map(([id, name]) => el("button", { class: "chip", type: "button", "aria-pressed": String(id === this._filter), onclick: () => { this._filter = id; this._chosen.clear(); this._drawContacts(); } }, `${t(name)} ${count(mine, id)}`))),
      el("div", { class: "find" }, field, sort),
      rows.length ? list : el("p", { class: "muted" }, t("empty")), remove, status,
      !heard && el("details", { class: "tidy", open: !!this._tidy, ontoggle: (ev) => { this._tidy = ev.target.open; } }, el("summary", {}, t("ctTidy")), el("div", {}, el("div", { class: "save" }, el("select", { class: "field", "aria-label": t("notHeardFor"), onchange: (ev) => { this._days = Number(ev.target.value); } }, [7, 14, 30, 90].map((days) => el("option", { value: days, selected: days === this._days }, `${t("notHeardFor")} ${days} ${t("u_d")}`))), el("button", { class: "b", type: "button", onclick: old }, t("choose"))), el("p", { class: "muted" }, t("chooseHelp"))))].filter(Boolean));
    const saved = all.filter((item) => item.added).length, room = this._info?.max_contacts;
    this._list.status("contacts", room ? `${saved} ${t("ndOf")} ${room} ${t("ndPlaces")}` : `${t("inNode")}: ${saved}`, room ? (saved / room > 0.9 ? "warn" : "ok") : "");
  }

  // Lista przekaźników zostaje u góry, a wybrany przekaźnik i wynik są pod nią
  _drawTrace(target) {
    this._tracing?.stop();
    this._tracing = null;
    const now = Date.now() / 1000, relays = (this._contacts || []).filter((item) => item.type === 2).sort(SORTS.new);
    const about = (item) => [item.heard ? `${t("heard")} ${ago(now - item.heard)}` : t("neverHeard"), item.km !== null && W.distance(["line", item.km])].filter(Boolean).join(" · ");
    this._list.status("route", target ? target.name : t("ndRoute"));
    if (!this._goal || !this._traceBox.contains(this._goal.root)) {
      this._goal = finder({ label: t("ndRouteTo"), about, pick: (item) => { this._drawTrace(item); this._tracing.root.scrollIntoView({ block: "nearest", behavior: "smooth" }); } });
      this._traceBox.replaceChildren(el("section", { class: "card" }, el("h2", {}, t("drTitle")), el("p", { class: "muted" }, t("ndRouteHelp")), el("span", {}, t("ndRouteTo")), this._goal.root));
    }
    this._goal.update({ rows: relays, chosen: target?.key || "" });
    const top = this._traceBox.firstChild;
    if (target) this._tracing = new TraceCard({ client: this._client, call: (name, data) => this._call(name, data), node: this._tag, target, relays, about, ago, close: () => this._drawTrace() });
    this._traceBox.replaceChildren(top, ...(this._tracing ? [this._tracing.root] : []));
  }

  _trace(target) {
    this._drawTrace(target);
    if (!W.isOpen("node", "route")) this._list.show("route");
    this._tracing.root.scrollIntoView({ block: "nearest", behavior: "smooth" });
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
}

const PART_SIZE = { basic: 5, forward: 7, advanced: 17, device: 7 };

// Czy przekaźnik milczy: kilka pytań bez odpowiedzi albo pilnowanie, i nikt go potem nie słyszał
const isQuiet = ({ guard, mute, fails }) => (guard?.quiet ? !(guard.heard > (mute || guard.from || 0)) : fails >= 3 && !(guard?.heard > mute));

class Relays extends Page {
  show(view) {
    this._shown = view;
    if (!this._stage) return;
    if (view === "base" && !this._base) { this._base = document.createElement("mesh-radio-chat-relay-base"); this._base.setup(this._client); }
    this._stage.replaceChildren(view === "base" ? this._base : this._own);
    if (this._bar) this._bar.hidden = view === "base";
  }

  disconnectedCallback() { super.disconnectedCallback(); clearInterval(this._ticking); clearTimeout(this._again); }

  _start() {
    if (this._stop) return;
    this._relays = [];
    this._stop = this._client.listen((event) => { if (event.type === "relay") { this._got += 1; this._merge(event.node, event.relays); this._draw(); } });
    this._card = el("section", { class: "card" }, el("p", { class: "muted" }, t("loading")));
    this._which = el("div", { class: "tiles", role: "group" });
    this._frame = this._main = el("div", { class: "frame" }, this._card);
    // Moje: zarządzanie dodanymi przekaźnikami, Baza: nazwy wszystkich usłyszanych
    this._own = el("main", {}, this._which, this._frame);
    this._stage = el("div");
    this.shadowRoot.replaceChildren(el("style", {}, CSS), this._stage);
    this.show(this._shown || "mine");
    this._part(this._card, t("relays"), async () => {
      const nodes = W.coreNodes(this._client.state);
      const lists = await Promise.all(nodes.map((node) => this._client.call("relays", { node: node.tag })));
      nodes.forEach((node, index) => this._merge(node.tag, lists[index]));
      // Przekaźnik pracuje na tej samej częstotliwości co węzeł, który się z nim łączy
      this._radios = {};
      if (this._relays.length) await Promise.all(nodes.map((node) => this._client.call("node_info", { node: node.tag }).then((info) => { this._radios[node.tag] = info.radio; }, () => {})));
      this._draw();
    });
  }

  // Ten sam przekaźnik może być dodany w kilku węzłach. Kafelek jest jeden, od węzła, przez który się z nim łączymy
  _merge(node, rows) {
    this._relays = [...this._relays.filter((item) => item.node !== node && !rows.some((row) => row.key === item.key && row.chosen !== false)), ...rows.filter((item) => item.chosen !== false).map((item) => ({ ...item, node, id: item.key }))].sort((a, b) => a.name.localeCompare(b.name));
  }

  // Węzeł, przez który łączymy się z przekaźnikiem, nie działa
  _down(relay) { return this._client.state.nodes.find((node) => node.tag === relay.node)?.online === false; }

  // Inny węzeł z hasłem tego przekaźnika. Nic nie nadaje
  async _through(relay, node) {
    if (this._busy || node === relay.node) return;
    this._problem = this._done = "";
    try {
      await this._client.call("relay_through", { key: relay.key, node });
      const nodes = W.coreNodes(this._client.state), lists = await Promise.all(nodes.map((item) => this._client.call("relays", { node: item.tag })));
      nodes.forEach((item, index) => this._merge(item.tag, lists[index]));
      this._done = `${t("saved")} ✓`;
    } catch (err) { this._problem = W.problem(err); }
    this._draw();
  }

  // ---- przekaźniki ----

  _draw() {
    const nodes = W.coreNodes(this._client.state), how = [[t("adRelay1"), [[`${t("adOpen")} MeshCore`, "meshcore"]]], [t("adRelay2")]];
    if (!this._relays.length) {
      this._which.replaceChildren(this._adder(t("adRelay"), how));
      this._frame.classList.add("free");
      this._main.replaceChildren(el("section", { class: "card" }, el("h2", {}, t("relays")), el("p", {}, t("noRelay"))));
      return;
    }
    // Postęp odczytu nie może skasować wpisywanego tekstu
    if (this.shadowRoot.activeElement?.matches("input:not([type=checkbox]):not([type=range])")) return;
    const relay = this._relays.find((item) => item.id === this._relay) || this._relays[0];
    this._relay = relay.id;
    const nodeName = (tag) => W.nodeName(this._client.state, tag), mains = (item) => W.mains(this._client.state, item.key), volted = (item) => t(mains(item) ? "ms_supply" : "battery");
    this._whose(relay.name);
    this._tiles(this._relays.map((item) => ({ id: item.id, name: item.name, on: this._down(item) ? undefined : isQuiet(item) ? false : item.status ? true : undefined, todo: item.copy?.due && item.copy.remind && t("kpRelay"), lines: [
      !this._down(item) && isQuiet(item) && t("rlQuiet"), item.copy?.due && item.copy.remind && t("kpRelay"),
      item.status ? `${volted(item)}: ${num(item.status.v.bat && Math.round(item.status.v.bat / 10) / 100, "V")} · ${stamp(item.status.t)}` : t("notRead"),
      nodes.length > 1 && `${t("viaNode")} ${nodeName(item.node)}${this._down(item) ? `, ${t("rnDown")}` : ""}`] })), relay.id, (id) => { if (this._busy) return; this._relay = id; this._problem = this._done = ""; this._draw(); }, this._adder(t("adRelay"), how));
    const busy = !!this._busy;
    const run = (action, data = {}) => this._run(relay, action, data);
    const set = (name) => (value) => run("set", { name, value });
    const { status, neighbours, settings, regions, version } = relay;
    const values = settings?.v || {};
    const title = (key, part, action, label = part ? "refresh" : "readAll2") => el("h3", {}, el("span", {}, t(key), part && el("span", { class: "muted" }, ` · ${stamp(part.t)}`)), el("button", { class: "b", type: "button", onclick: () => (action === "regions" ? run("read", { name: action }) : run(action)) }, t(label)));
    // Każdy dział to osobna karta. Odczyt ustawień jest wspólny, więc jego przycisk jest w każdym, którego dotyczy
    const items = [], states = [];
    let body;
    const add = (...parts) => body.append(...parts.filter(Boolean));
    const part = (id, name, state = "", kind = "") => { body = el("section", { class: `card parts${busy ? " busy" : ""}` }); items.push([id, name, body]); states.push([id, state, kind]); };
    // Każdy dział czyta tylko swoje. Zapis sprzed tej wersji miał jeden wspólny czas
    const read = (id) => {
      const seen = relay.parts?.v[id] || (id === "device" ? null : settings), missing = relay.parts?.v[id]?.missing || [], all = PART_SIZE[id];
      add(el("h3", {}, el("span", {}, items.at(-1)[1], seen && el("span", { class: "muted" }, ` · ${stamp(seen.t)}`)), el("button", { class: "b", type: "button", onclick: () => run("read", { name: id }) }, t(seen ? "refresh" : "readAll2"))),
        !seen && el("p", { class: "muted" }, t("readHelp")),
        missing.length > 0 && el("div", { class: "row missing" }, el("span", {}, el("b", {}, `${t("rdGot")} ${all - missing.length} ${t("ndOf")} ${all}. `), `${t("rdMissing")}: ${missing.map((name) => (name === "radio" ? t("raTitle") : nameOf(name)[0])).join(", ")}.`), el("button", { class: "go", type: "button", onclick: () => run("read", { name: id, value: 1 }) }, t("rdFinish"))));
    };

    // Kto milczy, tego stare liczby nie mogą wyglądać jak obecne. Jedno pytanie bez odpowiedzi to jeszcze nie milczenie
    const { guard, came } = relay, fresh = guard?.heard && Date.now() / 1000 - guard.heard < 43200;
    const dead = isQuiet(relay);
    const silent = (dead && (relay.mute || guard?.from || guard?.last)) || null, deaf = !dead && relay.mute && fresh ? relay.mute : null, once = !dead && !deaf && relay.mute;
    const moment = (sec) => `${W.when(sec)}${W.when(sec) === W.clock(sec) ? "" : ` ${W.clock(sec)}`}`;

    const volt = status?.v.bat && num(Math.round(status.v.bat / 10) / 100, "V");
    part("state", t("ndRelay"), relay.trial ? `${t("raTrial").toLowerCase()} ${W.clock(relay.trial.until)}` : silent ? `${t("rlSilent").toLowerCase()} ${moment(silent)}` : deaf || once ? t("rlOnceState") : status ? `${volt ? `${volt}, ` : ""}${stamp(status.t)}` : t("notRead"), relay.trial ? "warn" : silent ? "bad" : deaf ? "warn" : status ? "ok" : "gone");
    add(el("h2", {}, t("ndRelay")), el("p", { class: "muted" }, [`${t("key")} ${relay.key}`, nodes.length > 1 && `${t("viaNode")} ${nodeName(relay.node)}`, version && `${t("version")}: ${version.v}${relay.firmware && !relay.firmware.fresh && relay.firmware.own === relay.firmware.new ? ` (${t("fwLatest")})` : ""}`].filter(Boolean).join(", ")),
      this._down(relay) && el("div", { class: "alarm" }, el("b", {}, `${t("rnNode")} ${nodeName(relay.node)} ${t("rnDown")}.`), ` ${t("rnDownHelp")}`, el("div", { class: "pills", style: "margin-top:10px" }, (relay.ways || []).filter((item) => item.added && item.node !== relay.node && nodes.find((node) => node.tag === item.node)?.online).map((item) => el("button", { class: "go", type: "button", onclick: () => this._through(relay, item.node) }, `${t("rnSwitch")} ${nodeName(item.node)}`)))),
      silent && !relay.trial && el("div", { class: "alarm" }, el("b", {}, `${t("rlSilent")} ${moment(silent)}.`), status && ` ${t("rlRead")} ${moment(status.t)}.`, el("div", {}, t("rlFar"), relay.way && ` ${t("rlTryForget")}`)),
      deaf && !relay.trial && el("div", { class: "soft" }, el("b", {}, t("rlHears")), ` ${t("rlHeardAt")} ${moment(guard.heard)}, ${t("rlNoAnswer")} ${moment(deaf)}.`, el("div", {}, relay.way ? t("rlTryForget") : came ? t("rlTryWay") : "")),
      once && !relay.trial && el("p", { class: "muted" }, `${t("rlOnce")} (${moment(once)}).`),
      this._firmware(relay.firmware, () => run("skip_firmware")));
    add(title("state", status, "status"));
    if (!status) add(el("p", { class: "muted" }, `${t("notRead")}.`));
    if (status) {
      const s = status.v;
      add(el("div", { class: `facts${silent ? " old" : ""}` }, [[volted(relay), num(s.bat && Math.round(s.bat / 10) / 100, "V")], [t(silent ? "rlUptime" : "uptime"), s.uptime ? span(s.uptime) : "–"], [t("noise"), num(s.noise_floor, "dBm")], [t("snrRelay"), num(s.last_snr, "dB")], [t("received"), num(s.nb_recv)], [t("sentCount"), num(s.nb_sent)], [t("airtime"), s.uptime ? `${W.decimal(Math.round((s.airtime / s.uptime) * 1000) / 10)} %` : "–"]].map(([name, value]) => el("span", {}, el("span", { class: "muted" }, name), el("b", {}, value)))));
    }
    const way = relay.way ?? (relay.hops === null || relay.hops === undefined ? null : []);
    const ways = relay.ways || [], far = (item) => (!item.added ? t("rnNoPassword") : item.hops === null ? t("rnNoWay") : item.hops ? `${t("rnHops")}: ${item.hops}` : t("rnStraight"));
    const through = ways.length > 1 && el("div", { class: "way" }, el("span", {}, el("b", {}, t("rnTitle")), el("span", { class: "muted" }, el("br"), t("rnHelp"))),
      el("select", { class: "field", style: "width:auto;max-width:100%", "aria-label": t("rnTitle"), disabled: busy, onchange: (ev) => this._through(relay, ev.target.value) }, ways.map((item) => el("option", { value: item.node, selected: item.node === relay.node, disabled: !item.added }, `${nodeName(item.node)} · ${far(item)}`))));
    add(el("h3", {}, t("rlWay")), through, ways.some((item) => !item.added) && el("p", { class: "muted" }, t("rnAdd")), el("div", { class: "way" }, el("span", {}, el("b", {}, way ? (way.length ? way.join(" → ") : t("rlStraight")) : t("rlNoWay")), way && el("span", { class: "muted" }, el("br"), t("rlSaved"))), way && el("button", { class: silent || deaf ? "go" : "b", type: "button", onclick: () => run("forget_way") }, t("rlForget"))), way && el("p", { class: "muted" }, t("rlForgetHelp")),
      came && el("div", { class: "way" }, el("span", {}, el("b", {}, came.way.length ? [...came.way].reverse().join(" → ") : t("rlStraight")), el("span", { class: "muted" }, el("br"), `${t("rlCame")}, ${moment(came.at)}`)), !came.same && el("button", { class: deaf && !way ? "go" : "b", type: "button", onclick: () => run("use_way") }, t("rlUse"))),
      came && !came.same && el("p", { class: "muted" }, t("rlUseHelp")));
    add(el("h3", {}, t("orders")), el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => run("advert") }, t("advert")), el("button", { class: "b", type: "button", onclick: () => run("zerohop") }, t("advertNear")), el("button", { class: "b", type: "button", onclick: () => run("login") }, t("login")), this._ask(t("rebootRelay"), () => run("reboot"), t("rebootSure"))), el("p", { class: "muted" }, t("loginHelp")));

    if (this._measuresFor !== `${relay.node}:${relay.id}`) {
      this._measuresFor = `${relay.node}:${relay.id}`;
      this._measuresState = "";
      this._measures = new Pomiary({ client: this._client, node: relay.node, key: relay.key, note: (relay.ways || []).filter((item) => item.added).length > 1 ? `${t("rnCharts")} ${nodeName(relay.node)}.` : "", mains: () => W.mains(this._client.state, relay.key), told: (text) => { this._measuresState = text; this._parts?.status("measures", text); } });
      this._measures.load();
    }
    part("measures", t("msTitle"), this._measuresState);
    items.at(-1)[2] = this._measures.root;

    part("near", t("neighbours"), neighbours ? `${t("ndCount")}: ${neighbours.v.length}` : t("notRead"));
    add(title("neighbours", neighbours, "neighbours"));
    const { search } = relay, now = Date.now() / 1000, looking = search?.state === "waiting", left = el("span", { class: "muted", role: "status" });
    const tick = () => { left.textContent = looking ? `${t("nbSearching")} ${Math.max(0, Math.round(search.until - Date.now() / 1000))} s` : search?.state === "failed" ? t("nbFailed") : search ? `${t("nbNew")}: ${(neighbours?.v || []).filter((row) => row.new).length}` : ""; };
    tick();
    clearInterval(this._ticking);
    clearTimeout(this._again);
    if (looking) this._ticking = setInterval(tick, 1000);
    else if (search && now < search.again) this._again = setTimeout(() => this._draw(), (search.again - now) * 1000 + 300);
    add(el("div", { class: "pills" }, el("button", { class: "b", type: "button", disabled: looking || (!!search && now < search.again), onclick: () => run("search") }, t("nbGo")), left), el("p", { class: "muted" }, t("nbHelp")));
    if (neighbours?.v.length) add(el("p", { class: "muted" }, `${t("snrRelayHears")} ${relay.name}.`));
    if (neighbours) add(neighbours.v.length ? el("table", { class: "neigh" }, neighbours.v.map((row) => el("tr", {}, el("td", {}, row.name, row.new && el("b", { class: "tag on" }, t("nbFresh"))), el("td", {}, typeof row.snr === "number" ? W.snr(row.snr, this._client.state, null, "") : "–"), el("td", { class: "muted" }, ago(row.ago)),
      el("td", {}, row.key && this._ask(t("remove"), () => run("forget_neighbour", { name: row.key }), t("sureShort"), "link"))))) : el("p", { class: "muted" }, t("noNeighbours")));

    const device = relay.parts?.v.device, source = device && values["pwrmgt.source"];
    part("device", t("dvTitle"), !device ? t("notRead") : source ? t(source === "external" ? "dvExternal" : "dvBattery") : values.board || "", device ? "ok" : "");
    read("device");
    add(...deviceParts({ relay, values: device ? values : {}, run, set, ask: (...args) => this._ask(...args), stamp, mains: mains(relay), power: this._client.state.settings && W.part(t("msg_power"), W.mainsRow(this._client, relay.key, "pwRelay", (wrong) => { this._problem = wrong || ""; this._measures.redraw(); this._draw(); })) }));

    const power = values.tx !== undefined && powerBox({ client: this._client, id: relay.key, radio: this._radios[relay.node], tx: Number(values.tx) });
    const intervals = (list, unit) => [[0, t("off")], ...list.map((value) => [value, `${value} ${t(unit)}`])];
    const has = (name) => values[name] !== undefined;
    if (relay.clock) {
      part("clock", t("zgTitle"), relay.clock.off === null ? t("notRead") : silent && !relay.clock.bad ? `${t("rlOld")} ${moment(relay.clock.at)}` : relay.clock.bad ? offText(relay.clock) : t("zgGood"), relay.clock.off === null || (silent && !relay.clock.bad) ? "gone" : relay.clock.bad ? "bad" : "ok");
      add(...clockParts(this._client, relay, run, (...args) => this._ask(...args)));
    }

    if (relay.guard) {
      const on = guard.hours !== null, { news } = guard;
      const chosen = () => ({ ...this._client.state.settings.guard });
      const keep = async (hours) => {
        const { [relay.key]: _old, ...others } = chosen();
        try {
          await this._client.call("settings", { settings: { guard: hours ? { ...others, [relay.key]: hours } : others } });
          this._merge(relay.node, await this._client.call("relays", { node: relay.node }));
        } catch (err) { this._problem = W.problem(err); }
        this._draw();
      };
      part("guard", t("gdTitle"), guard.quiet ? t("gdQuiet") : on ? `${t("gdEvery").toLowerCase()} ${guard.hours} ${t("hoursShort")}` : t("off"), guard.quiet ? "bad" : on ? "ok" : "");
      add(el("h2", {}, t("gdTitle")),
        el("label", { class: "row" }, el("span", {}, t("gdOn"), el("span", { class: "muted" }, el("br"), t("gdHelp"))), el("input", { type: "checkbox", class: "sw", checked: on, onchange: (ev) => keep(ev.target.checked ? 3 : 0) })),
        on && this._slide(t("gdEvery"), guard.hours, t("hoursShort"), 1, 24, keep, t("gdDelay")),
        guard.quiet && el("p", { class: "error" }, `${t("gdQuiet")}.`),
        el("p", { class: "muted" }, `${t("gdLast")}: ${guard.last ? moment(guard.last) : "–"}.`));
      if (on && news) {
        const tell = async (change) => {
          try {
            await this._client.call("settings", { settings: { relay_news: { ...this._client.state.settings.relay_news, [relay.key]: { ...news, ...change } } } });
            this._merge(relay.node, await this._client.call("relays", { node: relay.node }));
          } catch (err) { this._problem = W.problem(err); }
          this._draw();
        };
        const line = (id, name, help, checked = news[id], change = (value) => ({ [id]: value })) => el("label", { class: "row" }, el("span", {}, el("b", { class: "nm" }, name), help && el("span", { class: "muted" }, el("br"), help)), el("input", { type: "checkbox", class: "sw", checked, onchange: (ev) => tell(change(ev.target.checked)) }));
        const volts = (value) => `${t("nwBattery")} ${W.decimal(value.toFixed(1))} V`, low = line("battery", volts(news.battery || 3.5), "", news.battery > 0, (value) => ({ battery: value ? 3.5 : 0 }));
        add(W.part(t("nwTitle"), line("quiet", t("nwQuiet"), t("nwQuietHelp")), line("clock", t("nwClock"), t("nwClockHelp")), line("boot", t("nwBoot"), t("nwBootHelp")), !mains(relay) && low,
          !mains(relay) && news.battery > 0 && el("input", { type: "range", min: 3, max: 4, step: 0.1, value: news.battery, "aria-label": t("nwBattery"), oninput: (ev) => { low.querySelector(".nm").textContent = volts(Number(ev.target.value)); }, onchange: (ev) => tell({ battery: Number(ev.target.value) }) }),
          line("repeat", t("nwRepeat"), t("nwRepeatHelp")), el("p", { class: "muted" }, t("nwNight"))));
      }
    }

    part("basic", t("ndBasic"), has("tx") ? `${values.tx} dBm` : t("notRead"));
    read("basic");
    add(...[
      has("name") && W.part([t("nodeName"), W.raw("name")], this._text(t("nodeName"), values.name, set("name"), t("relayNameHelp"))),
      has("tx") && W.part(t("sPower"), this._slide(t("tx"), Number(values.tx), "dBm", 1, 22, set("tx"), t("txHelp"), power.update, "tx"), power.box),
      has("lat") && has("lon") && W.part([t("sPosition"), W.raw("lat, lon")], this._place(values.lat, values.lon, async (value) => { if (await run("set", { name: "lat", value: value.lat })) await run("set", { name: "lon", value: value.lon }); }),
        has("advert.loc") && el("div", {}, setLine(t("avLoc"), "advert.loc", t("avLocHelp"), values["advert.loc"], ["prefs", "share", "none"].map((id) => [id, t(`loc_${id}`)]), set("advert.loc")))),
    ].filter(Boolean));

    part("forward", t("ndForward"), has("repeat") ? `${t("repeat").toLowerCase()}: ${t(values.repeat === "on" ? "on" : "off")}` : t("notRead"), has("repeat") ? (values.repeat === "on" ? "ok" : "warn") : "");
    read("forward");
    if (values.repeat === "off") add(el("div", { class: "soft" }, el("b", {}, t("rlOff")), ` ${t("rlOffHelp")}`));
    add(...[
      has("repeat") || has("flood.max") || has("flood.max.unscoped") || has("path.hash.mode") || has("loop.detect") ? W.part(t("sForward"),
        has("repeat") && el("div", { class: "row" }, el("span", {}, el("b", { class: "nm" }, t("repeat")), " ", W.raw("repeat"), " ", el("b", { class: `tag ${values.repeat === "on" ? "on" : "off"}` }, t(values.repeat === "on" ? "on" : "off")), el("span", { class: "muted" }, el("br"), t("repeatHelp"))), values.repeat === "on" ? this._ask(t("turnOff"), () => run("set", { name: "repeat", value: "off" }), t("repeatSure")) : el("button", { class: "b", type: "button", onclick: () => run("set", { name: "repeat", value: "on" }) }, t("turnOn"))),
        has("flood.max") && this._slide(t("floodMax"), Number(values["flood.max"]), "", 0, 64, set("flood.max"), t("floodMaxHelp"), undefined, "flood.max"),
        has("flood.max.unscoped") && this._slide(t("floodUnscoped"), Number(values["flood.max.unscoped"]), "", 0, 64, set("flood.max.unscoped"), t("floodUnscopedHelp"), undefined, "flood.max.unscoped"),
        has("path.hash.mode") && this._pick(t("hash"), values["path.hash.mode"], [[0, `${t("hash1")} (0)`], [1, `${t("hash2")} (1)`], [2, `${t("hash3")} (2)`]], set("path.hash.mode"), t("hashHelp"), "path.hash.mode"),
        has("loop.detect") && this._pick(t("loop"), values["loop.detect"], [["off", `${t("off")} (off)`], ["minimal", `${t("loop1")} (minimal)`], ["moderate", `${t("loop2")} (moderate)`], ["strict", `${t("loop3")} (strict)`]], set("loop.detect"), t("loopHelp"), "loop.detect"),
      ) : null,
      has("flood.advert.interval") || has("advert.interval") ? W.part(t("sAdverts"),
        has("flood.advert.interval") && this._pick(t("floodAdvert"), values["flood.advert.interval"], intervals([12, 24, 47, 72, 168], "u_h"), set("flood.advert.interval"), t("floodAdvertHelp"), "flood.advert.interval"),
        has("advert.interval") && this._pick(t("nearAdvert"), values["advert.interval"], intervals([60, 120, 180, 240], "u_min"), set("advert.interval"), "", "advert.interval"),
      ) : null,
    ].filter(Boolean));

    part("regions", t("relayRegions"), regions ? `${t("ndOn")}: ${regions.v.filter((item) => item.on).length}` : t("notRead"));
    if (!regions) add(title("relayRegions", regions, "regions"), el("p", { class: "muted" }, t("relayRegionsHelp")));
    else {
      const name = el("input", { class: "field", placeholder: t("regionName"), "aria-label": t("regionName"), maxLength: 30 });
      const parent = el("select", { class: "field", "aria-label": t("rgParent") }, el("option", { value: "" }, t("rgTop")), regions.v.filter((item) => item.name !== "*").map((item) => el("option", { value: item.name }, `${t("rgIn")} ${item.name}`)));
      const change = (region, value, above) => run("region", { name: region, value, ...(above && { parent: above }) });
      add(title("relayRegions", regions, "regions"), el("p", { class: "muted" }, t("relayRegionsHelp")),
        el("div", { class: "lines" }, regions.v.map((item) => el("div", { class: "row" }, el("span", { style: `padding-left:${Math.min(4, item.level) * 14}px` }, item.name === "*" ? t("unscoped") : item.name),
          el("span", { class: "pills" }, item.name !== "*" && this._ask(t("remove"), () => change(item.name, "remove"), t("sureShort"), "link"), el("input", { type: "checkbox", class: "sw", "aria-label": item.name, checked: item.on, onchange: (ev) => change(item.name, ev.target.checked ? "on" : "off") }))))),
        el("div", { class: "save rg" }, name, parent, el("button", { class: "b", type: "button", onclick: () => name.value.trim() && change(name.value.trim().replace(/^#/, "").toLowerCase(), "add", parent.value) }, t("add"))), el("p", { class: "muted" }, t("rgHelp")));
    }
    const { access } = relay;
    part("access", t("acTitle"), access ? `${t("ndCount")}: ${access.v.length}` : t("notRead"));
    add(title("acTitle", access, "access"), ...accessParts({ access, run, ask: (...args) => this._ask(...args) }));
    const ownRadio = this._radios[relay.node], { config } = this._client.hass;
    part("advanced", t("ndAdvanced"), relay.trial ? `${t("raTrial").toLowerCase()} ${W.clock(relay.trial.until)}` : has("dutycycle") ? `${t("avDuty").toLowerCase()}: ${values.dutycycle}%` : t("notRead"),
      relay.trial ? "warn" : has("dutycycle") && values.radio && Number(values.dutycycle) > (bandFor(values.radio.split(",").map(Number), config?.country)?.duty ?? 100) ? "warn" : "");
    read("advanced");
    if (relay.parts?.v.advanced) add(el("p", { class: "muted" }, t("avHelp")), ...relayAdvanced(values, set, { band: values.radio && bandFor(values.radio.split(",").map(Number), config?.country), regions }));
    if (values.radio) add(W.part([t("raTitle"), W.raw("radio")], ...radioBox({ radio: values.radio, own: ownRadio, trial: relay.trial, name: relay.name, node: false, country: config?.country, act: (action, value, name) => run(`radio_${action}`, { value, ...(name && { name }) }) })));

    // Zestawy pytają serwer osobno, więc nie powstają od nowa przy każdym rysowaniu
    if (this._setsFor !== `${relay.node}:${relay.id}`) {
      this._setsFor = `${relay.node}:${relay.id}`;
      this._sets = new Zestawy({ call: (data) => this._client.call("sets", { ...data, node: relay.node, key: relay.key }), relay: true, told: (...told) => { this._setsState = told; this._parts?.status("sets", ...told); }, after: () => this._draw() });
      this._setsState = [""];
      this._sets.load();
    } else if (!busy && this._wasBusy) this._sets.load();
    this._wasBusy = busy;
    part("sets", t("stTitle"), ...this._setsState);
    items.at(-1)[2] = this._sets.root;

    const note = el("p", { class: `note ${this._problem ? "error" : "muted"}`, role: "alert" }, busy ? `${t(this._busy === "clock_repair" ? "zgRepairing" : "waitingRelay")}${this._total ? ` ${t("rdGot")} ${this._got} ${t("ndOf")} ${this._total}.` : ""}` : this._problem || this._done || "");
    if (relay.copy) {
      part("copy", t("kpKeyTitle"), relay.copy.at ? copyBrief(relay.copy) : t("ndNoKey"), relay.copy.at ? "ok" : relay.copy.remind ? "bad" : "");
      add(...copyParts(relay.copy, async (does, value = true) => {
        this._merge(relay.node, await this._client.call("backup", { node: relay.node, key: relay.key, action: does, value }));
        this._draw();
      }, true));
    }
    const list = W.parts("relay", items, [el("span", { class: "muted" }, el("b", {}, t("rlDots")), ` ${t("rlDotsHelp")}`)],
      [[t("gView"), ["state", "measures", "near", "device"]], [t("gSet"), ["basic", "forward", "regions", "clock", "guard", "access", "advanced"]], [t("gCopies"), ["sets", "copy"]]]);
    for (const state of states) list.status(...state);
    this._parts = list;
    for (const [id, , card] of items) if (!["sets", "measures"].includes(id)) W.boxed(card, { first: true });
    this._main.replaceChildren(list.root);
    // Zawsze widoczne, bo przycisk bywa daleko od góry strony
    this._bar?.remove();
    this._bar = note.textContent ? el("div", { class: "bar" }, note) : null;
    if (this._bar) this.shadowRoot.append(this._bar);
    // Potwierdzenie znika samo, błąd zostaje do następnego polecenia
    clearTimeout(this._hide);
    if (this._done && !busy) this._hide = setTimeout(() => { this._done = ""; this._bar?.remove(); }, 6000);
  }

  async _run(relay, action, data) {
    if (this._busy) return false;
    this._busy = action;
    // Przy odczycie działu widać, ile odpowiedzi już przyszło
    this._got = 0;
    this._total = action === "read" ? (data.value ? relay.parts?.v[data.name]?.missing.length : PART_SIZE[data.name]) || 0 : 0;
    this._problem = this._done = "";
    this.shadowRoot.activeElement?.blur();
    this._draw();
    try {
      const rows = await this._client.call("relay", { key: relay.key, node: relay.node, action, ...data });
      const { result } = rows.find((row) => row.key === relay.key) || {};
      this._merge(relay.node, rows.map(({ result: _result, ...row }) => row));
      if (result?.state === "other") this._problem = `${t("setOther")}: ${result.got} (${t("setWanted")} ${result.want}).`;
      else if (result?.state === "unchecked") this._problem = t("setUnchecked");
      else if (action === "read" && rows.find((row) => row.key === relay.key)?.parts?.v[data.name]?.missing.length) this._done = "";
      else this._done = `${t(result ? "setSame" : action === "reboot" || action === "radio_keep" ? "rebooting" : action === "clock_repair" ? "zgRepaired" : "doneOk")} ✓`;
    } catch (err) {
      this._problem = err?.code === "refused" ? `${t("e_refused")} ${err.message || ""}` : W.problem(err);
      await this._client.call("relays", { node: relay.node }).then((rows) => this._merge(relay.node, rows)).catch(() => {});
    }
    this._busy = false;
    this._draw();
    return !this._problem;
  }
}
for (const [name, page] of [["node", Node], ["relays", Relays]]) if (!customElements.get(`mesh-radio-chat-${name}`)) customElements.define(`mesh-radio-chat-${name}`, page);
