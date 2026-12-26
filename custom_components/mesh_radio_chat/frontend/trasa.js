// Droga wiadomości przez przekaźniki: na mapie albo jako sama linia. Bez zewnętrznych bibliotek.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const SIZE = 256, MAX = 14;
const NS = "http://www.w3.org/2000/svg";
const svg = (tag, attributes, text) => {
  const node = document.createElementNS(NS, tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  if (text) node.textContent = text;
  return node;
};
// Położenie na mapie świata o szerokości 1
const world = ([lat, lon]) => {
  const s = Math.sin((lat * Math.PI) / 180);
  return [(lon + 180) / 360, 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)];
};

// Kolejne miejsca trasy. Odcinek jest niepewny, gdy pomiędzy był przekaźnik bez położenia
export const segments = (route) => {
  const stops = [{ ...route.sender, end: "sender" }, ...route.relays, { ...route.me, end: "me" }];
  const parts = [];
  let last = null, gap = false;
  for (const stop of stops) {
    // Nadawca zwykle nie podaje położenia, więc jego brak to nie dziura w trasie
    if (!stop.place) { gap ||= stop.end !== "sender"; continue; }
    if (last) parts.push({ from: last, to: stop, sure: !gap });
    last = stop;
    gap = false;
  }
  return { stops, parts };
};

const CSS = `${W.CSS}
dialog{width:min(860px,calc(100vw - 16px));max-width:none;max-height:calc(100dvh - 60px);border:1px solid var(--divider-color);border-radius:14px;padding:0;background:var(--card-background-color);color:var(--primary-text-color)}
dialog::backdrop{background:rgba(0,0,0,.55)}
.head{display:flex;align-items:center;gap:12px;padding:12px 16px}.head b{flex:1;font-size:17px;font-weight:500;overflow-wrap:anywhere}
.map{position:relative;height:min(52vh,420px);overflow:hidden;background:var(--secondary-background-color);touch-action:none;cursor:grab;user-select:none}
.map img{position:absolute;width:256px;height:256px;pointer-events:none;max-width:none}.map svg{position:absolute;inset:0;width:100%;height:100%;max-width:none;pointer-events:none}
.map svg text{font-size:13px;font-weight:500;fill:#111;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}
.zoom{position:absolute;top:10px;right:10px;display:grid;gap:6px}.zoom button{width:44px;height:44px;font-size:22px;background:var(--card-background-color)}
.by{position:absolute;right:0;bottom:0;background:rgba(255,255,255,.8);color:#222;font-size:11px;padding:1px 6px}.by a{color:#222}
.body{padding:14px 16px;display:flex;flex-direction:column;gap:10px}.stops{margin:0;padding:0 0 0 26px;display:grid;gap:4px;line-height:1.4}.stops .muted{margin-left:6px}`;

class Route extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }); }

  show(client, route, title) {
    Object.assign(this, { _client: client, _route: route });
    const { stops, parts } = segments(route);
    this._stops = stops.filter((stop) => stop.place);
    this._parts = parts;
    const label = (stop) => (stop.end === "sender" ? `${stop.name} (${t("rtSender")})` : stop.end === "me" ? `${stop.name} (${t("rtMe")})` : stop.name);
    this._dialog = el("dialog", { "aria-label": t("rtTitle"), onclose: () => { this._watch?.disconnect(); clearTimeout(this._later); this.remove(); }, onclick: (ev) => { if (ev.target === this._dialog) this._dialog.close(); } },
      el("div", { class: "head" }, el("b", {}, title), el("button", { class: "b", type: "button", onclick: () => this._dialog.close() }, t("close"))),
      this._map = el("div", { class: "map" }),
      el("div", { class: "body" }, route.km && el("div", {}, W.distance(route.km, true)),
        el("ol", { class: "stops" }, stops.map((stop) => el("li", {}, label(stop), !stop.place && el("span", { class: "muted" }, t("rtNoPlace"))))),
        typeof route.snr === "number" && client.state.prefs.signal && el("div", {}, `${t("rtLast")}: `, W.snr(route.snr, client.state, route.node)),
        parts.some((part) => !part.sure) && el("p", { class: "muted" }, t("rtDashed")),
        this._missing = el("p", { class: "muted", hidden: true }, t("rtNoTiles")),
        this._switch = el("label", { class: "row" }, el("span", {}, t("rtTiles"), el("span", { class: "muted" }, el("br"), t("rtTilesHelp"))), el("input", { type: "checkbox", class: "sw", checked: client.state.prefs.map_tiles, onchange: (ev) => {
          const on = ev.target.checked;
          client.state.prefs.map_tiles = on;
          if (on) this._unlock(); else this._draw();
          client.setPrefs({ map_tiles: on }).catch(() => {});
        } }))));
    this.shadowRoot.replaceChildren(el("style", {}, CSS), this._dialog);
    this._dialog.showModal();
    if (!this._stops.length) { this._map.style.height = "auto"; this._map.replaceChildren(el("p", { class: "muted", style: "padding:16px" }, t("rtNothing"))); return; }
    this._fit();
    this._drag();
    if (client.state.prefs.map_tiles) this._unlock();
    this._watch = new ResizeObserver(() => { if (this._map.clientWidth !== this._wide) this._fit(); });
    this._watch.observe(this._map);
  }

  // Kafelki podaje Home Assistant (od 2026.9). Jego przepustka zmienia się co 30 minut
  async _unlock() {
    clearTimeout(this._later);
    try {
      this._token = (await this._client.hass.callWS({ type: "map_tiles/access_token" })).token;
      if (this.isConnected) this._later = setTimeout(() => this._unlock(), 20 * 60000);
    } catch (err) { this._token = null; }
    this._missing.hidden = !!this._token;
    this._switch.hidden = !this._token;
    this._draw();
  }

  // Cała trasa w okienku, z miejscem na nazwy
  _fit() {
    const { clientWidth: w, clientHeight: h } = this._map, points = this._stops.map((stop) => world(stop.place));
    this._wide = w;
    const range = (axis) => { const list = points.map((point) => point[axis]); return [Math.min(...list), Math.max(...list)]; };
    const [left, right] = range(0), [top, bottom] = range(1);
    this._center = [(left + right) / 2, (top + bottom) / 2];
    const fits = (span, room) => (span ? Math.log2(Math.max(60, room) / span / SIZE) : MAX);
    this._zoom = Math.max(3, Math.min(12, Math.floor(Math.min(fits(right - left, w - 130), fits(bottom - top, h - 80)))));
    this._draw();
  }

  _drag() {
    let from = null;
    this._map.addEventListener("pointerdown", (ev) => { if (ev.target.closest("button,a")) return; from = [ev.clientX, ev.clientY, ...this._center]; this._map.setPointerCapture(ev.pointerId); });
    this._map.addEventListener("pointermove", (ev) => {
      if (!from) return;
      const scale = SIZE * 2 ** this._zoom;
      this._center = [from[2] - (ev.clientX - from[0]) / scale, from[3] - (ev.clientY - from[1]) / scale];
      this._draw();
    });
    for (const type of ["pointerup", "pointercancel"]) this._map.addEventListener(type, () => { from = null; });
  }

  _step(by) { this._zoom = Math.max(3, Math.min(MAX, this._zoom + by)); this._draw(); }

  _draw() {
    if (!this._center) return;
    const { clientWidth: w, clientHeight: h } = this._map, count = 2 ** this._zoom, scale = SIZE * count;
    const left = this._center[0] * scale - w / 2, top = this._center[1] * scale - h / 2;
    const at = (place) => { const [x, y] = world(place); return [x * scale - left, y * scale - top]; };
    const nodes = [], tiles = this._client.state.prefs.map_tiles && this._token;
    // Te same kafelki zostają, żeby mapa nie migała przy przesuwaniu
    const old = this._tiles || new Map();
    this._tiles = new Map();
    if (tiles) {
      for (let x = Math.floor(left / SIZE); x * SIZE < left + w; x++) {
        for (let y = Math.max(0, Math.floor(top / SIZE)); y * SIZE < top + h && y < count; y++) {
          const spot = `${this._zoom}/${((x % count) + count) % count}/${y}`;
          const tile = old.get(spot) || el("img", { alt: "", draggable: false, onerror: (ev) => { ev.currentTarget.style.visibility = "hidden"; }, src: `/api/map_tiles/raster/${spot}.png?token=${encodeURIComponent(tiles)}` });
          tile.style.transform = `translate(${x * SIZE - left}px,${y * SIZE - top}px)`;
          this._tiles.set(spot, tile);
          nodes.push(tile);
        }
      }
    }
    const image = svg("svg", { role: "img", "aria-label": t("rtTitle") });
    const { state } = this._client, { snr, node } = this._route;
    for (const { from, to, sure } of this._parts) {
      // SNR znamy tylko dla ostatniego odcinka
      const paint = to.end === "me" && sure && typeof snr === "number" && state.prefs.signal ? W.SIGNAL[W.signal(snr, state, node)] : "#c2410c";
      const [x1, y1] = at(from.place), [x2, y2] = at(to.place);
      image.append(svg("line", { x1, y1, x2, y2, stroke: "#fff", "stroke-width": 7, "stroke-linecap": "round", opacity: 0.85 }),
        svg("line", { x1, y1, x2, y2, stroke: paint, "stroke-width": 3.5, "stroke-linecap": "round", ...(sure ? {} : { "stroke-dasharray": "2 9" }) }));
      // Kierunek: od nadawcy do nas. Na bardzo krótkim odcinku strzałka zasłoniłaby punkty
      if (Math.hypot(x2 - x1, y2 - y1) > 34) {
        const turn = (Math.atan2(y2 - y1, x2 - x1) * 180) / Math.PI;
        image.append(svg("path", { class: "arrow", d: "M-7 -8L9 0L-7 8L-3 0z", transform: `translate(${(x1 + x2) / 2} ${(y1 + y2) / 2}) rotate(${turn})`, fill: paint, stroke: "#fff", "stroke-width": 2, "stroke-linejoin": "round" }));
      }
    }
    const taken = [];
    for (const stop of this._stops) {
      const [x, y] = at(stop.place), number = this._route.relays.indexOf(stop) + 1 || "";
      image.append(svg("circle", { cx: x, cy: y, r: stop.end ? 8 : 6, fill: stop.end === "me" ? "#15803d" : stop.end ? "#1d4ed8" : "#c2410c", stroke: "#fff", "stroke-width": 2.5 }));
      // Nazwa obok, chyba że zasłoniłaby inną. Pełna lista jest pod mapą
      const right = x < w - 110, box = [right ? x + 12 : x - 112, y - 10, 100, 20];
      if (taken.some(([a, b, c, d]) => box[0] < a + c && a < box[0] + box[2] && box[1] < b + d && b < box[1] + box[3])) continue;
      taken.push(box);
      image.append(svg("text", { x: right ? x + 12 : x - 12, y: y + 5, "text-anchor": right ? "start" : "end" }, stop.name.length > 16 ? `${stop.name.slice(0, 15)}…` : stop.name || String(number)));
    }
    nodes.push(image, el("div", { class: "zoom" }, el("button", { class: "b", type: "button", "aria-label": t("rtIn"), onclick: () => this._step(1) }, "+"), el("button", { class: "b", type: "button", "aria-label": t("rtOut"), onclick: () => this._step(-1) }, "−")));
    if (tiles) nodes.push(el("div", { class: "by" }, "© ", el("a", { href: "https://www.openstreetmap.org/copyright", target: "_blank", rel: "noopener" }, "OpenStreetMap")));
    this._map.replaceChildren(...nodes);
  }
}
if (!customElements.get("mesh-radio-chat-route")) customElements.define("mesh-radio-chat-route", Route);

export const openRoute = (host, client, route, title) => {
  const view = document.createElement("mesh-radio-chat-route");
  host.append(view);
  view.show(client, route, title);
};
