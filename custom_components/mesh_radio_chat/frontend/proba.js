// Próba zasięgu w zakładce „Węzeł”: wybór kanału, start i porównanie wyników. Tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

const CSS = `${W.CSS}${W.PAGE}
:host([flat]) .card{background:none;border:0;border-radius:0;padding:0}
.try{border-top:1px solid var(--divider-color);padding:12px 0;display:grid;gap:4px}.try .top{display:flex;justify-content:space-between;gap:12px;align-items:baseline}.try b{font-weight:500;overflow-wrap:anywhere}
.bar{height:8px;border-radius:4px;background:var(--divider-color);overflow:hidden}.bar i{display:block;height:100%;background:var(--primary-color)}
ul{margin:4px 0 0;padding:0;list-style:none;display:grid;gap:2px;font-size:14px}`;

class Trial extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }); this._form = { conv: "", label: "", count: 5, gap: 60 }; }

  setup(client, node) { this._client = client; this._node = node; if (this.isConnected) this._start(); }
  connectedCallback() { if (this._client) this._start(); }
  disconnectedCallback() { this._stop?.(); this._stop = null; }

  _start() {
    if (this._stop) return;
    this._stop = this._client.listen((event) => { if (event.type === "trials") { this._rows = event.trials; this._drawRows(); } });
    this._error = el("p", { class: "error", role: "alert" });
    this._setup = el("div", { class: "stack", style: "gap:12px" });
    this._list = el("div");
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("section", { class: "card" }, el("h2", {}, t("trTitle")), el("p", { class: "muted" }, t(this._net() === "mc" ? "trHelp" : "mtTrialHelp")), this._setup, this._error, this._list));
    this._call({});
  }

  async _call(data) {
    this._error.textContent = "";
    try { this._rows = await this._client.call("trials", data); } catch (err) { this._error.textContent = W.problem(err); }
    this._drawRows();
  }

  _net() { return this._client.state.nodes.find((item) => item.tag === this._node)?.net || "mc"; }

  _drawRows() {
    // Wyniki tylko z sieci tego węzła. Trwająca próba blokuje następną w każdej
    const all = this._rows || [], rows = all.filter((row) => W.netOf(row.conv) === this._net()), running = all.find((row) => row.state === "running");
    // Formularz zostaje, dopóki próba nie ruszy, żeby nie zgubić wpisanej nazwy
    if (!!running !== this._busy) { this._busy = !!running; this._drawSetup(running); }
    if (running) this._progress.textContent = `${t("trSent")}: ${running.sent} / ${running.count}`;
    this._list.replaceChildren(...rows.map((row) => {
      let sure = false;
      const drop = row.state !== "running" && el("button", { class: "link", type: "button", onclick: (ev) => { if (!sure) { sure = true; ev.currentTarget.textContent = t("sure"); return; } this._call({ action: "remove", trial: row.id }); } }, t("delete"));
      const about = [`${W.when(row.t)}, ${row.name}`, row.state === "stopped" && t("trStopped"), row.state === "failed" && `${t("trFailed")}: ${W.problem({ code: row.error })}`].filter(Boolean).join(". ");
      return el("div", { class: "try" }, el("div", { class: "top" }, el("b", {}, row.label || t("trNoLabel")), drop),
        el("span", { class: "muted" }, about),
        el("div", {}, `${t("trHeard")}: ${row.heard} / ${row.sent}`),
        el("div", { class: "bar" }, el("i", { style: `width:${row.sent ? (row.heard / row.sent) * 100 : 0}%` })),
        row.relays.length > 0 && el("div", { class: "muted" }, `${t("snrHeard")} ${t("snrYourNode")}:`), row.relays.length > 0 && el("ul", {}, row.relays.map((relay) => el("li", {}, `${relay.name}: ${relay.count}×`, relay.snr !== null && [", ", W.snr(relay.snr, this._client.state, this._node, "")]))));
    }));
    if (!rows.length) this._list.replaceChildren(el("p", { class: "muted" }, t("trNone")));
  }

  _drawSetup(running) {
    this._progress = el("span", { role: "status" });
    if (running) {
      this._setup.replaceChildren(el("div", { class: "row" }, this._progress, el("button", { class: "b", type: "button", onclick: () => this._call({ action: "stop" }) }, t("trStop"))));
      return;
    }
    const form = this._form, node = this._node, net = this._net();
    const channels = this._client.state.convs.filter((conv) => W.isChannel(conv.id) && W.netOf(conv.id) === net && conv.name.toLowerCase() !== "public" && (!conv.nodes || !node || conv.nodes.includes(node)));
    if (!channels.some((conv) => conv.id === form.conv)) form.conv = (channels.find((conv) => conv.name === "#test") || channels[0])?.id || "";
    const slider = (key, min, max, step, text) => {
      const title = el("span", {}, text(form[key]));
      return el("label", { class: "stack" }, title, el("input", { type: "range", min, max, step, value: form[key], oninput: (ev) => { form[key] = Number(ev.target.value); title.textContent = text(form[key]); } }));
    };
    let sure = false;
    this._setup.replaceChildren(
      el("label", { class: "stack" }, t("trLabel"), el("input", { class: "field", type: "text", maxLength: 40, value: form.label, placeholder: t("trLabelHint"), oninput: (ev) => { form.label = ev.target.value; } })),
      el("label", { class: "stack" }, t("trChannel"), el("select", { class: "field", onchange: (ev) => { form.conv = ev.target.value; } }, channels.map((conv) => el("option", { value: conv.id, selected: conv.id === form.conv }, conv.name)))),
      slider("count", 3, 10, 1, (value) => `${t("trCount")}: ${value}`),
      slider("gap", 30, 120, 10, (value) => `${t("trGap")}: ${value} s`),
      el("div", {}, el("button", { class: "go", type: "button", disabled: !form.conv, onclick: (ev) => { if (!sure) { sure = true; ev.currentTarget.textContent = t("trSure"); return; } this._call({ action: "start", ...form, ...(node ? { node } : {}) }); } }, t("trStart"))));
  }
}
if (!customElements.get("mesh-radio-chat-trial")) customElements.define("mesh-radio-chat-trial", Trial);
