// Mapa sieci: przekaźniki, które słyszy węzeł, w kolorach siły odbioru. Tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const { MapDialog, svg, label } = await import(`./mapa.js${V}`);
const DAY = 86400, FAR = "#1e88e5", QUIET = "#9e9e9e", REFRESH = 30000, AWAY = 26;

const CSS = `
.legend{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:.9em}.legend i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:-1px;box-shadow:0 0 0 1px rgba(0,0,0,.25)}
.about{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap;border-top:1px solid var(--divider-color);padding-top:10px;min-height:44px}.about b{font-weight:500;overflow-wrap:anywhere}.about div>span{display:block}
.map svg g{outline:none}.map svg g:focus-visible .dot{stroke:#212121;stroke-width:4}`;

class NetworkMap extends MapDialog {
  async show(client, watching, toggle) {
    Object.assign(this, { _client: client, _watching: watching, _toggle: toggle, _role: "group" });
    const { nodes } = client.state, mark = (color, text) => el("span", {}, el("i", { style: `background:${color}` }), text);
    const option = (key, text) => el("label", { class: "row" }, el("span", {}, text), el("input", { type: "checkbox", class: "sw", onchange: (ev) => { this[key] = ev.target.checked; this._refresh(); } }));
    this._error = el("p", { class: "error", role: "alert" });
    this._open(client, t("nmTitle"), t("nmTitle"), [
      nodes.length > 1 && el("label", { class: "stack" }, t("nmNode"), el("select", { class: "field", onchange: (ev) => { this._node = ev.target.value; this._chosen = null; this._load(true); } }, nodes.map((node) => el("option", { value: node.tag, selected: node.tag === this._node }, node.name)))),
      el("div", { class: "legend" }, W.SIGNAL.map((color, level) => mark(color, t(`sig${level}`))), mark(FAR, t("nmFar")), mark(QUIET, t("nmQuiet"))),
      this._about = el("div", { class: "about", "aria-live": "polite" }),
      this._count = el("p", { class: "muted" }),
      option("_links", t("nmLinks")), option("_hide", t("nmHide")), this._error], CSS);
    await this._load(true);
    this._timer = setInterval(() => this._map.clientWidth && this._load(), REFRESH);
  }

  _closed() { clearInterval(this._timer); }

  async _load(fit = false) {
    const node = this._node;
    let data;
    try { data = await this._client.call("network", node ? { node } : {}); } catch (err) { this._error.textContent = W.problem(err); return; }
    if (node !== this._node || !this.isConnected) return;
    this._error.textContent = "";
    this._data = data;
    const { place } = data.me;
    if (!data.relays.length) { this._count.textContent = ""; this._about.hidden = true; this._ready = false; this._nothing(t("nmNothing")); return; }
    this._about.hidden = false;
    this._map.style.height = "";
    // Na start okolica: węzeł i to, co słyszy wprost
    const near = data.relays.filter((row) => row.direct).map((row) => row.place);
    this._places = [...(near.length ? near : data.relays.map((row) => row.place)), ...(place ? [place] : [])];
    if (!this._watch) this._start(); else if (fit || !this._ready) this._fit();
    this._ready = true;
    this._refresh();
  }

  _quiet(row) { return Date.now() / 1000 - row.seen > DAY; }
  _level(row) { return typeof row.snr === "number" && Date.now() / 1000 - row.direct < DAY ? W.signal(row.snr, this._client.state, this._data.node) : -1; }
  _color(row) { return this._quiet(row) ? QUIET : W.SIGNAL[this._level(row)] || FAR; }
  get _rows() { return this._data.relays.filter((row) => !(this._hide && this._quiet(row))); }

  _refresh() {
    if (!this._ready) return;
    const rows = this._rows, { missing } = this._data;
    if (!rows.some((row) => row.key === this._chosen)) this._chosen = null;
    this._count.textContent = `${t("nmCount")}: ${rows.length}. ${missing ? `${t("nmMissing")}: ${missing}.` : ""}`;
    this._draw();
    this._tell();
  }

  _tell() {
    const row = this._data.relays.find((item) => item.key === this._chosen);
    if (!row) { this._about.replaceChildren(el("span", { class: "muted" }, t("nmPick"))); return; }
    const level = this._level(row), on = this._watching(row.key);
    const how = this._quiet(row) ? t("nmQuiet") : level < 0 ? t("nmFarLong") : el("span", {}, `${row.name} → `, W.heardAs(row.snr, this._client.state, this._data.node, W.me(this._client.state, this._data.node), t("average")), `, ${t(`sig${level}`)}`);
    this._about.replaceChildren(el("div", {}, el("b", {}, row.name), el("span", { class: "muted" }, `${typeof row.km === "number" ? `${row.km < 1 ? `${t("kmUnder")} 1` : Math.round(row.km)} km ${t("nmFrom")}, ` : ""}${t("rbHeardAt")} ${W.when(row.seen)}`), el("span", {}, how)),
      el("button", { class: "b", type: "button", "aria-pressed": String(on), onclick: async () => { await this._toggle(row.key, !on); this._tell(); } }, t(on ? "cuOff" : "cuOn")));
  }

  _extra() { return el("button", { class: "b", type: "button", title: t("nmAll"), "aria-label": t("nmAll"), onclick: () => this._fit(this._rows.map((row) => row.place).concat(this._data.me.place ? [this._data.me.place] : [])) }, "⤢"); }

  _choose(key) { this._chosen = key; this._refresh(); }

  _tap(x, y) {
    const near = (this._spots || []).map(([row, a, b]) => [Math.hypot(a - x, b - y), row]).sort((one, two) => one[0] - two[0])[0];
    if (near && near[0] < 24) this._choose(near[1].key);
  }

  // Słyszane wprost bywają tuż obok węzła, więc odsuwamy je spod jego znacznika, w ich prawdziwym kierunku
  _apart([x, y], heard) {
    const close = this._spots.filter(([row, a, b]) => heard(row) && Math.hypot(a - x, b - y) < AWAY).slice(0, 7)
      .map((spot) => ({ spot, turn: Math.atan2(spot[2] - y, spot[1] - x) })).sort((one, two) => one.turn - two.turn);
    close.forEach((item, index) => {
      if (index) item.turn = Math.max(item.turn, close[index - 1].turn + 0.85);
      item.spot[1] = x + AWAY * Math.cos(item.turn);
      item.spot[2] = y + AWAY * Math.sin(item.turn);
    });
  }

  _paint(image, at, w) {
    const { me, links } = this._data, places = new Map(this._data.relays.map((row) => [row.key, row.place])), focused = this.shadowRoot.activeElement?.dataset?.key;
    if (me.place) places.set("", me.place);
    if (this._links) {
      for (const [one, two] of links) {
        const [x1, y1] = at(places.get(one)), [x2, y2] = at(places.get(two));
        image.append(svg("line", { x1, y1, x2, y2, stroke: "#fff", "stroke-width": 5, opacity: 0.8 }), svg("line", { class: "link", x1, y1, x2, y2, stroke: "#37474f", "stroke-width": 2 }));
      }
    }
    // Najważniejsze na wierzchu i z nazwą: wybrany, słyszane wprost, z tras, milczące
    const order = (row) => (row.key === this._chosen ? 0 : this._quiet(row) ? 3 : this._level(row) < 0 ? 2 : 1);
    const rows = [...this._rows].sort((one, two) => order(one) - order(two)), taken = [], dots = [];
    this._spots = rows.map((row) => [row, ...at(row.place)]);
    if (me.place) this._apart(at(me.place), (row) => order(row) < 2);
    if (me.place) {
      const [x, y] = at(me.place);
      dots.push(svg("rect", { x: x - 9, y: y - 9, width: 18, height: 18, rx: 4, fill: "#212121", stroke: "#fff", "stroke-width": 2.5 }));
    }
    for (const [row, x, y] of this._spots) {
      const dot = svg("g", { role: "button", tabindex: 0, "aria-label": row.name, "data-key": row.key });
      dot.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); this._choose(row.key); } });
      if (row.key === this._chosen) dot.append(svg("circle", { cx: x, cy: y, r: 14, fill: "none", stroke: "#212121", "stroke-width": 3 }));
      dot.append(svg("circle", { class: "dot", cx: x, cy: y, r: order(row) > 1 ? 7 : 9, fill: this._color(row), stroke: "#fff", "stroke-width": 2 }));
      dots.push(dot);
      if (x > 0 && x < w && y > 0 && y < this._map.clientHeight) dots.push(label(taken, x, y, w, row.name, row.name.length * 8, row.key === this._chosen ? 19 : 12));
    }
    // Nazwa węzła na końcu: ważniejsze, co jest obok niego
    if (me.place) dots.push(label(taken, ...at(me.place), w, me.name, me.name.length * 8));
    image.append(...dots.filter(Boolean).reverse());
    if (focused) queueMicrotask(() => image.querySelector(`[data-key="${focused}"]`)?.focus());
  }
}
if (!customElements.get("mesh-radio-chat-network")) customElements.define("mesh-radio-chat-network", NetworkMap);

const openNetwork = (host, client, watching, toggle, node) => {
  const view = document.createElement("mesh-radio-chat-network");
  Object.assign(view, { _wideView: true, _node: node });
  host.append(view);
  return view.show(client, watching, toggle);
};

// Mapa w dziale „Baza i mapa”. Dane pobiera dopiero, gdy ktoś go otworzy
export const networkBox = (host, client, watching, toggle) => {
  const view = document.createElement("mesh-radio-chat-network");
  view._larger = () => openNetwork(host, client, watching, toggle, view._node).catch(() => {});
  const seen = new IntersectionObserver((items) => { if (items.some((item) => item.isIntersecting)) { seen.disconnect(); view.show(client, watching, toggle).catch(() => {}); } });
  view.style.cssText = "display:block;min-height:1px";
  seen.observe(view);
  return view;
};
