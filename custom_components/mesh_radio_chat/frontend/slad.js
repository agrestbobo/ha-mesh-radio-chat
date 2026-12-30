// Karta „Sprawdź trasę”: którędy idzie pakiet do przekaźnika i jak słyszą się kolejne odcinki.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const PAUSE = 30, MOST = 8;
// Kiedy węzeł przyjmie następną próbę. Przerwa jest wspólna dla wszystkich celów, więc zmiana celu jej nie kasuje
const READY = new Map();

export const SLAD_CSS = `
.secs .trace>.card:not(:only-child){border:1px solid var(--divider-color);border-radius:12px;padding:14px}.secs .trace>.card+.card{margin-top:12px;background:var(--secondary-background-color)}
.steps{display:flex;flex-direction:column;gap:8px}.step{display:flex;align-items:center;gap:4px;border:1px solid var(--divider-color);border-radius:10px;padding:0 4px 0 12px;min-height:44px}.step span{flex:1;min-width:0;overflow-wrap:anywhere}
.step button{background:none;border:0;min-width:40px;min-height:44px;color:var(--secondary-text-color)}
.way{display:grid;grid-template-columns:26px minmax(0,1fr);margin:0}.way .n{width:18px;height:18px;border-radius:50%;background:var(--primary-color);margin:2px 4px}.way .n.end{background:none;border:3px solid var(--primary-color)}
.way .leg{border-left:4px solid var(--q);margin-left:11px;min-height:40px}.way .txt{display:flex;align-items:center;flex-wrap:wrap;gap:0 6px;font-size:14px}.way b{font-weight:500;overflow-wrap:anywhere}
.finder{display:flex;flex-direction:column;gap:8px}.finder .hits{max-height:228px;overflow-y:auto;border:1px solid var(--divider-color);border-radius:10px}.finder .hits p{margin:0;padding:10px 12px}
.finder .hits button{display:block;width:100%;min-height:44px;padding:6px 12px;text-align:left;background:none;border:0;border-left:3px solid transparent;overflow-wrap:anywhere}.finder .hits button+button{border-top:1px solid var(--divider-color)}.finder .hits button span{display:block}.finder .hits [aria-pressed=true]{border-left-color:var(--primary-color);background:var(--secondary-background-color)}
.known{overflow-wrap:anywhere}.known b{font-weight:500}.known .link{padding:8px 0 0}
.works{border:1px solid var(--primary-color);border-radius:10px;padding:10px 12px}`;

// Pole szukania i lista pod nim. Lista ma stałą wysokość, więc to, co niżej, nie skacze
export const finder = ({ label, about, pick }) => {
  let rows = [], chosen = "", locked = false;
  const field = el("input", { class: "field", type: "search", placeholder: t("rbFind"), "aria-label": label, oninput: () => draw() });
  const hits = el("div", { class: "hits", role: "group", "aria-label": label });
  const draw = () => {
    const text = field.value.trim().toLowerCase(), found = rows.filter((item) => item.name.toLowerCase().includes(text) || item.key.startsWith(text)), top = hits.scrollTop;
    field.disabled = locked;
    hits.replaceChildren(...(found.length ? found.map((item) => el("button", { type: "button", disabled: locked, "aria-pressed": String(item.key === chosen), onclick: () => pick(item) }, item.name, el("span", { class: "muted" }, about(item)))) : [el("p", { class: "muted" }, t("drNoFound"))]));
    hits.scrollTop = top;
  };
  return { root: el("div", { class: "finder" }, field, hits), update(change) { ({ rows, chosen, locked } = { rows, chosen, locked, ...change }); draw(); }, clear() { field.value = ""; } };
};

// Jeden wynik na dwa razy krótszy tekst: do wysłania komuś albo zapisania
export const traceText = (result, target) => {
  const names = [result.me.name, ...result.stops.map((stop) => stop.name), result.me.name];
  return [`${t("drTitle")}: ${target}, ${W.when(result.t)} ${W.sameDay(result.t, Date.now() / 1000) ? "" : W.clock(result.t)}`.trim(),
    [names[0], ...result.snr.map((snr, i) => `(${W.decimal(snr)} dB) ${names[i + 1]}`)].join(" → ")].join("\n");
};

export class TraceCard {
  // call(name, data) pyta węzeł wybrany na stronie
  constructor({ client, call, node, target, relays, about, ago, close }) {
    Object.assign(this, { client, call, node, target, relays, ago, close });
    this.auto = true;
    this.path = [];
    this.more = finder({ label: t("drAdd"), about, pick: (item) => { this.path.push(item); this.more.clear(); this.draw(); } });
    this.root = el("section", { class: "card" });
    this.draw();
    this.recall();
    this.tick();
  }

  // Droga, której użyje „Automatycznie”. To pytanie do czatu, nic nie idzie w eter
  async recall() {
    try { this.known = await this.call("trace_way", { key: this.target.key }); } catch (err) { this.known = { source: "", stops: [], codes: [] }; }
    this.draw();
  }

  stop() { clearInterval(this.timer); }

  async run() {
    this.error = "";
    this.busy = true;
    this.draw();
    try {
      this.result = await this.call("trace", { key: this.target.key, ...(!this.auto ? { path: this.path.map((item) => item.key) } : ["node", "heard"].includes(this.known?.source) ? { shown: this.known.codes } : {}) });
      this.wait(PAUSE);
    } catch (err) {
      this.result = null;
      this.error = err?.code === "trace_lost" && err.message ? `${W.problem(err)} ${t("drTried")}: ${err.message}.` : W.problem(err);
      this.wait(err?.code === "trace_wait" ? Number(err.message) || PAUSE : ["trace_lost", "trace_no_way"].includes(err?.code) ? PAUSE : 0);
    }
    this.busy = false;
    this.draw();
    if (this.auto) this.recall();
  }

  wait(seconds) {
    READY.set(this.node, Date.now() + seconds * 1000);
    this.tick();
  }

  get until() { return READY.get(this.node) || 0; }

  tick() {
    clearInterval(this.timer);
    this.timer = setInterval(() => { if (Date.now() >= this.until) clearInterval(this.timer); this.label(); }, 1000);
  }

  label() {
    const left = Math.ceil((this.until - Date.now()) / 1000);
    this.go.disabled = this.busy || left > 0 || (this.auto && !this.known?.source);
    this.go.textContent = this.busy ? t("drRunning") : left > 0 ? `${t(this.result || this.error ? "drAgain" : "drWait")} ${left} s` : t(this.result || this.error ? "drOnce" : "drGo");
  }

  move(index, step) {
    const [item] = this.path.splice(index, 1);
    if (step) this.path.splice(index + step, 0, item);
    this.draw();
  }

  draw() {
    const { target, path, busy } = this;
    const pick = (auto) => el("button", { class: "chip", type: "button", disabled: busy, "aria-pressed": String(this.auto === auto), onclick: () => { this.auto = auto; this.draw(); } }, t(auto ? "drAuto" : "drPick"));
    const left = this.relays.filter((item) => item.key !== target.key && path.at(-1)?.key !== item.key);
    const steps = el("div", { class: "steps" }, path.map((item, i) => el("div", { class: "step" }, `${i + 1}.`, el("span", {}, item.name),
      el("button", { type: "button", disabled: busy || !i, "aria-label": `${t("up")}: ${item.name}`, onclick: () => this.move(i, -1) }, "↑"),
      el("button", { type: "button", disabled: busy || i === path.length - 1, "aria-label": `${t("down")}: ${item.name}`, onclick: () => this.move(i, 1) }, "↓"),
      el("button", { type: "button", disabled: busy, "aria-label": `${t("drDrop")}: ${item.name}`, onclick: () => this.move(i, 0) }, "✕"))),
    path.length < MOST && el("span", {}, t("drAdd")), path.length < MOST && this.more.root);
    this.more.update({ rows: left, locked: busy });
    this.go = el("button", { class: "b", type: "button", onclick: () => this.run() });
    this.root.replaceChildren(...[
      el("div", { class: "row" }, el("h2", {}, `${t("drTitle")}: ${target.name}`), el("button", { class: "b", type: "button", disabled: busy, onclick: () => { this.stop(); this.close(); } }, t("close"))),
      el("div", { class: "pills" }, pick(true), pick(false)),
      this.auto ? this.route() : el("p", { class: "muted" }, t(path.length ? "drOrder" : "drStraight")),
      !this.auto && steps, this.go, el("p", { class: "muted" }, t("drHelp")),
      el("p", { class: "error", role: "alert" }, this.error || ""), ...(this.result ? this.shown() : [])].filter(Boolean));
    this.label();
  }

  // Zapamiętana droga, zanim cokolwiek zostanie nadane
  route() {
    const { known, target, busy } = this, box = (...parts) => el("div", { class: "works known", role: "status" }, parts);
    if (!known) return box(el("div", { class: "muted" }, t("loading")));
    if (!known.source) return box(el("b", {}, t("drUnknown")), el("div", { class: "muted" }, t("drUnknownHelp")));
    if (known.source === "ask") return box(el("b", {}, t("drUnknown")), el("div", { class: "muted" }, t("drAsk")));
    const { stops } = known, whole = stops.every((stop) => this.relays.some((item) => item.key === stop.key));
    const change = () => { this.path = stops.map((stop) => this.relays.find((item) => item.key === stop.key)); this.auto = false; this.draw(); };
    return box(el("div", {}, el("b", {}, `${t("drKnown")}: `), stops.length ? [t("drFromNode"), ...stops.map((stop) => stop.name), target.name].join(" → ") : t("drNone")),
      el("div", { class: "muted" }, known.source === "node" ? t("drInNode") : `${t("drHeard")} ${this.ago(Date.now() / 1000 - known.t)}`),
      whole && stops.length <= MOST ? el("button", { class: "link", type: "button", disabled: busy, onclick: change }, t("drChange")) : el("div", { class: "muted" }, t("drNoChange")));
  }

  shown() {
    const { result, client: { state } } = this, { stops, snr, me } = result;
    const half = (stops.length - 1) / 2, weakest = snr.indexOf(Math.min(...snr));
    const names = [me, ...stops, me];
    const way = el("div", { class: "way" }, names.flatMap((stop, i) => {
      const end = i === 0 || i === names.length - 1, note = i - 1 === half ? "drGoal" : !end && i - 1 > half ? "drBack" : "";
      return [...(i ? [el("div", { class: "leg", style: `--q:${W.SIGNAL[W.signal(snr[i - 1], state, this.node)]}` }), el("div", { class: "txt" })] : []),
        el("div", { class: `n${end ? " end" : ""}` }), el("div", {}, i ? [W.snr(snr[i - 1], state, this.node, "", ""), " "] : "", el("b", {}, end ? stop.name || t("myNode") : stop.name), i - 1 === weakest && snr.length > 1 && el("span", { class: "muted" }, ` ${t("drWeak")}`), note && el("span", { class: "muted" }, ` ${t(note)}`))];
    }));
    const note = el("p", { class: "muted", role: "status" });
    const map = async () => {
      const { openRoute } = await import(`./trasa.js${V}`);
      openRoute(this.root.getRootNode(), this.client, { sender: { ...stops[half], goal: true }, relays: stops.slice(half + 1), me, node: this.node }, this.target.name);
    };
    return [el("div", { class: "works", role: "status" }, el("b", { style: "font-weight:500" }, t("drWorks")), el("div", { class: "muted" }, `${t("drTime")} ${W.decimal((result.ms / 1000).toFixed(1))} s · ${W.clock(result.t)}`)), way,
      el("p", { class: "muted" }, t("drWho")),
      el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => W.copy(traceText(result, this.target.name), note) }, t("drCopy")),
        el("button", { class: "b", type: "button", onclick: () => map().catch(() => {}) }, t("rtShow"))), note];
  }
}
