// Zakładka „Ustawienia”, tylko dla administratora. Każda zmiana zapisuje się od razu.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { sections, SECTIONS_CSS } = await import(`./sekcje.js${V}`);
const { t, el } = W;

const CSS = `
.note:not(:empty){position:sticky;top:8px;z-index:3;margin:0 0 12px;padding:12px 14px;border-radius:12px;border:1px solid currentColor;background:var(--card-background-color)}${W.CSS}${W.PAGE}
.drop{display:flex;flex-direction:column;gap:10px;padding:12px!important;background:var(--secondary-background-color);border-radius:10px}.drop label{display:flex;gap:8px;align-items:center;min-height:36px}.danger{color:var(--error-color,#c62828)}
.channel .link{min-height:40px}.channel{display:grid;grid-template-columns:minmax(0,1fr) 120px auto auto;align-items:center;gap:12px;min-height:52px}.channel span{overflow-wrap:anywhere}
.channel label{display:flex;align-items:center;gap:6px;font-size:13px;color:var(--secondary-text-color)}
main{display:block}.card>.sec:first-child{border:0;padding-top:0;margin-top:0}.in>.pills{align-items:center;margin-bottom:16px}.error:not(:empty){margin-bottom:12px}
.add{display:flex;gap:8px}@media(max-width:480px){.channel{grid-template-columns:minmax(0,1fr) 110px}.channel .link{justify-self:end}}${SECTIONS_CSS}`;

// Jeden wspólny wykres: linie przekaźników na tle progów, pod spodem legenda od najsilniejszego
const COLORS = ["#2196f3", "#ba68c8", "#ff7043", "#00bcd4", "#90a4ae"];
const signed = (value) => `${value > 0 ? "+" : ""}${W.decimal(Math.round(value * 10) / 10)} dB`;

const chart = (rows, hours, levels) => {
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
  for (const value of [...new Set([10, 5, 0, -5, -10, -15, ...levels])]) {
    const index = levels.indexOf(value), color = W.SIGNAL[index];
    add("line", { x1: left, x2: right, y1: y(value), y2: y(value), stroke: color || "currentColor", "stroke-opacity": color ? 0.9 : 0.2, ...(color && { "stroke-dasharray": "5 4" }) });
    if (value % 5 === 0) add("text", { x: left - 6, y: y(value) + 4, "text-anchor": "end" }, String(value).replace("-", "−"));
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

export const relayRows = (found, hours, state = window.meshRadioChat?.state, tag) => {
  const levels = W.signalLevels(state, tag), minus = (value) => W.decimal(value);
  if (!found.length) return [el("p", { class: "muted" }, t("noRelays"))];
  const rows = [...found].sort((a, b) => b.snr - a.snr);
  return [chart(rows, hours, levels),
    el("div", { class: "relays" }, rows.map((row, n) => {
      const [sec, last] = row.points.at(-1);
      return el("div", {}, el("i", { style: `background:${COLORS[n]}` }), el("span", {}, el("b", {}, row.name), el("br"),
        el("span", { class: "muted" }, `${W.when(sec)}${W.when(sec) === W.clock(sec) ? "" : ` ${W.clock(sec)}`}: ${signed(last)} · ${t("average")} ${signed(row.snr)} · ${t("packets")}: ${row.packets}`)));
    })),
    el("div", { class: "relays muted" }, el("span", {}, t("snrHourly")), W.SIGNAL.map((color, index) => el("div", {}, el("i", { class: "dash", style: `background:${color}` }), el("span", {}, `${index < 3 ? `${t("sigUp")} ${minus(levels[index])}` : `${t("sigDown")} ${minus(levels[2])}`} dB: ${t(`sig${index}`)}${index === 3 ? `, ${t("sigLoss")}` : ""}`))))];
};

// Nazwa i klucz nowego kanału według tych samych zasad, co w węźle. Klucza nie powtarzamy w opisie błędu, tylko miejsce znaku
export const newChannel = (typed, key, state) => {
  const secret = key !== null, text = typed.split(/\s+/).filter(Boolean).join(" "), low = text.toLowerCase(), size = W.bytes(text);
  const name = secret ? text : !low || low.startsWith("#") || low === "public" ? low : `#${low}`;
  const taken = state.nodes.length < 2 && state.convs.some((conv) => !conv.private && conv.writable && conv.name.toLowerCase() === name.toLowerCase());
  const wrong = !text ? "" : secret ? (low.startsWith("#") || low === "public" ? t("chIsPublic") : size > 31 ? t("chTooLong") : "")
    : low !== "public" && !/^#[a-z0-9-]{0,30}$/.test(name) ? t("chPlain") : "";
  const count = secret && text ? `${size} ${t("ndOf")} 31 ${t("chBytes")}` : "", problem = wrong || (text && taken ? t("chTaken") : "");
  const chars = (key || "").replace(/\s/g, ""), at = chars.search(/[^0-9a-f]/i), full = chars.length === 32;
  const zeros = full && /^0+$/.test(chars), badKey = at >= 0 || chars.length > 32 || zeros;
  return {
    name,
    ok: !!text && name !== "#" && !problem && (!secret || (full && !badKey)),
    aboutName: [[count, problem].filter(Boolean).join(". "), !!problem],
    aboutKey: [`${chars.length} ${t("ndOf")} 32${at >= 0 ? `. ${t("chBadSign").replace("%", at + 1)}` : zeros ? `. ${t("chZeros")}` : ""}`, badKey],
  };
};

class Settings extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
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
      if (event.type !== "state") return;
      // ani nie kasujemy niedokończonego kanału, powodu odmowy i pytania o usunięcie
      if (this.shadowRoot.querySelector(".drop") || this._writing?.()) { this._missed = true; this._states(); }
      else if (!this.shadowRoot.activeElement?.matches("input:not([type=checkbox]),select")) this._load();
      else this._states();
    });
    this._load();
  }

  async _load() {
    this._missed = false;
    try {
      this._accounts = await this._client.call("accounts");
      this._phones = await this._client.call("phones");
    } catch (err) {
      this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, el("p", { class: "error" }, W.problem(err))));
      return;
    }
    // Bez wybranego konta widać ustawienia wspólne
    this._account = this._accounts.find((item) => item.id === this._account?.id) || null;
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
    this._note = el("p", { class: "error note", role: "alert" });
    // Na początku konto, z którego ktoś patrzy
    this._account ||= this._accounts.find((item) => item.id === this._client.state.user.id) || this._accounts[0] || null;
    this._list = sections([
      { id: "accounts", name: t("secAccounts"), body: this._account ? [this._who(), this._access()] : [] },
      { id: "channels", name: t("secChannels"), body: [this._channels()] },
      { id: "talks", name: t("secTalks"), body: [this._alarm(), this._direct()] },
      { id: "history", name: t("history"), body: [this._history()] },
      { id: "integration", name: t("secIntegration"), body: [this._copiesCard(), el("div", { class: "sec", style: "margin-top:16px" }, this._usageCard())] },
    ], { open: this._open, onopen: (id) => { this._open = id; } });
    this._states();
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, this._note, this._list.root));
  }

  // Krótki stan pod nazwą sekcji
  _states() {
    const { settings } = this, pl = W.locale() === "pl", say = this._list?.status;
    if (!say || !settings) return;
    const count = (n, one, few, many) => `${n} ${n === 1 ? one : pl && n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many}`;
    const hidden = this._accounts.filter((item) => settings.hidden_accounts.includes(item.id)).length;
    const channels = this._client.state.convs.filter((conv) => !conv.private && conv.writable), region = channels.filter((conv) => conv.region).length;
    say("accounts", `${count(this._accounts.length, t("stAccount"), t("stAccounts"), t("stAccountsMany"))}${hidden ? `, ${t("stHidden")}: ${hidden}` : ""}`);
    say("channels", `${count(channels.length, t("stChannel"), t("stChannels"), t("stChannelsMany"))}${region ? `, ${t("stRegion")}: ${region}` : ""}`);
    say("talks", `${settings.alarm ? `${t("stAlarm")}: ${settings.alarm}` : t("stNoAlarm")}, ${count(settings.tries, t("stTry"), t("stTries"), t("stTriesMany"))}`);
    say("history", count(settings.months, t("stMonth"), t("stMonths"), t("stMonthsMany")));
    const version = new URL(import.meta.url).searchParams.get("v");
    say("integration", version ? `${t("copyVersion")} ${version}` : "");
  }

  // Liczy się dopiero, gdy ktoś otworzy ten dział
  _usageCard() {
    const pl = W.locale() === "pl", box = el("div");
    import(`./stan.js${V}`).then(({ card, tools }) => {
      const { number, at, size, unit } = tools(pl);
      box.replaceChildren(card({ pl, ha: this._client.hass.config?.version || "?", load: () => this._client.call("usage"), extra: (state) => [
        [t("usMessages"), `${number(state.messages)} (${number(state.chats)} ${unit(state.chats, t("usChat"), t("usChats"), t("usChatsMany"))})`],
        [t("usPackets"), `${number(state.packets / Math.max(1 / 60, state.uptime / 3600))} ${t("usHour")}`],
        [t("usRelays"), `${t("usHeard")} ${number(state.heard)}, ${t("usFromMap")} ${number(state.map)}`],
        [t("usMap"), `${at(state.at)}${state.at && state.map_size ? `, ${size(state.map_size)}` : ""}`],
      ] }));
    }, () => {});
    return box;
  }

  _who() {
    const hidden = this.settings.hidden_accounts, count = this._accounts.filter((item) => hidden.includes(item.id)).length;
    const shown = this._accounts.filter((item) => this._all || item === this._account || !hidden.includes(item.id));
    const chip = (item, name) => el("button", { class: "chip", type: "button", "aria-pressed": String(item === this._account), onclick: () => { this._account = item; this._draw(); } }, name);
    return el("div", { class: "pills" }, shown.map((item) => chip(item, item.name)),
      count > 0 && el("button", { class: "link", type: "button", onclick: () => { this._all = !this._all; this._draw(); } }, this._all ? t("lessAccounts") : `${t("moreAccounts")} (${count})`));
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
    const hide = async () => {
      await this._save({ hidden_accounts: isHidden ? hidden.filter((id) => id !== account.id) : [...hidden, account.id] });
      if (!isHidden && !this._all) this._account = null;
      this._draw();
    };
    return el("section", { class: "card" },
      W.part(t("sPermissions"), account.admin ? el("p", { class: "muted" }, t("adminAll")) : el("div", { class: "lines" }, channels.map((conv) => {
        const on = account.channels.includes(conv.name);
        return el("label", { class: "row" }, el("span", {}, conv.name, conv.public && el("span", { class: "muted" }, el("br"), t("everyone"))),
          el("input", { type: "checkbox", class: "sw", checked: on, onchange: (ev) => change({ channels: ev.target.checked ? [...account.channels, conv.name] : account.channels.filter((name) => name !== conv.name) }) }));
      })),
      !account.admin && el("p", { class: "muted" }, t("accessHelp"))),
      W.part(t("sign"), el("input", { class: "field", "aria-label": t("sign"), value: account.signature, maxLength: 30, placeholder: t("noSign"), oninput: (ev) => show(ev.target.value.trim()), onchange: (ev) => change({ signature: ev.target.value.trim() }) }), el("p", { class: "muted" }, `${t("signHelp")} ${t("receiver")}: `, preview)),
      // Dopiero przy kilku węzłach jest co wybierać
      this._client.state.nodes.length > 1 && W.part(t("accountNode"), el("select", { class: "field", "aria-label": t("accountNode"), onchange: (ev) => change({ node: ev.target.value }) },
        [["", t("anyNode")], ...this._client.state.nodes.map((node) => [node.tag, node.name])].map(([tag, name]) => el("option", { value: tag, selected: tag === (account.node || "") }, name))), el("span", { class: "muted" }, t("accountNodeHelp"))),
      W.part(t("sPhone"), el("select", { class: "field", "aria-label": t("phone"), onchange: async (ev) => { await change({ phone: ev.target.value }); this._draw(); } },
        [{ id: "", name: t("noPhone") }, ...this._phones, ...(account.phone && !this._phones.some((item) => item.id === account.phone) ? [{ id: account.phone, name: `${account.phone.slice(11).replaceAll("_", " ")} (${t("phoneGone")})` }] : [])].map(({ id, name }) => el("option", { value: id, selected: id === (account.phone || "") }, name))),
        el("p", { class: "muted" }, t(!account.phone ? "phoneNone" : account.id === this._client.state.user.id ? "phoneOwn" : "phoneHelp").replaceAll("%", account.name)),
        account.phone && account.id === this._client.state.user.id && el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => this.dispatchEvent(new CustomEvent("mesh-radio-chat-notify", { bubbles: true, composed: true })) }, t("phoneSet"))),
      this._accounts.length > 1 && W.part(null, el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: hide }, t(isHidden ? "unhideAccount" : "hideAccount")), el("p", { class: "muted" }, t("hideHelp"))));
  }

  _region(value, label, save) {
    return el("input", { class: "field", value, placeholder: t("noRegion"), "aria-label": label, maxLength: 30, onchange: (ev) => save(ev.target.value.trim().replace(/^#/, "").toLowerCase()) });
  }

  _channels() {
    const { settings } = this;
    const channels = this._client.state.convs.filter((conv) => !conv.private && conv.writable);
    return el("section", { class: "card" }, el("h2", {}, t("regionsTitle")), el("p", { class: "muted" }, t("regionHelp")),
      el("div", { class: "lines" }, channels.map((conv) => el("div", { class: "channel" }, el("span", {}, conv.name),
        this._region(conv.region, `${t("region")}: ${conv.name}`, (region) => this._save({ regions: { ...settings.regions, [conv.name]: region } })),
        el("label", { title: t("smallHelp") }, el("input", { type: "checkbox", checked: conv.small, onchange: (ev) => this._save({ small: ev.target.checked ? [...settings.small, conv.name] : settings.small.filter((item) => item !== conv.name) }) }), t("small")),
        el("button", { class: "link", type: "button", "aria-label": `${t("chRemove")}: ${conv.name}`, onclick: (ev) => this._drop(ev.currentTarget, conv) }, t("chRemove"))))),
      W.part(t("defaultRegion"), this._region(settings.default_region, t("defaultRegion"), (region) => this._save({ default_region: region }))),
      W.part(t("sNewChannel"), this._newChannel(), el("p", { class: "muted" }, t("channelsHelp"))));
  }

  // Błąd widać od razu przy polu, a nie dopiero po odmowie węzła
  _newChannel() {
    const box = el("div", { class: "stack", style: "gap:10px" });
    const draw = (secret) => {
      const label = t(secret ? "chName" : "channelName");
      const name = el("input", { class: "field", placeholder: label, "aria-label": label, maxLength: 31, autocomplete: "off", oninput: () => check() });
      // Klucz jest tylko w tym polu i znika zaraz po wysłaniu
      const key = secret && el("input", { class: "field", type: "password", placeholder: t("chKey"), "aria-label": t("chKey"), maxLength: 48, autocomplete: "new-password", spellcheck: false, oninput: () => check() });
      const aboutName = el("p", { class: "muted", role: "status" }), aboutKey = secret && el("p", { class: "muted", role: "status" }), refused = el("p", { class: "error", role: "alert" });
      const say = (node, text, bad) => { node.textContent = text; node.className = bad ? "error" : "muted"; };
      const add = el("button", { class: "b", type: "button", onclick: async () => {
        const data = { action: "add_channel", name: check().name, ...(secret && { secret: key.value }) };
        if (key) key.value = "";
        add.disabled = true;
        try {
          await this._client.call("node", data);
          name.value = "";
          check();
          add.textContent = `${t("add")} ✓`;
          if (this._missed) this._load();
        } catch (err) { check(); refused.textContent = W.problem(err); }
      } }, t("add"));
      const check = () => {
        const found = newChannel(name.value, key ? key.value : null, this._client.state);
        add.disabled = !found.ok;
        add.textContent = t("add");
        refused.textContent = "";
        say(aboutName, ...found.aboutName);
        if (key) say(aboutKey, ...found.aboutKey);
        return found;
      };
      this._writing = () => !!(name.value || key?.value || refused.textContent);
      box.replaceChildren(el("div", { class: "pills" }, [false, true].map((kind) => el("button", { class: "chip", type: "button", "aria-pressed": String(kind === secret), onclick: () => draw(kind) }, t(kind ? "chSecret" : "chPublic")))),
        ...(secret ? [name, aboutName, el("div", { class: "add" }, key, add), aboutKey] : [el("div", { class: "add" }, name, add), aboutName]), refused, el("p", { class: "muted" }, t(secret ? "chKeyHelp" : "chPublicHelp")));
      check();
    };
    draw(false);
    return box;
  }

  // Pytanie pod kanałem, bo usunięcia prywatnego nie da się cofnąć bez klucza
  _drop(button, conv) {
    const row = button.closest(".channel"), open = row.nextElementSibling?.classList.contains("drop");
    this.shadowRoot.querySelectorAll(".drop").forEach((item) => item.remove());
    if (open) return;
    const history = el("input", { type: "checkbox" });
    const remove = el("button", { class: "b danger", type: "button", onclick: async () => {
      remove.disabled = true;
      try {
        // Kanał może być w kilku węzłach
        for (const node of conv.nodes) await this._client.call("node", { action: "remove_channel", name: conv.name, node, history: history.checked });
        this._message("");
        row.nextElementSibling?.classList.contains("drop") && row.nextElementSibling.remove();
        if (this._missed) this._load();
      } catch (err) { this._message(W.problem(err)); remove.disabled = false; }
    } }, `${t("chRemoveSure")}: ${conv.name}`);
    row.after(el("div", { class: "drop" }, el("p", {}, t(conv.public ? "chGone" : "chGoneSecret")), el("label", {}, history, ` ${t("chHistory")}`),
      el("div", { class: "pills" }, remove, el("button", { class: "b", type: "button", onclick: (ev) => ev.currentTarget.closest(".drop").remove() }, t("cancel")))));
  }

  _alarm() {
    const { settings } = this;
    const names = [...new Set([...this._client.state.convs.filter((conv) => !conv.private).map((conv) => conv.name), settings.alarm].filter(Boolean))];
    return el("section", { class: "card" }, el("h2", {}, t("alarm")),
      el("select", { class: "field", "aria-label": t("alarm"), onchange: (ev) => this._save({ alarm: ev.target.value }) }, ["", ...names].map((name) => el("option", { value: name, selected: name === settings.alarm }, name || t("none")))),
      this._slider("alarm_hours", t("alarmHours"), t("hours"), 1, 72, 1, 24));
  }

  _copiesCard() {
    const box = el("div", { class: "stack", style: "gap:8px" });
    const draw = (copies) => box.replaceChildren(...(copies.length ? copies.map(({ version, at }) => {
      const name = `${version ? `${t("copyVersion")} ${version}` : t("copyEarlier")}, ${W.when(at)}${W.sameDay(at, Date.now() / 1000) ? "" : ` ${W.clock(at)}`}`;
      let sure = false;
      return el("div", { class: "row" }, el("span", {}, name), el("button", { class: "b", type: "button", onclick: async (ev) => {
        if (!sure) { sure = true; ev.currentTarget.textContent = t("copySure"); return; }
        try { draw(await this._client.call("restore", { at })); this._message(""); await this._load(); } catch (err) { this._message(W.problem(err)); }
      } }, t("copyRestore")));
    }) : [el("p", { class: "muted" }, t("copyNone"))]));
    this._client.call("copies").then(draw, (err) => { box.textContent = W.problem(err); });
    return el("section", { class: "card" }, el("h2", {}, t("copies")), el("p", { class: "muted" }, t("copiesHelp")), box);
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

  _direct() {
    return el("section", { class: "card" }, el("h2", {}, t("directTitle")),
      this._slider("tries", t("tries"), "", 1, 3, 1, 3), el("p", { class: "muted" }, t("triesHelp")),
      el("label", { class: "row" }, el("span", {}, t("merge")), el("input", { type: "checkbox", class: "sw", checked: this.settings.merge, onchange: (ev) => this._save({ merge: ev.target.checked }) })),
      el("p", { class: "muted" }, t("mergeHelp")));
  }

  _history() {
    return el("section", { class: "card" },
      this._slider("months", t("months"), t("monthsUnit"), 1, 24, 1, 6),
      // Jedna skala, żeby różnice było widać po samym położeniu suwaków
      W.part(t("limits"), el("div", { class: "split" }, [["limit", "limit", 200], ["limit_small", "limitSmall", 100], ["limit_direct", "limitDirect", 1000]].map(([key, label, normal]) => this._slider(key, t(label), "", 50, 1000, 50, normal)))),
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
