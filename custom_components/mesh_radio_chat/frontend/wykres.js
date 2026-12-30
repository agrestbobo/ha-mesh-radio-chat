// Wykres w czasie: cienkie linie, przerwy tam, gdzie nic nie przyszło, i wartości po najechaniu albo dotknięciu.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

const WYKRES_CSS = `
.plot{position:relative;min-width:0;touch-action:pan-y}.plot svg{display:block;width:100%;max-width:none;overflow:visible}.plot svg text{fill:var(--secondary-text-color);font-size:12px}
.plot .grid{stroke:var(--primary-text-color);stroke-opacity:.14}.plot .line{fill:none;stroke-width:1.6;stroke-linejoin:round;stroke-linecap:round}.plot .cursor{stroke:var(--primary-text-color);stroke-opacity:.5}
.plot .restart{stroke:var(--warning-color,#fb8c00);stroke-dasharray:4 4}.read{min-height:42px;font-size:14px;display:flex;flex-wrap:wrap;gap:2px 14px;align-content:flex-start;color:var(--secondary-text-color)}.read b{color:var(--primary-text-color);font-weight:500}
.read i{display:inline-block;width:10px;height:3px;border-radius:2px;margin-right:6px;vertical-align:middle}.panel-name{font-size:15px;font-weight:700;margin-top:6px}.panel-name .muted{font-weight:400}`;

const NS = "http://www.w3.org/2000/svg";
const draw = (tag, attributes, text = "") => {
  const node = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text) node.textContent = text;
  return node;
};
export const pretty = (value, digits = 1) => W.decimal(Number(value.toFixed(digits)));

// Równe kreski: 1, 2 albo 5 razy potęga dziesięciu
export const scale = (low, high, count = 4) => {
  if (high - low < 1e-9) { low -= 1; high += 1; }
  const rough = (high - low) / count, size = 10 ** Math.floor(Math.log10(rough)), step = [1, 2, 5, 10].find((item) => item * size >= rough) * size;
  const from = Math.floor(low / step) * step, ticks = [];
  for (let value = from; value < high + step - 1e-9; value += step) ticks.push(Number(value.toFixed(6)));
  return ticks;
};

// Punkty [kiedy, wartość, z ilu sekund] na odcinki bez przerw
export const runs = (points) => {
  const found = [];
  for (const point of points) {
    const run = found.at(-1), last = run?.at(-1);
    if (last && point[0] - last[0] <= 3 * Math.max(last[2] || 900, point[2] || 900) + 1) run.push(point); else found.push([point]);
  }
  return found;
};

const times = (from, to) => {
  const hours = (to - from) / 3600, marks = [], day = new Date(from * 1000);
  day.setHours(0, 0, 0, 0);
  if (hours <= 30) {
    for (let at = day / 1000; at <= to; at += 3 * 3600) if (at >= from) marks.push([at, W.clock(at)]);
    return marks;
  }
  const months = hours > 24 * 100;
  if (months) day.setDate(1);
  for (let every = hours > 24 * 10 && !months ? 5 : 1; day / 1000 <= to; months ? day.setMonth(day.getMonth() + 1) : day.setDate(day.getDate() + every)) {
    if (day / 1000 >= from) marks.push([day / 1000, months ? day.toLocaleDateString(W.locale(), { month: "short" }) : `${day.getDate()}.${String(day.getMonth() + 1).padStart(2, "0")}`]);
  }
  return marks;
};

// panels: [{ name, help, height, series: [{ name, color, points }], ticks, levels: [[wartość, kolor]], unit, digits }], marks = restarty
export const plot = ({ panels, from, to, marks = [], label }) => {
  const root = el("div", { class: "plot", role: "img", "aria-label": label || "" }), read = el("div", { class: "read", role: "status" });
  const LEFT = 44, parts = panels.map((panel) => {
    const holder = el("div");
    if (panel.name) root.append(el("div", { class: "panel-name" }, panel.name, panel.help && el("span", { class: "muted" }, ` ${panel.help}`)));
    root.append(holder);
    return { ...panel, holder };
  });
  const grid = times(from, to);
  let width = 0, cursors = [];
  const x = (at) => LEFT + ((at - from) / (to - from)) * (width - LEFT - 8);
  const paint = () => {
    cursors = [];
    parts.forEach((panel, index) => {
      const last = index === parts.length - 1, { height } = panel, low = panel.ticks[0], high = panel.ticks.at(-1);
      const y = (value) => 8 + ((high - Math.max(low, Math.min(high, value))) / (high - low)) * (height - 16);
      const svg = draw("svg", { viewBox: `0 0 ${width} ${height + (last ? 20 : 0)}`, "aria-hidden": "true" });
      let seen = -Infinity;
      for (const [at, text] of grid) {
        svg.append(draw("line", { class: "grid", x1: x(at), x2: x(at), y1: 4, y2: height - 4 }));
        // Na wąskim ekranie tylko tyle napisów, ile się zmieści
        if (last && x(at) - seen > 52 && x(at) < width - 14) { svg.append(draw("text", { x: x(at), y: height + 14, "text-anchor": "middle" }, text)); seen = x(at); }
      }
      for (const value of panel.ticks) svg.append(draw("line", { class: "grid", x1: LEFT, x2: width - 8, y1: y(value), y2: y(value) }), draw("text", { x: LEFT - 7, y: y(value) + 4, "text-anchor": "end" }, W.decimal(value)));
      for (const [value, color] of panel.levels || []) if (value > low && value < high) svg.append(draw("line", { x1: LEFT, x2: width - 8, y1: y(value), y2: y(value), stroke: color, "stroke-dasharray": "5 6", "stroke-opacity": 0.75 }));
      for (const at of marks) if (at > from && at < to) svg.append(draw("line", { class: "restart", x1: x(at), x2: x(at), y1: 4, y2: height - 4 }));
      for (const { points, color } of panel.series) for (const run of runs(points)) {
        if (run.length > 1) svg.append(draw("polyline", { class: "line", stroke: color, points: run.map(([at, value]) => `${x(at).toFixed(1)},${y(value).toFixed(1)}`).join(" ") }));
        if (run.length === 1 || run.at(-1) === points.at(-1)) svg.append(draw("circle", { cx: x(run.at(-1)[0]), cy: y(run.at(-1)[1]), r: 2.4, fill: color }));
      }
      const cursor = draw("line", { class: "cursor", x1: 0, x2: 0, y1: 4, y2: height - 4, visibility: "hidden" });
      svg.append(cursor);
      cursors.push(cursor);
      panel.holder.replaceChildren(svg);
    });
  };
  const near = (points, at) => {
    const best = points.reduce((one, two) => (!one || Math.abs(two[0] - at) < Math.abs(one[0] - at) ? two : one), null);
    return best && Math.abs(best[0] - at) <= 1.5 * (best[2] || 900) ? best : null;
  };
  const show = (at) => {
    for (const cursor of cursors) { cursor.setAttribute("visibility", at === null ? "hidden" : "visible"); if (at !== null) { cursor.setAttribute("x1", x(at)); cursor.setAttribute("x2", x(at)); } }
    if (at === null) { read.replaceChildren(el("span", {}, t("plTouch"))); return; }
    const found = parts.flatMap((panel) => panel.series.map((one) => [one, near(one.points, at), panel])).filter(([, point]) => point);
    read.replaceChildren(el("b", {}, `${to - from > 90000 ? `${W.day(at)} ` : ""}${W.clock(at)}`), ...(found.length ? found.map(([one, point, panel]) => el("span", {}, el("i", { style: `background:${one.color}` }), one.name, " ", el("b", {}, `${pretty(point[1], panel.digits ?? 1)}${panel.unit ? ` ${panel.unit}` : ""}`))) : [el("span", {}, t("plNothing"))]));
  };
  root.addEventListener("pointermove", (ev) => {
    const { left } = root.getBoundingClientRect(), at = from + ((ev.clientX - left - LEFT) / (width - LEFT - 8)) * (to - from);
    show(at < from || at > to ? null : at);
  });
  root.addEventListener("pointerdown", (ev) => root.dispatchEvent(new PointerEvent("pointermove", { clientX: ev.clientX })));
  root.addEventListener("pointerleave", (ev) => { if (ev.pointerType !== "touch") show(null); });
  new ResizeObserver(([entry]) => { const now = Math.round(entry.contentRect.width); if (now && now !== width) { width = now; paint(); } }).observe(root);
  show(null);
  return el("div", { style: "min-width:0" }, el("style", {}, WYKRES_CSS), root, read);
};

// Średnie w równych przedziałach z historii albo statystyk Home Assistanta: { encja: [[kiedy, wartość, z ilu sekund]] }.
// sum = liczniki, zamiast średniej wychodzi, ile w tym czasie przybyło. Po restarcie licznik rusza od zera, więc liczy się jego nowy stan
export const past = async (hass, ids, from, to, sum = []) => {
  const start = new Date(from * 1000).toISOString(), hours = (to - from) / 3600;
  if (!ids.length) return {};
  if (hours > 30) {
    const period = hours > 24 * 40 ? "day" : "hour", size = period === "day" ? 86400 : 3600;
    const found = await hass.callWS({ type: "recorder/statistics_during_period", start_time: start, statistic_ids: ids, period, types: ["mean", "change"] });
    return Object.fromEntries(ids.map((id) => [id, (found[id] || []).map((row) => [row.start / 1000 + size / 2, sum.includes(id) ? row.change : row.mean, size]).filter(([, value]) => typeof value === "number")]));
  }
  const found = await hass.callWS({ type: "history/history_during_period", start_time: start, end_time: new Date(to * 1000).toISOString(), entity_ids: ids, minimal_response: true, no_attributes: true });
  return Object.fromEntries(ids.map((id) => {
    const states = (found[id] || []).map((row) => [Math.max(from, row.lc ?? row.lu), Number(row.s)]), step = 900, first = Math.floor(from / step), cells = [];
    const spread = (a, b, value) => {
      for (let at = a; at < b;) {
        const index = Math.floor(at / step) - first, next = Math.min(b, (index + first + 1) * step), cell = (cells[index] ||= [0, 0]);
        cell[0] += value * (next - at);
        cell[1] += next - at;
        at = next;
      }
    };
    const usual = states.slice(1).map(([since], index) => since - states[index][0]).sort((a, b) => a - b)[Math.floor((states.length - 1) / 2)] || 0;
    states.forEach(([since, value], index) => {
      const next = states[index + 1], until = next?.[0] ?? to;
      if (!Number.isFinite(value) || until <= since) return;
      if (!sum.includes(id)) spread(since, until, value); // stan trwa do następnej zmiany
      // Ostatni odczyt: czy licznik stoi, widać dopiero, gdy trwa to dłużej niż zwykła przerwa między odczytami
      else if (!next) { if (until - since > 3 * usual) spread(since + usual, until, 0); }
      else if (Number.isFinite(next[1])) spread(since, until, (next[1] >= value ? next[1] - value : next[1]) / (until - since));
    });
    return [id, cells.map(([total, time], index) => [Math.max(from, Math.min(to, (index + first + 0.5) * step)), sum.includes(id) ? (total / time) * step : total / time, step, time]).filter(([, , , time]) => time > 60).map((row) => row.slice(0, 3))];
  }));
};
