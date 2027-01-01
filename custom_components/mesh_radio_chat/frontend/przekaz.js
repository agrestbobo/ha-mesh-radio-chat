// Dział „Przekazywanie między sieciami” w Ustawieniach. Tylko dla administratora, a reguły powstają wyłączone.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

const HAM = "cm"; // do sieci krótkofalarskiej idzie tylko to, co napisał właściciel znaku
const net = (id) => id.slice(0, 2);

export class Przekaz {
  constructor({ client, save, told }) {
    Object.assign(this, { client, save, told, data: {}, accounts: [] });
    this.root = el("div", { class: "stack", style: "gap:12px" }, el("p", { class: "muted" }, t("loading")));
  }

  async load() { try { this.accounts = await this.client.call("accounts"); this.data = await this.client.call("forward"); } catch (err) { this.data = {}; } this.draw(); }

  event(data) { this.data = data; if (!this.root.contains(this.root.getRootNode().activeElement)) this.draw(); }

  get rules() { return this.client.state.settings.forward || []; }
  get channels() { return this.client.state.convs.filter((conv) => !conv.private); }

  async store(rules) { await this.save({ forward: rules }); this.draw(); }

  draw() {
    const { rules } = this, on = rules.filter((rule) => rule.on).length;
    this.root.replaceChildren(...[W.part(t("fwTitle"), el("p", { class: "muted" }, t("fwHelp")),
      el("div", { class: "pills" }, el("button", { class: "b", type: "button", disabled: rules.length >= 10, onclick: () => this.store([...rules, { id: `r${Date.now().toString(36)}`, on: false, from: "", to: "", both: false, limit: 20, sure: false, owner: "" }]) }, t("fwAdd")))), rules.map((rule, index) => this.card(rule, index))].flat().filter(Boolean));
    this.told(on ? `${t("fwOn")}: ${on}` : t("off"));
  }

  card(rule, index) {
    const change = (values) => this.store(this.rules.map((item, place) => (place === index ? { ...item, ...values } : item)));
    const list = (name, label, fits) => el("label", { class: "stack" }, t(label), el("select", { class: "field", "aria-label": `${t(label)} ${index + 1}`, onchange: (ev) => change({ [name]: ev.target.value, sure: false, ...(name === "from" && { to: "", on: false }) }) },
      el("option", { value: "", selected: !rule[name] }, t("fwChoose")), this.channels.filter(fits).map((conv) => el("option", { value: conv.id, selected: conv.id === rule[name] }, W.fullName(this.client.state, conv)))));
    const open = (id) => this.channels.find((conv) => conv.id === id)?.public, ready = rule.from && rule.to, leak = ready && ((!open(rule.from) && open(rule.to)) || (rule.both && !open(rule.to) && open(rule.from)));
    const ham = ready && (net(rule.to) === HAM || (rule.both && net(rule.from) === HAM));
    const state = this.data[rule.id], why = state?.why && t(`fw_${state.why}`) !== `fw_${state.why}` ? t(`fw_${state.why}`) : state?.why ? W.problem({ code: state.why }) : "";
    const sure = el("input", { type: "checkbox", checked: rule.sure, onchange: (ev) => change({ sure: ev.target.checked, ...(!ev.target.checked && { on: false }) }) });
    return W.part(`${t("fwRule")} ${index + 1}`, el("div", { class: "find" }, list("from", "fwFrom", () => true), list("to", "fwTo", (conv) => rule.from && net(conv.id) !== net(rule.from))),
      rule.from && el("label", { class: "row" }, el("span", {}, t("fwBoth")), el("input", { type: "checkbox", class: "sw", checked: rule.both, disabled: !ready, onchange: (ev) => change({ both: ev.target.checked, sure: false }) })),
      el("label", { class: "row" }, el("span", {}, t("quLimit")), el("input", { class: "field", inputMode: "numeric", style: "max-width:110px", value: rule.limit, "aria-label": `${t("quLimit")} ${index + 1}`, onchange: (ev) => change({ limit: Math.max(1, Math.min(120, parseInt(ev.target.value, 10) || 20)) }) })),
      ham && el("label", { class: "stack" }, t("fwOwner"), el("select", { class: "field", "aria-label": `${t("fwOwner")} ${index + 1}`, onchange: (ev) => change({ owner: ev.target.value }) }, el("option", { value: "", selected: !rule.owner }, t("fwChoose")), this.accounts.map((user) => el("option", { value: user.id, selected: user.id === rule.owner }, user.name))), el("span", { class: "muted" }, t("fwOwnerHelp"))),
      leak && el("label", { class: "row soft", style: "justify-content:flex-start" }, sure, el("span", {}, t("fwSure"))),
      el("label", { class: "row" }, el("b", {}, t("fwActive")), el("input", { type: "checkbox", class: "sw", "aria-label": `${t("fwActive")} ${index + 1}`, checked: rule.on, disabled: !ready || (ham && !rule.owner) || (leak && !rule.sure), onchange: (ev) => change({ on: ev.target.checked }) })),
      state && el("p", { class: "muted" }, `${t("fwDone")}: ${state.done}, ${t("fwHour")}: ${state.hour}, ${t("fwLost")}: ${state.lost}.${why ? ` ${t("fwLast")}: ${why}` : ""}`),
      el("div", { class: "pills" }, this.dropper(index)));
  }

  dropper(index) {
    const button = el("button", { class: "b", type: "button", onclick: () => { if (button.dataset.sure) { this.store(this.rules.filter((_, place) => place !== index)); return; } button.dataset.sure = "1"; button.textContent = t("sureShort"); button.classList.add("danger"); } }, t("fwDrop"));
    return button;
  }
}
