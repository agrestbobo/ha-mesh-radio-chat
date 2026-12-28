// Widok „Czat radiowy” w menu bocznym.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
await import(`./rozmowa.js${V}`);
await import(`./ustawienia.js${V}`);
await import(`./wezel.js${V}`);
await import(`./bot.js${V}`);
const { t, el } = W;
const TOUCH = ["pointerdown", "keydown", "input"];
const LOADED = new URLSearchParams(V).get("v");

const CSS = `${W.CSS}
:host{display:flex;flex-direction:column;height:100vh;height:calc(100dvh - var(--safe-area-inset-top,0px) - var(--safe-area-inset-bottom,0px));background:var(--primary-background-color)}
header{flex:none;display:flex;flex-wrap:wrap;align-items:center;gap:0 12px;min-height:56px;padding:0 12px;background:var(--app-header-background-color,var(--primary-color));color:var(--app-header-text-color,#fff)}
h1{font-size:20px;font-weight:400;margin:0 8px 0 4px}.menu{background:none;border:0;padding:8px;min-width:44px;min-height:44px}
nav{display:flex;flex:1;align-self:stretch}nav button{background:none;border:0;border-bottom:3px solid transparent;border-top:3px solid transparent;padding:0 16px;font-size:14px;font-weight:500;opacity:.8;min-height:48px}.todo{display:inline-block;width:9px;height:9px;border-radius:50%;margin-left:6px;vertical-align:1px;background:#e53935;box-shadow:0 0 0 1.5px #fff}nav button[aria-selected=true]{opacity:1;border-bottom-color:currentColor}
.node{display:flex;align-items:center;gap:8px;font-size:14px}.dot{width:10px;height:10px;border-radius:50%;background:var(--error-color,#c62828)}.dot.on{background:var(--success-color,#43a047)}
.body{flex:1;min-height:0;display:flex}.scroll{flex:1;overflow-y:auto}
aside{width:340px;flex:none;display:flex;flex-direction:column;gap:10px;padding:14px;overflow-y:auto;border-right:1px solid var(--divider-color)}
section.talk{flex:1;min-width:0;display:flex;flex-direction:column;min-height:0}mesh-radio-chat-conversation{flex:1}
.head{display:flex;align-items:center;gap:10px;padding:10px 16px;border-bottom:1px solid var(--divider-color)}.head div{flex:1;min-width:0}h2{margin:0;font-size:18px;font-weight:500;overflow-wrap:anywhere}
.filters{display:flex;gap:6px}.filters .chip{flex:1;min-height:44px;padding:0 6px;font-weight:500}
.seek{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}.dates{display:grid;grid-template-columns:1fr 1fr;gap:8px}.dates label{display:flex;flex-direction:column;gap:2px;font-size:13px;color:var(--secondary-text-color);min-width:0}.dates .field{width:100%;min-width:0;color:var(--primary-text-color)}
.items{display:flex;flex-direction:column;gap:6px}
.group{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:40px}.group:not(:first-child){margin-top:4px}.fold{display:flex;align-items:center;gap:8px;background:none;border:0;padding:8px 0;font-size:14px;font-weight:500;color:var(--secondary-text-color)}.fold:disabled{opacity:1}.item[draggable=true]{cursor:grab}.item.over{border-color:var(--primary-color);border-style:dashed}
.item{text-align:left;background:var(--ha-card-background,var(--card-background-color));border:1px solid var(--divider-color);border-radius:12px;padding:10px 14px;display:flex;flex-direction:column;gap:4px;width:100%;min-height:44px;justify-content:center}
.item[aria-current=true]{border-color:var(--primary-color)}.item.alarm{background:var(--c-alarm);color:var(--c-alarm-text)}.item.alarm .muted{color:inherit}
.top{display:flex;align-items:center;gap:8px;width:100%}.kind{display:flex;flex:none;color:var(--secondary-text-color)}.kind svg{width:18px;height:18px;fill:currentColor}.alarm .kind{color:inherit}.top b{font-weight:500;overflow-wrap:anywhere}.unread .top b{font-weight:700}.top time{margin-left:auto;font-size:13px;color:var(--secondary-text-color);flex:none}.alarm .top time{color:inherit}
.preview{font-size:14px;line-height:1.4;color:var(--secondary-text-color);overflow-wrap:anywhere}.alarm .preview{color:inherit}
.center{margin:auto;padding:24px;max-width:420px;text-align:center;line-height:1.5}
.prefs{padding:12px 16px;border-bottom:1px solid var(--divider-color);background:var(--ha-card-background,var(--card-background-color));overflow-y:auto;max-height:70vh}.prefs .set{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:6px 32px;align-items:start}.prefs>.foot{display:flex;justify-content:flex-end;padding-top:12px}${W.PARTS_CSS}
.stack{display:flex;flex-direction:column;gap:4px;padding:6px 0}.pair{display:flex;gap:6px}select.field{width:auto}
input[type=color]{width:52px;height:36px;padding:3px;border:1px solid var(--divider-color);border-radius:8px;background:none;cursor:pointer}
.menu{display:none}.narrow .menu{display:block}.narrow aside{width:100%;border:0}.narrow .talk{display:none}.narrow.open aside{display:none}.narrow.open .talk{display:flex}.back{display:none}.narrow .back{display:block}
.narrow nav{order:9;flex:0 0 100%}.narrow nav{overflow-x:auto}.narrow nav button{flex:1 0 auto;padding:0 10px}.narrow h1{flex:1}.narrow.open header{display:none}
.own{border:2px solid var(--primary-color);flex:none}.own[aria-pressed=true]{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff))}.named{display:flex;flex:1;flex-direction:column;min-width:0;padding:6px 0}.narrow .named h1{flex:none;margin:0;line-height:1.2}.narrow .named .node{font-size:13px}.scroll:has(.man){padding:0}
.root{display:contents}
:host([embed]){height:100%;background:none}:host([embed]) header,:host([embed]) .few{display:none}`;

const icon = (path) => {
  const holder = el("span", { style: "display:flex" });
  // Tylko stałe rysunki z tego pliku
  holder.innerHTML = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
  return holder;
};

class Panel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "chat";
    this._back = () => this._fromAddress(true);
    this._moved = () => this._linked();
    this._touch = () => this._wait();
  }

  // Karta na dashboardzie: sam czat, bez nagłówka i zakładek. start: kanał startowy,
  // back: po ilu minutach bez dotykania do niego wrócić (0 = nigdy), write: gdzie wolno pisać (puste = wszędzie)
  set embed(value) {
    this._embed = value;
    this.toggleAttribute("embed", !!value);
    if (this._built) this._show(this._startId());
  }

  set narrow(value) { const changed = !!value !== !!this._narrow; this._narrow = value; this._layout(); if (changed && this._built) this._header(); }
  set hass(hass) {
    const first = !this._client;
    this._client = W.Client.get(hass);
    if (first && this.isConnected) this._start();
  }

  connectedCallback() {
    // Home Assistant tworzy widok, zanim ten plik się wczyta. Dane czekają wtedy obok setterów
    for (const key of ["narrow", "hass"]) {
      if (!Object.hasOwn(this, key)) continue;
      const value = this[key];
      delete this[key];
      this[key] = value;
    }
    if (this._client) this._start();
  }
  disconnectedCallback() {
    this._stop?.();
    this._stop = null;
    window.removeEventListener("popstate", this._back);
    window.removeEventListener("location-changed", this._moved);
    for (const type of TOUCH) this.removeEventListener(type, this._touch);
    this._width?.disconnect();
    clearTimeout(this._idle);
  }

  // Na wąskiej karcie początkiem jest lista
  _startId() { return this._narrow || !this._client.conv(this._embed.start) ? null : this._embed.start; }

  // Dotknięcie karty z nowymi wiadomościami podaje rozmowę w adresie. Adres zaraz czyścimy,
  // żeby po powrocie na tę zakładkę znów był kanał startowy
  _linked() {
    let id = null;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (err) { /* cudzy adres */ }
    if (!id || !this._built || !this._client.conv(id)) return false;
    history.replaceState(history.state, "", location.pathname + location.search);
    this._show(id);
    this._wait();
    return true;
  }

  _wait() {
    clearTimeout(this._idle);
    if (this._embed.back > 0) this._idle = setTimeout(() => { if (this._current !== this._startId()) this._show(this._startId()); }, this._embed.back * 60000);
  }

  _start() {
    if (this._stop) return;
    this._stop = this._client.listen((event) => this._event(event));
    if (this._embed) {
      const fit = (width) => {
        if (!width || width < 700 === !!this._narrow) return;
        this.narrow = width < 700;
        if (this._built) this._show(this._current ?? this._startId());
      };
      fit(this.getBoundingClientRect().width);
      this._width = new ResizeObserver(([entry]) => fit(entry.contentRect.width));
      this._width.observe(this);
      window.addEventListener("location-changed", this._moved);
      for (const type of TOUCH) this.addEventListener(type, this._touch);
      if (this._built && !this._linked()) this._show(this._startId());
    } else window.addEventListener("popstate", this._back);
    if (this._client.state) this._event({ type: "state" });
    else this._message(t(this._client.failed ? "noNode" : "loading"));
  }

  _message(text) {
    this._built = false;
    this.shadowRoot.replaceChildren(el("style", {}, CSS), el("div", { class: "center" }, text));
  }

  _event(event) {
    if (event.type === "failed") { if (!this._client.state) this._message(t("noNode")); return; }
    const { state } = this._client;
    if (!state) return;
    // Strona otwarta przed aktualizacją ma stary skrypt, a serwer mówi już po nowemu
    const unsent = [...this._client.drafts.values()].some((text) => text.trim()); // niedokończona wiadomość by przepadła
    if (state.version && LOADED && state.version !== LOADED && !unsent) {
      this._message(t("stale"));
      this.shadowRoot.lastChild.append(el("button", { class: "b", type: "button", style: "margin-top:16px", onclick: () => (window.swiezaStrona || (() => location.reload()))() }, t("reload")));
      return;
    }
    W.applyColors(this, state.prefs);
    if (!this._built || this._admin !== state.user.admin) this._build();
    if (event.type === "state" || event.type === "prefs") this._header();
    this._items();
    if (this._current && !this._client.conv(this._current)) this._show(null);
  }

  _build() {
    const { state } = this._client;
    this._built = true;
    this._admin = state.user.admin;
    this._filter ??= state.prefs.filter;
    this._header1 = el("header");
    this._list = el("div", { class: "items" });
    this._filters = el("div", { class: "filters" });
    this._searchField = el("input", { class: "field", type: "search", placeholder: t("search"), "aria-label": t("search"), oninput: () => this._typing() });
    const date = (label) => el("input", { class: "field", type: "date", "aria-label": t(label), max: new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10), onchange: () => this._typing(true) });
    [this._from, this._to] = [date("dateFrom"), date("dateTo")];
    this._dates = el("div", { class: "dates", hidden: true }, el("label", {}, t("dateFrom"), this._from), el("label", {}, t("dateTo"), this._to));
    const days = el("button", { class: "chip", type: "button", "aria-expanded": "false", onclick: () => {
      this._dates.hidden = !this._dates.hidden;
      days.setAttribute("aria-expanded", String(!this._dates.hidden));
      if (this._dates.hidden && (this._from.value || this._to.value)) { this._from.value = this._to.value = ""; this._typing(true); }
    } }, t("dates"));
    this._seek = el("div", { class: "seek" }, this._searchField, days);
    this._people = el("div", { class: "items", hidden: true });
    this._name = el("h2");
    this._kind = el("span", { class: "muted" });
    this._mine = el("button", { class: "b own", type: "button", "aria-pressed": "false", onclick: () => { this._prefs.hidden = !this._prefs.hidden; this._mine.setAttribute("aria-pressed", String(!this._prefs.hidden)); this._drawPrefs(); } }, t("mine"));
    this._prefs = el("div", { class: "prefs", hidden: true });
    this._talk = document.createElement("mesh-radio-chat-conversation");
    this._pick = el("div", { class: "center muted" });
    this._head = el("div", { class: "head" }, el("button", { class: "menu back", type: "button", "aria-label": t("back"), onclick: () => this._go(null) }, icon("M19 12H5M11 6l-6 6 6 6")), el("div", {}, this._name, this._kind), !this._embed && this._mine);
    this._body = el("div", { class: "body" });
    this._chat = [
      el("aside", {}, this._filters, this._seek, this._dates, this._list, ...(this._embed ? [] : [
        el("button", { class: "b", type: "button", onclick: () => this._client.call("read").catch(() => {}) }, t("readAll")),
        state.user.admin && el("button", { class: "b", type: "button", onclick: () => this._togglePeople() }, t("newChat")), this._people])),
      el("section", { class: "talk" }, this._head, this._prefs, this._pick, this._talk),
    ];
    this._root = el("div", { class: "root" }, this._header1, this._body);
    this.shadowRoot.replaceChildren(el("style", {}, CSS), this._root);
    this._talk.setup(this._client, this._embed ? this._options = {} : { onWrite: (person) => this._writeTo(person), onMessages: (name) => this._showMessagesOf(name) });
    // Inna zakładka przygotowała tekst: wpisz go w pole, wysyła człowiek
    this._root.addEventListener("mesh-radio-chat-notify", () => { W.openPart("mine", "notify"); this._openMine(); });
    this._root.addEventListener("mesh-radio-chat-write", ({ detail }) => { this._switch("chat"); this._go(detail.conv); this._talk.write(detail.text); });
    this._layout();
    this._switch(!["chat", "help"].includes(this._tab) && !this._admin ? "chat" : this._tab);
    if (!this._embed) this._fromAddress();
    else if (!this._linked()) this._show(this._startId());
  }

  _layout() {
    this._root?.classList.toggle("narrow", !!this._narrow);
    this._root?.classList.toggle("open", !!this._current && this._tab === "chat");
  }

  _header() {
    const { state } = this._client;
    const tab = (id, name = id) => el("button", { type: "button", role: "tab", "aria-selected": String(this._tab === id), onclick: () => this._switch(id) }, t(name), state.backup?.[id] && el("span", { class: "todo", role: "img", "aria-label": t("kpDot"), title: t("kpDot") }));
    // Na telefonie stan węzła stoi pod nazwą, żeby zmieścił się przycisk Pomocy
    const narrow = !!this._narrow, title = el("h1", {}, t(this._tab === "help" ? "help" : "title"));
    this._header1.replaceChildren(
      el("button", { class: "menu", type: "button", "aria-label": t("menu"), onclick: () => this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })) }, icon("M4 6h16M4 12h16M4 18h16")),
      narrow ? el("div", { class: "named" }, title, this._nodes()) : title,
      ...(state.user.admin && this._tab !== "help" ? [el("nav", { role: "tablist" }, tab("chat"), tab("bot"), tab("node", "nodeTab"), tab("relays"), tab("settings"))] : narrow ? [] : [el("span", { style: "flex:1" })]),
      ...(narrow ? [] : [this._nodes()]), ...(this._embed ? [] : [this._helpButton()]),
    );
  }

  _helpButton() {
    const open = this._tab === "help", name = open ? `← ${t(this._before === "chat" ? "backToChat" : this._before === "node" ? "nodeTab" : this._before)}` : `? ${t("help")}`;
    return el("button", { class: "help-button", type: "button", "aria-label": open ? name.slice(2) : t("help"), onclick: () => this._switch(open ? this._before : "help") }, name);
  }

  // Pomoc otwiera się na dziale zakładki, z której ktoś przyszedł
  async _help(box) {
    const open = this._before === "chat" && !this._prefs.hidden ? "mine" : this._before;
    const [{ buildManual, parse }, answer] = await Promise.all([import(`./podrecznik.js${V}`), fetch(new URL(`./pomoc/pomoc.${W.locale()}.md${V}`, import.meta.url))]);
    if (!answer.ok) throw new Error(answer.statusText);
    box.replaceChildren(await buildManual({
      parts: parse(await answer.text()), admin: this._admin, open, texts: { search: t("helpSearch"), none: t("helpNone") }, foot: `Mesh Radio Chat + Bot ${this._client.state.version || LOADED}`,
      go: (id) => (id === "mine" ? this._openMine() : this._switch(id)),
    }));
  }

  _nodes() {
    const { nodes } = this._client.state;
    const on = nodes.filter((node) => node.online).length;
    return el("span", { class: "node", title: nodes.map((node) => `${node.name}: ${t(node.online ? "online" : "offline")}`).join("\n") }, el("span", { class: `dot${on === nodes.length ? " on" : ""}` }),
      nodes.length > 1 ? `${t("nodesOn")}: ${on} / ${nodes.length}` : t(on ? "online" : "offline"));
  }

  // Na telefonie „Mój czat” jest nad rozmową, więc jakaś musi być otwarta
  _openMine() {
    this._switch("chat");
    if (this._narrow && !this._current && this._first()) this._go(this._first().id);
    if (this._prefs.hidden) this._mine.click(); else this._drawPrefs();
  }

  _switch(tab) {
    if (tab === "help" && this._tab !== "help") this._before = this._tab;
    this._tab = tab;
    if (tab === "help") {
      const box = el("div", { class: "scroll" }, el("p", { class: "center muted" }, t("loading")));
      this._body.replaceChildren(box);
      this._help(box).catch((err) => { console.error("Pomoc:", err); box.replaceChildren(el("p", { class: "center muted" }, t("helpFailed"))); });
    } else if (tab !== "chat") {
      const settings = document.createElement(`mesh-radio-chat-${tab}`);
      settings.setup(this._client);
      this._body.replaceChildren(el("div", { class: "scroll" }, settings));
    } else if (this._body.firstChild !== this._chat[0]) this._body.replaceChildren(...this._chat);
    this._header();
    this._layout();
    this._items();
  }

  // Adres pamięta rozmowę: działa „wstecz” na telefonie i wejście prosto z karty
  _go(id, target) {
    if (this._embed) { this._show(id, target); return; }
    const address = id ? `#${encodeURIComponent(id)}` : location.pathname;
    if (id && this._current) history.replaceState(history.state, "", address);
    else history.pushState(history.state, "", address);
    this._show(id, target);
  }

  _fromAddress(back) {
    let id = null;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (err) { /* cudzy adres */ }
    if (!this._client.conv(id)) id = null;
    // Cofnięcie mapy: rozmowa ta sama, więc zostaje tak, jak była
    if (!back || id !== this._current) this._show(id);
  }

  _show(id, target) {
    this._current = id;
    if (!id && !this._narrow && this._client.state) id = this._first()?.id;
    this._shown = id;
    const conv = id && this._client.conv(id);
    this._talk.hidden = !conv;
    this._head.hidden = !conv;
    this._pick.hidden = !!conv;
    this._pick.textContent = t(this._client.state.convs.length ? "pick" : "noAccess");
    if (conv) {
      const writable = !this._embed?.write?.length || this._embed.write.includes(id);
      const changed = this._embed && this._options.writable !== writable;
      if (this._embed) this._options.writable = writable;
      this._name.textContent = conv.name;
      this._kind.textContent = t(W.kindOf(conv, this._client.state));
      if (this._talk._id !== id || !this._narrow || changed || target) this._talk.open(id, target);
    }
    if (!this._prefs.hidden) this._drawPrefs();
    this._layout();
    this._items();
  }

  // Na komputerze od razu widać pierwszą rozmowę prywatną, publicznej nie otwieramy sami
  _first() {
    const { state } = this._client;
    return W.sortConvs(state, W.filterConvs(state, "private"))[0] || W.sortConvs(state, W.filterConvs(state, "all"))[0];
  }

  _items() {
    // Nowa wiadomość w trakcie przeciągania nie może zabrać rozmowy spod kursora
    if (!this._built || this._tab !== "chat" || this._drag) return;
    const { state } = this._client;
    // Na karcie z kilkoma kanałami filtry i szukanie tylko zabierają miejsce
    for (const node of [this._filters, this._seek]) node.classList.toggle("few", !!this._embed && state.convs.length < 6);
    this._filters.replaceChildren(...["all", "new", "private"].map((id) => el("button", { class: "chip", type: "button", "aria-pressed": String(this._filter === id), onclick: () => { this._filter = id; this._items(); } }, t(id))));
    const query = this._searchField.value.trim();
    if ((query.length > 1 || this._range()) && this._found) { this._list.replaceChildren(...this._results()); return; }
    const convs = W.filterConvs(state, this._filter).filter((conv) => conv.name.toLowerCase().includes(query.toLowerCase()));
    this._list.replaceChildren(...(convs.length ? this._grouped(convs, !query && this._filter === "all") : [el("p", { class: "muted" }, t(state.convs.length ? "empty" : "noAccess"))]));
  }

  // Nagłówki tylko wtedy, gdy jest co dzielić. Przy filtrze i szukaniu nic nie jest zwinięte
  _grouped(convs, folding) {
    const { state } = this._client, { prefs } = state;
    const { alarm, groups } = W.groupConvs(state, convs);
    const save = (change) => this._client.setPrefs(change).catch(() => {});
    return [...alarm.map((conv) => this._item(conv)), ...groups.flatMap(({ id, own, convs: items }) => {
      const closed = folding && prefs.closed.includes(id) && groups.length > 1;
      const unread = items.filter((conv) => W.modeOf(prefs, conv) !== "muted").reduce((sum, conv) => sum + conv.unread, 0);
      const quiet = items.reduce((sum, conv) => sum + conv.unread, 0) - unread;
      const head = groups.length > 1 && el("div", { class: "group" },
        el("button", { class: "fold", type: "button", disabled: !folding, "aria-expanded": String(!closed), onclick: () => save({ closed: closed ? prefs.closed.filter((item) => item !== id) : [...prefs.closed, id] }) },
          el("span", { "aria-hidden": "true" }, closed ? "▸" : "▾"), t(`g_${id}`), closed && unread > 0 && el("span", { class: "badge" }, String(unread)), closed && !unread && quiet > 0 && el("span", { class: "badge quiet" }, String(quiet))),
        !closed && items.length > 1 && el("button", { class: "link", type: "button", title: t("sortTitle"), onclick: () => save(own ? { sort: { ...prefs.sort, [id]: "new" } } : { sort: { ...prefs.sort, [id]: "own" }, order: this._order(id, items) }) }, t(own ? "byOwn" : "byNew")));
      return [head, ...(closed ? [] : items.map((conv) => this._item(conv, own && folding && { id, items })))].filter(Boolean);
    })];
  }

  // Kolejność całej listy: ta grupa na nowo, pozostałe bez zmian
  _order(id, items) {
    const { state } = this._client, ids = items.map((conv) => conv.id);
    return [...state.prefs.order.filter((conv) => !ids.includes(conv)), ...ids];
  }

  _dragging(node, conv, { id, items }) {
    node.draggable = true;
    node.addEventListener("dragstart", (ev) => { this._drag = { id, conv }; ev.dataTransfer.effectAllowed = "move"; ev.dataTransfer.setData("text/plain", conv.name); });
    node.addEventListener("dragend", () => { this._drag = null; this._items(); });
    node.addEventListener("dragover", (ev) => { if (this._drag?.id === id) { ev.preventDefault(); node.classList.add("over"); } });
    node.addEventListener("dragleave", () => node.classList.remove("over"));
    node.addEventListener("drop", (ev) => {
      ev.preventDefault();
      const moved = this._drag?.conv;
      if (!moved || moved.id === conv.id) return;
      const from = items.findIndex((item) => item.id === moved.id), to = items.findIndex((item) => item.id === conv.id);
      const list = items.filter((item) => item.id !== moved.id);
      list.splice(list.findIndex((item) => item.id === conv.id) + (from < to ? 1 : 0), 0, items[from]);
      this._client.setPrefs({ order: this._order(id, list) }).catch(() => {});
    });
    return node;
  }

  _item(conv, own) {
    const node = this._entry(conv);
    return own ? this._dragging(node, conv, own) : node;
  }

  _entry(conv) {
    const { state } = this._client;
    const muted = W.modeOf(state.prefs, conv) === "muted", alarm = W.alarmFresh(state, conv);
    const preview = conv.last && !muted && (conv.unread || alarm || !state.prefs.collapse);
    return el("button", { class: `item${conv.unread && !muted ? " unread" : ""}${alarm ? " alarm" : ""}`, type: "button", "aria-current": String(conv.id === this._shown), onclick: () => this._go(conv.id) },
      el("span", { class: "top" }, W.kindSign(conv, state), el("b", {}, conv.name), muted && el("span", { class: "muted" }, t("muted")), el("time", {}, conv.last ? W.when(conv.last.t) : ""), conv.unread > 0 && el("span", { class: `badge${muted ? " quiet" : ""}`, "aria-label": W.newCount(conv.unread) }, String(conv.unread))),
      preview && el("span", { class: "preview" }, `${W.author(conv.last, state.user.id)}: ${W.body(conv.last)}`));
  }

  // Dni wybrane w wyszukiwaniu, w czasie tej przeglądarki. „Do” razem z całym tym dniem
  _range() {
    const at = (value, more = 0) => { const [y, m, d] = value.split("-").map(Number); return new Date(y, m - 1, d + more).getTime() / 1000; };
    const range = { ...(this._from?.value && { since: at(this._from.value) }), ...(this._to?.value && { until: at(this._to.value, 1) }) };
    return Object.keys(range).length ? range : null;
  }

  // keep: zmieniły się tylko daty, więc szukanie wiadomości jednej osoby zostaje
  _typing(keep = false) {
    clearTimeout(this._timer);
    this._found = null;
    if (!keep) this._author = false;
    const text = this._searchField.value.trim(), turn = this._turn = (this._turn || 0) + 1, range = this._range();
    this._items();
    if (text.length > 1 || range) this._timer = setTimeout(async () => {
      const found = await this._client.call("search", { text: text.length > 1 ? text : "", ...range, ...(this._author && { author: true }) }).catch(() => []);
      if (turn !== this._turn) return;
      this._found = found;
      this._items();
    }, 300);
  }

  _results() {
    const { state } = this._client, me = state.user.id;
    const rows = this._found.map(({ conv, msg }) => el("button", { class: "item", type: "button", onclick: () => this._go(conv, msg.i) },
      el("span", { class: "top" }, this._client.conv(conv) && W.kindSign(this._client.conv(conv), state), el("b", {}, this._client.conv(conv)?.name || conv), el("time", {}, `${W.when(msg.t)}${W.when(msg.t) === W.clock(msg.t) ? "" : ` ${W.clock(msg.t)}`}`)),
      el("span", { class: "preview" }, `${W.author(msg, me)}: ${W.body(msg)}`)));
    if (rows.length >= 60) rows.push(el("p", { class: "muted" }, t("manyFound")));
    return rows.length ? rows : [el("p", { class: "muted" }, t("empty"))];
  }

  _writeTo(person) {
    const id = `mc:d:${person.key}`;
    if (!this._client.conv(id)) this._client.extra.set(id, { id, name: person.name, private: true, writable: true, limit: 160, unread: 0, since: Date.now() / 1000, last: null });
    this._go(id);
  }

  async _showMessagesOf(name) {
    clearTimeout(this._timer);
    this._searchField.value = name;
    this._author = true;
    this._turn = (this._turn || 0) + 1;
    this._found = await this._client.call("search", { text: name, author: true, ...this._range() }).catch(() => []);
    if (this._narrow) this._go(null);
    this._items();
    this._searchField.scrollIntoView({ block: "nearest" });
  }

  async _togglePeople() {
    this._people.hidden = !this._people.hidden;
    if (this._people.hidden) return;
    this._people.replaceChildren(el("p", { class: "muted" }, t("loading")));
    let people = [];
    try { people = await this._client.call("people"); } catch (err) { this._people.replaceChildren(el("p", { class: "error" }, W.problem(err))); return; }
    const list = el("div", { class: "items" });
    const error = el("p", { class: "error", role: "alert" });
    const field = el("input", { class: "field", type: "search", placeholder: t("findPerson"), "aria-label": t("findPerson"), oninput: () => draw() });
    const draw = () => list.replaceChildren(...people.filter((person) => person.name.toLowerCase().includes(field.value.trim().toLowerCase())).slice(0, 30).map((person) => el("button", { class: "item", type: "button", onclick: async () => {
      if (!person.added) {
        try { await this._client.call("node", { action: "add_contact", key: person.key, node: person.node }); } catch (err) { error.textContent = W.problem(err); return; }
        person.added = true;
        draw();
        return;
      }
      this._people.hidden = true;
      this._writeTo(person);
    } }, el("span", {}, person.name), !person.added && el("span", { class: "muted" }, `${t("notAdded")}, ${t("key")} ${person.key.slice(0, 8)}. ${t("addToNode")}`))));
    const advert = W.advertButton(this._client, (text) => { error.textContent = text; });
    this._people.replaceChildren(el("p", { class: "muted" }, t("advertChat")), advert, field, error, list);
    // Nowa osoba pojawia się sama, bez ponownego otwierania listy
    const timer = setInterval(async () => {
      if (this._people.hidden || !list.isConnected) { clearInterval(timer); return; }
      const fresh = await this._client.call("people").catch(() => null);
      if (fresh && JSON.stringify(fresh) !== JSON.stringify(people)) { people = fresh; draw(); }
    }, 10000);
    draw();
    // Przycisk jest pod listą rozmów, więc bez tego wyniki byłyby poza ekranem
    this._people.previousElementSibling.scrollIntoView({ block: "start" });
  }

  _forget(conv) {
    let sure = false;
    const button = el("button", { class: "b", type: "button", onclick: async () => {
      if (!sure) { sure = true; button.textContent = t("cdChatSure"); return; }
      button.disabled = true;
      try {
        await this._client.call("forget", { conv: conv.id });
        this._client.extra.delete(conv.id);
        this._client.drafts.delete(conv.id);
        this._client.cache.delete(conv.id);
        this._mine.click();
        this._go(null);
      } catch (err) { button.textContent = W.problem(err); button.disabled = false; sure = false; }
    } }, `${t("cdChat")}: ${conv.name}`);
    return button;
  }

  _drawPrefs() {
    const { state } = this._client;
    const { prefs } = state;
    const conv = this._shown && this._client.conv(this._shown);
    const save = async (change, redraw = true) => {
      await this._client.setPrefs(change).catch(() => {});
      if (redraw) this._drawPrefs();
    };
    const toggle = (key, label, help) => el("label", { class: "row" }, el("span", {}, t(label), help && el("span", { class: "muted" }, el("br"), t(help))), el("input", { type: "checkbox", class: "sw", checked: prefs[key], onchange: (ev) => save({ [key]: ev.target.checked }) }));
    const choice = (label, value, options, change) => el("label", { class: "row" }, el("span", {}, label), el("select", { class: "field", onchange: (ev) => change(ev.target.value) }, options.map(([id, name]) => el("option", { value: id, selected: id === value }, name))));
    const size = el("span", {}, `${t("size")}: ${prefs.size} px`);
    const group = conv && W.groupOf(state, conv);
    const move = (step) => {
      const items = W.sortConvs(state, state.convs.filter((item) => W.groupOf(state, item) === group && !this._client.extra.has(item.id)), prefs.sort[group] === "own");
      const from = items.findIndex((item) => item.id === conv.id), to = from + step;
      if (to < 0 || to >= items.length) return;
      [items[from], items[to]] = [items[to], items[from]];
      save({ order: this._order(group, items), sort: { ...prefs.sort, [group]: "own" } });
    };
    const moveGroup = (id, step) => {
      const groups = [...prefs.groups], from = groups.indexOf(id), to = from + step;
      if (to < 0 || to >= groups.length) return;
      [groups[from], groups[to]] = [groups[to], groups[from]];
      save({ groups });
    };
    const arrows = (run) => el("span", { class: "pair" }, el("button", { class: "chip", type: "button", onclick: () => run(-1) }, t("up")), el("button", { class: "chip", type: "button", onclick: () => run(1) }, t("down")));
    // Kolor startowy w okienku wyboru: to, co widać teraz
    const shown = (key) => {
      const probe = el("span", { style: `color:var(--c-${key})` });
      this._prefs.append(probe);
      const values = getComputedStyle(probe).color;
      probe.remove();
      return W.toHex(values);
    };
    const hidden = state.convs.filter((item) => W.modeOf(prefs, item) === "hidden");
    const box = (...rows) => el("div", { class: "set" }, rows.filter(Boolean));
    const items = [["look", t("ndLook"), box(
      el("label", { class: "stack" }, size, el("input", { type: "range", min: 14, max: 24, value: prefs.size, oninput: (ev) => { size.textContent = `${t("size")}: ${ev.target.value} px`; }, onchange: (ev) => save({ size: Number(ev.target.value) }) })),
      toggle("details", "showDetails"), toggle("distance", "showDistance", "showDistanceHelp"), toggle("signal", "showSignal", "showSignalHelp"),
      ...["mine", "other", "new", "alarm"].map((key) => el("label", { class: "row" }, el("span", {}, `${t("color")}: ${t(`c_${key}`)}`), el("input", { type: "color", value: shown(key), onchange: (ev) => save({ colors: { ...prefs.colors, [key]: ev.target.value } }) }))),
      Object.keys(prefs.colors).length > 0 && el("button", { class: "b", type: "button", onclick: () => save({ colors: {} }) }, t("themeColors")),
      el("label", { class: "stack" }, el("span", {}, t("myIcons")), el("input", { class: "field", value: prefs.icons, maxLength: 300, placeholder: "📻 🏡 🎣", onchange: (ev) => save({ icons: ev.target.value }) })),
    )], ["list", t("ndList"), box(
      toggle("collapse", "collapse", "collapseHelp"), toggle("enter", "enterSend", "enterHelp"),
      choice(t("startFilter"), prefs.filter, ["all", "new", "private"].map((id) => [id, t(id)]), (filter) => save({ filter })),
      el("label", { class: "stack" }, el("span", {}, t("badge")), el("select", { class: "field", onchange: (ev) => save({ badge: ev.target.value }) }, ["all", "important", "private", "off"].map((id) => el("option", { value: id, selected: id === prefs.badge }, t(`b_${id}`)))), el("span", { class: "muted" }, t("badgeHelp"))),
      el("div", { class: "stack" }, el("span", {}, t("groups")), prefs.groups.map((id) => el("div", { class: "row" }, el("span", {}, t(`g_${id}`)), arrows((step) => moveGroup(id, step)))), el("span", { class: "muted" }, t("dragHelp"))),
    )], ["notify", t("ndNotify"), box(
      ...(state.phone ? [["direct", "nDirect", state.user.admin], ["mention", "nMention", true], ["alarm", "nAlarm", state.convs.some((item) => item.name === state.alarm.channel)], ["offline", "nOffline", state.user.admin], ["failed", "nFailed", state.user.admin]]
        .filter(([, , on]) => on).map(([key, label]) => el("label", { class: "row" }, el("span", {}, t(label)), el("input", { type: "checkbox", class: "sw", checked: prefs.notify[key] ?? true, onchange: (ev) => save({ notify: { ...prefs.notify, [key]: ev.target.checked } }) }))) : [el("p", { class: "muted stack" }, t("nNone"))]),
      state.phone && conv && !conv.private && el("label", { class: "row" }, el("span", {}, `${t("nChannel")}: ${conv.name}`), el("input", { type: "checkbox", class: "sw", checked: prefs.notify.convs[conv.id] ?? !conv.public, onchange: (ev) => save({ notify: { ...prefs.notify, convs: { ...prefs.notify.convs, [conv.id]: ev.target.checked } } }) })),
    )]];
    if (conv && !this._client.extra.has(conv.id)) items.push(["talk", t("thisChat")[0].toUpperCase() + t("thisChat").slice(1), box(
      el("div", { class: "stack" }, choice(`${conv.name}: ${t("thisChat")}`, W.modeOf(prefs, conv), ["normal", "muted", "hidden"].map((id) => [id, t(id)]), (mode) => save({ modes: { ...prefs.modes, [conv.id]: mode } })), el("span", { class: "muted" }, t("modeHelp"))),
      el("div", { class: "row" }, el("span", {}, `${conv.name}: ${t("place")}`), arrows(move)),
      conv?.public && el("label", { class: "row" }, el("span", {}, `${conv.name}: ${t("inTest")}`), el("input", { type: "checkbox", class: "sw", checked: group === "test", onchange: (ev) => save({ test: ev.target.checked ? [...prefs.test, conv.id] : prefs.test.filter((id) => id !== conv.id) }) })),
      conv?.private && state.user.admin && el("div", { class: "stack" }, this._forget(conv), el("span", { class: "muted" }, t("cdChatHelp"))),
    )]);
    if (hidden.length || prefs.hide?.length) items.push(["put", t("ndPut"), box(
      prefs.hide?.length > 0 && el("div", { class: "stack" }, el("span", {}, t("hiddenPeople")), prefs.hide.map((name) => el("div", { class: "row" }, el("span", {}, name), el("button", { class: "chip", type: "button", onclick: () => save({ hide: prefs.hide.filter((item) => item !== name) }) }, t("show"))))),
      hidden.length > 0 && el("div", { class: "stack" }, el("span", {}, t("hiddenChats")), hidden.map((item) => el("div", { class: "row" }, el("span", {}, item.name), el("button", { class: "chip", type: "button", onclick: () => save({ modes: { ...prefs.modes, [item.id]: "normal" } }) }, t("show"))))),
    )]);
    const list = W.parts("mine", items);
    list.status("look", `${prefs.size} px`);
    list.status("notify", state.phone ? "" : t("off"));
    if (items.some(([id]) => id === "talk")) list.status("talk", conv.name);
    if (items.some(([id]) => id === "put")) list.status("put", String(hidden.length + (prefs.hide?.length || 0)));
    const top = this._prefs.scrollTop;
    this._prefs.replaceChildren(list.root, el("div", { class: "foot" }, el("button", { class: "b", type: "button", onclick: () => this._mine.click() }, t("close"))));
    this._prefs.scrollTop = top;
  }
}
if (!customElements.get("mesh-radio-chat-panel")) customElements.define("mesh-radio-chat-panel", Panel);
