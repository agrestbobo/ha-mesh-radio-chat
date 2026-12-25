// Zakładka „Ustawienia”, tylko dla administratora. Każda zmiana zapisuje się od razu.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

const CSS = `${W.CSS}
:host{display:block}
main{max-width:1240px;margin:0 auto;padding:16px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:16px;align-items:start}
.col{display:flex;flex-direction:column;gap:16px;min-width:0}
.card{background:var(--ha-card-background,var(--card-background-color));border:1px solid var(--ha-card-border-color,var(--divider-color));border-radius:var(--ha-card-border-radius,12px);padding:16px;display:flex;flex-direction:column;gap:12px}
h2{margin:0;font-size:17px;font-weight:500}p{margin:0}.pills{display:flex;flex-wrap:wrap;gap:8px}
.lines{display:flex;flex-direction:column}.lines>*{border-top:1px solid var(--divider-color);padding:4px 0}
.channel{display:grid;grid-template-columns:minmax(0,1fr) 120px auto;align-items:center;gap:12px;min-height:52px}.channel span{overflow-wrap:anywhere}
.channel label{display:flex;align-items:center;gap:6px;font-size:13px;color:var(--secondary-text-color)}
.stack{display:flex;flex-direction:column;gap:4px}
.scale{display:grid;grid-template-columns:1fr auto 1fr;gap:8px}.scale span:last-child{text-align:right}.add{display:flex;gap:8px}@media(max-width:480px){.channel{grid-template-columns:minmax(0,1fr) 110px}.channel label{grid-column:1/-1}}`;

// Jeden wspólny wykres: linie przekaźników na tle progów, pod spodem legenda od najsilniejszego
const COLORS = ["#2196f3", "#ba68c8", "#ff7043", "#00bcd4", "#90a4ae"];
const LEVELS = [[0, "#43a047", "snrGood"], [-5, "#fbc02d", "snrWeak"], [-10, "#e53935", "snrLost"]];
const signed = (value) => `${value > 0 ? "+" : ""}${W.decimal(Math.round(value * 10) / 10)} dB`;

const chart = (rows, hours) => {
  const NS = "http://www.w3.org/2000/svg", [left, right, top, bottom] = [34, 392, 10, 170];
  const now = Math.floor(Date.now() / 3600000) * 3600, first = now - (hours - 1) * 3600;
  const svg = document.createElementNS(NS, "svg");
  const add = (tag, attributes, text = "") => {
    const node = document.createElementNS(NS, tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    node.textContent = text;
    svg.append(node);
  };
  svg.setAttribute("viewBox", "0 0 400 190");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", t("snr"));
  const x = (sec) => Math.max(left, Math.min(right, left + ((sec - first) / (now - first)) * (right - left)));
  const y = (snr) => top + ((12 - Math.max(-17, Math.min(12, snr))) / 29) * (bottom - top);
  for (const value of [10, 5, 0, -5, -10, -15]) {
    const color = LEVELS.find(([level]) => level === value)?.[1];
    add("line", { x1: left, x2: right, y1: y(value), y2: y(value), stroke: color || "currentColor", "stroke-opacity": color ? 0.9 : 0.2, ...(color && { "stroke-dasharray": "5 4" }) });
    add("text", { x: left - 6, y: y(value) + 4, "text-anchor": "end" }, String(value).replace("-", "−"));
  }
  const label = (sec, text) => add("text", { x: x(sec), y: 186, "text-anchor": x(sec) > right - 18 ? "end" : x(sec) < left + 14 ? "start" : "middle" }, text);
  if (hours <= 24) for (const ago of [23, 18, 12, 6, 0]) label(now - ago * 3600, W.clock(now - ago * 3600));
  else {
    const day = new Date(now * 1000);
    day.setHours(0, 0, 0, 0);
    for (; day / 1000 >= first; day.setDate(day.getDate() - 1)) {
      add("line", { x1: x(day / 1000), x2: x(day / 1000), y1: top, y2: bottom, stroke: "currentColor", "stroke-opacity": 0.2 });
      label(day / 1000, `${day.getDate()}.${String(day.getMonth() + 1).padStart(2, "0")}`);
    }
  }
  rows.forEach((row, n) => {
    if (row.points.length > 1) add("polyline", { points: row.points.map(([sec, snr]) => `${x(sec).toFixed(1)},${y(snr).toFixed(1)}`).join(" "), fill: "none", stroke: COLORS[n], "stroke-width": 2, "stroke-linejoin": "round" });
    for (const [sec, snr] of row.points) add("circle", { cx: x(sec), cy: y(snr), r: hours <= 24 ? 3 : 1.5, fill: COLORS[n] });
  });
  return svg;
};

export const relayRows = (found, hours) => {
  if (!found.length) return [el("p", { class: "muted" }, t("noRelays"))];
  const rows = [...found].sort((a, b) => b.snr - a.snr);
  return [chart(rows, hours),
    el("div", { class: "relays" }, rows.map((row, n) => {
      const [sec, last] = row.points.at(-1);
      return el("div", {}, el("i", { style: `background:${COLORS[n]}` }), el("span", {}, el("b", {}, row.name), el("br"),
        el("span", { class: "muted" }, `${W.when(sec)}${W.when(sec) === W.clock(sec) ? "" : ` ${W.clock(sec)}`}: ${signed(last)} · ${t("average")} ${signed(row.snr)} · ${t("packets")}: ${row.packets}`)));
    })),
    el("div", { class: "relays muted" }, el("span", {}, t("snrHourly")), LEVELS.map(([, color, key]) => el("div", {}, el("i", { class: "dash", style: `background:${color}` }), el("span", {}, t(key)))))];
};

class Settings extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hours = 24;
  }

  setup(client) {
    this._client = client;
    if (this.isConnected) this._start();
  }

  connectedCallback() { if (this._client) this._start(); }
  disconnectedCallback() { this._stop?.(); this._stop = null; }

  _start() {
    this._stop ||= this._client.listen((event) => {
      // Nie przerysowujemy pod palcami osoby, która właśnie coś wpisuje
      if (event.type === "state" && !this.shadowRoot.activeElement?.matches("input:not([type=checkbox]),select")) this._load();
    });
    this._load();
  }

  async _load() {
    try {
      this._accounts = await this._client.call("accounts");
      this._phones = await this._client.call("phones");
      this._relays = await this._client.call("radio", { hours: this._hours });
    } catch (err) {
      this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, el("p", { class: "error" }, W.problem(err))));
      return;
    }
    this._account = this._accounts.find((item) => item.id === this._account?.id) || this._accounts.find((item) => !item.admin && item.channels.length && !this.settings.hidden_accounts.includes(item.id)) || this._accounts.find((item) => !item.admin) || this._accounts[0];
    this._draw();
  }

  get settings() { return this._client.state.settings; }

  async _save(settings) {
    try {
      await this._client.call("settings", { settings });
      this._message("");
    } catch (err) { this._message(W.problem(err)); }
  }

  _message(text) { if (this._note) this._note.textContent = text; }

  _draw() {
    if (!this._client.state?.settings) return;
    this._note = el("p", { class: "error", role: "alert" });
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {},
      el("div", { class: "col" }, this._access(), this._alarm(), this._history()),
      el("div", { class: "col" }, this._channels(), this._radio(), this._note)));
  }

  _access() {
    const account = this._account, { settings } = this;
    const change = (values) => {
      const old = settings.accounts[account.id] || { channels: account.channels };
      Object.assign(account, values);
      return this._save({ accounts: { ...settings.accounts, [account.id]: { ...old, ...values } } });
    };
    const channels = this._client.state.convs.filter((conv) => !conv.private);
    const preview = el("b");
    const show = (sign) => { preview.textContent = `${sign ? `${sign} ` : ""}${t("example")}`; };
    show(account.signature);
    // Tylko porządek na liście. Uprawnienia ukrytego konta się nie zmieniają
    const hidden = settings.hidden_accounts, isHidden = hidden.includes(account.id);
    const count = this._accounts.filter((item) => hidden.includes(item.id)).length;
    const shown = this._accounts.filter((item) => this._all || item === account || !hidden.includes(item.id));
    const hide = async () => {
      await this._save({ hidden_accounts: isHidden ? hidden.filter((id) => id !== account.id) : [...hidden, account.id] });
      if (!isHidden && !this._all) this._account = this._accounts.find((item) => item !== account && !hidden.includes(item.id)) || account;
      this._draw();
    };
    return el("section", { class: "card" }, el("h2", {}, t("access")),
      el("div", { class: "pills" }, shown.map((item) => el("button", { class: "chip", type: "button", "aria-pressed": String(item === account), onclick: () => { this._account = item; this._draw(); } }, item.name))),
      count > 0 && el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => { this._all = !this._all; this._draw(); } }, this._all ? t("lessAccounts") : `${t("moreAccounts")} (${count})`),
      account.admin ? el("p", { class: "muted" }, t("adminAll")) : el("div", { class: "lines" }, channels.map((conv) => {
        const on = account.channels.includes(conv.name);
        return el("label", { class: "row" }, el("span", {}, conv.name, conv.public && el("span", { class: "muted" }, el("br"), t("everyone"))),
          el("input", { type: "checkbox", class: "sw", checked: on, onchange: (ev) => change({ channels: ev.target.checked ? [...account.channels, conv.name] : account.channels.filter((name) => name !== conv.name) }) }));
      })),
      !account.admin && el("p", { class: "muted" }, t("accessHelp")),
      el("label", { class: "stack" }, el("span", {}, t("sign")), el("input", { class: "field", value: account.signature, maxLength: 30, placeholder: t("noSign"), oninput: (ev) => show(ev.target.value.trim()), onchange: (ev) => change({ signature: ev.target.value.trim() }) })),
      el("label", { class: "stack" }, el("span", {}, t("phone")), el("select", { class: "field", onchange: (ev) => change({ phone: ev.target.value }) },
        [...new Set(["", ...this._phones, account.phone || ""])].map((name) => el("option", { value: name, selected: name === (account.phone || "") }, name.replace("mobile_app_", "").replaceAll("_", " ") || t("noPhone")))), el("span", { class: "muted" }, t("phoneHelp"))),
      el("p", { class: "muted" }, `${t("signHelp")} ${t("receiver")}: `, preview),
      this._accounts.length > 1 && el("div", {}, el("button", { class: "link", type: "button", onclick: hide }, t(isHidden ? "unhideAccount" : "hideAccount")), el("p", { class: "muted" }, t("hideHelp"))));
  }

  _region(value, label, save) {
    return el("input", { class: "field", value, placeholder: t("noRegion"), "aria-label": label, maxLength: 30, onchange: (ev) => save(ev.target.value.trim().replace(/^#/, "").toLowerCase()) });
  }

  _channels() {
    const { settings } = this;
    const channels = this._client.state.convs.filter((conv) => !conv.private && conv.writable);
    const name = el("input", { class: "field", placeholder: t("channelName"), "aria-label": t("channelName"), maxLength: 31 });
    return el("section", { class: "card" }, el("h2", {}, t("channels")), el("p", { class: "muted" }, t("regionHelp")),
      el("div", { class: "lines" }, channels.map((conv) => el("div", { class: "channel" }, el("span", {}, conv.name),
        this._region(conv.region, `${t("region")}: ${conv.name}`, (region) => this._save({ regions: { ...settings.regions, [conv.name]: region } })),
        el("label", { title: t("smallHelp") }, el("input", { type: "checkbox", checked: conv.small, onchange: (ev) => this._save({ small: ev.target.checked ? [...settings.small, conv.name] : settings.small.filter((item) => item !== conv.name) }) }), t("small"))))),
      el("label", { class: "stack" }, el("span", {}, t("defaultRegion")), this._region(settings.default_region, t("defaultRegion"), (region) => this._save({ default_region: region }))),
      el("div", { class: "add" }, name, this._action(t("add"), () => {
        const value = name.value.trim().toLowerCase();
        return { action: "add_channel", name: value.startsWith("#") ? value : `#${value}` };
      })),
      el("p", { class: "muted" }, t("channelsHelp")));
  }

  _alarm() {
    const { settings } = this;
    const names = [...new Set([...this._client.state.convs.filter((conv) => !conv.private).map((conv) => conv.name), settings.alarm].filter(Boolean))];
    return el("section", { class: "card" }, el("h2", {}, t("alarm")),
      el("select", { class: "field", "aria-label": t("alarm"), onchange: (ev) => this._save({ alarm: ev.target.value }) }, ["", ...names].map((name) => el("option", { value: name, selected: name === settings.alarm }, name || t("none")))),
      this._slider("alarm_hours", t("alarmHours"), t("hours"), 1, 72, 1, 24));
  }

  _radio() {
    const list = el("div", {}, relayRows(this._relays, this._hours));
    return el("section", { class: "card" }, el("h2", {}, t("radio")), el("p", { class: "muted" }, t("snr")),
      el("div", { class: "pills" }, [[24, "h24"], [72, "days3"], [168, "days7"]].map(([hours, key]) => el("button", { class: "chip", type: "button", "aria-pressed": String(hours === this._hours), onclick: () => { this._hours = hours; this._load(); } }, t(key)))),
      list, el("div", { class: "pills" }, this._action(t("advert"), () => ({ action: "advert" })), this._action(t("reboot"), () => ({ action: "reboot" }), t("rebootSure"))),
      el("p", { class: "muted" }, t("advertHelp")), this._slider("offline", t("offlineAfter"), "min", 1, 60, 1, 10));
  }

  _action(label, data, question) {
    let sure = !question;
    const button = el("button", { class: "b", type: "button", onclick: async () => {
      if (!sure) { sure = true; button.textContent = question; return; }
      button.disabled = true;
      try {
        await this._client.call("node", data());
        this._message("");
        button.textContent = `${label} ✓`;
      } catch (err) { this._message(W.problem(err)); button.textContent = label; }
      sure = !question;
      button.disabled = false;
    } }, label);
    return button;
  }

  _history() {
    return el("section", { class: "card" }, el("h2", {}, t("history")),
      this._slider("months", t("months"), t("monthsUnit"), 1, 24, 1, 6),
      // Jedna skala, żeby różnice było widać po samym położeniu suwaków
      el("p", {}, t("limits")), ...[["limit", "limit", 200], ["limit_small", "limitSmall", 100], ["limit_direct", "limitDirect", 1000]].map(([key, label, normal]) => this._slider(key, t(label), "", 50, 1000, 50, normal)),
      el("p", { class: "muted" }, t("historyHelp")));
  }

  _slider(key, label, unit, min, max, step, normal) {
    const value = this.settings[key];
    const text = (number) => `${label}: ${number} ${unit}`.trim();
    const title = el("span", {}, text(value));
    return el("div", { class: "stack" }, el("label", { class: "stack" }, title, el("input", { type: "range", min, max, step, value, oninput: (ev) => { title.textContent = text(ev.target.value); }, onchange: async (ev) => { await this._save({ [key]: Number(ev.target.value) }); this._draw(); } })),
      el("div", { class: "scale muted" }, el("span", {}, `${min} ${unit}`.trim()), el("span", {}, `${t("recommended")}: ${normal} ${unit}`.trim()), el("span", {}, `${max} ${unit}`.trim())), value !== normal && el("button", { class: "link", type: "button", style: "align-self:center", onclick: async () => { await this._save({ [key]: normal }); this._draw(); } }, t("reset")));
  }
}
if (!customElements.get("mesh-radio-chat-settings")) customElements.define("mesh-radio-chat-settings", Settings);
