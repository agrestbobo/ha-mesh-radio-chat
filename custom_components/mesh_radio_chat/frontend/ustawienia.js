// Zakładka „Ustawienia”, tylko dla administratora. Każda zmiana zapisuje się od razu.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { sections, SECTIONS_CSS } = await import(`./sekcje.js${V}`);
const { plot, past, scale } = await import(`./wykres.js${V}`);
const { t, el } = W;

const CSS = `
.note:not(:empty){position:sticky;top:8px;z-index:3;margin:0 0 12px;padding:12px 14px;border-radius:12px;border:1px solid currentColor;background:var(--card-background-color)}${W.CSS}${W.PAGE}
.danger{color:var(--st-bad)}
main{display:block}.secs>.in:has(>.card~div)>.askrow{top:calc(23px + var(--secs-drop,0px))!important;right:27px!important}.secs.tight>.in:has(>.card~div)>.askrow{top:calc(11px + var(--secs-drop,0px))!important;right:20px!important}.card>.sec:first-child{border:0;padding-top:0;margin-top:0}.in>.pills{align-items:center;margin-bottom:16px}.error:not(:empty){margin-bottom:12px}
${SECTIONS_CSS}
.ng{border:1px solid var(--divider-color);border-radius:10px;padding:8px 12px;margin-top:10px}.ng>.lines{margin-top:6px;border-top:1px solid var(--divider-color)}.ng>.shut{opacity:.55}
/* „?” na pasku pierwszej ramki, także gdy ramki dorysują się później */
.secs>.in:has(>.framed)>.askrow{position:absolute;top:calc(23px + var(--secs-drop,0px));right:27px;padding:0;z-index:1}.secs>.in:has(>.framed)>.askrow b{display:none}.secs.tight>.in:has(>.framed)>.askrow{top:calc(11px + var(--secs-drop,0px));right:20px}.framed .st-box{margin-top:0}.framed>.stack{margin-top:0}.left{display:flex;gap:8px;flex:none}.left .b{min-width:84px}.danger.b{border-color:currentColor}@media(max-width:599px){.left{flex-direction:column}}.framed .find{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px}`;

// Jeden wspólny wykres: linie przekaźników na tle progów, pod nim szum tła, na końcu legenda od najsilniejszego
const COLORS = ["#2196f3", "#ba68c8", "#ff7043", "#00bcd4", "#90a4ae"], NOISE = "#e9b949";
const signed = (value) => `${W.decimal(Math.round(value * 10) / 10)} dB`;
const middle = (values) => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];

// Od kiedy szum jest wyraźnie wyższy niż zwykle. Zwykle to najcichsza ćwiartka, bo zakłócenia bywają codziennie
export const disturbed = (noise) => {
  if (noise.length < 24) return null;
  const quiet = [...noise].map(([, value]) => value).sort((a, b) => a - b)[Math.floor(noise.length / 4)];
  if (middle(noise.slice(-3).map(([, value]) => value)) - quiet <= 6) return null;
  let index = noise.length - 1;
  while (index > 0 && noise[index - 1][1] - quiet > 6) index -= 1;
  return noise[index][0] - noise[index][2] / 2;
};

export const relayRows = (found, hours, state = window.meshRadioChat?.state, tag, noise = []) => {
  const levels = W.signalLevels(state, tag), minus = (value) => W.decimal(value), now = Date.now() / 1000;
  if (!found.length) return [el("p", { class: "muted" }, t("noRelays"))];
  const rows = [...found].sort((a, b) => b.snr - a.snr), values = rows.flatMap((row) => row.points.map(([, value]) => value));
  const stamp = (sec) => `${W.when(sec)}${W.when(sec) === W.clock(sec) ? "" : ` ${W.clock(sec)}`}`;
  const panels = [{ height: 230, unit: "dB", ticks: scale(Math.min(-10, ...values), Math.max(10, ...values), 5), levels: levels.map((value, index) => [value, W.SIGNAL[index]]), series: rows.map((row, n) => ({ name: row.name, color: COLORS[n], points: row.points })) }];
  if (noise.length > 1) panels.push({ name: t("noise"), help: t("noiseHelp"), height: 104, unit: "dBm", digits: 0, ticks: scale(Math.min(...noise.map(([, value]) => value)), Math.max(...noise.map(([, value]) => value)), 2), series: [{ name: t("noise").toLowerCase(), color: NOISE, points: noise }] });
  const loud = hours <= 24 && disturbed(noise);
  return [plot({ panels, from: now - hours * 3600, to: now, label: t("snr") }),
    loud && el("p", { class: "loud" }, `${t("noiseLoud")} ${W.clock(loud)}.`),
    el("div", { class: "relays" }, rows.map((row, n) => {
      const last = row.last || row.points.at(-1)[0], lost = now - last > 2700;
      return el("div", {}, el("i", { style: `background:${COLORS[n]}` }), el("span", {}, el("b", {}, row.name), el("br"),
        el("span", { class: "muted" }, `${lost ? `${t("lastHeard")} ${stamp(last)}` : `${t("raNow").toLowerCase()} ${signed(row.points.at(-1)[1])}`} · ${t("average")} ${signed(row.snr)} · ${t("packets")}: ${row.packets}`)));
    })),
    el("div", { class: "relays muted" }, el("span", {}, t(hours <= 24 ? "snrQuarter" : "snrHourly")), W.SIGNAL.map((color, index) => el("div", {}, el("i", { class: "dash", style: `background:${color}` }), el("span", {}, `${index < 3 ? `${t("sigUp")} ${minus(levels[index])}` : `${t("sigDown")} ${minus(levels[2])}`} dB: ${t(`sig${index}`)}${index === 3 ? `, ${t("sigLoss")}` : ""}`))))].filter(Boolean);
};

// Szum tła węzła z historii Home Assistanta. Gdy jej nie ma, wykres zostaje bez szumu
export const noiseOf = async (client, tag, hours) => {
  const entity = client.state.nodes.find((node) => node.tag === tag)?.entities?.noise_floor, now = Date.now() / 1000;
  try { return (entity && (await past(client.hass, [entity], now - hours * 3600, now))[entity]) || []; } catch (err) { return []; }
};

class Settings extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  // Dział, który ma być od razu otwarty
  set open(id) { this._open = id; }

  setup(client) {
    this._client = client;
    if (this.isConnected) this._start();
  }

  connectedCallback() { if (this._client) this._start(); }
  disconnectedCallback() { this._stop?.(); this._stop = null; }

  _start() {
    this._stop ||= this._client.listen((event) => {
      if (event.type === "forward") { this._forward?.event(event.rules); return; }
      if (event.type === "queue") { this._queue?.event(event); return; }
      // Nie przerysowujemy pod palcami osoby, która właśnie coś wpisuje
      if (event.type !== "state") return;
      if (!this.shadowRoot.activeElement?.matches("input:not([type=checkbox]),select")) this._load();
      else this._states();
    });
    this._load();
  }

  async _load() {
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
      { id: "talks", name: t("secTalks"), body: [this._alarm(), this._direct(), this._small()] },
      { id: "queue", name: t("quTitle"), body: [this._queueCard()] },
      ...(W.netsIn(this._client.state).length > 1 ? [{ id: "forward", name: t("fwTitle"), body: [this._forwardCard()] }] : []),
      { id: "history", name: t("history"), body: [this._history()] },
      { id: "integration", name: t("secIntegration"), body: [this._copiesCard(), el("div", { style: "margin-top:16px" }, this._usageCard())] },
    ], { open: this._open, onopen: (id) => { this._open = id; this._queue?.unfold(false); if (id === "history") this._loadLeft(); }, ask: W.ask("settings") });
    if (this._open === "history") this._loadLeft();
    this._states();
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("main", {}, this._note, this._list.root));
  }

  // Krótki stan pod nazwą sekcji
  _states() {
    if (this._told) this._list?.status("queue", this._told);
    if (this._toldForward) this._list?.status("forward", this._toldForward);
    const { settings } = this, pl = W.locale() === "pl", say = this._list?.status;
    if (!say || !settings) return;
    const count = (n, one, few, many) => `${n} ${n === 1 ? one : pl && n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many}`;
    const hidden = this._accounts.filter((item) => settings.hidden_accounts.includes(item.id)).length;
    say("accounts", `${count(this._accounts.length, t("stAccount"), t("stAccounts"), t("stAccountsMany"))}${hidden ? `, ${t("stHidden")}: ${hidden}` : ""}`);
    say("talks", `${settings.alarm ? `${t("stAlarm")}: ${settings.alarm}` : t("stNoAlarm")}, ${count(settings.tries, t("stTry"), t("stTries"), t("stTriesMany"))}`);
    say("history", count(settings.months, t("stMonth"), t("stMonths"), t("stMonthsMany")));
    const version = new URL(import.meta.url).searchParams.get("v");
    say("integration", version ? `${t("copyVersion")} ${version}` : "");
  }

  _forwardCard() {
    const box = el("div", { class: "framed" });
    import(`./przekaz.js${V}`).then(async ({ Przekaz }) => {
      this._forward ??= new Przekaz({ client: this._client, save: (change) => this._save(change), told: (text) => { this._toldForward = text; this._list?.status("forward", text); } });
      box.replaceChildren(this._forward.root);
      this._forward.draw();
      await this._forward.load();
    }, () => {});
    return box;
  }

  _queueCard() {
    // Ramki rysują się później, więc miejsce na „?” na pierwszym pasku trzeba zapowiedzieć
    const box = el("div", { class: "framed" });
    import(`./kolejka.js${V}`).then(async ({ Kolejka, QUEUE_CSS }) => {
      this._queue ??= new Kolejka({ client: this._client, save: (change) => this._save(change), told: (text) => { this._told = text; this._list?.status("queue", text); } });
      box.replaceChildren(el("style", {}, QUEUE_CSS), this._queue.root);
      if (this._queue.data) this._queue.draw(); else await this._queue.load();
    }, () => {});
    return box;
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
    const line = (conv, shut = false) => {
      const ref = W.refOf(conv), on = account.channels.includes(ref);
      return el("label", { class: "row" }, el("span", {}, conv.name, conv.public && el("span", { class: "muted" }, el("br"), t("everyone"))),
        el("input", { type: "checkbox", class: "sw", checked: on, disabled: shut, onchange: (ev) => change({ channels: ev.target.checked ? [...account.channels, ref] : account.channels.filter((name) => name !== ref) }) }));
    };
    // Przy kilku sieciach każda ma własną ramkę i jeden przełącznik na całość. Ukrytą widać też wtedy, gdy została jedna
    const off = account.nets_off || [], nets = W.netsIn(this._client.state), grouped = nets.length > 1 || nets.some((net) => off.includes(net));
    const group = (net) => {
      const shut = off.includes(net), name = W.NETS[net], mine = channels.filter((conv) => W.netOf(conv.id) === net);
      return el("div", { class: "ng", role: "group", "aria-label": name },
        el("label", { class: "row" }, el("span", {}, el("span", { class: `net ${net}` }, name), el("span", { class: "muted" }, el("br"), t(shut ? "netShut" : "netShown"))),
          el("input", { type: "checkbox", class: "sw", "aria-label": `${t("netWhole")}: ${name}`, checked: !shut, onchange: async (ev) => { await change({ nets_off: ev.target.checked ? off.filter((item) => item !== net) : [...off, net] }); this._draw(); } })),
        mine.length > 0 && el("div", { class: `lines${shut ? " shut" : ""}` }, mine.map((conv) => line(conv, shut))));
    };
    return el("section", { class: "card" },
      W.part(t("sPermissions"), account.admin ? el("p", { class: "muted" }, t("adminAll")) : grouped ? nets.map(group) : el("div", { class: "lines" }, channels.map((conv) => line(conv))),
      !account.admin && el("p", { class: "muted" }, t("accessHelp"))),
      W.part(t("sign"), el("input", { class: "field", "aria-label": t("sign"), value: account.signature, maxLength: 30, placeholder: t("noSign"), oninput: (ev) => show(ev.target.value.trim()), onchange: (ev) => change({ signature: ev.target.value.trim() }) }), el("p", { class: "muted" }, `${t("signHelp")} ${t("receiver")}: `, preview)),
      // Dopiero przy kilku węzłach jest co wybierać
      this._client.state.nodes.length > 1 && W.part(t("accountNode"), el("select", { class: "field", "aria-label": t("accountNode"), onchange: (ev) => change({ node: ev.target.value }) },
        [["", t("anyNode")], ...this._client.state.nodes.map((node) => [node.tag, W.nodeLabel(this._client.state, node.tag)])].map(([tag, name]) => el("option", { value: tag, selected: tag === (account.node || "") }, name))), el("span", { class: "muted" }, t("accountNodeHelp"))),
      W.part(t("sPhone"), el("select", { class: "field", "aria-label": t("phone"), onchange: async (ev) => { await change({ phone: ev.target.value }); this._draw(); } },
        [{ id: "", name: t("noPhone") }, ...this._phones, ...(account.phone && !this._phones.some((item) => item.id === account.phone) ? [{ id: account.phone, name: `${account.phone.slice(11).replaceAll("_", " ")} (${t("phoneGone")})` }] : [])].map(({ id, name }) => el("option", { value: id, selected: id === (account.phone || "") }, name))),
        el("p", { class: "muted" }, t(!account.phone ? "phoneNone" : account.id === this._client.state.user.id ? "phoneOwn" : "phoneHelp").replaceAll("%", account.name)),
        account.phone && account.id === this._client.state.user.id && el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: () => this.dispatchEvent(new CustomEvent("mesh-radio-chat-notify", { bubbles: true, composed: true })) }, t("phoneSet"))),
      this._accounts.length > 1 && W.part(null, el("button", { class: "link", type: "button", style: "align-self:flex-start", onclick: hide }, t(isHidden ? "unhideAccount" : "hideAccount")), el("p", { class: "muted" }, t("hideHelp"))));
  }

  _alarm() {
    const { settings } = this;
    const { state } = this._client, names = new Map(state.convs.filter((conv) => !conv.private).map((conv) => [W.refOf(conv), W.fullName(state, conv)]));
    // Kanał usunięty z węzła zostaje na liście, dopóki ktoś nie wybierze innego
    if (settings.alarm && !names.has(settings.alarm)) names.set(settings.alarm, settings.alarm);
    return el("section", { class: "card" }, el("h2", {}, t("alarm")),
      el("select", { class: "field", "aria-label": t("alarm"), onchange: (ev) => this._save({ alarm: ev.target.value }) }, [["", t("none")], ...names].map(([ref, name]) => el("option", { value: ref, selected: ref === settings.alarm }, name))),
      this._slider("alarm_hours", t("alarmHours"), t("hours"), 1, 72, 1, 24));
  }

  // Kanały, na których dużo się dzieje. To dotyczy czatu, a nie węzła
  _small() {
    const { settings } = this, channels = this._client.state.convs.filter((conv) => !conv.private && conv.writable);
    return el("section", { class: "card" }, el("h2", {}, t("smallTitle")), el("p", { class: "muted" }, t("smallHelp")),
      el("div", { class: "lines" }, channels.map((conv) => el("label", { class: "row" }, el("span", {}, W.fullName(this._client.state, conv)), el("input", { type: "checkbox", class: "sw", "aria-label": `${t("smallTitle")}: ${W.fullName(this._client.state, conv)}`, checked: conv.small, onchange: (ev) => this._save({ small: ev.target.checked ? [...settings.small, W.refOf(conv)] : settings.small.filter((item) => item !== W.refOf(conv)) }) })))));
  }

  _copiesCard() {
    const box = el("div", { class: "stack", style: "gap:8px", "data-framed": "" });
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

  // Rozmowy bez węzła i dane po usuniętych urządzeniach. Ramki są tylko wtedy, gdy jest co pokazać
  async _loadLeft() {
    try { this._drawLeft(await this._client.call("leftovers")); } catch (err) { this._message(W.problem(err)); }
  }

  _drawLeft({ talks, things }) {
    const drop = (name, run) => {
      let sure = false;
      return el("button", { class: "b", type: "button", "aria-label": `${t("lfDrop")}: ${name}`, onclick: async ({ currentTarget: button }) => {
        if (!sure) { sure = true; button.textContent = t("lfSure"); button.ariaLabel = `${t("lfSure")} ${name}`; button.classList.add("danger"); return; }
        button.disabled = true;
        try { await run(); this._message(""); } catch (err) { this._message(W.problem(err)); this._loadLeft(); }
      } }, t("lfDrop"));
    };
    const line = (name, badge, about, ...acts) => el("div", { class: "row" }, el("div", {}, el("b", {}, name), " ", badge, el("div", { class: "muted" }, about.filter(Boolean).join(" · "))), el("div", { class: "left" }, acts));
    const day = (at) => at && `${t("lfLast")} ${W.when(at)}`;
    this._left.replaceChildren(...[
      talks.length && W.part(t("lfTalks"), el("p", { class: "muted" }, t("lfTalksHelp")), el("div", { class: "lines" }, talks.map((row) => line(row.name, W.netBadge(row.conv), [t(`lf_${row.why}`), `${t("lfCount")}: ${row.count}`, day(row.last)],
        el("button", { class: "b", type: "button", "aria-label": `${t("lfOpen")}: ${row.name}`, onclick: () => this._read(row) }, t("lfOpen")),
        drop(row.name, async () => { await this._client.call("forget", { conv: row.conv }); this._client.extra.delete(row.conv); this._client.cache.delete(row.conv); await this._loadLeft(); }))))),
      things.length && W.part(t("lfThings"), el("p", { class: "muted" }, t("lfThingsHelp")), el("div", { class: "lines" }, things.map((row) => line(row.name, null, [t(row.kind === "node" ? "lfNode" : "lfRelay"), row.name !== row.id && row.id, row.at && `${t("lfData")} ${W.when(row.at)}`],
        drop(row.name, async () => this._drawLeft(await this._client.call("leftover_drop", { kind: row.kind, ident: row.id }))))))),
    ].filter(Boolean));
  }

  // Tylko do czytania: na liście rozmów jej nie ma, więc strona musi ją dostać stąd
  _read({ conv, name, why, last }) {
    this._client.extra.set(conv, { id: conv, name, why, private: conv.slice(2, 5) === ":d:", writable: false, nodes: [], limit: 160, unread: 0, since: last, last: null });
    this.dispatchEvent(new CustomEvent("mesh-radio-chat-read", { bubbles: true, composed: true, detail: { conv } }));
  }

  _history() {
    this._left ||= el("div", { class: "stack", style: "gap:12px" });
    return el("div", { class: "framed" }, el("div", { class: "stack", style: "gap:12px" },
      W.part(t("keepTitle"), this._slider("months", t("months"), t("monthsUnit"), 1, 24, 1, 6), el("p", { class: "muted" }, t("historyHelp"))),
      // Jedna skala, żeby różnice było widać po samym położeniu suwaków
      W.part(t("limits"), el("div", { class: "split" }, [["limit", "limit", 200], ["limit_small", "limitSmall", 100], ["limit_direct", "limitDirect", 1000]].map(([key, label, normal]) => this._slider(key, t(label), "", 50, 1000, 50, normal)))), this._left));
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
