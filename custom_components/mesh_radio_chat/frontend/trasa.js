// Droga wiadomości przez przekaźniki: na mapie albo jako sama linia.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const { MapDialog, svg, label } = await import(`./mapa.js${V}`);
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

class Route extends MapDialog {
  show(client, route, title) {
    this._route = route;
    const { stops, parts } = segments(route);
    this._stops = stops.filter((stop) => stop.place);
    this._places = this._stops.map((stop) => stop.place);
    // Gdzie jest osoba: same punkty, bo linia udawałaby drogę wiadomości
    const { where } = route;
    this._parts = route.only ? [] : parts;
    const full = (stop) => (stop.end === "sender" ? `${stop.name} (${t(stop.goal ? "drGoal" : "rtSender")})` : stop.end === "me" ? `${stop.name} (${t("rtMe")})` : stop.name);
    if (route.only) {
      const far = where.km == null ? "" : `${W.distance(["line", where.km])} ${t("kmFromMe")}`;
      this._open(client, t("whTitle"), title, [el("div", {}, where.kind === "near" ? `${t("whNear")} ${where.name}${far && `, ${far}`}.` : t("whExact")),
        where.kind === "exact" && far && el("div", {}, far), where.kind === "near" && el("p", { class: "muted" }, t("whNearHelp"))]);
      this._start();
      return;
    }
    this._open(client, t("rtTitle"), title, [route.km && el("div", {}, W.distance(route.km, true)),
      el("ol", { class: "stops" }, stops.map((stop) => el("li", {}, full(stop), !stop.place && el("span", { class: "muted" }, t("rtNoPlace"))))),
      typeof route.snr === "number" && client.state.prefs.signal && el("div", {}, `${t("rtLast")}: `, W.snr(route.snr, client.state, route.node)),
      parts.some((part) => !part.sure) && el("p", { class: "muted" }, t("rtDashed"))]);
    if (this._stops.length) this._start(); else this._nothing(t("rtNothing"));
  }

  _paint(image, at, w) {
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
      // Pełna lista jest pod mapą
      const name = label(taken, x, y, w, stop.name.length > 16 ? `${stop.name.slice(0, 15)}…` : stop.name || String(number));
      if (name) image.append(name);
    }
  }
}
if (!customElements.get("mesh-radio-chat-route")) customElements.define("mesh-radio-chat-route", Route);

export const openPlace = (host, client, route, title) => {
  const { where, me } = route, near = where.kind === "near";
  openRoute(host, client, { only: true, where, me, sender: { name: where.name, place: near ? null : where.place }, relays: near ? [{ name: where.name, place: where.place }] : [], km: null }, title);
};

export const openRoute = (host, client, route, title) => {
  const view = document.createElement("mesh-radio-chat-route");
  host.append(view);
  view.show(client, route, title);
};
