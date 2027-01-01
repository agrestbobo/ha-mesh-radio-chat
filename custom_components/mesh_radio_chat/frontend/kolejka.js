// Dział „Kolejka nadawania” w Ustawieniach: kto pierwszy i kto z zewnątrz może nadawać. Tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

export const QUEUE_CSS = `
.qu{display:grid;grid-template-columns:28px minmax(0,1fr) auto;gap:4px 12px;align-items:center;padding:10px 0;border-top:1px solid var(--divider-color)}.qu:first-child{border:0}.qu>.no{color:var(--secondary-text-color);text-align:right}.qu .b{min-width:44px;padding:0 12px}.qu .acts{display:flex;gap:6px}.qu>.more{grid-column:2/-1;display:flex;flex-direction:column;gap:12px;padding:4px 0 8px}
@media (max-width:480px){.qu{grid-template-columns:20px minmax(0,1fr) auto;gap:4px 8px}.qu .b{min-width:40px;padding:0 8px}}`;

const OWN = ["direct", "channel", "bot", "trial", "forward"];

export class Kolejka {
  constructor({ client, save, told }) {
    Object.assign(this, { client, save, told, open: "", data: null });
    this.root = el("div", { class: "stack", style: "gap:16px" }, el("p", { class: "muted" }, t("loading")));
  }

  async load() {
    try { this.data = await this.client.call("queue"); } catch (err) { this.root.replaceChildren(el("p", { class: "error" }, W.problem(err))); return; }
    this.draw();
  }

  // Ktoś się zgłosił albo coś wyszło
  event(data) { this.data = data; if (!this.root.contains(this.root.getRootNode().activeElement)) this.draw(); }

  get queue() { return this.client.state.settings.queue; }

  async store(change) { await this.save({ queue: { ...this.queue, ...change } }); this.draw(); }

  name(kind) {
    if (OWN.includes(kind)) return [t(`qu_${kind}`), t(`qu_${kind}Help`)];
    if (kind === "automation") return [t("qu_automation"), t("qu_automationHelp")];
    const known = this.data.kinds[kind];
    return known ? [`${known.source}: ${known.name}`, ""] : [kind, ""];
  }

  draw() {
    if (!this.data) return;
    const { order, rows } = this.queue, { kinds, waiting } = this.data;
    const move = (index, by) => { const next = [...order]; next.splice(index + by, 0, ...next.splice(index, 1)); this.store({ order: next }); };
    const line = (kind, index) => {
      const [name, help] = this.name(kind), row = rows[kind], open = this.open === kind;
      const where = row && (row.convs.length ? row.convs.map((id) => this.place(id)).join(", ") : t("quNowhere"));
      return el("div", { class: "qu", role: "group", "aria-label": name }, el("span", { class: "no" }, `${index + 1}.`), el("div", {}, el("b", { class: "nm" }, name), el("div", { class: "muted" }, where || help)),
        el("div", { class: "acts" }, row && el("button", { class: "b", type: "button", "aria-expanded": String(open), "aria-label": `${t("mtChange")}: ${name}`, onclick: () => { this.open = open ? "" : kind; this.draw(); } }, t(open ? "close" : "mtChange")),
          el("button", { class: "b", type: "button", disabled: !index, "aria-label": `${t("quUp")}: ${name}`, title: t("quUp"), onclick: () => move(index, -1) }, "↑"), el("button", { class: "b", type: "button", disabled: index === order.length - 1, "aria-label": `${t("quDown")}: ${name}`, title: t("quDown"), onclick: () => move(index, 1) }, "↓")),
        open && row && this.edit(kind, row));
    };
    const fresh = [...Object.keys(kinds), "automation"].filter((kind, index, all) => !rows[kind] && all.indexOf(kind) === index);
    this.root.replaceChildren(...[el("section", { class: "card" }, el("h2", {}, t("quTitle")), el("p", { class: "muted" }, t("quHelp")), el("div", {}, order.map(line))),
      el("section", { class: "card" }, el("h2", {}, t("quOthers")), el("p", { class: "muted" }, t("quOthersHelp")), el("div", { class: "lines" }, fresh.length ? fresh.map((kind) => {
        const [name] = this.name(kind);
        return el("div", { class: "row" }, el("span", {}, name), el("button", { class: "b", type: "button", "aria-label": `${t("quAdd")}: ${name}`, onclick: () => { this.open = kind; this.store({ rows: { ...rows, [kind]: { convs: [], mode: "all", limit: 20 } } }); } }, t("quAdd")));
      }) : el("p", { class: "muted" }, t("quNoOthers")))),
      waiting.length > 0 && el("section", { class: "card" }, el("h2", {}, t("quWaiting")), el("div", { class: "lines" }, waiting.map((item) => el("div", { class: "row" }, el("span", {}, item.text, el("br"), el("span", { class: "muted" }, `${this.name(item.kind)[0]}, ${W.when(item.at)}`)), item.state === "waiting" && el("button", { class: "b", type: "button", onclick: async () => { try { this.data = await this.client.call("queue", { cancel: item.id }); this.draw(); } catch (err) { await this.load(); } } }, t("quCancel")))))),
    ].filter(Boolean));
    this.told(`${t("quFirst")}: ${this.name(order[0])[0].toLowerCase()}${waiting.length ? `, ${t("quWaits")}: ${waiting.length}` : ""}`);
  }

  place(id) { const conv = this.client.state.convs.find((item) => item.id === id); return conv ? W.fullName(this.client.state, conv) : id.slice(5); }

  // Dokąd może nadawać cudzy rodzaj wiadomości. Kanał, który czyta każdy, trzeba potwierdzić osobno
  edit(kind, row) {
    const change = (values) => this.store({ rows: { ...this.queue.rows, [kind]: { ...row, ...values } } });
    const convs = this.client.state.convs.filter((conv) => conv.writable || row.convs.includes(conv.id));
    const check = (conv) => {
      const on = row.convs.includes(conv.id), box = el("input", { type: "checkbox", class: "sw", checked: on, "aria-label": W.fullName(this.client.state, conv) });
      const ask = el("span", { class: "error", hidden: true }, t("quOpenSure"));
      let sure = on || !conv.public;
      box.addEventListener("change", () => {
        if (box.checked && !sure) { sure = true; box.checked = false; ask.hidden = false; return; }
        change({ convs: box.checked ? [...row.convs, conv.id] : row.convs.filter((id) => id !== conv.id) });
      });
      return el("label", { class: "row" }, el("span", {}, W.fullName(this.client.state, conv), conv.public && el("span", { class: "muted" }, el("br"), t("everyone")), el("br"), ask), box);
    };
    const limit = el("input", { class: "field", inputMode: "numeric", style: "max-width:110px", value: row.limit, "aria-label": t("quLimit"), onchange: (ev) => change({ limit: Math.max(1, Math.min(200, parseInt(ev.target.value, 10) || 20)) }) });
    return el("div", { class: "more" }, el("b", {}, t("quWhere")), el("div", { class: "lines" }, convs.map(check)),
      row.convs.length > 1 && el("label", { class: "stack" }, t("quMode"), el("select", { class: "field", onchange: (ev) => change({ mode: ev.target.value }) }, [["all", "quAll"], ["next", "quNext"]].map(([id, name]) => el("option", { value: id, selected: id === row.mode }, t(name))))),
      el("label", { class: "stack" }, t("quLimit"), limit),
      el("button", { class: "b", type: "button", style: "align-self:flex-start", onclick: () => { const { [kind]: _, ...rest } = this.queue.rows; this.open = ""; this.store({ rows: rest }); } }, t("quDrop")));
  }
}
