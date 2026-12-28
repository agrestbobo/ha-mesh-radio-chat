// Karta „Sprawdź trasę”: którędy idzie pakiet do przekaźnika i jak słyszą się kolejne odcinki.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const PAUSE = 30, MOST = 8;

export const SLAD_CSS = `
.steps{display:flex;flex-direction:column;gap:8px}.step{display:flex;align-items:center;gap:4px;border:1px solid var(--divider-color);border-radius:10px;padding:0 4px 0 12px;min-height:44px}.step span{flex:1;min-width:0;overflow-wrap:anywhere}
.step button{background:none;border:0;min-width:40px;min-height:44px;color:var(--secondary-text-color)}
.way{display:grid;grid-template-columns:26px minmax(0,1fr);margin:0}.way .n{width:18px;height:18px;border-radius:50%;background:var(--primary-color);margin:2px 4px}.way .n.end{background:none;border:3px solid var(--primary-color)}
.way .leg{border-left:4px solid var(--q);margin-left:11px;min-height:40px}.way .txt{display:flex;align-items:center;flex-wrap:wrap;gap:0 6px;font-size:14px}.way b{font-weight:500;overflow-wrap:anywhere}
.works{border:1px solid var(--primary-color);border-radius:10px;padding:10px 12px}`;

// Jeden wynik na dwa razy krótszy tekst: do wysłania komuś albo zapisania
export const traceText = (result, target) => {
  const names = [result.me.name, ...result.stops.map((stop) => stop.name), result.me.name];
  return [`${t("drTitle")}: ${target}, ${W.when(result.t)} ${W.sameDay(result.t, Date.now() / 1000) ? "" : W.clock(result.t)}`.trim(),
    ...result.snr.map((snr, i) => `${names[i]} → ${names[i + 1]}: SNR ${W.decimal(snr)} dB`)].join("\n");
};

export class TraceCard {
  // call(name, data) pyta węzeł wybrany na stronie
  constructor({ client, call, node, target, relays, close }) {
    Object.assign(this, { client, call, node, target, relays, close });
    this.auto = target.added;
    this.path = [];
    this.root = el("section", { class: "card" });
    this.draw();
  }

  stop() { clearInterval(this.timer); }

  async run() {
    this.error = "";
    this.busy = true;
    this.draw();
    try {
      this.result = await this.call("trace", { key: this.target.key, ...(this.auto ? {} : { path: this.path.map((item) => item.key) }) });
      this.wait(PAUSE);
    } catch (err) {
      this.result = null;
      this.error = err?.code === "trace_wait" ? "" : W.problem(err);
      this.wait(err?.code === "trace_wait" ? Number(err.message) || PAUSE : ["trace_lost", "trace_no_way"].includes(err?.code) ? PAUSE : 0);
    }
    this.busy = false;
    this.draw();
  }

  wait(seconds) {
    clearInterval(this.timer);
    this.until = Date.now() + seconds * 1000;
    this.timer = setInterval(() => { if (Date.now() >= this.until) clearInterval(this.timer); this.label(); }, 1000);
  }

  label() {
    const left = Math.ceil(((this.until || 0) - Date.now()) / 1000);
    this.go.disabled = this.busy || left > 0;
    this.go.textContent = this.busy ? t("drRunning") : left > 0 ? `${t("drAgain")} ${left} s` : t(this.result || this.error ? "drOnce" : "drGo");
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
    path.length < MOST && el("select", { class: "field", disabled: busy, "aria-label": t("drAdd"), onchange: (ev) => { path.push(this.relays.find((item) => item.key === ev.target.value)); this.draw(); } },
      el("option", { value: "" }, t("drAdd")), left.map((item) => el("option", { value: item.key }, item.name))));
    this.go = el("button", { class: "b", type: "button", onclick: () => this.run() });
    this.root.replaceChildren(...[
      el("div", { class: "row" }, el("h2", {}, `${t("drTitle")}: ${target.name}`), el("button", { class: "b", type: "button", disabled: busy, onclick: () => { this.stop(); this.close(); } }, t("close"))),
      el("div", { class: "pills" }, pick(true), pick(false)),
      el("p", { class: "muted" }, t(this.auto ? (target.added ? "drAutoHelp" : "e_trace_add") : path.length ? "drOrder" : "drStraight")),
      !this.auto && steps, this.go, el("p", { class: "muted" }, t("drHelp")),
      el("p", { class: "error", role: "alert" }, this.error || ""), ...(this.result ? this.shown() : [])].filter(Boolean));
    this.label();
    if (this.auto && !target.added) this.go.disabled = true;
  }

  shown() {
    const { result, client: { state } } = this, { stops, snr, me } = result;
    const half = (stops.length - 1) / 2, weakest = snr.indexOf(Math.min(...snr));
    const names = [me, ...stops, me];
    const way = el("div", { class: "way" }, names.flatMap((stop, i) => {
      const end = i === 0 || i === names.length - 1, note = i - 1 === half ? "drGoal" : !end && i - 1 > half ? "drBack" : "";
      return [...(i ? [el("div", { class: "leg", style: `--q:${W.SIGNAL[W.signal(snr[i - 1], state, this.node)]}` }), el("div", { class: "txt" }, W.snr(snr[i - 1], state, this.node), i - 1 === weakest && snr.length > 1 && el("span", { class: "muted" }, t("drWeak")))] : []),
        el("div", { class: `n${end ? " end" : ""}` }), el("div", {}, el("b", {}, end ? stop.name || t("myNode") : stop.name), note && el("span", { class: "muted" }, ` ${t(note)}`))];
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
