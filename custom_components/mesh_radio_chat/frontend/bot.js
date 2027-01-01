// Zakładka „Bot”, tylko dla administratora.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { Page, FRAME_CSS } = await import(`./wezel.js${V}`);
const { t, el } = W;

const CSS = `${W.CSS}${W.PAGE}${W.PARTS_CSS}${FRAME_CSS}
textarea.field{padding:10px 12px;min-height:88px;resize:vertical;line-height:1.45}
.out{background:var(--secondary-background-color);border-radius:12px;padding:10px 14px;white-space:pre-wrap;overflow-wrap:anywhere;min-height:42px}
.power{flex-direction:row;align-items:center;gap:12px;min-width:min(340px,100%);cursor:pointer}.power>span{flex:1;min-width:0}.power .muted{display:block}.power i{flex:none;width:12px;height:12px;border-radius:50%;background:var(--disabled-color,#8a8f98)}.power.on i{background:var(--success-color,#43a047)}.power.idle i{background:var(--warning-color,#fb8c00)}
.frame{--secs-drop:0px}.frame>.error:not(:empty){padding:12px 16px 0}.lead{display:flex;flex-direction:column;gap:12px;padding:16px}.lead+.secs{border-top:1px solid var(--divider-color)!important}.pad{padding:16px}
.secs i.gone{background:var(--disabled-color,#8a8f98)}.secs>button small{white-space:pre-line}.adder{display:flex;flex-direction:column;gap:8px}
/* Otwarta reguła: tytuł z włącznikiem, a pod nim części, każda w swojej ramce */
.edit{display:flex;flex-direction:column;gap:12px;min-width:0}.secs .edit>.card{border:1px solid var(--divider-color);border-radius:12px;padding:14px}.secs .edit>.title{border:0;padding:0}.secs .edit>.fold{padding:0}
.log>*{padding:0;overflow-wrap:anywhere}.log details span{display:block}.log summary{padding:10px 0;color:inherit}.log summary span{display:inline}.log summary b{font-weight:500}.log details[open]{padding-bottom:12px}.late{color:var(--st-warn)}
.fold{gap:0}.fold>summary{padding:11px 14px;color:inherit;border-radius:11px;background:color-mix(in srgb,var(--primary-text-color) 9%,transparent)}.fold[open]>summary{border-radius:11px 11px 0 0}.fold h2{display:inline;font-size:17px}.fold>summary .muted{display:block;margin-top:2px}.fold[open]>summary .muted{display:none}.fold>.inner{display:flex;flex-direction:column;gap:12px;padding:14px}
.filters{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}.log h3{border:0;margin:0;padding:12px 0 4px;font-size:14px;font-weight:500;color:var(--secondary-text-color)}.no{color:var(--st-bad)}
.secs .edit>.foot{position:sticky;bottom:0;background:var(--ha-card-background,var(--card-background-color));box-shadow:0 -4px 16px rgba(0,0,0,.25);padding:12px 16px;gap:8px}.foot p:empty{display:none}
.modes{display:grid;gap:8px}.mode{text-align:left;display:flex;flex-direction:column;gap:4px;padding:12px 14px;border-radius:12px;border:2px solid var(--divider-color);background:none}.mode[aria-pressed=true]{border-color:var(--primary-color)}.mode b{font-weight:500}
.warn{border-left:4px solid var(--warning-color,#f9a825);background:var(--secondary-background-color);border-radius:8px;padding:10px 14px;display:flex;flex-direction:column;gap:6px}.warn.red{border-color:var(--error-color,#c62828)}.warn.red b,.risky{color:var(--st-bad)}.warn label{display:flex;gap:10px;align-items:center;min-height:44px;font-weight:500}.warn input{width:20px;height:20px;accent-color:var(--error-color,#c62828)}
summary{cursor:pointer;padding:10px 0;color:var(--primary-color)}details p{margin:0 0 10px}details b{font-weight:500}a{color:var(--primary-color)}
.state{display:grid;grid-template-columns:minmax(0,1fr) 130px;gap:8px;align-items:end}.state .go{grid-column:1/-1;justify-self:start}@media(max-width:480px){.state{grid-template-columns:1fr}}`;

const LIMITS = { hops: [0, 21, 10, "hop"], delay: [5, 60, 15, "s"], gap: [0, 600, 60, "s"], person: [0, 120, 2, "min"], day: [1, 300, 60, ""], length: [60, 160, 130, "B"], tries: [3, 10, 5, ""] };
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
// W nowej sieci każdy kanał uchodzi za publiczny, tak samo na serwerze
const isPublic = (id) => { if (W.netOf(id) !== "mc") return true; const name = id.slice(5); return name.startsWith("#") || name.toLowerCase() === "public"; };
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
    this._head = el("div", { class: "tiles" });
    this._error = el("p", { class: "error", role: "alert" });
    this._main = el("div", {}, el("section", { class: "card" }, el("p", { class: "muted" }, t("loading"))));
    this._right = el("div", { class: "edit" }); // otwarta reguła, przechodzi do swojego działu na liście
    this._adder = el("div", { class: "adder" });
    [this._may, this._told, this._skip, this._keep] = Array.from({ length: 4 }, () => el("section", { class: "card" }));
    this._setup = W.parts("botset", [["may", t("mayDo"), this._may], ["notify", t("ntTitle"), this._told], ["skip", t("skipWho"), this._skip], ["keep", t("botLog"), this._keep]], undefined, undefined, "bot");
    this._logCard = el("section", { class: "card" });
    this._stage = el("div");
    this._filter = { rule: "", result: "" };
    this._count = PAGE_ROWS;
    this._opened = new Set();
    this._drawLogCard();
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, this._head, el("div", { class: "frame" }, this._error, this._stage)));
    this.show(this._shown || "rules");
    this._part(this._main, t("bot"), () => this._load());
  }

  // Podzakładki z drugiego paska
  show(view) {
    this._shown = view;
    if (!this._stage) return;
    this._stage.replaceChildren({ rules: this._main, log: this._logCard, setup: this._setup.root }[view]);
    if (view === "log" && this._bot) this._loadLog();
  }

  async _load() { this._take(await this._client.call("bot")); }

  // Wpisy przychodzą same. Otwarta reguła zostaje, żeby nie zginęło wpisywane
  _take({ settings }) {
    this._bot = settings;
    const typing = this.shadowRoot.activeElement;
    if (!typing?.matches("input[type=text]") || this._right.contains(typing)) this._drawMain();
    if (this._logCard.isConnected) this._loadLog();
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

  // Nazwa kanału, a przy kilku sieciach także sieć
  _chat(id) { return W.fullName(this._client.state, { id, name: id.slice(5) }); }

  _where(rule) {
    return [...rule.chats.map((id) => this._chat(id)), rule.direct && t("directRule")].filter(Boolean).join(", ");
  }

  _drawMain() {
    const bot = this._bot, add = (name, rule) => el("button", { class: "b", type: "button", onclick: () => { this._adding = false; this._open(rule()); } }, t(name));
    const works = bot.rules.filter((rule) => rule.on).length, many = (n) => (n === 1 ? "botRule" : W.locale() === "pl" && (n % 10 < 2 || n % 10 > 4 || (n % 100 > 11 && n % 100 < 15)) ? "botRulesMany" : "botRules");
    this._head.replaceChildren(el("label", { class: `tile lit power${bot.on ? (works ? " on" : " idle") : ""}` }, el("i"), el("span", {}, el("b", {}, t("botOn")), el("span", { class: "muted" }, bot.on ? (works ? `${t("botIsOn")}: ${works} ${t(many(works))}` : t("botIdle")) : t("botIsOff"))), el("input", { class: "sw", type: "checkbox", "aria-label": t("botOn"), checked: bot.on, onchange: (ev) => this._save({ on: ev.target.checked }) })));
    this._drawRules();
    const choosing = this._adding || !bot.rules.length;
    this._adder.replaceChildren(...(choosing ? [add("addReady", ready), this._steers && add("addLight", light), add("addRule", blank)].filter(Boolean) : [el("button", { class: "b", type: "button", onclick: () => { this._adding = true; this._drawMain(); } }, `+ ${t("addNew")}`)]));
    this._may.replaceChildren(el("h2", {}, t("mayDo")), el("p", { class: "muted" }, t("botHelp")), ...this._mode(), this._safety());
    this._told.replaceChildren(el("h2", {}, t("ntTitle")), el("label", { class: "row" }, el("span", {}, el("b", { class: "nm" }, t("btNotify")), el("span", { class: "muted" }, el("br"), t("btNotifyHelp"))), el("input", { type: "checkbox", class: "sw", checked: bot.notify !== false, onchange: (ev) => this._save({ notify: ev.target.checked }) })));
    this._skip.replaceChildren(el("h2", {}, t("skipBots")), el("input", { class: "field", "aria-label": t("skipBots"), type: "text", value: bot.skip.join(", "), onchange: (ev) => this._save({ skip: list(ev.target.value) }) }), el("p", { class: "muted" }, t("skipHelp")));
    this._keep.replaceChildren(el("h2", {}, t("botLog")), el("label", { class: "stack" }, t("keepLog"), el("select", { class: "field", onchange: (ev) => this._save({ keep: Number(ev.target.value) }) }, KEEP.map((value) => el("option", { value: String(value), selected: value === bot.keep }, `${value}${value === 200 ? ` (${t("recommended").toLowerCase()})` : ""}`)))), el("p", { class: "muted" }, t("keepHelp")),
      el("div", {}, this._ask(t("clearLog"), async () => { this._error.textContent = ""; try { this._take(await this._client.call("bot_clear")); } catch (err) { this._error.textContent = W.problem(err); } }, t("clearSure"))), el("p", { class: "muted" }, t("clearHelp")));
    this._setup.status("may", bot.mode ? t(`mode_${bot.mode}`) : "–", bot.mode ? "" : "warn");
    this._setup.status("notify", t(bot.notify === false ? "off" : "on"));
    this._setup.status("skip", bot.skip.join(", ") || "–");
    this._setup.status("keep", `${bot.keep} ${t("botRows")}`);
    this._ruleFilter?.();
  }

  // Lista powstaje od nowa tylko wtedy, gdy coś się na niej zmieniło, bo w niej stoi otwarta reguła
  _drawRules() {
    const { rules, mode } = this._bot;
    if (this._rule?.id && !rules.some((rule) => rule.id === this._rule.id)) { if (this._dirty) this._rule.id = ""; else this._rule = null; }
    // Na szerokim ekranie pierwsza reguła jest od razu otwarta
    if (!this._rule && rules.length) { this._picked = false; this._begin(rules[0]); this._drawRule(); }
    const rows = rules.map((rule) => [rule.id, rule.name || rule.words.join(", "),
      [`${rule.words.join(", ")} → ${this._where(rule)}${rule.on ? "" : `, ${t("ruleOffNow")}`}`, rule.action && `${serviceName(rule.action.entity, rule.action.service)}: ${this._named(rule.action.entity)}`, rule.risk && t("riskMark"), rule.why && `${t("ruleOff")}: ${t(`e_bot_${rule.why}`)}`].filter(Boolean).join("\n"),
      rule.why || (rule.risk && rule.on) ? "warn" : rule.on ? "ok" : "gone"]);
    if (this._rule && !this._rule.id) rows.push(["new", t("newRule"), t("unsaved"), "warn"]);
    const now = this._rule ? this._rule.id || "new" : "", look = JSON.stringify([rows, now, this._picked, !mode]);
    if (look === this._look && this._main.contains(this._right)) { if (!mode) this._asked.replaceChildren(...this._mode()); return; }
    this._look = look;
    this._asked = mode ? null : el("div", { class: "lead" }, ...this._mode());
    if (!rows.length) {
      this._main.replaceChildren(...[this._asked, el("div", { class: "lead" }, el("p", {}, t("noRules")), this._adder, el("p", { class: "muted" }, t("botOther")))].filter(Boolean));
      return;
    }
    this._slots = Object.fromEntries(rows.map(([id]) => [id, el("div")]));
    this._ruleList = W.sections(rows.map(([id, name]) => ({ id, name, word: "bot.rule", body: [this._slots[id]] })), { open: this._picked ? now : "", foot: [this._adder], ask: W.ask("bot"),
      guard: (id) => id === (this._rule?.id || "new") || this._leave(),
      onopen: (id) => { if (id && id !== (this._rule?.id || "new")) this._open(rules.find((rule) => rule.id === id)); else this._picked = !!id; } });
    for (const [id, , text, kind] of rows) this._ruleList.status(id, text, kind);
    this._slots[now]?.append(this._right);
    this._main.replaceChildren(...[this._asked, this._ruleList.root].filter(Boolean));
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
    const where = [this._client.conv(row.c)?.name || (W.isChannel(row.c) ? row.c.slice(5) : t("directRule")), Number.isInteger(row.h) && W.hopCount(row.h)].filter(Boolean);
    return el("span", { class: "muted" }, ` · ${where.join(" · ")} · `, el("span", { class: { skipped: "late", error: "no" }[row.o] || "" }, result));
  }

  async _loadRecent() {
    const rule = this._rule, box = this._recent;
    if (!rule?.id || !box) return;
    const found = await this._client.call("bot_log", { rule: rule.id, count: 3 }).catch(() => null);
    if (!found || box !== this._recent) return;
    box.replaceChildren(el("h2", {}, t("logRecent")), ...(found.rows.length ? found.rows.map((row) => el("div", {}, `${W.when(row.t)} ${row.s}`, this._line(row))) : [el("p", { class: "muted" }, t("logNoneRule"))]),
      ...(found.count ? [el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => { this._filter = { rule: rule.id, result: "" }; this._count = PAGE_ROWS; this._drawLogCard(); this._ruleFilter(); this._tell("log"); } }, t("logWhole"))] : []));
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

  _idle() { this._rule = this._recent = null; this._dirty = this._sure = false; }

  _begin(rule) {
    this._rule = JSON.parse(JSON.stringify(rule));
    // Nowa reguła od razu rozwinięta, w zapisanej widać skrót
    this._folds = new Set(rule.id ? [] : ["where", "does", "limits"]);
  }

  _open(rule) {
    if (!this._leave()) return;
    this._begin(rule);
    this._picked = true;
    this._drawRule();
    this._drawMain();
    if (!rule.id) this._right.scrollIntoView({ block: "nearest" });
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
  _warn(rule, { level, found = [], clear, does = [], hidden }) {
    if (!this._risk) return;
    const deeds = does.length > 0 && el("b", {}, `${t("doesHead")} ${does.map((id) => t(`does_${id}`)).join(", ")}`), blind = hidden && el("span", {}, t("noticeHidden"));
    const mark = rule.action && `${rule.action.service} ${rule.action.entity}`, uses = found.length > 0 && el("span", {}, `${t("riskUses")}: ${found.join(", ")}`);
    const alarm = rule.action?.entity.startsWith("alarm_control_panel.") && el("span", { class: "muted" }, t("alarmPin"));
    this._risk.replaceChildren(...(level === "risk" ? [el("div", { class: "warn red" }, el("b", {}, t("riskHead")), deeds, blind, uses, el("span", {}, t("riskText")), rule.direct && el("span", {}, t("riskDirect")), alarm,
      this._bot.mode === "full" && el("label", {}, el("input", { type: "checkbox", checked: rule.ack === mark, onchange: (ev) => { rule.ack = ev.target.checked ? mark : ""; this._changed(); } }), t("riskAck")))]
      : deeds || blind ? [el("div", { class: `warn${deeds ? " red" : ""}` }, deeds, uses, el("span", {}, t(!blind && clear ? "noticeText" : deeds ? "doesMore" : "noticeHidden")))]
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
    const channels = [...new Set([...state.convs.map((conv) => conv.id), ...rule.chats])].filter((id) => W.isChannel(id) && !(rule.action && isPublic(id)));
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
    // Zapisana reguła włącza się od razu, bez „Zapisz”, a niezapisane zmiany zostają na ekranie
    this._power = el("input", { class: "sw", type: "checkbox", checked: rule.on, "aria-label": `${t("ruleOnOff")}: ${rule.name || t("newRule")}`, onchange: async (ev) => {
      const on = ev.target.checked;
      if (!rule.id) { set("on", on); return; }
      if (await this._save({ rules: this._bot.rules.map((item) => (item.id === rule.id ? { ...item, on } : item)) })) rule.on = on; else ev.target.checked = !on;
    } });
    const picker = el("div", { class: "stack" });
    const limits = Object.entries(LIMITS).filter(([key]) => key !== "tries" || rule.action).map(([key, [min, max, , unit]]) => this._limit(key, min, max, unit, rule));
    this._briefs = [];
    this._recent = rule.id ? el("section", { class: "card recent" }) : null;
    this._right.replaceChildren(...[
      el("section", { class: "card title" }, el("div", { class: "row" }, el("h2", {}, rule.name || (rule.id ? rule.words.join(", ") : t("newRule"))), this._power)),
      this._fold("where", t("foldWhere"), () => `${rule.words.join(", ") || "–"} → ${this._where(rule) || "–"}`,
        el("label", { class: "stack" }, t("ruleName"), el("input", { class: "field", type: "text", value: rule.name, maxLength: 40, oninput: (ev) => set("name", ev.target.value) })),
        el("div", { class: "stack" }, t("whereHears"), el("div", { class: "pills" }, channels.map((id) => chip(this._chat(id), rule.chats.includes(id), (on) => { rule.chats = on ? [...rule.chats, id] : rule.chats.filter((item) => item !== id); })), chip(t("directRule"), rule.direct, (on) => { rule.direct = on; }))), people, loud, everyone,
        state.nodes.length > 1 && el("label", { class: "stack" }, t("fromNode"), el("select", { class: "field", onchange: (ev) => set("node", ev.target.value) }, [["", t("nodeHeard")], ...state.nodes.map((node) => [node.tag, W.nodeLabel(state, node.tag)])].map(([value, name]) => el("option", { value, selected: value === rule.node }, name)))),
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
    // Zaznaczeni na początku, a potem bez przestawiania, żeby nic nie uciekało spod palca
    all.sort((a, b) => rule.people.includes(b.key) - rule.people.includes(a.key));
    box.replaceChildren(t("whoMay"), el("div", { class: "pills" }, all.map(({ key, name }) => chip(name, rule.people.includes(key), (on) => { rule.people = on ? [...rule.people, key] : rule.people.filter((item) => item !== key); }))), el("span", { class: "muted" }, `${t("whoFrom")} ${t(rule.action ? "whoAct" : "whoTell")} ${t("whoHelp")}`));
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
