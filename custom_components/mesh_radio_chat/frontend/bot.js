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
const INSERTS = { sender: "nadawca", time: "godzina", channel: "kanal", hops: "hopy", snr: "snr", route: "trasa", relays: "przekazniki", result: "wynik" };
// To samo co ACTIONS w reguly.py
const ACTIONS = { light: ["turn_on", "turn_off"], switch: ["turn_on", "turn_off"], input_boolean: ["turn_on", "turn_off"], fan: ["turn_on", "turn_off"], scene: ["turn_on"], script: ["turn_on"], automation: ["trigger"], button: ["press"], cover: ["open_cover", "close_cover"] };
const CODE = "•";
const services = (entity) => ACTIONS[(entity || "").split(".")[0]] || [];
const serviceName = (entity, service) => t(/^(scene|script)\./.test(entity) ? "s_start" : `s_${service}`);
const isPublic = (id) => { const name = id.slice(5); return name.startsWith("#") || name.toLowerCase() === "public"; };
const token = (name) => `{${W.locale() === "pl" ? INSERTS[name] : name}}`;
const list = (text) => text.split(",").map((word) => word.trim()).filter(Boolean);
const blank = () => ({ id: "", name: "", on: true, chats: [], direct: false, people: [], node: "", action: null, code: "", match: "whole", words: [], answer: "", limits: Object.fromEntries(Object.entries(LIMITS).map(([key, [, , normal]]) => [key, normal])) });
const ready = () => ({ ...blank(), name: t("testRule"), words: ["test", "ping"], answer: `🤖 @[${token("sender")}] ACK ${token("time")}, ${token("hops")} ${token("route")}, ${token("snr")}` });

const light = () => ({ ...blank(), name: t("lightRule"), words: [t("lightWords")], action: { entity: "", service: "" }, answer: `🤖 @[${token("sender")}] ${t("lightAnswer")}: ${token("result")}`, limits: { ...blank().limits, hops: 20, delay: 5, gap: 0, person: 0 } });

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

  _named(entity) { return this._client.hass.states?.[entity]?.attributes?.friendly_name || entity; }

  _where(rule) {
    return [...rule.chats.map((id) => id.slice(5)), rule.direct && t("directRule")].filter(Boolean).join(", ");
  }

  _drawMain() {
    const bot = this._bot;
    this._error = el("p", { class: "error", role: "alert" });
    const rules = bot.rules.map((rule) => el("div", { class: "rule" },
      el("button", { type: "button", "aria-pressed": String(rule.id === this._rule?.id), onclick: () => this._open(rule) }, el("b", {}, rule.name || rule.words.join(", ")), el("span", { class: "muted" }, `${rule.words.join(", ")} → ${this._where(rule)}`), rule.action && el("span", { class: "muted" }, `${serviceName(rule.action.entity, rule.action.service)}: ${this._named(rule.action.entity)}`)),
      el("input", { class: "sw", type: "checkbox", checked: rule.on, "aria-label": rule.name || rule.words.join(", "), onchange: async (ev) => {
        const on = ev.target.checked;
        if (await this._save({ rules: this._bot.rules.map((item) => (item.id === rule.id ? { ...item, on } : item)) }) && this._rule?.id === rule.id) this._rule.on = on;
      } })));
    this._main.replaceChildren(el("h2", {}, t("bot")),
      el("label", { class: "row" }, el("span", {}, t("botOn")), el("input", { class: "sw", type: "checkbox", checked: bot.on, onchange: (ev) => this._save({ on: ev.target.checked }) })),
      el("p", { class: "muted" }, t("botHelp")),
      el("label", { class: "row" }, el("span", {}, t("control")), el("input", { class: "sw", type: "checkbox", checked: bot.control, disabled: !bot.on, onchange: (ev) => this._save({ control: ev.target.checked }) })), el("p", { class: "muted" }, t("controlHelp")), el("p", { class: "muted" }, t("botOther")), this._error,
      W.part(t("rules"), rules.length ? el("div", { class: "lines" }, rules) : el("p", { class: "muted" }, t("noRules")),
      el("div", { class: "pills" }, el("button", { class: rules.length ? "b" : "go", type: "button", onclick: () => this._open(ready()) }, t("addReady")), el("button", { class: "b", type: "button", onclick: () => this._open(light()) }, t("addLight")), el("button", { class: "b", type: "button", onclick: () => this._open(blank()) }, t("addRule")))),
      W.part(t("skipBots"), el("input", { class: "field", "aria-label": t("skipBots"), type: "text", value: bot.skip.join(", "), onchange: (ev) => this._save({ skip: list(ev.target.value) }) }), el("p", { class: "muted" }, t("skipHelp"))));
  }

  _drawLog(log) {
    this._logCard.hidden = false;
    const name = (id) => this._bot.rules.find((rule) => rule.id === id)?.name || "";
    const reason = (code) => (t(`x_${code}`) === `x_${code}` ? t("x_other") : t(`x_${code}`));
    const rows = log.slice(-30).reverse().map((row) => el("div", {}, el("b", {}, `${W.when(row.t)} ${row.s}`),
      el("span", { class: "muted" }, [this._client.conv(row.c)?.name || (row.c.startsWith("mc:c:") ? row.c.slice(5) : t("directRule")), Number.isInteger(row.h) && W.hopCount(row.h), name(row.r)].filter(Boolean).join(" · ")),
      row.a && el("span", { class: row.a === "failed" ? "no" : "" }, `${t("control")}: ${row.a === "failed" ? t("a_failed") : t("a_done")}`), el("span", { class: row.x ? "no" : "" }, row.x ? reason(row.x) : row.m || t("botWaiting"))));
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
    const mark = () => { everyone.hidden = !(rule.direct && !rule.people.length) && !rule.chats.some(isPublic); people.hidden = !rule.direct; };
    const channels = [...new Set([...state.convs.map((conv) => conv.id), ...rule.chats])].filter((id) => id.startsWith("mc:c:") && id.toLowerCase() !== "mc:c:public" && !(rule.action && isPublic(id)));
    const people = el("div", { class: "stack" });
    const chip = (name, on, change) => el("button", { class: "chip", type: "button", "aria-pressed": String(on), onclick: (ev) => { const now = ev.currentTarget.getAttribute("aria-pressed") !== "true"; ev.currentTarget.setAttribute("aria-pressed", String(now)); change(now); mark(); this._changed(); } }, name);
    mark();
    this._people(people, rule, chip);
    const kind = el("select", { class: "field", onchange: (ev) => {
      Object.assign(rule, ev.target.value ? { action: { entity: "", service: "" }, match: "whole", chats: rule.chats.filter((id) => !isPublic(id)) } : { action: null, code: "" });
      this._drawRule();
      this._changed();
    } }, [["", "onlyReply"], ["1", "doesControl"]].map(([value, name]) => el("option", { value, selected: !!value === !!rule.action }, t(name))));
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
        el("div", { class: "stack" }, t("whereHears"), el("div", { class: "pills" }, channels.map((id) => chip(id.slice(5), rule.chats.includes(id), (on) => { rule.chats = on ? [...rule.chats, id] : rule.chats.filter((item) => item !== id); })), chip(t("directRule"), rule.direct, (on) => { rule.direct = on; }))), people, everyone,
        state.nodes.length > 1 && el("label", { class: "stack" }, t("fromNode"), el("select", { class: "field", onchange: (ev) => set("node", ev.target.value) }, [["", t("nodeHeard")], ...state.nodes.map((node) => [node.tag, node.name])].map(([value, name]) => el("option", { value, selected: value === rule.node }, name)))),
        !rule.action && el("label", { class: "stack" }, t("whenReacts"), el("select", { class: "field", onchange: (ev) => set("match", ev.target.value) }, [["whole", "mWhole"], ["start", "mStart"], ["contains", "mContains"]].map(([value, name]) => el("option", { value, selected: value === rule.match }, t(name))))),
        el("label", { class: "stack" }, t("wordsComma"), el("input", { class: "field", type: "text", value: rule.words.join(", "), oninput: (ev) => set("words", list(ev.target.value)) }))),
      el("section", { class: "card" }, el("h2", {}, t("whatDoes")), kind, rule.action && this._control(rule)),
      el("section", { class: "card" }, el("h2", {}, t("answerText")), this._answer,
        el("div", { class: "pills" }, Object.keys(INSERTS).filter((name) => name !== "result" || rule.action).map((name) => el("button", { class: "chip", type: "button", onclick: () => this._insert(token(name)) }, `+ ${t(`ins_${name}`)}`)), el("button", { class: "chip", type: "button", onclick: () => this._entity(picker) }, `+ ${t("insState")}`)), picker,
        W.part(null, el("div", { class: "row" }, el("span", {}, t("preview")), this._size), this._out, this._why, el("p", { class: "muted" }, t("tooLongCut")))),
      el("section", { class: "card" }, el("h2", {}, t("ruleLimits")), el("div", { class: "split" }, limits)),
      el("section", { class: "card foot" }, this._note, el("div", { class: "pills" }, el("button", { class: "go", type: "button", onclick: () => this._store() }, t("saveRule")), rule.id && el("button", { class: "b", type: "button", onclick: () => this._open({ ...rule, id: "", code: "", name: `${rule.name} (${t("copyOf")})`.slice(0, 40) }) }, t("copyRule")), rule.id && this._ask(t("deleteRule"), () => this._drop(), t("deleteRuleSure")))));
    this._preview();
  }

  // Kto może pisać prywatnie. Lista to kontakty dodane w węźle
  async _people(box, rule, chip) {
    let known = [];
    try { known = (await this._client.call("people")).filter((person) => person.added); } catch (err) { /* zostają już wybrane */ }
    const all = [...known, ...rule.people.filter((key) => !known.some((person) => person.key === key)).map((key) => ({ key, name: key }))];
    box.replaceChildren(t("whoMay"), el("div", { class: "pills" }, all.map(({ key, name }) => chip(name, rule.people.includes(key), (on) => { rule.people = on ? [...rule.people, key] : rule.people.filter((item) => item !== key); }))), el("span", { class: "muted" }, t("whoHelp")));
  }

  _control(rule) {
    const box = el("div", { class: "stack" }), service = el("div", { class: "stack" }), outcome = el("p", { role: "status" });
    const choose = () => {
      const names = services(rule.action.entity);
      if (!names.includes(rule.action.service)) rule.action.service = names[0] || "";
      service.replaceChildren(...(names.length ? [el("label", { class: "stack" }, t("serviceDo"), el("select", { class: "field", onchange: (ev) => { rule.action.service = ev.target.value; this._changed(); } }, names.map((name) => el("option", { value: name, selected: name === rule.action.service }, serviceName(rule.action.entity, name)))))] : []));
    };
    const pick = (entity) => { rule.action.entity = entity; choose(); this._changed(); };
    choose();
    W.mapPicker().then((ready) => {
      const field = ready
        ? Object.assign(document.createElement("ha-selector"), { hass: this._client.hass, selector: { entity: { filter: [{ domain: Object.keys(ACTIONS) }] } }, value: rule.action.entity })
        : el("input", { class: "field", type: "text", value: rule.action.entity, placeholder: "light.salon", "aria-label": t("entity"), oninput: (ev) => pick(ev.target.value.trim()) });
      field.addEventListener("value-changed", (ev) => { ev.stopPropagation(); field.value = ev.detail.value || ""; pick(field.value); });
      box.replaceChildren(t("entity"), field);
    });
    const code = el("input", { class: "field", type: "text", inputMode: "numeric", maxLength: 8, autocomplete: "off", value: rule.code === CODE ? "" : rule.code, placeholder: rule.code === CODE ? t("codeKept") : "", oninput: (ev) => { rule.code = ev.target.value.trim(); this._changed(); } });
    const run = async () => {
      outcome.className = "";
      outcome.textContent = t("trying");
      try { outcome.textContent = `${t("tryResult")}: ${await this._client.call("bot_try", { rule })}`; } catch (err) { outcome.className = "error"; outcome.textContent = W.problem(err); }
    };
    return el("div", { class: "stack", style: "gap:12px" }, el("p", { class: "muted" }, t("controlWhere")), box, service,
      el("label", { class: "stack" }, t("codeLabel"), code, el("span", { class: "muted" }, t("codeHelp"))),
      rule.code === CODE && el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => { rule.code = ""; this._drawRule(); this._changed(); } }, t("codeRemove")),
      W.part(null, el("div", { class: "row" }, el("span", {}, el("span", { class: "muted" }, t("tryHelp"))), el("button", { class: "b", type: "button", onclick: run }, t("tryNow"))), outcome));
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
