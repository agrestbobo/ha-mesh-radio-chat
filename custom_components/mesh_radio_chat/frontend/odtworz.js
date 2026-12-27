// Odtwarzanie ruchu na mapie: jedna godzina, pakiet po pakiecie. Tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const { MapDialog, svg, label } = await import(`./mapa.js${V}`);
const HOUR = 3600, TRAIL = 60, SPEED = 60; // widać ostatnią minutę, a godzina trwa minutę

class Replay extends MapDialog {
  async show(client, node, first, relay) {
    Object.assign(this, { _client: client, _node: node, _at: HOUR, _relay: relay });
    const last = Math.floor(Date.now() / 1000 / HOUR) * HOUR, hours = [];
    for (let at = last; at + HOUR > first && hours.length < 24; at -= HOUR) hours.push(at);
    this._error = el("p", { class: "error", role: "alert" });
    this._clock = el("span");
    this._bar = el("input", { type: "range", min: 0, max: HOUR, step: 10, value: this._at, "aria-label": t("tfTime"), oninput: (ev) => { this._stop(); this._at = Number(ev.target.value); this._show(); } });
    this._button = el("button", { class: "go", type: "button", onclick: () => (this._timer ? this._stop() : this._play()) }, t("tfPlay"));
    this._count = el("p", { class: "muted" });
    const title = `${t("tfReplay")}${relay ? `: ${relay.name}` : ""}`;
    this._open(client, title, title, [
      el("label", { class: "stack" }, t("tfHour"), el("select", { class: "field", onchange: (ev) => this._load(Number(ev.target.value)) }, hours.map((at) => el("option", { value: at }, `${W.when(at) === W.clock(at) ? "" : `${W.when(at)}, `}${W.clock(at)}–${W.clock(at + HOUR)}`)))),
      el("div", { class: "row" }, this._button, this._clock), this._bar, this._count, this._error]);
    await this._load(last);
  }

  _closed() { this._stop(); }

  async _load(start) {
    this._stop();
    this._wanted = start;
    let data;
    try { data = await this._client.call("traffic_replay", { ...(this._node ? { node: this._node } : {}), ...(this._relay ? { key: this._relay.key } : {}), start }); } catch (err) { this._error.textContent = W.problem(err); return; }
    if (start !== this._wanted || !this.isConnected) return;
    this._error.textContent = "";
    this._data = data;
    this._spots = new Map(data.relays.map((row) => [row.key, row]));
    this._empty = !data.packets.length;
    this._button.disabled = this._bar.disabled = this._empty;
    if (this._empty) { this._count.textContent = this._clock.textContent = ""; this._nothing(t("tfReplayNone")); return; }
    this._map.style.height = "";
    this._at = 0;
    this._places = [...data.relays.map((row) => row.place), ...(data.me.place ? [data.me.place] : [])];
    if (this._watch) this._fit(); else this._start();
    this._show();
  }

  _play() {
    if (this._at >= HOUR) this._at = 0;
    this._button.textContent = t("tfPause");
    let before = performance.now();
    this._timer = setInterval(() => {
      const now = performance.now();
      this._at = Math.min(HOUR, this._at + ((now - before) / 1000) * SPEED);
      before = now;
      this._show();
      if (this._at >= HOUR) this._stop();
    }, 100);
  }

  _stop() { clearInterval(this._timer); this._timer = null; if (this._button) this._button.textContent = t("tfPlay"); }

  _show() {
    if (this._empty) return;
    this._bar.value = this._at;
    this._clock.textContent = W.clock(this._data.start + Math.min(HOUR - 1, this._at));
    this._count.textContent = `${t("tfPackets")}: ${this._data.packets.filter(([at]) => at <= this._at).length} / ${this._data.packets.length}`;
    this._draw();
  }

  _paint(image, at, w) {
    if (!this._data || this._empty) return;
    const { me, packets } = this._data, lit = new Set(), taken = [], dots = [];
    const place = (key) => (key ? this._spots.get(key).place : me.place);
    for (const [when, path] of packets) {
      const age = this._at - when;
      if (age < 0 || age > TRAIL) continue;
      const stops = [...path, ...(me.place ? [""] : [])], fade = 1 - (age / TRAIL) * 0.8;
      for (const key of path) lit.add(key);
      for (let n = 1; n < stops.length; n++) {
        const [x1, y1] = at(place(stops[n - 1])), [x2, y2] = at(place(stops[n]));
        image.append(svg("line", { x1, y1, x2, y2, stroke: "#fff", "stroke-width": 5, opacity: 0.7 * fade }), svg("line", { class: "hop", x1, y1, x2, y2, stroke: "#d84315", "stroke-width": 2.5, opacity: fade }));
      }
    }
    if (me.place) {
      const [x, y] = at(me.place);
      dots.push(svg("rect", { x: x - 9, y: y - 9, width: 18, height: 18, rx: 4, fill: "#212121", stroke: "#fff", "stroke-width": 2.5 }), label(taken, x, y, w, me.name, me.name.length * 8));
    }
    for (const row of [...this._data.relays].sort((one, two) => lit.has(two.key) - lit.has(one.key))) {
      const [x, y] = at(row.place), on = lit.has(row.key);
      dots.push(svg("circle", { class: "dot", cx: x, cy: y, r: on ? 9 : 6, fill: on ? "#d84315" : "#78909c", stroke: "#fff", "stroke-width": 2 }));
      if (on && x > 0 && x < w && y > 0 && y < this._map.clientHeight) dots.push(label(taken, x, y, w, row.name, row.name.length * 8));
    }
    image.append(...dots.filter(Boolean).reverse());
  }
}
if (!customElements.get("mesh-radio-chat-replay")) customElements.define("mesh-radio-chat-replay", Replay);

export const openReplay = (host, client, node, first, relay = null) => {
  const view = document.createElement("mesh-radio-chat-replay");
  host.append(view);
  return view.show(client, node, first, relay);
};
