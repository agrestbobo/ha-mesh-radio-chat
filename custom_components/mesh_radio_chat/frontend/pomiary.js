// Dział „Pomiary”: płytki w grupach i wykres po dotknięciu. Dane z historii Home Assistanta, bez pytań przez radio.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { plot, past, scale, pretty } = await import(`./wykres.js${V}`);
const { t, el } = W;

const UNITS = { voltage: "V", level: "%", noise: "dBm", snr: "dB", rssi: "dBm", received: "", sent: "", errors: "%", repeats: "", rx_time: "%", tx_time: "%", queue: "", busy: "%", air: "%", bad: "", nodes: "", temperature: "°C", humidity: "%", pressure: "hPa", gas: "", contacts: "", uptime: "" };
const DIGITS = { voltage: 2, level: 0, noise: 0, rssi: 0, snr: 1, queue: 1, busy: 1, air: 2, nodes: 0, contacts: 0, pressure: 0, humidity: 0, gas: 0 };
const RANGES = [[24, "h24"], [168, "days7"], [720, "days30"], [8760, "year"]], COLOR = "#e9b949";

export const POMIARY_CSS = `
.tilegrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,150px),1fr));gap:8px}
.measure{display:flex;flex-direction:column;gap:2px;text-align:left;padding:10px 12px;min-height:84px;border-radius:10px;border:1px solid transparent;background:color-mix(in srgb,var(--primary-text-color) 6%,transparent)}
.measure:hover{background:color-mix(in srgb,var(--primary-text-color) 12%,transparent)}.measure[aria-expanded=true]{background:color-mix(in srgb,var(--primary-color) 20%,transparent);border-color:var(--primary-color)}
.measure b{font-size:18px;font-weight:600}.measure svg{width:100%;height:20px;margin-top:auto}.measure polyline{fill:none;stroke:var(--secondary-text-color);stroke-width:1.3;vector-effect:non-scaling-stroke}
.big{display:flex;flex-direction:column;gap:10px;grid-column:1/-1;border-top:1px solid var(--divider-color);padding-top:12px}.sums{display:flex;flex-wrap:wrap;gap:4px 24px}.sums b{font-weight:600}`;

// Integracja podaje czas pracy raz w dniach, raz w sekundach. Historia i statystyki mają tę samą jednostkę, co stan
const MINUTES = { d: 1440, h: 60, min: 1, s: 1 / 60 };

const span = (minutes) => {
  if (minutes < 90) return `${Math.round(minutes)} ${t("u_min")}`;
  return minutes < 2880 ? `${Math.round(minutes / 60)} ${t("hoursShort")}` : `${Math.round(minutes / 1440)} ${t("u_d")}`;
};

const spark = (points) => {
  const values = points.map(([, value]) => value), low = Math.min(...values), high = Math.max(...values), [first, last] = [points[0][0], points.at(-1)[0]];
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), line = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
  svg.setAttribute("viewBox", "0 0 100 20");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");
  line.setAttribute("points", points.map(([at, value]) => `${(((at - first) / (last - first || 1)) * 100).toFixed(1)},${(18 - ((value - low) / (high - low || 1)) * 16).toFixed(1)}`).join(" "));
  svg.append(line);
  return svg;
};

export class Pomiary {
  constructor({ client, node, key, told, mains, note }) {
    Object.assign(this, { client, node, key, told, mains, note, open: "", hours: 24 });
    this.root = el("section", { class: "card" }, el("p", { class: "muted" }, t("loading")));
  }

  async load() {
    try {
      this.data = await this.client.call("measures", { node: this.node, ...(this.key && { key: this.key }) });
      this.day = await this.fetch(24);
    } catch (err) {
      this.root.replaceChildren(el("h2", {}, t("msTitle")), el("p", { class: "error" }, W.problem(err)), el("button", { class: "b", type: "button", onclick: () => this.load() }, t("retry")));
      return;
    }
    this.draw();
  }

  rows() { return this.data.groups.flatMap((group) => group.rows); }

  // Bez baterii napięcie to zasilanie, a procenty nic nie znaczą
  name(row) { return row.id === "voltage" && this.mains?.() ? "supply" : row.id; }

  redraw() { if (this.day) this.draw(); }

  // Gotowe do narysowania punkty wszystkich pomiarów z ostatnich godzin
  async fetch(hours) {
    const to = Date.now() / 1000, from = to - hours * 3600, rows = this.rows(), counters = rows.filter((row) => row.kind !== "gauge").flatMap((row) => [row.entity, row.with]).filter(Boolean);
    const raw = await past(this.client.hass, [...new Set([...rows.map((row) => row.entity), ...counters, this.data.uptime].filter(Boolean))], from, to, counters);
    const { uptime } = this.data;
    if (raw[uptime]) raw[uptime] = raw[uptime].map(([at, value, step]) => [at, value * this.minutes(uptime), step]);
    const grown = (id) => raw[id] || [];
    const found = Object.fromEntries(rows.map((row) => {
      if (row.kind === "gauge") return [row.id, raw[row.entity] || []];
      const mine = grown(row.entity);
      if (row.kind === "count") return [row.id, mine.map(([at, value, step]) => [at, (value * 3600) / step, step])];
      if (row.kind === "air") return [row.id, mine.map(([at, value, step]) => [at, Math.min(100, (value * 6000) / step), step])];
      const all = new Map(grown(row.with).map(([at, value]) => [at, value]));
      return [row.id, mine.map(([at, value, step]) => [at, value, all.get(at) || 0, step]).filter(([, bad, good]) => bad + good > 0).map(([at, bad, good, step]) => [at, (100 * bad) / (bad + good), step])];
    }));
    // Czas pracy cofa się tylko po ponownym uruchomieniu
    const up = raw[this.data.uptime] || [], marks = hours <= 30 ? up.filter(([, value], index) => index && value < up[index - 1][1] - 1).map(([at, value]) => at - Math.min(value * 60, 900)) : [];
    return { from, to, found, marks };
  }

  minutes(id) { return MINUTES[this.client.hass.states?.[id]?.attributes?.unit_of_measurement] ?? 1; }

  text(row, value) {
    if (row.id === "uptime") return span(value);
    if (row.kind === "count") return value >= 120 ? `${pretty(value / 60)}/${t("u_min")}` : `${pretty(value, value < 10 ? 1 : 0)}/${t("perHour")}`;
    return `${pretty(value, DIGITS[row.id] ?? 1)}${UNITS[row.id] && ` ${UNITS[row.id]}`}`;
  }

  // Teraz: ostatni stan, a przy licznikach średnia z ostatniej godziny
  now(row) {
    const points = this.day.found[row.id], state = this.client.hass.states?.[row.entity]?.state;
    if (row.kind === "gauge") return state !== undefined && state !== "" && Number.isFinite(Number(state)) ? Number(state) * (row.id === "uptime" ? this.minutes(row.entity) : 1) : null;
    const last = points.filter(([at]) => at > this.day.to - 4500);
    return last.length ? last.reduce((sum, [, value]) => sum + value, 0) / last.length : null;
  }

  draw() {
    const shown = this.data.groups.map((group) => [group, group.rows.filter((row) => row.id !== "level" || !this.mains?.()).map((row) => [row, this.now(row)]).filter(([row, value]) => value !== null || this.day.found[row.id].length)]).filter(([, rows]) => rows.length);
    const noise = this.rows().find((row) => row.id === "noise"), value = noise && this.now(noise);
    this.told?.(value !== null && value !== undefined ? `${t("noise").toLowerCase()} ${this.text(noise, value)}` : "");
    this.root.replaceChildren(...[el("h2", {}, t("msTitle")), el("p", { class: "muted" }, t(this.key ? "msHelpRelay" : "msHelp"), this.note && ` ${this.note}`),
      ...(shown.length ? shown.map(([group, rows]) => W.part(t(`msg_${group.id}`), el("div", { class: "tilegrid" }, rows.map(([row, current]) => {
        const points = this.day.found[row.id], on = this.open === row.id;
        const tile = el("button", { class: "measure", type: "button", "aria-expanded": String(on), onclick: () => { this.open = on ? "" : row.id; this.hours = 24; this.draw(); } }, el("span", { class: "muted" }, t(`ms_${this.name(row)}`)), el("b", {}, current === null ? "–" : this.text(row, current)), points.length > 3 && row.id !== "uptime" && spark(points));
        return tile;
      }), rows.filter(([row]) => row.id === this.open).map(([row]) => {
        const box = el("div", { class: "big" });
        this.chart(box, row);
        return box;
      })))) : [el("p", {}, t("msNone"))])]);
  }

  async chart(box, row) {
    const pick = el("div", { class: "pills" }, RANGES.map(([hours, name]) => el("button", { class: "chip", type: "button", "aria-pressed": String(hours === this.hours), onclick: () => { this.hours = hours; box.replaceChildren(); this.chart(box, row); } }, t(name))));
    const place = el("div", {}, el("p", { class: "muted" }, t("loading"))), { hours } = this;
    box.replaceChildren(el("b", { class: "nm" }, `${t(`ms_${this.name(row)}`)}${row.kind === "count" ? `, ${t("msPerHour")}` : UNITS[row.id] && `, ${UNITS[row.id]}`}`), pick, place, el("p", { class: "muted" }, t(`msh_${this.name(row)}`)));
    let data;
    try { data = hours === 24 ? this.day : await this.fetch(hours); } catch (err) { place.replaceChildren(el("p", { class: "error" }, W.problem(err))); return; }
    if (hours !== this.hours || this.open !== row.id) return;
    const points = row.id === "uptime" ? data.found.uptime.map(([at, value, step]) => [at, value / 1440, step]) : data.found[row.id];
    if (points.length < 2) { place.replaceChildren(el("p", { class: "muted" }, t("msFew"))); return; }
    const values = points.map(([, value]) => value), unit = row.id === "uptime" ? t("u_d") : row.kind === "count" ? `/${t("perHour")}` : UNITS[row.id], digits = row.id === "uptime" ? 1 : DIGITS[row.id] ?? 1;
    const say = (value) => (row.id === "uptime" ? span(value * 1440) : this.text(row, value)), low = Math.min(...values), high = Math.max(...values);
    place.replaceChildren(plot({ panels: [{ height: 210, unit, digits, ticks: scale(low, high), series: [{ name: t(`ms_${this.name(row)}`), color: COLOR, points }] }], from: data.from, to: data.to, marks: data.marks, label: t(`ms_${this.name(row)}`) }),
      el("div", { class: "sums" }, [["msLow", low], ["average", values.reduce((sum, value) => sum + value, 0) / values.length], ["msHigh", high]].map(([name, value]) => el("span", {}, el("span", { class: "muted" }, `${t(name)} `), el("b", {}, say(value))))),
      data.marks.length > 0 && el("p", { class: "muted" }, `${t("msRestart")}: ${data.marks.map((at) => W.clock(at)).join(", ")}.`) || "");
  }
}
