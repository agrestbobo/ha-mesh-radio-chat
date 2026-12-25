// Zakładka „Bot”, tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { Page } = await import(`./wezel.js${V}`);
const { t, el } = W;

const CSS = `${W.CSS}${W.PAGE}
.rule{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center;padding:8px 0}.rule button{text-align:left;background:none;border:0;padding:6px 0;min-height:44px;overflow-wrap:anywhere}
.rule button span{display:block}.rule button[aria-pressed=true] b{color:var(--primary-color)}.rule b{font-weight:500}
textarea.field{padding:10px 12px;min-height:88px;resize:vertical;line-height:1.45}
.out{background:var(--secondary-background-color);border-radius:12px;padding:10px 14px;white-space:pre-wrap;overflow-wrap:anywhere;min-height:42px}
.log>*{padding:8px 0;overflow-wrap:anywhere}.log span{display:block}.no{color:var(--error-color,#c62828)}
.foot{position:sticky;bottom:0;box-shadow:0 -4px 16px rgba(0,0,0,.25);padding:12px 16px;gap:8px}.foot p:empty{display:none}
.state{display:grid;grid-template-columns:minmax(0,1fr) 130px;gap:8px;align-items:end}.state .go{grid-column:1/-1;justify-self:start}@media(max-width:480px){.state{grid-template-columns:1fr}}`;

const LIMITS = { hops: [0, 20, 10, "hop"], delay: [5, 60, 15, "s"], gap: [0, 600, 60, "s"], person: [0, 120, 2, "min"], day: [1, 300, 60, ""], length: [60, 160, 130, "B"] };
// Nazwy wstawek w języku użytkownika, serwer rozumie oba
const INSERTS = { sender: "nadawca", time: "godzina", channel: "kanal", hops: "hopy", snr: "snr", route: "trasa", relays: "przekazniki" };
const token = (name) => `{${W.locale() === "pl" ? INSERTS[name] : name}}`;
const list = (text) => text.split(",").map((word) => word.trim()).filter(Boolean);
const blank = () => ({ id: "", name: "", on: true, chats: [], direct: false, node: "", match: "whole", words: [], answer: "", limits: Object.fromEntries(Object.entries(LIMITS).map(([key, [, , normal]]) => [key, normal])) });
const ready = () => ({ ...blank(), name: t("testRule"), words: ["test", "ping"], answer: `🤖 @[${token("sender")}] ACK ${token("time")}, ${token("hops")} ${token("route")}, ${token("snr")}` });

class Bot extends Page {
  _start() {
    if (this._stop) return;
    const stop = this._client.listen((event) => { if (event.type === "bot") this._load().catch(() => {}); });
    this._stop = () => { stop(); clearTimeout(this._timer); };
    this._main = el("section", { class: "card" }, el("p", { class: "muted" }, t("loading")));
    this._logCard = el("section", { class: "card", hidden: true });
    this._right = el("div", { class: "col" });
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, el("div", { class: "col" }, this._main, this._logCard), this._right));
    this._part(this._main, t("bot"), () => this._load());
  }

  async _load() { this._take(await this._client.call("bot")); }

  // Dziennik zmienia się sam. Otwarta reguła zostaje, żeby nie zginęło wpisywane
  _take({ settings, log }) {
    this._bot = settings;
    if (!this.shadowRoot.activeElement?.matches("input[type=text]") || !this._main.contains(this.shadowRoot.activeElement)) this._drawMain();
    this._drawLog(log);
  }

  async _save(change) {
    this._error.textContent = "";
    try { this._take(await this._client.call("bot_set", { settings: change })); return true; } catch (err) { this._drawMain(); this._error.textContent = W.problem(err); return false; }
  }

  _where(rule) {
    return [...rule.chats.map((id) => id.slice(5)), rule.direct && t("directRule")].filter(Boolean).join(", ");
  }

  _drawMain() {
    const bot = this._bot;
    this._error = el("p", { class: "error", role: "alert" });
    const rules = bot.rules.map((rule) => el("div", { class: "rule" },
      el("button", { type: "button", "aria-pressed": String(rule.id === this._rule?.id), onclick: () => this._open(rule) }, el("b", {}, rule.name || rule.words.join(", ")), el("span", { class: "muted" }, `${rule.words.join(", ")} → ${this._where(rule)}`)),
      el("input", { class: "sw", type: "checkbox", checked: rule.on, "aria-label": rule.name || rule.words.join(", "), onchange: async (ev) => {
        const on = ev.target.checked;
        if (await this._save({ rules: this._bot.rules.map((item) => (item.id === rule.id ? { ...item, on } : item)) }) && this._rule?.id === rule.id) this._rule.on = on;
      } })));
    this._main.replaceChildren(el("h2", {}, t("bot")),
      el("label", { class: "row" }, el("span", {}, t("botOn")), el("input", { class: "sw", type: "checkbox", checked: bot.on, onchange: (ev) => this._save({ on: ev.target.checked }) })),
      el("p", { class: "muted" }, t("botHelp")), el("p", { class: "muted" }, t("botOther")), this._error,
      W.part(t("rules"), rules.length ? el("div", { class: "lines" }, rules) : el("p", { class: "muted" }, t("noRules")),
      el("div", { class: "pills" }, el("button", { class: rules.length ? "b" : "go", type: "button", onclick: () => this._open(ready()) }, t("addReady")), el("button", { class: "b", type: "button", onclick: () => this._open(blank()) }, t("addRule")))),
      W.part(t("skipBots"), el("input", { class: "field", "aria-label": t("skipBots"), type: "text", value: bot.skip.join(", "), onchange: (ev) => this._save({ skip: list(ev.target.value) }) }), el("p", { class: "muted" }, t("skipHelp"))));
  }

  _drawLog(log) {
    this._logCard.hidden = false;
    const name = (id) => this._bot.rules.find((rule) => rule.id === id)?.name || "";
    const reason = (code) => (t(`x_${code}`) === `x_${code}` ? t("x_other") : t(`x_${code}`));
    const rows = log.slice(-30).reverse().map((row) => el("div", {}, el("b", {}, `${W.when(row.t)} ${row.s}`),
      el("span", { class: "muted" }, [this._client.conv(row.c)?.name || (row.c.startsWith("mc:c:") ? row.c.slice(5) : t("directRule")), Number.isInteger(row.h) && W.hopCount(row.h), name(row.r)].filter(Boolean).join(" · ")),
      el("span", { class: row.x ? "no" : "" }, row.x ? reason(row.x) : row.m || t("botWaiting"))));
    this._logCard.replaceChildren(el("h2", {}, t("botLog")), rows.length ? el("div", { class: "lines log" }, rows) : el("p", { class: "muted" }, t("noBotLog")));
  }

  // ---- jedna reguła ----

  _open(rule) {
    if (this._dirty && !this._sure) {
      this._sure = true;
      this._note.textContent = t("discard");
      this._note.scrollIntoView({ block: "center" });
      return;
    }
    this._sure = this._dirty = false;
    this._rule = JSON.parse(JSON.stringify(rule));
    this._drawMain();
    this._drawRule();
    if (this.getBoundingClientRect().width < 800) this._right.scrollIntoView();
  }

  _changed() {
    this._dirty = true;
    this._sure = false;
    this._note.textContent = t("unsaved");
    clearTimeout(this._timer);
    this._timer = setTimeout(() => this._preview(), 300);
  }

  async _preview() {
    const rule = this._rule, turn = (this._turn = (this._turn || 0) + 1);
    let found;
    try { found = await this._client.call("bot_preview", { rule }); } catch (err) { found = { text: "", problem: "", error: W.problem(err) }; }
    if (turn !== this._turn || rule !== this._rule) return;
    this._out.textContent = found.text || "–";
    this._size.textContent = found.limit ? `${found.size} / ${found.limit} B` : "";
    this._why.textContent = found.error || (found.problem ? t(`e_${found.problem === "too_long" ? "" : "bot_"}${found.problem}`) : "");
  }

  _insert(text) {
    const box = this._answer, at = box.selectionStart ?? box.value.length;
    box.setRangeText(text, at, box.selectionEnd ?? at, "end");
    this._rule.answer = box.value;
    box.focus();
    this._changed();
  }

  _drawRule() {
    const rule = this._rule, { state } = this._client;
    const set = (key, value) => { rule[key] = value; this._changed(); };
    const everyone = el("p", { class: "muted" }, t("publicNote"));
    const isPublic = (id) => { const name = id.slice(5); return name.startsWith("#") || name.toLowerCase() === "public"; };
    const mark = () => { everyone.hidden = !rule.direct && !rule.chats.some(isPublic); };
    const channels = [...new Set([...state.convs.map((conv) => conv.id), ...rule.chats])].filter((id) => id.startsWith("mc:c:") && id.toLowerCase() !== "mc:c:public");
    const chip = (name, on, change) => el("button", { class: "chip", type: "button", "aria-pressed": String(on), onclick: (ev) => { const now = ev.currentTarget.getAttribute("aria-pressed") !== "true"; ev.currentTarget.setAttribute("aria-pressed", String(now)); change(now); mark(); this._changed(); } }, name);
    mark();
    this._answer = el("textarea", { class: "field", value: rule.answer, maxLength: 400, "aria-label": t("answerText"), oninput: (ev) => set("answer", ev.target.value) });
    this._out = el("div", { class: "out" });
    this._size = el("span", { class: "muted" });
    this._why = el("p", { class: "error", role: "alert" });
    this._note = el("p", { class: "muted", role: "status" });
    const picker = el("div", { class: "stack" });
    const limits = Object.entries(LIMITS).map(([key, [min, max, , unit]]) => this._limit(key, min, max, unit, rule));
    this._right.replaceChildren(
      el("section", { class: "card" }, el("h2", {}, rule.name || t("newRule")),
        el("label", { class: "stack" }, t("ruleName"), el("input", { class: "field", type: "text", value: rule.name, maxLength: 40, oninput: (ev) => set("name", ev.target.value) })),
        el("div", { class: "stack" }, t("whereHears"), el("div", { class: "pills" }, channels.map((id) => chip(id.slice(5), rule.chats.includes(id), (on) => { rule.chats = on ? [...rule.chats, id] : rule.chats.filter((item) => item !== id); })), chip(t("directRule"), rule.direct, (on) => { rule.direct = on; }))), everyone,
        state.nodes.length > 1 && el("label", { class: "stack" }, t("fromNode"), el("select", { class: "field", onchange: (ev) => set("node", ev.target.value) }, [["", t("nodeHeard")], ...state.nodes.map((node) => [node.tag, node.name])].map(([value, name]) => el("option", { value, selected: value === rule.node }, name)))),
        el("label", { class: "stack" }, t("whenReacts"), el("select", { class: "field", onchange: (ev) => set("match", ev.target.value) }, [["whole", "mWhole"], ["start", "mStart"], ["contains", "mContains"]].map(([value, name]) => el("option", { value, selected: value === rule.match }, t(name))))),
        el("label", { class: "stack" }, t("wordsComma"), el("input", { class: "field", type: "text", value: rule.words.join(", "), oninput: (ev) => set("words", list(ev.target.value)) }))),
      el("section", { class: "card" }, el("h2", {}, t("answerText")), this._answer,
        el("div", { class: "pills" }, Object.keys(INSERTS).map((name) => el("button", { class: "chip", type: "button", onclick: () => this._insert(token(name)) }, `+ ${t(`ins_${name}`)}`)), el("button", { class: "chip", type: "button", onclick: () => this._entity(picker) }, `+ ${t("insState")}`)), picker,
        W.part(null, el("div", { class: "row" }, el("span", {}, t("preview")), this._size), this._out, this._why, el("p", { class: "muted" }, t("tooLongCut")))),
      el("section", { class: "card" }, el("h2", {}, t("ruleLimits")), el("div", { class: "split" }, limits)),
      el("section", { class: "card foot" }, this._note, el("div", { class: "pills" }, el("button", { class: "go", type: "button", onclick: () => this._store() }, t("saveRule")), rule.id && this._ask(t("deleteRule"), () => this._drop(), t("deleteRuleSure")))));
    this._preview();
  }

  _limit(key, min, max, unit, rule) {
    const label = (value) => (key === "hops" && value >= max ? t("lim_hops_any") : `${t(`lim_${key}`)}: ${key === "hops" ? W.hopCount(value) : `${value} ${unit}`.trim()}`);
    const title = el("span", {}, label(rule.limits[key]));
    const step = key === "gap" ? 10 : 1;
    return el("div", { class: "stack" }, el("label", { class: "stack" }, title, el("input", { type: "range", min, max, step, value: rule.limits[key], oninput: (ev) => { rule.limits[key] = Number(ev.target.value); title.textContent = label(rule.limits[key]); this._changed(); } })), el("span", { class: "muted" }, t(`lim_${key}_h`)));
  }

  // Wybór encji z Home Assistanta, a gdy się nie wczyta, zwykłe pole
  async _entity(box) {
    if (box.firstChild) { box.replaceChildren(); return; }
    let chosen = "";
    const places = el("select", { class: "field" }, [["", t("asIs")], ["0", "0"], ["1", "1"], ["2", "2"]].map(([value, name]) => el("option", { value }, name)));
    const field = await W.mapPicker()
      ? Object.assign(document.createElement("ha-selector"), { hass: this._client.hass, selector: { entity: {} }, value: "" })
      : el("input", { class: "field", type: "text", placeholder: "sensor.temperatura", "aria-label": t("insState"), oninput: (ev) => { chosen = ev.target.value.trim(); } });
    field.addEventListener("value-changed", (ev) => { ev.stopPropagation(); chosen = ev.detail.value || ""; field.value = chosen; });
    box.replaceChildren(el("div", { class: "state" }, el("div", { class: "stack" }, t("insState"), field), el("label", { class: "stack" }, t("rounding"), places),
      el("button", { class: "go", type: "button", onclick: () => { if (!chosen) return; box.replaceChildren(); this._insert(`{${W.locale() === "pl" ? "encja" : "state"}:${chosen}${places.value && `:${places.value}`}}`); } }, t("insertEntity"))));
  }

  async _store() {
    const rule = this._rule, old = this._bot.rules;
    const at = rule.id ? old.findIndex((item) => item.id === rule.id) : -1;
    try {
      const saved = await this._client.call("bot_set", { settings: { rules: at < 0 ? [...old, rule] : old.map((item, index) => (index === at ? rule : item)) } });
      this._dirty = false;
      this._rule = JSON.parse(JSON.stringify(at < 0 ? saved.settings.rules.at(-1) : saved.settings.rules[at]));
      this._take(saved);
      this._drawRule();
      this._note.textContent = t("ruleSaved");
    } catch (err) { this._note.textContent = ""; this._note.append(el("span", { class: "error" }, W.problem(err))); }
  }

  async _drop() {
    if (!await this._save({ rules: this._bot.rules.filter((item) => item.id !== this._rule.id) })) return;
    this._rule = null;
    this._dirty = false;
    this._right.replaceChildren();
    this._drawMain();
  }
}
if (!customElements.get("mesh-radio-chat-bot")) customElements.define("mesh-radio-chat-bot", Bot);
