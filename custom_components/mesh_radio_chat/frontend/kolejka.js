// Dział „Kolejka nadawania” w Ustawieniach: co się teraz dzieje, kto pierwszy i którym węzłem. Tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

export const QUEUE_CSS = `
.qu{display:grid;grid-template-columns:28px minmax(0,1fr) auto;gap:4px 12px;align-items:center;padding:10px 0;border-top:1px solid var(--divider-color)}.qu:first-child{border:0}.qu>.no{color:var(--secondary-text-color);text-align:right}.qu .b{min-width:44px;padding:0 12px}.qu .acts{display:flex;gap:6px}.qu>.more{grid-column:2/-1;display:flex;flex-direction:column;gap:12px;padding:4px 0 8px}
.qn .net,.qr .net{margin-left:6px}.qo{margin-top:14px;border:1px solid var(--divider-color);border-radius:10px;padding:12px}.qo p{margin:2px 0 8px}.qn{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}.qn>div{border:1px solid var(--divider-color);border-radius:10px;padding:12px}.qn .row,.qr .row{align-items:center;gap:10px}.qn .row>:first-child,.qr .row>:first-child{min-width:0;overflow-wrap:anywhere}
.qf{display:flex;align-items:center;gap:10px;width:calc(100% + 24px);min-height:44px;margin:-12px;padding:12px;border:0;border-radius:10px;background:none;color:inherit;font:inherit;text-align:left;cursor:pointer}.qf>:first-child{flex:1;min-width:0;overflow-wrap:anywhere}.qf .muted{display:block}.qf [hidden]{display:none}.qf .bad{color:var(--error-color)}.qf .arrow::after{content:"▼"}.qf[aria-expanded=true] .arrow::after{content:"▲"}.qf[aria-expanded=true]{margin-bottom:0}
.qs{flex:none;max-width:45%;text-align:right;font-size:14px}.qs{color:var(--secondary-text-color)}.qs.ok{color:var(--primary-text-color);font-weight:500}.qs.bad{color:var(--error-color)}
@media (max-width:480px){.qu{grid-template-columns:20px minmax(0,1fr) auto;gap:4px 8px}.qu .b{min-width:40px;padding:0 8px}}`;

const OWN = ["direct", "channel", "bot", "trial", "forward"];
const LIMITS = [0, 5, 10, 20, 50, 100, 200];
const SHORT = 8; // tyle ostatnich widać, zanim ktoś poprosi o resztę

export class Kolejka {
  constructor({ client, save, told }) {
    Object.assign(this, { client, save, told, open: "", data: null, all: false });
    this.live = el("div", { class: "stack", style: "gap:10px" });
    this.rules = el("div", { class: "stack", style: "gap:12px" });
    // Ostatnie wiadomości stoją w ramce „Teraz” zwinięte, a zwinięty wiersz mówi, co się stało z najnowszą
    this.newest = el("span", { class: "muted" });
    this.list = el("div", { hidden: true });
    this.fold = el("button", { class: "qf", type: "button", "aria-expanded": "false", onclick: () => this.unfold(this.list.hidden) }, el("span", {}, el("b", {}, t("quRecent")), this.newest), el("span", { class: "arrow", "aria-hidden": "true" }));
    this.recent = el("div", { class: "qo qr" }, this.fold, this.list);
    this.now = W.part(t("quWaiting"), this.live, this.recent);
    this.root = el("div", { class: "stack", style: "gap:12px" }, el("p", { class: "muted" }, t("loading")));
  }

  async load() {
    try { this.data = await this.client.call("queue"); } catch (err) { this.root.replaceChildren(el("p", { class: "error" }, W.problem(err))); return; }
    this.draw();
  }

  // Coś stanęło w kolejce, wyszło albo ktoś się zgłosił
  event(data) {
    if (!this.data) return;
    const before = Object.keys(this.data.kinds).join();
    this.data = { ...this.data, ...data };
    this.drawLive();
    if (data.recent) this.drawRecent();
    if (before !== Object.keys(this.data.kinds).join() && !this.rules.contains(this.root.getRootNode().activeElement)) this.drawRules();
  }

  get queue() { return this.client.state.settings.queue; }

  async store(change) {
    this.held = { label: this.root.getRootNode().activeElement?.getAttribute?.("aria-label"), at: Date.now() };
    // Kto coś tu ustawił, widział już nowe wiersze
    const rows = Object.fromEntries(Object.entries(change.rows || this.queue.rows).map(([kind, { new: _, ...row }]) => [kind, row]));
    await this.save({ queue: { ...change, rows } });
    this.drawRules();
    this.refocus();
  }

  // Po przesunięciu można dalej naciskać tę samą strzałkę, choć zapis rysuje Ustawienia od nowa
  refocus() {
    if (!this.held?.label || Date.now() - this.held.at > 2000) return;
    [...this.rules.querySelectorAll("[aria-label]")].find((item) => item.getAttribute("aria-label") === this.held.label && !item.disabled)?.focus({ preventScroll: true });
  }

  name(kind) {
    if (OWN.includes(kind)) return [t(`qu_${kind}`), t(`qu_${kind}Help`)];
    if (kind === "automation") return [t("qu_automation"), ""];
    const known = this.data.kinds[kind];
    return known ? [`${known.source}: ${known.name}`, ""] : [kind, ""];
  }

  // Jedna wiadomość, a nie cały rodzaj
  one(kind) { return ["direct", "channel", "trial", "forward"].includes(kind) ? t(`qo_${kind}`) : this.name(kind)[0]; }

  place(id) { const conv = this.client.state.convs.find((item) => item.id === id); return conv ? W.fullName(this.client.state, conv) : id.slice(5); }

  draw() {
    if (!this.data) return;
    this.drawLive();
    this.drawRules();
    this.drawRecent();
    this.root.replaceChildren(this.now, this.rules);
    this.refocus();
  }

  // ---- teraz ----

  drawLive() {
    const { nodes, held } = this.data, { state } = this.client;
    this.clocks = [];
    const line = (row) => {
      const since = el("span", {}), say = { sending: "quSending", next: "quSoon", waiting: "quWaitsFor", node: "quNoNode" }[row.state];
      if (row.state !== "sending") this.clocks.push([since, row.at]);
      const name = this.one(row.kind), place = this.client.state.convs.find((item) => item.id === row.conv)?.name || this.place(row.conv);
      return el("div", { class: "row" }, el("div", {}, `${name} → ${place}`, row.state === "node" && W.netMark(state, row.conv), el("div", { class: "muted" }, [row.who, row.again && t("quAgain"), t(say)].filter(Boolean).join(", "), since)),
        ["waiting", "node"].includes(row.state) && el("button", { class: "b", type: "button", "aria-label": `${t("quCancel")}: ${name} → ${place}`, onclick: () => this.withdraw(row.id) }, t("quCancel")));
    };
    const box = (title, rows) => el("div", {}, el("b", {}, ...[title].flat().filter(Boolean)), el("div", { class: "lines" }, rows.length ? rows.map(line) : el("p", { class: "muted" }, t("quIdle"))));
    this.live.replaceChildren(nodes.length > 1 && el("p", { class: "muted" }, t("quNow")) || "", this.wrong = el("p", { class: "error", role: "alert", hidden: true }),
      el("div", { class: "qn" }, nodes.map(({ node, rows }) => box(W.nodeTitle(state, node), rows.filter((row) => row.conv))), held.length > 0 && box(t("quHeld"), held)));
    this.tick();
    const first = this.queue.order.find((kind) => !(this.data.gone || []).includes(kind));
    const waiting = nodes.reduce((sum, { rows }) => sum + rows.filter((row) => row.state === "waiting").length, held.length);
    this.told(`${t("quFirst")}: ${OWN.includes(first) ? this.name(first)[0].toLowerCase() : this.name(first)[0]}${waiting ? `, ${t("quWaits")}: ${waiting}` : ""}`);
  }

  // Sekundy zmieniają się same, bez rysowania przycisków od nowa
  tick() {
    clearTimeout(this.timer);
    for (const [box, at] of this.clocks) box.textContent = ` ${Math.max(0, Math.round(Date.now() / 1000 - at))}\u00a0s`;
    if (this.clocks.length) this.timer = setTimeout(() => { if (this.root.isConnected) this.tick(); }, 1000);
  }

  async withdraw(id) {
    try { this.data = await this.client.call("queue", { cancel: id }); this.drawLive(); this.drawRecent(); } catch (err) { await this.load(); this.wrong.textContent = W.problem(err); this.wrong.hidden = false; }
  }

  // ---- kto pierwszy i którym węzłem ----

  drawRules() {
    const { state } = this.client, { rows } = this.queue, { kinds } = this.data;
    // Ukryte wiersze zostają na swoich miejscach, także gdy ktoś przesunie resztę
    const hidden = [...(W.netsIn(state).length > 1 ? [] : ["forward"]), ...(this.data.gone || [])], order = this.queue.order.filter((kind) => !hidden.includes(kind));
    const arrows = (name, index, count, move) => [[-1, "↑", "quUp"], [1, "↓", "quDown"]].map(([by, sign, label]) => el("button", { class: "b", type: "button", disabled: index + by < 0 || index + by >= count, "aria-label": `${t(label)}: ${name}`, title: t(label), onclick: () => move(index, by) }, sign));
    const shift = (list, index, by) => { const next = [...list]; next.splice(index + by, 0, ...next.splice(index, 1)); return next; };
    const line = (kind, index) => {
      const [name, help] = this.name(kind), row = rows[kind], open = this.open === kind;
      return el("div", { class: "qu", role: "group", "aria-label": name }, el("span", { class: "no" }, `${index + 1}.`), el("div", {}, el("b", { class: "nm" }, name), row?.new && el("span", { class: "badge quiet", style: "margin-left:8px" }, t("quNew")), help && el("div", { class: "muted" }, help)),
        el("div", { class: "acts" }, row && el("button", { class: "b", type: "button", "aria-expanded": String(open), "aria-label": `${t("mtChange")}: ${name}`, onclick: () => { this.open = open ? "" : kind; this.drawRules(); } }, t(open ? "close" : "mtChange")),
          arrows(name, index, order.length, (at, by) => { const next = shift(order, at, by); this.store({ order: this.queue.order.map((item) => (hidden.includes(item) ? item : next.shift())) }); })),
        open && row && this.edit(kind, row));
    };
    const fresh = [...Object.keys(kinds), "automation"].filter((kind, index, all) => !rows[kind] && !hidden.includes(kind) && all.indexOf(kind) === index);
    const nets = Object.entries(W.NETS).map(([code, name]) => [code, name, this.nodes(code)]).filter(([, , list]) => list.length > 1);
    const nodes = ([code, net, list]) => el("div", { role: "group", "aria-label": net }, el("span", { class: `net ${code}` }, net), el("div", {}, list.map((node, index) => el("div", { class: "qu" }, el("span", { class: "no" }, `${index + 1}.`), el("div", {}, el("b", { class: "nm" }, node.name), el("div", { class: "muted" }, t(node.online ? "quWorks" : "quDead"))),
      el("div", { class: "acts" }, arrows(node.name, index, list.length, (at, by) => this.store({ nodes: { ...this.queue.nodes, [code]: shift(list.map((item) => item.tag), at, by) } })))))),
      this.toggle(t("quTurns"), t("quTurnsHelp"), !this.queue.apart.includes(code), (on) => this.store({ apart: on ? this.queue.apart.filter((item) => item !== code) : [...this.queue.apart, code] }), net));
    this.rules.replaceChildren(...[nets.length > 0 && W.part(t("quNodes"), el("p", { class: "muted" }, t("quNodesHelp")), nets.map(nodes)),
      W.part(t("quOrder"), ...[el("p", { class: "muted" }, t("quHelp")), el("div", {}, order.map(line)),
        // Zgoda dokłada wiersz do listy wyżej, więc stoi w tej samej ramce
        fresh.length > 0 && el("div", { class: "qo", role: "group", "aria-label": t("quOthers") }, el("b", {}, t("quOthers")), el("p", { class: "muted" }, t("quOthersHelp")), el("div", { class: "lines" }, fresh.map((kind) => {
          const [name] = this.name(kind);
          return el("div", { class: "row" }, el("span", {}, name), el("button", { class: "b", type: "button", "aria-label": `${t("quAdd")}: ${name}`, onclick: async () => { this.open = kind; try { this.data = await this.client.call("queue", { add: kind }); } catch (err) { this.open = ""; } this.drawRules(); } }, t("quAdd")));
        })))].filter(Boolean)),
    ].filter(Boolean));
  }

  // Węzły jednej sieci w ustawionej kolejności, nowe na końcu
  nodes(code) {
    const order = this.queue.nodes[code] || [], at = (node) => (order.includes(node.tag) ? order.indexOf(node.tag) : order.length);
    return this.client.state.nodes.filter((node) => (node.net || "mc") === code).sort((a, b) => at(a) - at(b));
  }

  toggle(name, help, on, change, about = "") {
    return el("label", { class: "row" }, el("span", {}, name, el("span", { class: "muted" }, el("br"), help)), el("input", { type: "checkbox", class: "sw", checked: on, "aria-label": about ? `${name}: ${about}` : name, onchange: (ev) => change(ev.target.checked) }));
  }

  edit(kind, row) {
    const change = (values) => this.store({ rows: { ...this.queue.rows, [kind]: { ...row, ...values } } });
    const limits = [...new Set([...LIMITS, row.limit])].sort((a, b) => a - b);
    return el("div", { class: "more" }, this.toggle(t("quOpen"), t("quOpenHelp"), row.open, (open) => change({ open })),
      el("label", { class: "row" }, t("quLimit"), el("select", { class: "field", style: "max-width:150px", "aria-label": t("quLimit"), onchange: (ev) => change({ limit: Number(ev.target.value) }) }, limits.map((limit) => el("option", { value: limit, selected: limit === row.limit }, limit ? String(limit) : t("quNoLimit"))))),
      el("button", { class: "b", type: "button", style: "align-self:flex-start", onclick: () => { const { [kind]: _, ...rest } = this.queue.rows; this.open = ""; this.store({ rows: rest }); } }, t("quDrop")));
  }

  // ---- ostatnio ----

  unfold(open) {
    this.list.hidden = !open;
    this.newest.hidden = open;
    this.fold.setAttribute("aria-expanded", String(open));
    if (!open && this.all) { this.all = false; this.drawRecent(); }
  }

  drawRecent() {
    const { recent } = this.data, shown = this.all ? recent : recent.slice(0, SHORT), direct = (row) => row.conv.slice(3, 4) === "d";
    const result = (row) => {
      if (row.state === "repeated") return ["ok", `${t("qsRepeated")}${row.count ? ` ${row.count}×` : ""}`];
      if (row.state === "delivered") return ["ok", t("qsDelivered")];
      if (row.state === "unconfirmed") return ["", t(direct(row) ? "qsUnconfirmed" : "qsSilent")];
      return [["failed", "expired"].includes(row.state) ? "bad" : "", t({ failed: "qsFailed", expired: "qsExpired", cancelled: "qsCancelled", unknown: "qsUnknown" }[row.state] || "qsSent")];
    };
    const about = (row) => {
      const where = row.conv ? this.client.state.convs.find((item) => item.id === row.conv)?.name || row.conv.slice(5) : row.to;
      return `${this.one(row.kind)}${where ? ` → ${where}` : ""}`;
    };
    const line = (row) => {
      const [tone, text] = result(row), why = row.reason && (t(`qr_${row.reason}`) === `qr_${row.reason}` ? W.problem({ code: row.reason }) : t(`qr_${row.reason}`));
      const { state } = this.client;
      return el("div", { class: "row" }, el("div", {}, about(row), row.conv && W.netMark(state, row.conv), el("div", { class: "muted" }, [W.when(row.t), row.who, row.node && state.nodes.length > 1 && `${t("through")} ${W.nodeName(state, row.node)}`, row.wait > 0 && `${t("quWaited")} ${row.wait}\u00a0s`].filter(Boolean).join(", ")), row.by?.length > 0 && el("div", { class: "muted" }, `${t("quBy")}: ${row.by.join(", ")}`), why && el("div", { class: "muted" }, why)), el("span", { class: `qs ${tone}` }, text));
    };
    const [last] = recent, [tone, text] = last ? result(last) : [];
    this.newest.replaceChildren(...(last ? [`${W.when(last.t)} ${about(last)}, `, el("span", { class: tone === "bad" ? "bad" : "" }, text)] : [t("quNone")]));
    this.list.replaceChildren(...[el("p", { class: "muted" }, t("quRecentHelp")), el("div", { class: "lines" }, shown.length ? shown.map(line) : el("p", { class: "muted" }, t("quNone"))),
      recent.length > shown.length && el("button", { class: "b", type: "button", style: "margin-top:10px", onclick: () => { this.all = true; this.drawRecent(); } }, `${t("quMore")} (${recent.length - shown.length})`)].filter(Boolean));
  }
}
