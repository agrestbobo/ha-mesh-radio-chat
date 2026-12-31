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
:host{container-type:inline-size}.views{max-width:1240px;margin:0 auto;padding:16px 16px 0;display:flex;flex-direction:column;gap:12px}.power{display:flex;align-items:center;gap:12px;width:400px;max-width:100%;padding:12px 16px;border:2px solid var(--divider-color);border-radius:12px;background:var(--ha-card-background,var(--card-background-color));cursor:pointer}.power>span{flex:1;min-width:0}.power b{font-weight:500}.power .muted{display:block;font-size:.9em}.power i{flex:none;width:12px;height:12px;border-radius:50%;background:var(--disabled-color,#8a8f98)}.power.on{border-color:var(--success-color,#43a047)}.power.on i{background:var(--success-color,#43a047)}.power.idle{border-color:var(--warning-color,#fb8c00)}.power.idle i{background:var(--warning-color,#fb8c00)}@media(max-width:480px){.power{width:100%}}.wide{grid-template-columns:minmax(0,820px)}
.log>*{padding:0;overflow-wrap:anywhere}.log details span{display:block}.log summary{padding:10px 0;color:inherit}.log summary span{display:inline}.log summary b{font-weight:500}.log details[open]{padding-bottom:12px}.late{color:var(--st-warn)}
.fold{gap:0;padding:0 16px}.fold>summary{padding:14px 0;color:inherit}.fold h2{display:inline}.fold>summary .muted{display:block;margin-top:2px}.fold[open]>summary .muted{display:none}.fold>.inner{display:flex;flex-direction:column;gap:12px;padding:0 0 16px}
.back{display:none;align-self:flex-start}@container (max-width:807px){main.one>.col:first-child{display:none}main.one .back{display:block}main:not(.one)>.col:last-child{display:none}}
.filters{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}.log h3{border:0;margin:0;padding:12px 0 4px;font-size:14px;font-weight:500;color:var(--secondary-text-color)}.no{color:var(--st-bad)}
.foot{position:sticky;bottom:0;box-shadow:0 -4px 16px rgba(0,0,0,.25);padding:12px 16px;gap:8px}.foot p:empty{display:none}
.modes{display:grid;gap:8px}.mode{text-align:left;display:flex;flex-direction:column;gap:4px;padding:12px 14px;border-radius:12px;border:2px solid var(--divider-color);background:none}.mode[aria-pressed=true]{border-color:var(--primary-color)}.mode b{font-weight:500}
.warn{border-left:4px solid var(--warning-color,#f9a825);background:var(--secondary-background-color);border-radius:8px;padding:10px 14px;display:flex;flex-direction:column;gap:6px}.warn.red{border-color:var(--error-color,#c62828)}.warn.red b,.risky{color:var(--st-bad)}.warn label{display:flex;gap:10px;align-items:center;min-height:44px;font-weight:500}.warn input{width:20px;height:20px;accent-color:var(--error-color,#c62828)}
summary{cursor:pointer;padding:10px 0;color:var(--primary-color)}details p{margin:0 0 10px}details b{font-weight:500}a{color:var(--primary-color)}
.state{display:grid;grid-template-columns:minmax(0,1fr) 130px;gap:8px;align-items:end}.state .go{grid-column:1/-1;justify-self:start}@media(max-width:480px){.state{grid-template-columns:1fr}}`;

const LIMITS = { hops: [0, 21, 10, "hop"], delay: [5, 60, 15, "s"], gap: [0, 600, 60, "s"], person: [0, 120, 2, "min"], day: [1, 300, 60, ""], length: [60, 160, 130, "B"] };
// Nazwy wstawek w języku użytkownika, serwer rozumie oba
const INSERTS = { sender: "nadawca", time: "godzina", channel: "kanal", hops: "hopy", snr: "snr", route: "trasa", relays: "przekazniki", distance: "odleglosc", result: "wynik" };
// To samo co ACTIONS w reguly.py
const SWITCH = ["turn_on", "turn_off"], PRESS = ["press"];
const ACTIONS = { light: SWITCH, switch: SWITCH, input_boolean: SWITCH, fan: SWITCH, humidifier: SWITCH, siren: SWITCH, climate: SWITCH, water_heater: SWITCH, media_player: [...SWITCH, "media_play", "media_pause", "media_stop"], vacuum: ["start", "stop", "return_to_base"], lawn_mower: ["start_mowing", "pause", "dock"], scene: ["turn_on"], script: ["turn_on"], automation: ["trigger"], button: PRESS, input_button: PRESS, valve: ["open_valve", "close_valve"], cover: ["open_cover", "close_cover", "stop_cover"], lock: ["lock", "unlock", "open"], alarm_control_panel: ["alarm_arm_home", "alarm_arm_away", "alarm_arm_night", "alarm_disarm"] };
const LOCKED = ["lock", "alarm_control_panel"], MODES = ["reply", "careful", "full"];
// Rodzaje do zawężenia listy. Każdy typ z ACTIONS jest w dokładnie jednym
const KINDS = { light: ["light"], switch: ["switch", "input_boolean"], scene: ["scene", "script"], automation: ["automation"], button: ["button", "input_button"], climate: ["climate", "water_heater", "fan", "humidifier"], media: ["media_player"], vacuum: ["vacuum", "lawn_mower"], cover: ["cover", "valve"], lock: ["lock", "alarm_control_panel", "siren"] };
const domainOf = (entity) => (entity || "").split(".")[0];
// Stany do wyboru przy „Sprawdź skutek”. Dla pozostałych typów zostaje pole do wpisania
const STATES = { cover: ["open", "closed"], valve: ["open", "closed"], lock: ["locked", "unlocked"], alarm_control_panel: ["disarmed", "armed_home", "armed_away", "armed_night"] };
for (const name of ["binary_sensor", "light", "switch", "input_boolean", "fan", "siren", "humidifier"]) STATES[name] = ["on", "off"];
const HELP = "https://github.com/agrestbobo/ha-mesh-radio-chat/blob/main/docs/";
const CODE = "•", KEEP = [50, 100, 200, 500, 1000], PAGE_ROWS = 20;
const services = (entity) => ACTIONS[domainOf(entity)] || [];
const serviceName = (entity, service) => t(/^(scene|script)\./.test(entity) ? "s_start" : `s_${service}`);
const isOpen = (id) => id.toLowerCase() === "mc:c:public";
const isPublic = (id) => { const name = id.slice(5); return name.startsWith("#") || name.toLowerCase() === "public"; };
const token = (name) => `{${W.locale() === "pl" ? INSERTS[name] : name}}`;
const list = (text) => text.split(",").map((word) => word.trim()).filter(Boolean);
const blank = () => ({ id: "", name: "", on: true, chats: [], direct: false, people: [], node: "", action: null, check: null, code: "", ack: "", match: "whole", words: [], answer: "", dist: "auto", limits: Object.fromEntries(Object.entries(LIMITS).map(([key, [, , normal]]) => [key, normal])) });
const ready = () => ({ ...blank(), name: t("testRule"), words: ["test", "ping"], answer: `🤖 @[${token("sender")}] ACK ${token("time")}, ${token("hops")} ${token("route")}, ${token("snr")}` });

const light = () => ({ ...blank(), name: t("lightRule"), words: [t("lightWords")], action: { entity: "", service: "" }, answer: `🤖 @[${token("sender")}] ${t("lightAnswer")}: ${token("result")}`, limits: { ...blank().limits, hops: 21, delay: 5, gap: 0, person: 0 } });

class Bot extends Page {
  _start() {
    if (this._stop) return;
    const stop = this._client.listen((event) => { if (event.type === "bot") this._load().catch(() => {}); });
    this._stop = () => { stop(); clearTimeout(this._timer); };
    this._head = el("div");
    this._error = el("p", { class: "error", role: "alert" });
    this._main = el("section", { class: "card" }, el("p", { class: "muted" }, t("loading")));
    this._right = el("div", { class: "col" });
    this._rulesView = el("main", {}, el("div", { class: "col" }, this._main), this._right);
    this._setup = el("div", { class: "col" });
    this._setupView = el("main", { class: "wide" }, this._setup);
    this._logCard = el("section", { class: "card" });
    this._logView = el("main", { class: "wide" }, this._logCard);
    this._body = el("div", {}, this._rulesView);
    this._filter = { rule: "", result: "" };
    this._count = PAGE_ROWS;
    this._opened = new Set();
    this._drawLogCard();
    const tabs = [["rules", this._rulesView], ["botLog", this._logView], ["botSetup", this._setupView]].map(([name, view]) => el("button", { class: "chip", type: "button", "aria-pressed": String(view === this._rulesView), onclick: () => this._show(view) }, t(name)));
    this._show = (view) => {
      [this._rulesView, this._logView, this._setupView].forEach((item, index) => tabs[index].setAttribute("aria-pressed", String(item === view)));
      this._body.replaceChildren(view);
      if (view === this._logView) this._loadLog();
    };
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("div", { class: "views" }, this._head, el("div", { class: "pills" }, tabs), this._error), this._body);
    this._idle();
    this._part(this._main, t("bot"), () => this._load());
  }

  async _load() { this._take(await this._client.call("bot")); }

  // Wpisy przychodzą same. Otwarta reguła zostaje, żeby nie zginęło wpisywane
  _take({ settings }) {
    this._bot = settings;
    const typing = this.shadowRoot.activeElement;
    if (!typing?.matches("input[type=text]") || this._right.contains(typing)) this._drawMain();
    if (this._logView.isConnected) this._loadLog();
    this._loadRecent();
  }

  async _save(change) {
    this._error.textContent = "";
    try { this._take(await this._client.call("bot_set", { settings: change })); return true; } catch (err) { this._drawMain(); this._error.textContent = W.problem(err); return false; }
  }

  get _steers() { return ["careful", "full"].includes(this._bot.mode); }

  // Pierwsze pytanie, a potem jedna linijka z przyciskiem „Zmień”
  _mode() {
    const { mode } = this._bot, open = !mode || this._choosing;
    const pick = async (id) => { this._choosing = false; if (id !== mode && await this._save({ mode: id })) { if (this._rule && !this._dirty) this._drawRule(); } else this._drawMain(); };
    if (!open) return [el("div", { class: "row" }, el("span", {}, `${t("modeNow")}: `, el("b", {}, t(`mode_${mode}`))), el("button", { class: "link", type: "button", onclick: () => { this._choosing = true; this._drawMain(); } }, t("modeChange")))];
    return [W.part(t("modeAsk"), el("p", { class: "muted" }, t(mode ? "modeOff" : "modeAskHelp")), el("div", { class: "modes" }, MODES.map((id) => el("button", { class: "mode", type: "button", "aria-pressed": String(id === mode), onclick: () => pick(id) }, el("b", {}, t(`mode_${id}`), id === "careful" && ` (${t("modeTip")})`), el("span", { class: "muted" }, t(`mode_${id}_h`))))),
      mode && el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => { this._choosing = false; this._drawMain(); } }, t("modeClose")))];
  }

  _safety() {
    const box = el("details", { open: !!this._reading, ontoggle: (ev) => { this._reading = ev.target.open; } }, el("summary", {}, t("safety")), [1, 2, 3, 4, 5].map((n) => el("p", { class: "muted" }, el("b", {}, `${t(`sr${n}h`)}. `), t(`sr${n}`))),
      el("p", {}, el("a", { href: `${HELP}${W.locale() === "pl" ? "bot.md" : "bot.en.md"}`, target: "_blank", rel: "noreferrer" }, t("safetyMore"))));
    return box;
  }

  _named(entity) { return this._client.hass.states?.[entity]?.attributes?.friendly_name || entity; }

  _where(rule) {
    return [...rule.chats.map((id) => id.slice(5)), rule.direct && t("directRule")].filter(Boolean).join(", ");
  }

  _drawMain() {
    const bot = this._bot, add = (name, rule) => el("button", { class: "b", type: "button", onclick: () => { this._adding = false; this._open(rule()); } }, t(name));
    const works = bot.rules.filter((rule) => rule.on).length, many = (n) => (n === 1 ? "botRule" : W.locale() === "pl" && (n % 10 < 2 || n % 10 > 4 || (n % 100 > 11 && n % 100 < 15)) ? "botRulesMany" : "botRules");
    this._head.replaceChildren(el("label", { class: `power${bot.on ? (works ? " on" : " idle") : ""}` }, el("i"), el("span", {}, el("b", {}, t("botOn")), el("span", { class: "muted" }, bot.on ? (works ? `${t("botIsOn")}: ${works} ${t(many(works))}` : t("botIdle")) : t("botIsOff"))), el("input", { class: "sw", type: "checkbox", "aria-label": t("botOn"), checked: bot.on, onchange: (ev) => this._save({ on: ev.target.checked }) })));
    const rules = bot.rules.map((rule) => el("div", { class: "rule" },
      el("button", { type: "button", "aria-pressed": String(rule.id === this._rule?.id), onclick: () => this._open(rule) }, el("b", {}, rule.name || rule.words.join(", ")), el("span", { class: "muted" }, `${rule.words.join(", ")} → ${this._where(rule)}`), rule.action && el("span", { class: "muted" }, `${serviceName(rule.action.entity, rule.action.service)}: ${this._named(rule.action.entity)}`), rule.risk && el("span", { class: "risky" }, t("riskMark")), rule.why && el("span", { class: "risky" }, `${t("ruleOff")}: ${t(`e_bot_${rule.why}`)}`)),
      el("input", { class: "sw", type: "checkbox", checked: rule.on, "aria-label": rule.name || rule.words.join(", "), onchange: async (ev) => {
        const on = ev.target.checked;
        if (await this._save({ rules: this._bot.rules.map((item) => (item.id === rule.id ? { ...item, on } : item)) }) && this._rule?.id === rule.id) this._rule.on = on;
      } })));
    const choosing = this._adding || !rules.length;
    this._main.replaceChildren(...(bot.mode ? [] : this._mode()), el("h2", {}, t("ruleList")),
      rules.length ? el("div", { class: "lines" }, rules) : el("p", { class: "muted" }, t("noRules")),
      choosing ? el("div", { class: "pills" }, add("addReady", ready), this._steers && add("addLight", light), add("addRule", blank))
        : el("div", {}, el("button", { class: "b", type: "button", onclick: () => { this._adding = true; this._drawMain(); } }, `+ ${t("addNew")}`)),
      ...(rules.length ? [] : [el("p", { class: "muted" }, t("botOther"))]));
    this._setup.replaceChildren(
      el("section", { class: "card" }, el("h2", {}, t("mayDo")), el("p", { class: "muted" }, t("botHelp")), ...this._mode(), this._safety()),
      el("section", { class: "card" }, el("label", { class: "row" }, el("span", {}, el("b", { class: "nm" }, t("btNotify")), el("span", { class: "muted" }, el("br"), t("btNotifyHelp"))), el("input", { type: "checkbox", class: "sw", checked: bot.notify !== false, onchange: (ev) => this._save({ notify: ev.target.checked }) }))),
      el("section", { class: "card" }, el("h2", {}, t("skipBots")), el("input", { class: "field", "aria-label": t("skipBots"), type: "text", value: bot.skip.join(", "), onchange: (ev) => this._save({ skip: list(ev.target.value) }) }), el("p", { class: "muted" }, t("skipHelp"))),
      el("section", { class: "card" }, el("h2", {}, t("botLog")), el("label", { class: "stack" }, t("keepLog"), el("select", { class: "field", onchange: (ev) => this._save({ keep: Number(ev.target.value) }) }, KEEP.map((value) => el("option", { value: String(value), selected: value === bot.keep }, `${value}${value === 200 ? ` (${t("recommended").toLowerCase()})` : ""}`)))), el("p", { class: "muted" }, t("keepHelp")),
        el("div", {}, this._ask(t("clearLog"), async () => { this._error.textContent = ""; try { this._take(await this._client.call("bot_clear")); } catch (err) { this._error.textContent = W.problem(err); } }, t("clearSure"))), el("p", { class: "muted" }, t("clearHelp"))));
    this._ruleFilter?.();
  }

  // ---- dziennik ----

  _drawLogCard() {
    const pick = (key, label, options) => el("label", { class: "stack" }, label, el("select", { class: "field", onchange: (ev) => { this._filter[key] = ev.target.value; this._count = PAGE_ROWS; this._loadLog(); } }, options));
    const option = ([value, name]) => el("option", { value, selected: value === this._filter.rule }, name);
    const rules = pick("rule", t("logRule"), []), select = rules.querySelector("select");
    this._ruleFilter = () => {
      if (this._filter.rule && !this._bot.rules.some((rule) => rule.id === this._filter.rule)) this._filter.rule = "";
      select.replaceChildren(...[["", t("logAll")], ...this._bot.rules.map((rule) => [rule.id, rule.name || rule.words.join(", ")])].map(option));
    };
    this._rows = el("div", { class: "lines log" });
    this._more = el("button", { class: "b", type: "button", hidden: true, onclick: () => { this._count += PAGE_ROWS; this._loadLog(); } }, t("logOlder"));
    this._logCard.replaceChildren(el("div", { class: "filters" }, rules, pick("result", t("logResult"), ["", "done", "skipped", "error"].map((id) => el("option", { value: id }, t(`lr_${id}`))))), this._rows, el("div", {}, this._more));
  }

  async _loadLog() {
    const turn = (this._logTurn = (this._logTurn || 0) + 1);
    let found;
    try { found = await this._client.call("bot_log", { ...this._filter, count: this._count }); } catch (err) { this._error.textContent = W.problem(err); return; }
    if (turn !== this._logTurn) return;
    let day = "";
    const rows = found.rows.flatMap((row) => {
      const key = `${row.t} ${row.s}`, now = W.day(row.t), head = now !== day && el("h3", {}, now);
      day = now;
      const detail = el("details", { open: this._opened.has(key), ontoggle: (ev) => { this._opened[ev.target.open ? "add" : "delete"](key); } }, el("summary", {}, el("b", {}, `${W.clock(row.t)} ${row.s}`), this._line(row)),
        el("span", { class: "muted" }, `${t("ruleOf")}: ${this._bot.rules.find((rule) => rule.id === row.r)?.name || t("ruleGone")}`),
        row.a && el("span", {}, `${t("control")}: ${t(`a_${row.a}`)}`), row.m && el("div", { class: "out" }, row.m));
      return head ? [head, detail] : [detail];
    });
    this._rows.replaceChildren(...(rows.length ? rows : [el("p", { class: "muted" }, t(this._filter.rule || this._filter.result ? "logNone" : "noBotLog"))]));
    this._more.hidden = found.rows.length >= found.count;
  }

  // Miejsce, hopy i wynik jednego wpisu
  _line(row) {
    const reason = t(`x_${row.x}`) === `x_${row.x}` ? t("x_other") : t(`x_${row.x}`);
    const result = row.x ? reason : ["failed", "unconfirmed"].includes(row.a) ? t(`a_${row.a}`) : t(row.m ? "logReplied" : "botWaiting");
    const where = [this._client.conv(row.c)?.name || (row.c.startsWith("mc:c:") ? row.c.slice(5) : t("directRule")), Number.isInteger(row.h) && W.hopCount(row.h)].filter(Boolean);
    return el("span", { class: "muted" }, ` · ${where.join(" · ")} · `, el("span", { class: { skipped: "late", error: "no" }[row.o] || "" }, result));
  }

  async _loadRecent() {
    const rule = this._rule, box = this._recent;
    if (!rule?.id || !box) return;
    const found = await this._client.call("bot_log", { rule: rule.id, count: 3 }).catch(() => null);
    if (!found || box !== this._recent) return;
    box.replaceChildren(el("h2", {}, t("logRecent")), ...(found.rows.length ? found.rows.map((row) => el("div", {}, `${W.when(row.t)} ${row.s}`, this._line(row))) : [el("p", { class: "muted" }, t("logNoneRule"))]),
      ...(found.count ? [el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => { this._filter = { rule: rule.id, result: "" }; this._count = PAGE_ROWS; this._drawLogCard(); this._ruleFilter(); this._show(this._logView); } }, t("logWhole"))] : []));
  }

  // ---- jedna reguła ----

  // Czy można wyjść z zakładki. Niezapisana reguła najpierw pyta
  ready() { return !this._rule || this._leave(); }

  // Pierwsze kliknięcie tylko pyta, gdy są niezapisane zmiany
  _leave() {
    if (this._dirty && !this._sure) {
      this._sure = true;
      this._note.textContent = t("discard");
      this._note.scrollIntoView({ block: "center" });
      return false;
    }
    this._sure = this._dirty = false;
    return true;
  }

  _idle() {
    this._rule = this._recent = null;
    this._rulesView.classList.remove("one");
    this._right.replaceChildren(el("section", { class: "card" }, el("p", { class: "muted" }, t("pickRule"))));
  }

  _open(rule) {
    if (!this._leave()) return;
    this._rule = JSON.parse(JSON.stringify(rule));
    // Nowa reguła od razu rozwinięta, w zapisanej widać skrót
    this._folds = new Set(rule.id ? [] : ["where", "does", "limits"]);
    this._rulesView.classList.add("one");
    this._drawMain();
    this._drawRule();
    this._right.scrollIntoView();
  }

  _fold(name, title, brief, ...children) {
    const short = el("span", { class: "muted" }, brief());
    this._briefs.push(() => { short.textContent = brief(); });
    return el("details", { class: "card fold", open: this._folds.has(name), ontoggle: (ev) => { if (ev.target === ev.currentTarget) this._folds[ev.target.open ? "add" : "delete"](name); } }, el("summary", {}, el("h2", {}, title), short), el("div", { class: "inner" }, ...children));
  }

  _changed() {
    this._dirty = true;
    this._sure = false;
    this._note.textContent = t("unsaved");
    for (const refresh of this._briefs) refresh();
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
    this._warn(rule, found.touches || {});
    this._why.textContent = found.error || (found.problem ? t(`e_${found.problem === "too_long" ? "" : "bot_"}${found.problem}`) : "");
  }

  // Ostrzeżenie zależy od tego, co serwer znalazł w środku skryptu, sceny albo grupy
  _warn(rule, { level, found = [], clear }) {
    if (!this._risk) return;
    const mark = rule.action && `${rule.action.service} ${rule.action.entity}`, uses = found.length > 0 && el("span", {}, `${t("riskUses")}: ${found.join(", ")}`);
    const alarm = rule.action?.entity.startsWith("alarm_control_panel.") && el("span", { class: "muted" }, t("alarmPin"));
    this._risk.replaceChildren(...(level === "risk" ? [el("div", { class: "warn red" }, el("b", {}, t("riskHead")), uses, el("span", {}, t("riskText")), rule.direct && el("span", {}, t("riskDirect")), alarm,
      this._bot.mode === "full" && el("label", {}, el("input", { type: "checkbox", checked: rule.ack === mark, onchange: (ev) => { rule.ack = ev.target.checked ? mark : ""; this._changed(); } }), t("riskAck")))]
      : level === "notice" ? [el("div", { class: "warn" }, uses, el("span", {}, t(clear ? "noticeText" : "noticeHidden")))] : []));
  }

  // Pytanie o odległość tylko wtedy, gdy jest w odpowiedzi
  _distance() { this._dist.hidden = !/\{(odleglosc|distance)\}/.test(this._rule.answer); }

  _insert(text) {
    const box = this._answer, at = box.selectionStart ?? box.value.length;
    box.setRangeText(text, at, box.selectionEnd ?? at, "end");
    this._rule.answer = box.value;
    box.focus();
    this._distance();
    this._changed();
  }

  _drawRule() {
    const rule = this._rule, { state } = this._client;
    const set = (key, value) => { rule[key] = value; this._changed(); };
    const everyone = el("p", { class: "muted" }, t("publicNote"));
    const consent = el("input", { type: "checkbox", checked: !!rule.open, onchange: (ev) => set("open", ev.target.checked) });
    const loud = el("div", { class: "warn red" }, el("b", {}, t("bpHead")), el("span", {}, t("bpText")), el("label", {}, consent, t("bpAgree")));
    const mark = () => { loud.hidden = !rule.chats.some(isOpen); loud.className = loud.hidden ? "" : "warn red"; if (loud.hidden) consent.checked = rule.open = false; everyone.hidden = !(rule.direct && !rule.people.length) && !rule.chats.some(isPublic); people.hidden = !rule.direct; };
    const channels = [...new Set([...state.convs.map((conv) => conv.id), ...rule.chats])].filter((id) => id.startsWith("mc:c:") && !(rule.action && isPublic(id)));
    const people = el("div", { class: "stack" });
    const chip = (name, on, change) => el("button", { class: "chip", type: "button", "aria-pressed": String(on), onclick: (ev) => { const now = ev.currentTarget.getAttribute("aria-pressed") !== "true"; ev.currentTarget.setAttribute("aria-pressed", String(now)); change(now); mark(); this._changed(); } }, name);
    mark();
    this._people(people, rule, chip);
    this._risk = null;
    const kind = !this._steers && !rule.action ? el("p", { class: "muted" }, t("controlHidden")) : el("select", { class: "field", onchange: (ev) => {
      Object.assign(rule, ev.target.value ? { action: { entity: "", service: "" }, match: "whole", chats: rule.chats.filter((id) => !isPublic(id)) } : { action: null, check: null, code: "", ack: "" });
      this._drawRule();
      this._changed();
    } }, [["", "onlyReply"], ["1", "doesControl"]].map(([value, name]) => el("option", { value, selected: !!value === !!rule.action }, t(name))));
    this._answer = el("textarea", { class: "field", value: rule.answer, maxLength: 400, "aria-label": t("answerText"), oninput: (ev) => { set("answer", ev.target.value); this._distance(); } });
    this._dist = el("div", { class: "stack" }, el("label", { class: "stack" }, t("distHow"), el("select", { class: "field", onchange: (ev) => set("dist", ev.target.value) }, ["auto", "route", "line"].map((id) => el("option", { value: id, selected: id === (rule.dist || "auto") }, t(`d_${id}`))))), el("span", { class: "muted" }, t("distHelp")));
    this._distance();
    this._out = el("div", { class: "out" });
    this._size = el("span", { class: "muted" });
    this._why = el("p", { class: "error", role: "alert" });
    this._note = el("p", { class: "muted", role: "status" });
    const picker = el("div", { class: "stack" });
    const limits = Object.entries(LIMITS).map(([key, [min, max, , unit]]) => this._limit(key, min, max, unit, rule));
    this._briefs = [];
    this._recent = rule.id ? el("section", { class: "card recent" }) : null;
    this._right.replaceChildren(...[
      el("section", { class: "card" }, el("button", { class: "link back", type: "button", onclick: () => { if (this._leave()) { this._idle(); this._drawMain(); } } }, `← ${t("rules")}`), el("div", {}, el("span", { class: "muted" }, t("ruleOf")), el("h2", {}, rule.name || t("newRule")))),
      this._fold("where", t("foldWhere"), () => `${rule.words.join(", ") || "–"} → ${this._where(rule) || "–"}`,
        el("label", { class: "stack" }, t("ruleName"), el("input", { class: "field", type: "text", value: rule.name, maxLength: 40, oninput: (ev) => set("name", ev.target.value) })),
        el("div", { class: "stack" }, t("whereHears"), el("div", { class: "pills" }, channels.map((id) => chip(id.slice(5), rule.chats.includes(id), (on) => { rule.chats = on ? [...rule.chats, id] : rule.chats.filter((item) => item !== id); })), chip(t("directRule"), rule.direct, (on) => { rule.direct = on; }))), people, loud, everyone,
        state.nodes.length > 1 && el("label", { class: "stack" }, t("fromNode"), el("select", { class: "field", onchange: (ev) => set("node", ev.target.value) }, [["", t("nodeHeard")], ...state.nodes.map((node) => [node.tag, node.name])].map(([value, name]) => el("option", { value, selected: value === rule.node }, name)))),
        !rule.action && el("label", { class: "stack" }, t("whenReacts"), el("select", { class: "field", onchange: (ev) => set("match", ev.target.value) }, [["whole", "mWhole"], ["start", "mStart"], ["contains", "mContains"]].map(([value, name]) => el("option", { value, selected: value === rule.match }, t(name))))),
        el("label", { class: "stack" }, t("wordsComma"), el("input", { class: "field", type: "text", value: rule.words.join(", "), oninput: (ev) => set("words", list(ev.target.value)) }), el("span", { class: "muted" }, t("wordsHelp")))),
      this._fold("does", t("foldDoes"), () => (rule.action ? `${serviceName(rule.action.entity, rule.action.service)}: ${this._named(rule.action.entity) || "–"}` : t("onlyReply")), kind, rule.action && this._control(rule),
        W.part(t("answerText"), this._answer,
        el("div", { class: "pills" }, Object.keys(INSERTS).filter((name) => name !== "result" || rule.action).map((name) => el("button", { class: "chip", type: "button", onclick: () => this._insert(token(name)) }, `+ ${t(`ins_${name}`)}`)), el("button", { class: "chip", type: "button", onclick: () => this._entity(picker) }, `+ ${t("insState")}`)), picker, this._dist,
        W.part(null, el("div", { class: "row" }, el("span", {}, t("preview")), this._size), this._out, this._why, rule.action && el("p", { class: "muted" }, t("resultHelp")), el("p", { class: "muted" }, t("tooLongCut"))))),
      this._fold("limits", t("ruleLimits"), () => [this._limitText("hops", rule.limits.hops), this._limitText("delay", rule.limits.delay), this._limitText("day", rule.limits.day)].join(" · "), el("div", { class: "split" }, limits)),
      this._recent,
      el("section", { class: "card foot" }, this._note, el("div", { class: "pills" }, el("button", { class: "go", type: "button", onclick: () => this._store() }, t("saveRule")), rule.id && el("button", { class: "b", type: "button", onclick: () => this._open({ ...rule, id: "", code: "", ack: "", open: false, name: `${rule.name} (${t("copyOf")})`.slice(0, 40) }) }, t("copyRule")), rule.id && this._ask(t("deleteRule"), () => this._drop(), t("deleteRuleSure")))),
    ].filter(Boolean));
    this._loadRecent();
    this._preview();
  }

  // Kto może pisać prywatnie. Lista to kontakty dodane w węźle
  async _people(box, rule, chip) {
    let known = [];
    try { known = (await this._client.call("people")).filter((person) => person.added); } catch (err) { /* zostają już wybrane */ }
    const all = [...known, ...rule.people.filter((key) => !known.some((person) => person.key === key)).map((key) => ({ key, name: key }))];
    box.replaceChildren(t("whoMay"), el("div", { class: "pills" }, all.map(({ key, name }) => chip(name, rule.people.includes(key), (on) => { rule.people = on ? [...rule.people, key] : rule.people.filter((item) => item !== key); }))), el("span", { class: "muted" }, t("whoHelp")));
  }

  // Skutek może potwierdzić inna encja, np. czujnik otwarcia bramy
  _check(rule) {
    const box = el("div", { class: "stack", style: "gap:12px" }), { hass } = this._client;
    const label = (state) => { const found = hass.states?.[rule.check.entity]; return found && hass.formatEntityState ? hass.formatEntityState(found, state) : state; };
    const draw = () => {
      if (!rule.check) { box.replaceChildren(); return; }
      const expected = el("div", { class: "stack" });
      const states = () => {
        const { check } = rule, options = STATES[domainOf(check.entity)], now = hass.states?.[check.entity]?.state;
        if (options && !options.includes(check.state)) check.state = options[0];
        const props = { class: "field", onchange: (ev) => { check.state = ev.target.value.trim(); this._changed(); } };
        expected.replaceChildren(...(check.entity ? [el("label", { class: "stack" }, t("checkState"), options ? el("select", props, options.map((state) => el("option", { value: state, selected: state === check.state }, label(state)))) : el("input", { ...props, type: "text", value: check.state })), now !== undefined && el("span", { class: "muted" }, `${t("checkNow")}: ${label(now)}`)].filter(Boolean) : []));
      };
      const pick = (entity) => { if (entity !== rule.check.entity) { rule.check.entity = entity; rule.check.state = ""; } states(); this._changed(); };
      const what = el("div", { class: "stack" });
      W.mapPicker().then((ready) => {
        const field = ready ? Object.assign(document.createElement("ha-selector"), { hass, selector: { entity: {} }, value: rule.check?.entity || "" })
          : el("input", { class: "field", type: "text", value: rule.check?.entity || "", placeholder: "binary_sensor.brama", "aria-label": t("checkWhat"), oninput: (ev) => pick(ev.target.value.trim()) });
        field.addEventListener("value-changed", (ev) => { ev.stopPropagation(); field.value = ev.detail.value || ""; pick(field.value); });
        what.replaceChildren(t("checkWhat"), field);
      });
      states();
      const text = (value) => `${t("checkWait")}: ${value} s`, title = el("span", {}, text(rule.check.wait));
      box.replaceChildren(what, expected, el("label", { class: "row" }, el("span", {}, t("checkSkip")), el("input", { class: "sw", type: "checkbox", checked: rule.check.skip, onchange: (ev) => { rule.check.skip = ev.target.checked; this._changed(); } })), el("span", { class: "muted" }, t("checkSkipHelp")), el("label", { class: "stack" }, title, el("input", { type: "range", min: 5, max: 120, step: 5, value: rule.check.wait, oninput: (ev) => { rule.check.wait = Number(ev.target.value); title.textContent = text(rule.check.wait); this._changed(); } })));
    };
    draw();
    return W.part(null, el("label", { class: "row" }, el("span", {}, t("checkOn")), el("input", { class: "sw", type: "checkbox", checked: !!rule.check, onchange: (ev) => { rule.check = ev.target.checked ? { entity: "", state: "", wait: 30, skip: true } : null; draw(); this._changed(); } })), el("p", { class: "muted" }, t("checkHelp")), box);
  }

  _control(rule) {
    const box = el("div", { class: "stack" }), service = el("div", { class: "stack" }), risk = (this._risk = el("div")), outcome = el("p", { role: "status" });
    const choose = () => {
      const names = services(rule.action.entity);
      if (!names.includes(rule.action.service)) rule.action.service = names[0] || "";
      service.replaceChildren(...(names.length ? [el("label", { class: "stack" }, t("serviceDo"), el("select", { class: "field", onchange: (ev) => { rule.action.service = ev.target.value; this._changed(); } }, names.map((name) => el("option", { value: name, selected: name === rule.action.service }, serviceName(rule.action.entity, name))))), domainOf(rule.action.entity) === "automation" && el("p", { class: "muted" }, t("autoHelp2"))].filter(Boolean) : []));
    };
    const pick = (entity) => { rule.action.entity = entity; choose(); this._changed(); };
    choose();
    // W trybie ostrożnym zamków i alarmu nie ma, więc z ostatniego rodzaju zostają syreny
    const allowed = (names) => names.filter((name) => this._bot.mode === "full" || !LOCKED.includes(name));
    const present = new Set([...Object.keys(this._client.hass.states || {}), rule.action.entity].map(domainOf));
    const kinds = Object.entries(KINDS).map(([id, names]) => [id, allowed(names)]).filter(([, names]) => names.some((name) => present.has(name)));
    let kind = kinds.find(([, names]) => names.includes(domainOf(rule.action.entity)))?.[0] || "all";
    const list = () => W.mapPicker().then((ready) => {
      const domain = kinds.find(([id]) => id === kind)?.[1] || allowed(Object.keys(ACTIONS));
      const field = ready
        ? Object.assign(document.createElement("ha-selector"), { hass: this._client.hass, selector: { entity: { filter: [{ domain }] } }, value: rule.action.entity })
        : el("input", { class: "field", type: "text", value: rule.action.entity, placeholder: `${domain[0]}.salon`, "aria-label": t("entity"), oninput: (ev) => pick(ev.target.value.trim()) });
      field.addEventListener("value-changed", (ev) => { ev.stopPropagation(); field.value = ev.detail.value || ""; pick(field.value); });
      box.replaceChildren(t("entity"), field, el("span", { class: "muted" }, t("entityHelp")));
    });
    const filter = el("label", { class: "stack" }, t("kind"), el("select", { class: "field", onchange: (ev) => { kind = ev.target.value; pick(""); list(); } },
      ["all", ...kinds.map(([id]) => id)].map((id) => el("option", { value: id, selected: id === kind }, t(`k_${id === "lock" && this._bot.mode !== "full" ? "siren" : id}`)))));
    list();
    const code = el("input", { class: "field", type: "text", inputMode: "numeric", maxLength: 8, autocomplete: "off", value: rule.code === CODE ? "" : rule.code, placeholder: rule.code === CODE ? t("codeKept") : "", oninput: (ev) => { rule.code = ev.target.value.trim(); this._changed(); } });
    const run = async () => {
      outcome.className = "";
      outcome.textContent = t("trying");
      try { outcome.textContent = `${t("tryResult")}: ${await this._client.call("bot_try", { rule })}`; } catch (err) { outcome.className = "error"; outcome.textContent = W.problem(err); }
    };
    return el("div", { class: "stack", style: "gap:12px" }, el("p", { class: "muted" }, t("controlWhere")), filter, box, service, risk,
      el("label", { class: "stack" }, t("codeLabel"), code, el("span", { class: "muted" }, t("codeHelp"))),
      rule.code === CODE && el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => { rule.code = ""; this._drawRule(); this._changed(); } }, t("codeRemove")),
      this._check(rule),
      W.part(null, el("div", { class: "row" }, el("span", {}, el("span", { class: "muted" }, t("tryHelp"))), el("button", { class: "b", type: "button", onclick: run }, t("tryNow"))), outcome));
  }

  _limitText(key, value) {
    const [, max, , unit] = LIMITS[key];
    return key === "hops" && value >= max ? t("lim_hops_any") : `${t(`lim_${key}`)}: ${key === "hops" ? W.hopCount(value) : `${value} ${unit}`.trim()}`;
  }

  _limit(key, min, max, unit, rule) {
    const label = (value) => this._limitText(key, value);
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
    this._dirty = false;
    this._idle();
    this._drawMain();
  }
}
if (!customElements.get("mesh-radio-chat-bot")) customElements.define("mesh-radio-chat-bot", Bot);
