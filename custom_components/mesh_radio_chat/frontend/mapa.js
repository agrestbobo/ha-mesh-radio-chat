// Okienko z mapą: podkład, przesuwanie i przybliżanie. Bez zewnętrznych bibliotek.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const SIZE = 256, MAX = 14;
const NS = "http://www.w3.org/2000/svg";
export const svg = (tag, attributes, text) => {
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

export const CSS = `${W.CSS}
dialog{width:min(860px,calc(100vw - 16px));max-width:none;max-height:calc(100dvh - 60px);border:1px solid var(--divider-color);border-radius:14px;padding:0;background:var(--card-background-color);color:var(--primary-text-color)}
dialog::backdrop{background:rgba(0,0,0,.55)}
.head{display:flex;align-items:center;gap:12px;padding:12px 16px}.head b{flex:1;font-size:17px;font-weight:500;overflow-wrap:anywhere}
.map{position:relative;height:min(52vh,420px);overflow:hidden;background:var(--secondary-background-color);touch-action:none;cursor:grab;user-select:none}
.map img{position:absolute;width:256px;height:256px;pointer-events:none;max-width:none}.map svg{position:absolute;inset:0;width:100%;height:100%;max-width:none;pointer-events:none}
.map svg text{font-size:13px;font-weight:500;fill:#111;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}
.zoom{position:absolute;top:10px;right:10px;display:grid;gap:6px}.zoom button{width:44px;height:44px;font-size:22px;background:var(--card-background-color)}
.by{position:absolute;right:0;bottom:0;background:rgba(255,255,255,.8);color:#222;font-size:11px;padding:1px 6px}.by a{color:#222}
.wide{width:calc(100vw - 16px);max-height:calc(100dvh - 16px)}.wide .map{height:max(300px,calc(100dvh - 340px))}
.inline .map{height:min(60vh,520px);border-radius:12px}.inline .head{padding:0 0 12px;justify-content:flex-end}.inline .head b{display:none}.inline .body{padding:14px 0 0}@media (pointer:coarse){.inline .map{height:min(50vh,400px);touch-action:pan-y}}
.body{padding:14px 16px;display:flex;flex-direction:column;gap:10px}.stops{margin:0;padding:0 0 0 26px;display:grid;gap:4px;line-height:1.4}.stops .muted{margin-left:6px}`;

// Punkty podaje this._places, a rysuje je this._paint(obraz, położenie na ekranie, szerokość)
export class MapDialog extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }); this._role = "img"; }

  _open(client, name, title, body, style = "") {
    Object.assign(this, { _client: client, _title: name });
    // Mapa w dziale strony zamiast w okienku: bez zamykania, za to z powiększeniem
    const larger = this._larger, props = larger ? { class: "inline" } : { class: this._wideView ? "wide" : "", "aria-label": name, onclose: () => this.remove(), onclick: (ev) => { if (ev.target === this._dialog) this._dialog.close(); } };
    this._dialog = el(larger ? "div" : "dialog", props,
      el("div", { class: "head" }, el("b", {}, title), el("button", { class: "b", type: "button", onclick: () => (larger ? larger() : this._dialog.close()) }, t(larger ? "nmFull" : "close"))),
      this._map = el("div", { class: "map" }),
      el("div", { class: "body" }, body,
        this._missing = el("p", { class: "muted", hidden: true }, t("rtNoTiles")),
        this._switch = el("label", { class: "row" }, el("span", {}, t("rtTiles"), el("span", { class: "muted" }, el("br"), t("rtTilesHelp"))), el("input", { type: "checkbox", class: "sw", checked: client.state.prefs.map_tiles, onchange: (ev) => {
          const on = ev.target.checked;
          client.state.prefs.map_tiles = on;
          if (on) this._unlock(); else this._draw();
          client.setPrefs({ map_tiles: on }).catch(() => {});
        } }))));
    this.shadowRoot.replaceChildren(el("style", {}, CSS + style), this._dialog);
    if (larger) return;
    this._dialog.showModal();
    this._remember();
  }

  // Mapa to osobny krok w historii, więc „wstecz” na telefonie zamyka ją, a rozmowa zostaje
  _remember() {
    const step = `${Date.now()}`;
    let leaving = false;
    const back = () => {
      window.removeEventListener("popstate", back);
      if (!leaving) { this._forget = null; this.remove(); }
    };
    history.pushState({ ...history.state, mapa: step }, "");
    window.addEventListener("popstate", back);
    this._forget = () => {
      leaving = history.state?.mapa === step;
      if (leaving) history.back();
      else window.removeEventListener("popstate", back);
    };
    // Okno ukryte razem z rozmową dalej blokowałoby całą stronę
    this._seen = new ResizeObserver(() => { if (!this._dialog.offsetWidth) this.remove(); });
    this._seen.observe(this._dialog);
  }

  disconnectedCallback() {
    this._watch?.disconnect();
    this._seen?.disconnect();
    clearTimeout(this._later);
    this._forget?.();
    this._forget = null;
    this._closed?.();
  }

  _start() {
    this._fit();
    this._drag();
    if (this._client.state.prefs.map_tiles) this._unlock();
    this._watch = new ResizeObserver(() => { if (this._map.clientWidth !== this._wide) this._fit(); });
    this._watch.observe(this._map);
  }

  _nothing(text) { this._map.style.height = "auto"; this._map.replaceChildren(el("p", { class: "muted", style: "padding:16px" }, text)); }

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

  // Wszystkie punkty w okienku, z miejscem na nazwy
  _fit(places = this._places) {
    const { clientWidth: w, clientHeight: h } = this._map, points = places.map(world);
    this._wide = w;
    if (!w) return; // dział jest zwinięty, dopasuje się po otwarciu
    const range = (axis) => { const list = points.map((point) => point[axis]); return [Math.min(...list), Math.max(...list)]; };
    const [left, right] = range(0), [top, bottom] = range(1);
    this._center = [(left + right) / 2, (top + bottom) / 2];
    const fits = (span, room) => (span ? Math.log2(Math.max(60, room) / span / SIZE) : MAX);
    this._zoom = Math.max(3, Math.min(12, Math.min(fits(right - left, w - 130), fits(bottom - top, h - 80))));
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
    this._map.addEventListener("pointerup", (ev) => {
      // Dotknięcie bez przesunięcia to wybór punktu
      if (from && Math.hypot(ev.clientX - from[0], ev.clientY - from[1]) < 6) { const box = this._map.getBoundingClientRect(); this._tap?.(ev.clientX - box.left, ev.clientY - box.top); }
      from = null;
    });
    this._map.addEventListener("pointercancel", () => { from = null; });
  }

  // Po dopasowaniu zoom bywa ułamkiem, a przyciski wracają do pełnych, na których podkład jest najostrzejszy
  _step(by) { this._zoom = Math.max(3, Math.min(MAX, by > 0 ? Math.floor(this._zoom + 0.01) + 1 : Math.ceil(this._zoom - 0.01) - 1)); this._draw(); }

  _draw() {
    if (!this._center) return;
    const { clientWidth: w, clientHeight: h } = this._map, level = Math.round(this._zoom), count = 2 ** level, scale = SIZE * 2 ** this._zoom, step = scale / count;
    const left = this._center[0] * scale - w / 2, top = this._center[1] * scale - h / 2;
    const at = (place) => { const [x, y] = world(place); return [x * scale - left, y * scale - top]; };
    const nodes = [], tiles = this._client.state.prefs.map_tiles && this._token;
    // Te same kafelki zostają, żeby mapa nie migała przy przesuwaniu
    const old = this._tiles || new Map();
    this._tiles = new Map();
    if (tiles) {
      for (let x = Math.floor(left / step); x * step < left + w; x++) {
        for (let y = Math.max(0, Math.floor(top / step)); y * step < top + h && y < count; y++) {
          const spot = `${level}/${((x % count) + count) % count}/${y}`;
          const tile = old.get(spot) || el("img", { alt: "", draggable: false, onerror: (ev) => { ev.currentTarget.style.visibility = "hidden"; }, src: `/api/map_tiles/raster/${spot}.png?token=${encodeURIComponent(tiles)}` });
          // Pełne piksele, żeby między kafelkami nie było szpar
          const [x1, y1, x2, y2] = [x * step - left, y * step - top, (x + 1) * step - left, (y + 1) * step - top].map(Math.round);
          Object.assign(tile.style, { transform: `translate(${x1}px,${y1}px)`, width: `${x2 - x1}px`, height: `${y2 - y1}px` });
          this._tiles.set(spot, tile);
          nodes.push(tile);
        }
      }
    }
    const image = svg("svg", { role: this._role, "aria-label": this._title });
    this._paint(image, at, w);
    nodes.push(image, el("div", { class: "zoom" }, this._extra?.(), el("button", { class: "b", type: "button", "aria-label": t("rtIn"), onclick: () => this._step(1) }, "+"), el("button", { class: "b", type: "button", "aria-label": t("rtOut"), onclick: () => this._step(-1) }, "−")));
    if (tiles) nodes.push(el("div", { class: "by" }, "© ", el("a", { href: "https://www.openstreetmap.org/copyright", target: "_blank", rel: "noopener" }, "OpenStreetMap")));
    this._map.replaceChildren(...nodes);
  }
}

// Nazwa obok punktu, chyba że zasłoniłaby inną
export const label = (taken, x, y, width, text, size = 100, gap = 12) => {
  const right = x < width - size - gap, box = [right ? x + gap : x - size - gap, y - 10, size, 20];
  if (taken.some(([a, b, c, d]) => box[0] < a + c && a < box[0] + box[2] && box[1] < b + d && b < box[1] + box[3])) return null;
  taken.push(box);
  return svg("text", { x: right ? x + gap : x - gap, y: y + 5, "text-anchor": right ? "start" : "end" }, text);
};
