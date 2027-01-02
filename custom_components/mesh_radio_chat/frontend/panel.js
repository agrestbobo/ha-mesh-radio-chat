// Widok „Czat radiowy” w menu bocznym.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
await import(`./rozmowa.js${V}`);
await import(`./ustawienia.js${V}`);
await import(`./wezel.js${V}`);
await import(`./bot.js${V}`);
const S = await import(`./dzwiek.js${V}`);
const { Seek, SZUKAJ_CSS } = await import(`./szukaj.js${V}`);
const { Fixed, STALA_CSS } = await import(`./stala.js${V}`);
const { onAgain } = await import(`./adres.js${V}`);
const { t, el } = W;
const TOUCH = ["pointerdown", "keydown", "input"];
const LOADED = new URLSearchParams(V).get("v");

const CSS = `${W.CSS}
:host{display:flex;flex-direction:column;height:100vh;height:calc(100dvh - var(--safe-area-inset-top,0px) - var(--safe-area-inset-bottom,0px));background:var(--primary-background-color)}
header{flex:none;display:flex;flex-wrap:wrap;align-items:center;gap:0 12px;min-height:56px;padding:0 12px;background:var(--app-header-background-color,var(--primary-color));color:var(--app-header-text-color,#fff)}
h1{font-size:20px;font-weight:400;margin:0 8px 0 4px}.menu{background:none;border:0;padding:8px;min-width:44px;min-height:44px}
nav{display:flex;flex:1;align-self:stretch}nav button{background:none;border:0;border-bottom:3px solid transparent;border-top:3px solid transparent;padding:0 16px;font-size:14px;font-weight:500;opacity:.8;min-height:48px}.todo{display:inline-block;width:9px;height:9px;border-radius:50%;margin-left:6px;vertical-align:1px;background:#e53935;box-shadow:0 0 0 1.5px #fff}.todo.soft{background:#fb8c00}nav button[aria-selected=true]{opacity:1;border-bottom-color:currentColor;background:var(--st-tab);border-radius:10px 10px 0 0;color:var(--st-mark,inherit)}
/* Drugi pasek: podzakładki wybranej zakładki, w tym samym kolorze co ona */
header:has(+.subs) nav button[aria-selected=true]{border-bottom-color:transparent}
.subs{flex:none;display:flex;gap:24px;overflow-x:auto;scrollbar-width:none;padding:0 16px 0 var(--at,16px);background:linear-gradient(var(--st-tab),var(--st-tab)),var(--app-header-background-color,var(--primary-color));color:var(--app-header-text-color,#fff)}.subs button{flex:none;background:none;border:0;border-bottom:3px solid transparent;padding:9px 2px 7px;min-height:42px;font-size:15px;opacity:.8}.subs button[aria-pressed=true]{opacity:1;font-weight:600;border-bottom-color:var(--st-mark,currentColor)}.subs button:focus-visible{outline-offset:-3px}
.node{display:flex;align-items:center;gap:8px;font-size:14px}.dot{width:10px;height:10px;border-radius:50%;background:var(--error-color,#c62828)}.dot.on{background:var(--success-color,#43a047)}
.body{flex:1;min-height:0;display:flex}.scroll{flex:1;overflow-y:auto}
aside{width:var(--side,340px);min-width:300px;max-width:max(300px,50%);flex:none;display:flex;flex-direction:column;gap:10px;padding:14px;overflow-y:auto;border-right:1px solid var(--divider-color)}
.split{flex:none;width:12px;margin:0 -6px;z-index:2;cursor:col-resize;touch-action:none;position:relative}.split::after{content:"";position:absolute;inset:0 5px;border-radius:2px}.split:hover::after,.split.on::after,.split:focus-visible::after{background:var(--primary-color)}.split::before{content:"";position:absolute;top:calc(50% - 20px);left:4px;width:4px;height:40px;border-radius:2px;background:var(--divider-color)}.narrow .split{display:none}
section.talk{flex:1;min-width:0;display:flex;flex-direction:column;min-height:0}mesh-radio-chat-conversation{flex:1}
.head{display:flex;align-items:center;gap:10px;padding:10px 16px;border-bottom:1px solid var(--divider-color)}.head div{flex:1;min-width:0}h2{margin:0;font-size:18px;font-weight:500;overflow-wrap:anywhere}
.filters{display:flex;align-items:center;gap:6px}.nets{flex-wrap:wrap}.nets[hidden]{display:none}.top .net,.talks .net{margin-left:6px}.filters .chip{min-height:34px;padding:0 10px;font-weight:500}
.plus{flex:none;margin-left:auto;display:grid;place-items:center;width:38px;height:38px;padding:0 0 2px;border:1.5px solid var(--primary-color);border-radius:50%;background:none;font-size:24px;line-height:1;color:color-mix(in srgb,var(--primary-color) 75%,var(--primary-text-color))}.plus:hover{background:color-mix(in srgb,var(--primary-color) 18%,transparent)}@media (pointer:coarse){.filters .chip{min-height:40px}.plus{width:44px;height:44px}}.badge.at{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff));padding:2px 6px}
.seek{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}.dates{display:grid;grid-template-columns:1fr 1fr;gap:8px}.dates label{display:flex;flex-direction:column;gap:2px;font-size:13px;color:var(--secondary-text-color);min-width:0}.dates .field{width:100%;min-width:0;color:var(--primary-text-color)}
.items{display:flex;flex-direction:column}
.items{gap:12px}.grp{flex:none;border:1px solid var(--divider-color);border-radius:12px;overflow:hidden;background:var(--ha-card-background,var(--card-background-color))}.group{display:flex;align-items:center;gap:10px;width:100%;min-height:48px;padding:8px 14px;border:0;background:var(--secondary-background-color);font-size:18px;text-align:left}.gname{flex:1;min-width:0;font-weight:600}.gname .muted{font-weight:400}.fold:disabled{opacity:1}.grp .item{border:0;border-radius:0}.grp>*+.item{border-top:1px solid var(--divider-color)}.grp .group:focus-visible,.grp .item:focus-visible{outline-offset:-2px}
.order{display:flex;flex-direction:column;gap:6px}.order .head2{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:18px;font-weight:600;padding-top:10px}.order .head2 span:nth-child(2){flex:1}.ord{display:grid;grid-template-columns:20px minmax(0,1fr) auto auto;gap:8px;align-items:center;border:1px solid var(--divider-color);border-radius:10px;padding:4px 8px 4px 12px;cursor:grab}.ord b{font-weight:500;overflow-wrap:anywhere}.ord.over{border-color:var(--primary-color);border-style:dashed}.ord select,.head2 select{min-height:40px;width:auto;font-size:14px}.pair .chip{min-width:44px;min-height:40px}.narrow .ord{grid-template-columns:20px minmax(0,1fr) auto}.narrow .ord select{grid-column:2;grid-row:2}.narrow .ord .pair{grid-column:3;grid-row:1/3;align-self:center}
.mark{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.mark .chip span{color:var(--secondary-text-color);margin-left:6px}h3{margin:8px 0 0;font-size:18px;font-weight:600}.item[draggable=true]{cursor:grab}.item.over{border-color:var(--primary-color);border-style:dashed}
.item{text-align:left;background:var(--ha-card-background,var(--card-background-color));border:1px solid var(--divider-color);border-radius:12px;padding:10px 14px;display:flex;flex-direction:column;gap:4px;width:100%;min-height:44px;justify-content:center}
.item[aria-current=true],.talks .now{background:color-mix(in srgb,var(--primary-text-color) 13%,var(--secondary-background-color))}.item.alarm{background:var(--c-alarm);color:var(--c-alarm-text)}.item.alarm[aria-current=true]{background:color-mix(in srgb,var(--c-alarm-text) 20%,var(--c-alarm))}.item.alarm .muted{color:inherit}
.top{display:flex;align-items:center;gap:8px;width:100%}.kind{display:flex;flex:none;color:var(--secondary-text-color)}.kind svg{width:18px;height:18px;fill:currentColor}.alarm .kind{color:inherit}.top b{font-weight:500;overflow-wrap:anywhere}.unread .top b{font-weight:700}.top time{margin-left:auto;font-size:13px;color:var(--secondary-text-color);flex:none}.alarm .top time{color:inherit}
.preview{font-size:14px;line-height:1.4;color:var(--secondary-text-color);overflow-wrap:anywhere}.alarm .preview{color:inherit}
.center{margin:auto;padding:24px;max-width:420px;text-align:center;line-height:1.5}
.prefs{padding:12px 16px;border-bottom:1px solid var(--divider-color);background:var(--ha-card-background,var(--card-background-color));overflow-y:auto;max-height:70vh}.prefs .set{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:6px 32px;align-items:start}.prefs>.foot{display:flex;justify-content:flex-end;padding-top:12px}${W.PARTS_CSS}
.stack{display:flex;flex-direction:column;gap:4px;padding:6px 0}.pair{display:flex;gap:6px}select.field{width:auto}
input[type=color]{width:52px;height:36px;padding:3px;border:1px solid var(--divider-color);border-radius:8px;background:none;cursor:pointer}
.menu{display:none}.narrow .menu{display:block}.narrow aside{width:100%;max-width:none;border:0}.narrow .talk{display:none}.narrow.open aside{display:none}.narrow.open .talk{display:flex}.back{display:none}.narrow .back{display:block}
.narrow nav{order:9;flex:0 0 100%}.narrow nav{overflow-x:auto}.narrow nav button{flex:1 0 auto;padding:0 10px}.narrow h1{flex:1}.narrow.open header{display:none}
.own{border:2px solid var(--primary-color);flex:none}.own[aria-pressed=true]{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff))}.named{display:flex;flex:1;flex-direction:column;min-width:0;padding:6px 0}.narrow .named h1{flex:none;margin:0;line-height:1.2}.narrow .named .node{font-size:13px}.scroll:has(.man){padding:0}
${W.TIP_CSS}${SZUKAJ_CSS}${STALA_CSS}
/* Tło dokładnie takie, jakie motyw daje na dashboardach */
.body.backdrop{background:var(--lovelace-background)}.backdrop .head{background:color-mix(in srgb,var(--primary-background-color) 85%,transparent)}
/* Tabela rozmów: na szerokim trzy kolumny, na wąskim trzy wiersze */
.talks{container-type:inline-size;display:flex;flex-direction:column}.talks .g{padding:14px 8px 6px;font-weight:700}.talks .r{display:grid;grid-template-columns:minmax(0,1fr) 222px 70px 110px;align-items:center;gap:6px 14px;min-height:56px;padding:6px 8px;border-top:1px solid var(--divider-color)}.talks .two{grid-template-columns:minmax(0,1fr) 222px 110px}.talks .both{display:contents}.talks .g{display:flex;align-items:center;justify-content:space-between;gap:12px}.talks .g label{width:110px;display:flex;align-items:center;gap:8px;font-weight:400;font-size:14px;white-space:nowrap}.talks .g input{flex:none;width:20px;height:20px;margin:0;accent-color:var(--primary-color)}.talks .shut{opacity:.5}.talks .here{margin:0 0 10px}.only{flex:1;display:flex;align-items:baseline;justify-content:space-between;gap:12px}.only .muted{font-weight:400;font-size:13px}.talks .dim{color:var(--secondary-text-color);font-size:14px;justify-content:flex-start}.talks .h{min-height:0;border:0;padding:0 8px;font-size:13px;color:var(--secondary-text-color)}.talks b{font-weight:600;overflow-wrap:anywhere}.talks .off b{color:var(--secondary-text-color)}.talks .r>div>.muted{display:block;font-size:13px}.talks .say{display:flex;align-items:center;justify-content:space-between;gap:12px}.talks .say span{display:none}.talks .h .seg{border:0}
.seg{display:inline-grid;grid-template-columns:repeat(3,auto);border:1px solid var(--divider-color);border-radius:10px;overflow:hidden}.seg button{border:0;background:none;min-height:38px;padding:0 11px;font-size:14px}.seg button+button{border-left:1px solid var(--divider-color)}.seg button[aria-pressed=true]{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff));font-weight:600}.seg button:focus-visible{outline-offset:-3px}
@container (max-width:619px){.talks .r{grid-template-columns:222px minmax(0,1fr);padding:10px 8px}.talks .r>div:first-child{grid-column:1/-1}.talks .h{display:none}.talks .say span{display:inline}.talks .both{display:flex;justify-content:flex-end;gap:20px}.talks .g label{width:auto}}
@container (max-width:489px){.talks .r{grid-template-columns:minmax(0,1fr)}.talks .both{justify-content:space-between}.talks .seg{display:grid;grid-template-columns:repeat(3,1fr)}.talks .seg button{min-height:42px;padding:0 4px}}
.stacked{display:flex;flex-direction:column;gap:16px}.tip .ln{display:flex;align-items:center;justify-content:space-between;gap:24px;min-height:42px}.tip{min-width:min(100%,280px)}.tip .link{min-height:0}.q{width:30px;height:30px;margin-left:10px;border:1.5px solid var(--primary-color);border-radius:50%;background:none;font-size:14px;font-weight:700;color:color-mix(in srgb,var(--primary-color) 75%,var(--primary-text-color))}.q[aria-expanded=true]{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff))}
.same{border-collapse:collapse;margin:6px 0 12px;font-size:14px}.same th,.same td{padding:6px 14px 6px 0;border-top:1px solid var(--divider-color);text-align:left;font-weight:500;vertical-align:top}.same td{font-weight:400;color:var(--secondary-text-color)}.auto{border:1px dashed var(--divider-color);border-radius:18px;padding:6px 12px;font-size:14px;color:var(--secondary-text-color)}
/* Szeroki ekran: rozmowa w kolumnie przy liście, a „Mój czat” obok niej, gdy jest na niego miejsce */
.side-top{display:none}.column>.head,.column>.seekbar,.column>mesh-radio-chat-conversation{width:100%;max-width:900px}
.talk>.split{display:none}.wide{display:grid!important;grid-template-columns:minmax(520px,1fr) min(var(--pins,calc(100% - 900px)),calc(100% - 520px));grid-template-rows:auto auto minmax(0,1fr)}.wide>*{grid-column:1}.wide>.head{grid-row:1}.wide>.seekbar{grid-row:2}.wide>.center,.wide>mesh-radio-chat-conversation{grid-row:3}.wide>.prefs{grid-column:2;grid-row:1/-1;max-height:none;border:0;border-left:1px solid var(--divider-color)}.wide>.prefs{--secs-top:66px}.wide:has(>.prefs:not([hidden]),>.fixed:not([hidden]))>.split{display:block;grid-column:2;grid-row:1/-1;justify-self:start;z-index:3}.wide .side-top{display:flex;align-items:center;justify-content:space-between;position:sticky;top:-12px;z-index:3;margin:-12px 0 0;padding:10px 0;background:var(--ha-card-background,var(--card-background-color))}.wide .prefs>.foot{display:none}.side-top button{width:40px;height:40px;border:0;border-radius:50%;background:var(--secondary-background-color)}
.root{display:contents}
:host([embed]){height:100%;background:none}:host([embed]) header,:host([embed]) .subs,:host([embed]) .few{display:none}`;

const SIDE = "mesh-radio-chat-podzial", SIDE_MIN = 380, PINS = "mesh-radio-chat-panel", PINS_MIN = 300, TALK_MIN = 520;
// Podzakładki: [nazwa widoku, tekst]. Zakładka bez nich nie ma drugiego paska
const SUBS = { bot: [["rules", "rules"], ["log", "botLog"], ["setup", "botSetup"]], node: [["mine", "rbNodes"], ["traffic", "tfTab"]], relays: [["mine", "rbMine"], ["base", "rbBase"]] };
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
    this._sub = {}; // otwarta podzakładka każdej zakładki, do odświeżenia strony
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
    if (hass.themes !== this._themes) { this._themes = hass.themes; requestAnimationFrame(() => this._backdrop()); }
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
    this._quiet?.();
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

  // Alerty i Sieć UniFi prowadzą prosto do kolejki nadawania: #settings.queue
  _aimed(id) {
    if (id !== "settings.queue" || !this._admin || this._embed) return false;
    history.replaceState(history.state, "", location.pathname + location.search);
    this._part = "queue";
    return true;
  }

  // Ta sama pozycja w menu bocznym: czat z ostatnią rozmową, a na telefonie lista
  _again(id) {
    if (!this._built || (this._tab === "bot" && !this._body.querySelector("mesh-radio-chat-bot")?.ready())) return;
    if (this._aimed(id)) { this._switch("settings"); return; }
    if (this._tab !== "chat") this._switch("chat");
    if (this._client.conv(id)) { this._show(id); return; }
    if (this._narrow) { this._prefs.hidden = true; this._mine.setAttribute("aria-pressed", "false"); this._show(null); } else if (this._current) history.replaceState(history.state, "", `#${encodeURIComponent(this._current)}`);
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
    } else {
      window.addEventListener("popstate", this._back);
      this._quiet = onAgain((id) => this._again(id));
    }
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
    W.applyColors(this, state.prefs);
    if (!this._built || this._admin !== state.user.admin) this._build();
    if (event.type === "state" || event.type === "prefs") { this._header(); this._backdrop(); this._fixed?.draw(); }
    this._items();
    // Kolejność mogła się zmienić przeciąganiem na liście obok
    if (event.type === "prefs" && !this._prefs.hidden && W.isOpen("mine", "order")) { this._lift = null; this._drawPrefs(); }
    if (this._current && !this._client.conv(this._current)) this._show(null);
  }

  _build() {
    const { state } = this._client;
    this._built = true;
    this._admin = state.user.admin;
    this._filter ??= state.prefs.filter;
    if (!this._embed) this._askable();
    this._header1 = el("header");
    this._list = el("div", { class: "items" });
    this._nets = el("div", { class: "filters nets", role: "group", "aria-label": t("netPick") });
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
    // Osoby widzi tylko administrator
    this._plus = !this._embed && state.user.admin && el("button", { class: "plus", type: "button", title: t("newChat"), "aria-label": t("newChat"), onclick: () => this._newChat() }, "+");
    this._name = el("h2");
    this._kind = el("span", { class: "muted" });
    this._mine = el("button", { class: "b own", type: "button", "aria-pressed": "false", onclick: () => { this._prefs.hidden = !this._prefs.hidden; this._mine.setAttribute("aria-pressed", String(!this._prefs.hidden)); this._drawPrefs(); } }, t("mine"));
    this._prefs = el("div", { class: "prefs", hidden: true });
    this._talk = document.createElement("mesh-radio-chat-conversation");
    this._pick = el("div", { class: "center muted" });
    this._seeker = new Seek({ client: this._client, talk: this._talk, told: () => this._lens.setAttribute("aria-pressed", String(this._seeker.on)), everywhere: (text) => { this._searchField.value = text; if (this._narrow) this._go(null); this._typing(); } });
    this._lens = el("button", { class: "lens", type: "button", "aria-pressed": "false", title: t("skHere"), "aria-label": t("skHere"), onclick: () => (this._seeker.on ? this._seeker.close() : this._seeker.open()) }, icon("M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14M16 16l5 5"));
    this._fixed?.stop();
    this._fixed = this._embed ? null : new Fixed({ client: this._client, options: { onWrite: (person) => this._writeTo(person), onMessages: (name) => this._showMessagesOf(name) }, changed: () => this._pinned() });
    this._head = el("div", { class: "head" }, el("button", { class: "menu back", type: "button", "aria-label": t("back"), onclick: () => this._go(null) }, icon("M19 12H5M11 6l-6 6 6 6")), el("div", {}, this._name, this._kind), this._lens, this._fixed?.button(() => this._shown), !this._embed && this._mine);
    this._body = el("div", { class: "body" });
    this._chat = [
      el("aside", {}, this._nets, this._filters, this._seek, this._dates, this._list, ...(this._embed ? [] : [
        el("button", { class: "b", type: "button", onclick: () => this._client.call("read").catch(() => {}) }, t("readAll"))])),
      this._splitter({ store: SIDE, name: "--side", label: t("split"), least: 300, width: () => this._chat[0].offsetWidth, most: () => this._body.clientWidth / 2, sign: 1 }),
      el("section", { class: "talk" }, this._head, this._seeker.root, this._prefs, this._pick, this._talk, this._fixed?.root,
        !this._embed && this._splitter({ store: PINS, name: "--pins", label: t("splitPins"), least: PINS_MIN, width: () => [this._prefs, this._fixed?.root].find((item) => item?.offsetWidth)?.offsetWidth || 0, most: () => this._chat.at(-1).clientWidth - TALK_MIN, sign: -1 })),
    ];
    this._room?.disconnect();
    this._room = new ResizeObserver(([entry]) => {
      const { width } = entry.contentRect;
      if (!width) return;
      entry.target.classList.toggle("column", width >= 1040);
      entry.target.classList.toggle("wide", width >= 900 + SIDE_MIN);
      this._fixed?.place({ wide: width >= 900 + SIDE_MIN });
      this._items();
    });
    this._room.observe(this._chat.at(-1));
    this._subs = el("div", { class: "subs", role: "group" });
    this._root = el("div", { class: "root" }, this._header1, this._body);
    this._root.addEventListener("mesh-radio-chat-view", ({ detail }) => { this._sub[this._tab] = detail; this._header(); });
    this.shadowRoot.replaceChildren(el("style", {}, CSS), this._root);
    this._talk.setup(this._client, this._embed ? this._options = {} : { onWrite: (person) => this._writeTo(person), onMessages: (name) => this._showMessagesOf(name) });
    // Inna zakładka przygotowała tekst: wpisz go w pole, wysyła człowiek
    this._root.addEventListener("mesh-radio-chat-notify", () => { W.openPart("mine", "notify"); this._openMine(); });
    this._root.addEventListener("mesh-radio-chat-read", ({ detail }) => { this._switch("chat"); this._go(detail.conv); });
    this._root.addEventListener("mesh-radio-chat-write", ({ detail }) => { this._switch("chat"); this._go(detail.conv); this._talk.write(detail.text); });
    this._layout();
    if (this._aimed(location.hash.slice(1))) this._tab = "settings";
    this._switch(!["chat", "help"].includes(this._tab) && !this._admin ? "chat" : this._tab);
    if (!this._embed) this._fromAddress();
    else if (!this._linked()) this._show(this._startId());
  }

  _layout() {
    this._root?.classList.toggle("narrow", !!this._narrow);
    this._root?.classList.toggle("open", !!this._current && this._tab === "chat");
  }

  // Motyw podaje obrazek albo gradient. Bez niego zostaje zwykłe tło
  _hasBackdrop() { return !!getComputedStyle(document.documentElement).getPropertyValue("--lovelace-background").trim(); }
  _backdrop() {
    const on = !this._embed && this._tab === "chat" && this._client.state?.prefs.backdrop !== false && this._hasBackdrop();
    this._body?.classList.toggle("backdrop", on);
    this._talk?.toggleAttribute("backdrop", on);
    this._fixed?.backdrop(on);
  }

  _header() {
    const { state } = this._client;
    const red = (id) => [id === "relays" && state.silent && t("rlDot"), state.backup?.[id] && t("kpDot")].filter(Boolean).join(", ");
    const tab = (id, name = id) => el("button", { type: "button", role: "tab", "aria-selected": String(this._tab === id), onclick: () => this._switch(id) }, t(name), red(id) ? el("span", { class: "todo", role: "img", "aria-label": red(id), title: red(id) }) : state.firmware?.[id] && el("span", { class: "todo soft", role: "img", "aria-label": t("fwDot"), title: t("fwDot") }));
    // Na telefonie stan węzła stoi pod nazwą, żeby zmieścił się przycisk Pomocy
    const narrow = !!this._narrow, title = el("h1", {}, t(this._tab === "help" ? "help" : "title"));
    this._header1.replaceChildren(
      el("button", { class: "menu", type: "button", "aria-label": t("menu"), onclick: () => this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })) }, icon("M4 6h16M4 12h16M4 18h16")),
      narrow ? el("div", { class: "named" }, title, this._nodes()) : title,
      ...(state.user.admin && this._tab !== "help" ? [el("nav", { role: "tablist" }, tab("chat"), tab("bot"), tab("node", "nodeTab"), tab("relays"), tab("settings"))] : narrow ? [] : [el("span", { style: "flex:1" })]),
      ...(narrow ? [] : [this._nodes()]), ...(this._embed ? [] : [this._helpButton()]),
    );
    this._drawSubs();
  }

  _drawSubs() {
    W.mark(this);
    const views = SUBS[this._tab];
    if (!views) { this._subs.remove(); return; }
    const now = this._sub[this._tab] || views[0][0];
    this._subs.replaceChildren(...views.map(([id, name]) => el("button", { type: "button", "aria-pressed": String(id === now), onclick: () => { this._sub[this._tab] = id; this._page.show(id); this._drawSubs(); } }, t(name))));
    if (!this._subs.isConnected) this._header1.after(this._subs);
    // Podzakładki zaczynają się pod swoją zakładką
    const tab = this._header1.querySelector("[aria-selected=true]"), left = this._narrow || !tab ? 16 : tab.getBoundingClientRect().left - this._header1.getBoundingClientRect().left + 14;
    this._subs.style.setProperty("--at", `${Math.max(16, Math.round(left))}px`);
  }

  _helpButton() {
    const open = this._tab === "help", name = open ? `← ${t(this._before === "chat" ? "backToChat" : this._before === "node" ? "nodeTab" : this._before)}` : `? ${t("help")}`;
    return el("button", { class: "help-button", type: "button", "aria-label": open ? name.slice(2) : t("help"), onclick: () => this._switch(open ? this._before : "help") }, name);
  }

  async _words() {
    const [{ parse }, answer] = await Promise.all([import(`./podrecznik.js${V}`), fetch(new URL(`./pomoc/pomoc.${W.locale()}.md${V}`, import.meta.url))]);
    if (!answer.ok) throw new Error(answer.statusText);
    return parse(await answer.text());
  }
  _goTo(id) { if (id === "mine") this._openMine(); else this._switch(id); }
  // „?” przy działach: jedno hasło w okienku, bez opuszczania strony
  _askable() {
    W.setHelper(import(`./podrecznik.js${V}`).then(({ helper }) => helper({ load: () => this._words(), admin: this._admin, go: (id) => this._goTo(id), more: (id) => { this._aim = id; this._switch("help"); }, texts: { close: t("close"), more: t("helpMore") } })));
  }

  // Pomoc otwiera się na dziale zakładki, z której ktoś przyszedł
  async _help(box) {
    const open = this._aim || (this._before === "chat" && !this._prefs.hidden ? "mine" : this._before);
    this._aim = "";
    const [{ buildManual }, words] = await Promise.all([import(`./podrecznik.js${V}`), this._words()]);
    box.replaceChildren(await buildManual({
      parts: words, admin: this._admin, open, texts: { search: t("helpSearch"), none: t("helpNone") }, foot: `Mesh Radio Chat + Bot ${this._client.state.version || LOADED}`,
      go: (id) => this._goTo(id),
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
      const settings = this._page = document.createElement(`mesh-radio-chat-${tab}`);
      if (this._sub[tab]) settings.show?.(this._sub[tab]);
      if (tab === "settings" && this._part) { settings.open = this._part; this._part = ""; }
      settings.setup(this._client);
      this._body.replaceChildren(el("div", { class: "scroll" }, settings));
    } else if (this._body.firstChild !== this._chat[0]) this._body.replaceChildren(...this._chat);
    this._header();
    this._backdrop();
    this._layout();
    this._items();
  }

  // Adres pamięta rozmowę: działa „wstecz” na telefonie i wejście prosto z karty
  // Ta sama rozmowa nie może być po obu stronach naraz, więc z lewej otwiera się inna
  _pinned() {
    if (this._fixed.chosen?.talk && this._fixed.chosen.talk === this._shown) { history.replaceState(history.state, "", location.pathname); this._show(null); }
    this._items();
    if (!this._prefs.hidden) this._drawPrefs();
  }

  _go(id, target) {
    if (this._fixed?.holds(id)) { this._fixed.show(target); return; }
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
    if (id !== this._current) this._seeker.close();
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
      this._kind.textContent = [t(W.kindOf(conv, this._client.state)), W.many(this._client.state) && W.NETS[W.netOf(id)], W.onlyBy(this._client.state, conv)].filter(Boolean).join(" · ");
      if (this._talk._id !== id || !this._narrow || changed || target) this._talk.open(id, target);
    }
    this._fixed?.place({ left: conv ? id : null });
    if (!this._prefs.hidden) this._drawPrefs();
    this._layout();
    this._items();
  }

  // Na komputerze od razu widać pierwszą rozmowę prywatną, publicznej nie otwieramy sami
  _first() {
    const { state } = this._client;
    const fixed = this._chat?.at(-1).clientWidth >= 900 + SIDE_MIN ? this._fixed?.chosen?.talk : null;
    const find = (filter) => W.sortConvs(state, W.filterConvs(state, filter)).find((conv) => conv.id !== fixed);
    return find("private") || find("all") || this._client.conv(fixed);
  }

  _items() {
    // Nowa wiadomość w trakcie przeciągania nie może zabrać rozmowy spod kursora
    if (!this._built || this._tab !== "chat" || this._drag) return;
    const { state } = this._client, nets = W.netsIn(state);
    // Wybrana sieć mogła zniknąć razem z węzłem
    const net = nets.length > 1 && nets.includes(this._net) ? this._net : "";
    this._nets.hidden = nets.length < 2;
    this._nets.replaceChildren(...(nets.length > 1 ? ["", ...nets] : []).map((id) => el("button", { class: "chip", type: "button", "aria-pressed": String(net === id), onclick: () => { this._net = id; this._items(); } }, id ? W.NETS[id] : t("netAll"))));
    // Na karcie z kilkoma kanałami filtry i szukanie tylko zabierają miejsce
    for (const node of [this._nets, this._filters, this._seek]) node.classList.toggle("few", !!this._embed && state.convs.length < 6);
    this._filters.replaceChildren(...["all", "new", "private"].map((id) => el("button", { class: "chip", type: "button", "aria-pressed": String(this._filter === id), onclick: () => { this._filter = id; this._items(); } }, t(id))), ...(this._plus ? [this._plus] : []));
    const query = this._searchField.value.trim();
    if ((query.length > 1 || this._range()) && this._found) { this._list.replaceChildren(...this._results()); return; }
    const convs = W.filterConvs(state, this._filter, net).filter((conv) => conv.name.toLowerCase().includes(query.toLowerCase()));
    this._list.replaceChildren(...(convs.length ? this._grouped(convs, !query && this._filter === "all") : [el("p", { class: "muted" }, t(state.convs.length ? "empty" : "noAccess"))]));
  }

  // Grupa w ramce. Nagłówki tylko wtedy, gdy jest co dzielić. Przy filtrze i szukaniu nic nie jest zwinięte
  _grouped(convs, folding) {
    const { state } = this._client, { prefs } = state;
    const { alarm, groups } = W.groupConvs(state, convs);
    // Przy „Nowe” z jednej grupy też widać, z której
    const named = groups.length > 1 || W.groupConvs(state, W.filterConvs(state, "all")).groups.length > 1;
    const save = (change) => this._client.setPrefs(change).catch(() => {});
    return [...alarm.map((conv) => this._item(conv)), ...groups.map(({ id, own, convs: items }) => {
      const closed = folding && prefs.closed.includes(id) && groups.length > 1;
      const unread = items.filter((conv) => W.modeOf(prefs, conv) !== "muted").reduce((sum, conv) => sum + conv.unread, 0);
      const quiet = items.reduce((sum, conv) => sum + conv.unread, 0) - unread;
      const head = named && el("button", { class: "group fold", type: "button", disabled: !folding, "aria-expanded": String(!closed), onclick: () => save({ closed: closed ? prefs.closed.filter((item) => item !== id) : [...prefs.closed, id] }) },
        el("span", { "aria-hidden": "true" }, W.SIGNS_OF[id]), el("span", { class: "gname" }, t(`g_${id}`), el("span", { class: "muted" }, ` ${items.length}`)),
        unread > 0 && el("span", { class: "badge" }, W.newCount(unread)), closed && !unread && quiet > 0 && el("span", { class: "badge quiet" }, String(quiet)), folding && el("span", { "aria-hidden": "true" }, closed ? "▸" : "▾"));
      return el("div", { class: "grp" }, head, ...(closed ? [] : items.map((conv) => this._item(conv, own && folding && { id, items }))));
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
    const by = W.onlyBy(state, conv);
    return el("button", { class: `item${conv.unread && !muted ? " unread" : ""}${alarm ? " alarm" : ""}`, type: "button", "aria-current": String(conv.id === this._shown), onclick: () => this._go(conv.id) },
      el("span", { class: "top" }, W.kindSign(conv, state), el("b", {}, conv.name), W.netMark(state, conv.id), this._fixed?.holds(conv.id) && el("span", { role: "img", title: t("pnTitle"), "aria-label": t("pnTitle") }, "📌"), muted && el("span", { class: "muted" }, t("muted")), el("time", {}, conv.last ? W.when(conv.last.t) : ""), conv.mention && conv.unread > 0 && el("span", { class: "badge at", role: "img", title: t("abBadge"), "aria-label": t("abBadge") }, "@"), conv.unread > 0 && el("span", { class: `badge${muted ? " quiet" : ""}`, "aria-label": W.newCount(conv.unread) }, String(conv.unread))),
      (by || preview) && el("span", { class: "preview" }, [by, preview && `${W.author(conv.last, state.user.id)}: ${W.body(conv.last)}`].filter(Boolean).join(" · ")));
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
    const id = person.conv || `mc:d:${person.key}`;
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

  async _newChat() {
    const { openPeople } = await import(`./osoby.js${V}`);
    openPeople(this.shadowRoot, this._client, (person) => this._writeTo(person));
  }

  // Kreska między kolumnami: lista i rozmowa albo rozmowa i panel z prawej. sign = w którą stronę kolumna rośnie.
  // Szerokość pamięta urządzenie, bo ekrany są różne
  _splitter({ store, name, label, least, width: wide, most, sign }) {
    const set = (width, keep = true) => {
      const now = width && Math.round(Math.min(Math.max(least, most()), Math.max(least, width)));
      if (now) this._body.style.setProperty(name, `${now}px`); else this._body.style.removeProperty(name);
      if (this._chat) line.setAttribute("aria-valuenow", String(Math.round(wide())));
      if (keep) try { if (now) localStorage.setItem(store, String(now)); else localStorage.removeItem(store); } catch (err) { /* tryb prywatny: do zamknięcia strony */ }
    };
    const line = el("div", { class: "split", role: "separator", "aria-orientation": "vertical", "aria-label": label, "aria-valuemin": String(least), title: t("splitHelp"), tabIndex: 0, ondblclick: () => set(0),
      onkeydown: (ev) => { const step = { ArrowLeft: -20, ArrowRight: 20 }[ev.key]; if (step) { ev.preventDefault(); set(wide() + sign * step); } else if (ev.key === "Home") { ev.preventDefault(); set(0); } },
      onpointerdown: (ev) => {
        if (ev.button) return;
        ev.preventDefault();
        const from = ev.clientX, width = wide();
        line.setPointerCapture(ev.pointerId);
        line.classList.add("on");
        let moved = false;
        const move = (now) => { if (moved || Math.abs(now.clientX - from) > 3) { moved = true; set(width + sign * (now.clientX - from), false); } };
        const stop = () => { line.removeEventListener("pointermove", move); line.classList.remove("on"); if (moved) set(wide()); };
        line.addEventListener("pointermove", move);
        for (const type of ["pointerup", "pointercancel"]) line.addEventListener(type, stop, { once: true });
      } });
    let saved = 0;
    try { saved = Number(localStorage.getItem(store)) || 0; } catch (err) { /* bez pamięci zostaje szerokość początkowa */ }
    if (saved >= least) this._body.style.setProperty(name, `${saved}px`);
    return line;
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

  // Do „Prywatne” i „Publiczne” trafia się samo, więc publicznego nikt nie weźmie za prywatny
  _groupPick(conv, save) {
    const { state } = this._client, home = W.homeOf(conv);
    return el("select", { class: "field", "aria-label": `${conv.name}: ${t("inGroup")}`, onchange: (ev) => save(W.moveTo(state.prefs, conv, ev.target.value)) },
      ["mine", home, ...(home === "public" ? ["test"] : [])].map((id) => el("option", { value: id, selected: id === W.groupOf(state, conv) }, `${W.SIGNS_OF[id]} ${t(`g_${id}`)}`)));
  }

  _ordering(save, moveGroup) {
    const { state } = this._client, { prefs } = state, known = state.convs.filter((item) => !this._client.extra.has(item.id));
    const put = (id, items) => save({ order: this._order(id, items), sort: { ...prefs.sort, [id]: "own" } });
    const pair = (run, first, last, names) => el("span", { class: "pair" }, [[-1, "▲", first, names[0]], [1, "▼", last, names[1]]].map(([step, sign, off, name]) => el("button", { class: "chip", type: "button", disabled: off, "aria-label": name, title: name, onclick: () => run(step) }, sign)));
    return el("div", { class: "order" }, el("span", { class: "muted" }, t("orderHelp")), prefs.groups.flatMap((id, index) => {
      const own = prefs.sort[id] === "own", items = W.sortConvs(state, known.filter((item) => W.groupOf(state, item) === id), own);
      if (!items.length && id !== "mine") return [];
      const head = el("div", { class: "head2" }, el("span", { "aria-hidden": "true" }, W.SIGNS_OF[id]), el("span", {}, t(`g_${id}`)),
        items.length > 1 && el("select", { class: "field", "aria-label": `${t(`g_${id}`)}: ${t("orderHow")}`, onchange: (ev) => (ev.target.value === "own" ? put(id, items) : save({ sort: { ...prefs.sort, [id]: "new" } })) }, [["new", "byNew"], ["own", "byOwn"]].map(([value, name]) => el("option", { value, selected: own === (value === "own") }, t(name)))),
        pair((step) => moveGroup(id, step), !index, index === prefs.groups.length - 1, [`${t("groupUp")}: ${t(`g_${id}`)}`, `${t("groupDown")}: ${t(`g_${id}`)}`]));
      const rows = items.map((conv, at) => {
        const shift = (to) => { const list = [...items]; list.splice(to, 0, ...list.splice(at, 1)); put(id, list); };
        const row = el("div", { class: "ord", draggable: true }, el("span", { class: "muted", "aria-hidden": "true" }, "⠿"), el("b", {}, conv.name), this._groupPick(conv, save), pair((step) => shift(at + step), !at, at === items.length - 1, [`${t("moveUp")}: ${conv.name}`, `${t("moveDown")}: ${conv.name}`]));
        row.addEventListener("dragstart", (ev) => { this._lift = { id, at }; ev.dataTransfer.effectAllowed = "move"; ev.dataTransfer.setData("text/plain", conv.name); });
        row.addEventListener("dragend", () => { this._lift = null; });
        row.addEventListener("dragover", (ev) => { if (this._lift?.id === id) { ev.preventDefault(); row.classList.add("over"); } });
        row.addEventListener("dragleave", () => row.classList.remove("over"));
        row.addEventListener("drop", (ev) => { ev.preventDefault(); const from = this._lift?.at; if (from === undefined || from === at) return; const list = [...items]; list.splice(at, 0, ...list.splice(from, 1)); put(id, list); });
        return row;
      });
      return [head, ...(rows.length ? rows : [el("span", { class: "muted" }, t("mineEmpty"))])];
    }));
  }

  // Dźwięk zapisuje się w przeglądarce, a nie na koncie: tablet może milczeć, a komputer grać
  _keepSound(change) { S.save(change); this._drawPrefs(); }

  _own(title) { return el("span", { class: "only" }, title, el("span", { class: "muted" }, t("sdHere"))); }

  _sounds() {
    const now = S.settings(), loud = el("span", { class: "nm" }, `${t("sdVolume")}: ${now.volume} %`);
    return W.part(this._own(t("sdTitle")), el("label", { class: "row" }, el("span", {}, t("sdOn"), el("span", { class: "muted" }, el("br"), t("sdOnHelp"))), el("input", { type: "checkbox", class: "sw", "aria-label": t("sdOn"), checked: now.on, onchange: (ev) => this._keepSound({ on: ev.target.checked }) })),
      ...(now.on ? [el("label", { class: "stack" }, loud, el("input", { type: "range", min: 5, max: 100, step: 5, value: now.volume, oninput: (ev) => { loud.textContent = `${t("sdVolume")}: ${ev.target.value} %`; }, onchange: (ev) => S.save({ volume: Number(ev.target.value) }) })),
        el("div", { class: "row" }, el("span", {}, t("sdListen")), el("span", { class: "pair" }, [["plain", "sdPlain"], ["alarm", "sdAlarm"]].map(([kind, name]) => el("button", { class: "b", type: "button", onclick: () => S.play(kind).catch(() => {}) }, `▶ ${t(name)}`)))),
        el("span", { class: "muted" }, t("sdHelp"))] : []));
  }

  _soundPeople() {
    const now = S.settings(), person = el("input", { class: "field", placeholder: t("sdPerson"), "aria-label": t("sdPerson"), maxLength: 60, style: "flex:1 1 160px;width:auto" });
    const add = () => { const name = person.value.trim(); if (name) this._keepSound({ people: [...new Set([...now.people, name])] }); };
    person.addEventListener("keydown", (ev) => { if (ev.key === "Enter") { ev.preventDefault(); add(); } });
    return W.part(this._own(t("sdPeople")), el("span", { class: "muted" }, t("sdPeopleHelp")),
      el("div", { class: "mark" }, now.people.map((name) => el("button", { class: "chip", type: "button", "aria-label": `${t("remove")}: ${name}`, onclick: () => this._keepSound({ people: now.people.filter((item) => item !== name) }) }, name, el("span", { "aria-hidden": "true" }, "✕"))), person, el("button", { class: "b", type: "button", onclick: add }, t("add"))));
  }

  _byGroup(rows) {
    const { state } = this._client;
    return state.prefs.groups.flatMap((id) => {
      const items = W.sortConvs(state, state.convs.filter((conv) => W.groupOf(state, conv) === id), state.prefs.sort[id] === "own");
      return items.length ? rows(id, items) : [];
    });
  }

  _notifyFor(conv, on, save) {
    const { notify } = this._client.state.prefs, alarm = W.isAlarm(this._client.state, conv);
    return save({ notify: alarm ? { ...notify, alarm: on } : { ...notify, convs: { ...notify.convs, [conv.id]: on } } });
  }

  // Wszystkie rozmowy naraz, także ukryte: jak wyglądają na liście, czy dzwoni telefon i czy gra to urządzenie
  _talks(save) {
    const { state } = this._client, { prefs } = state, phone = state.phone, conv = this._shown && this._client.conv(this._shown), now = S.settings();
    const cols = phone ? "r" : "r two", modes = ["normal", "muted", "hidden"];
    const plays = (item, mode) => {
      if (mode === "normal" && W.isAlarm(state, item)) return el("span", { class: "say dim" }, el("span", {}, t("sdTitle")), t(now.on ? "sdAlways" : "sdOffNow"));
      const off = mode !== "normal";
      return el("label", { class: `say${off || !now.on ? " shut" : ""}`, title: off ? t("sdMuted") : "" }, el("span", {}, t("sdTitle")), el("input", { type: "checkbox", class: "sw", "aria-label": `${t("sdTitle")}: ${item.name}`, disabled: off || !now.on, checked: !off && S.chosen(state, item), onchange: (ev) => this._keepSound({ convs: { ...now.convs, [item.id]: ev.target.checked } }) }));
    };
    // Zaznaczona grupa obejmuje też rozmowy, które dojdą później
    const whole = (id, items) => {
      const count = items.filter((item) => S.chosen(state, item)).length, name = `${t("sdTitle")}, ${t("sdGroup")}: ${t(`g_${id}`)}`;
      const box = el("input", { type: "checkbox", "aria-label": name, disabled: !now.on, checked: count === items.length, onchange: (ev) => { const convs = { ...now.convs }; for (const item of items) delete convs[item.id]; this._keepSound({ groups: { ...now.groups, [id]: ev.target.checked }, convs }); } });
      box.indeterminate = count > 0 && count < items.length;
      return el("label", { class: now.on ? "" : "shut" }, box, t("sdGroup"));
    };
    return el("div", { class: "talks" }, el("p", { class: "muted here" }, t("rmHere")),
      !now.on && el("div", { class: "row here" }, el("span", {}, t("sdOffHere")), el("button", { class: "b", type: "button", onclick: () => this._keepSound({ on: true }) }, t("sdTurnOn"))),
      el("div", { class: `${cols} h` }, el("span", {}, t("rmChat")), el("span", {}, t("rmList")), phone && el("span", {}, t("rmPhone")), el("span", {}, t("sdTitle"))),
      ...this._byGroup((id, items) => [el("div", { class: "g" }, el("span", {}, `${W.SIGNS_OF[id]} ${t(`g_${id}`)}`), whole(id, items)), ...items.map((item) => {
        const mode = W.modeOf(prefs, item), open = item.id === conv?.id;
        return el("div", { class: `${cols}${open ? " now" : ""}${mode === "hidden" ? " off" : ""}`, role: "group", "aria-label": item.name }, el("div", {}, el("b", {}, item.name), W.netMark(state, item.id), open && el("span", { class: "muted" }, t("rmOpen"))),
          el("div", { class: "seg" }, modes.map((name) => el("button", { type: "button", "aria-pressed": String(name === mode), onclick: () => save({ modes: { ...prefs.modes, [item.id]: name } }) }, t(`rm_${name}`)))),
          el("div", { class: "both" }, phone && el("label", { class: "say" }, el("span", {}, t("rmPhone")), el("input", { type: "checkbox", class: "sw", "aria-label": `${t("sPhone")}: ${item.name}`, checked: W.wants(state, item), onchange: (ev) => this._notifyFor(item, ev.target.checked, save) })), plays(item, mode)));
      })]),
      el("p", { class: "muted" }, t("modeHelp")),
      conv?.private && conv.last && state.user.admin && !this._client.extra.has(conv.id) && el("div", { class: "stack" }, this._forget(conv), el("span", { class: "muted" }, t("cdChatHelp"))));
  }

  _alerts(save) {
    const { state } = this._client, { prefs } = state, { notify } = prefs, { admin } = state.user;
    const line = (name, help, checked, change, some) => {
      const sw = el("input", { type: "checkbox", class: "sw", checked, "aria-label": name, onchange: (ev) => change(some || ev.target.checked) });
      sw.indeterminate = !!some;
      return el("label", { class: "row" }, el("span", {}, name, help && el("span", { class: "muted" }, el("br"), help)), sw);
    };
    const simple = (key, label, help) => line(t(label), help && t(help), notify[key] ?? true, (on) => save({ notify: { ...notify, [key]: on } }));
    const people = state.convs.filter((conv) => conv.private), on = people.filter((conv) => W.wants(state, conv)).length;
    const parts = [this._sounds()];
    if (!state.phone) parts.push(el("p", { class: "muted stack" }, t("nNone")));
    else {
      const all = (value) => save({ notify: { ...notify, direct: value, convs: Object.fromEntries(Object.entries(notify.convs).filter(([id]) => W.isChannel(id))) } });
      const mixed = on > 0 && on < people.length, whole = people.length ? on === people.length : notify.direct;
      const which = people.length > 0 && el("button", { class: "link fold", type: "button", "aria-expanded": String(!!this._whoRings), onclick: () => { this._whoRings = !this._whoRings; this._drawPrefs(); } }, `${t("nOn")} ${on} ${t("ndOf")} ${people.length}`);
      const close = () => { this._whoRings = false; this._drawPrefs(); };
      parts.push(W.part(t("sPhone"), ...[
        admin && line(t("nPrivate"), t("nPrivateHelp"), whole, all, mixed),
        admin && which && el("div", {}, which, this._whoRings && W.tip(() => which, close, ...people.map((conv) => el("label", { class: "ln" }, el("span", {}, conv.name), el("input", { type: "checkbox", class: "sw", "aria-label": conv.name, checked: W.wants(state, conv), onchange: (ev) => this._notifyFor(conv, ev.target.checked, save) }))))),
        el("p", { class: "muted", style: "margin:0" }, t("nRooms"))].filter(Boolean)));
    }
    parts.push(this._aboutMe(save, line));
    if (S.settings().on) parts.push(this._soundPeople());
    if (state.phone && admin) parts.push(W.part(t("nMore"), simple("offline", "nOffline"), simple("failed", "nFailed"), simple("firmware", "nFirmware")));
    return el("div", { class: "stacked" }, parts);
  }

  // Nazwy węzłów i przekaźników są tu same, własne słowa dopisuje konto
  _aboutMe(save, line) {
    const { state } = this._client, { prefs } = state, words = prefs.words || [], error = el("span", { class: "error", role: "alert" });
    const field = el("input", { class: "field", placeholder: t("abPlace"), "aria-label": t("abWords"), maxLength: 30, style: "flex:1 1 160px;width:auto" });
    const add = () => {
      const word = field.value.trim();
      if (word.replace(/[ \-_./]/g, "").length < 3) { error.textContent = word ? t("abShort") : ""; return; }
      save({ words: [...words, word] });
    };
    field.addEventListener("keydown", (ev) => { if (ev.key === "Enter") { ev.preventDefault(); add(); } });
    // Kliknięcie, bo telefon nie ma myszy. Na komputerze wystarczy też najechać
    const place = el("div"), ask = el("button", { class: "q", type: "button", title: t("abSigns"), "aria-label": t("abSigns"), "aria-expanded": "false" }, "?");
    let by = "", timer;
    const show = (how) => {
      clearTimeout(timer);
      by = how;
      ask.setAttribute("aria-expanded", String(!!how));
      place.replaceChildren(...(how ? [W.tip(() => ask, () => { show(""); ask.focus(); }, el("b", {}, t("abOnly")),
        el("table", { class: "same" }, ["i", "l", "o", "gap", "cyr"].map((id) => el("tr", {}, el("th", {}, t(`ab_${id}`)), el("td", {}, t(`ab_${id}Help`))))), el("b", {}, t("abNot")), el("div", { class: "muted" }, t("abNotHelp")))] : []));
    };
    ask.addEventListener("click", () => show(by === "click" ? "" : "click"));
    ask.addEventListener("pointerenter", (ev) => { if (ev.pointerType === "mouse" && !by) timer = setTimeout(() => show("hover"), 250); });
    ask.addEventListener("pointerleave", () => { clearTimeout(timer); if (by === "hover") timer = setTimeout(() => { if (by === "hover" && !place.matches(":hover")) show(""); }, 300); });
    place.addEventListener("pointerleave", () => { if (by === "hover") show(""); });
    const similar = el("div", { class: "row" }, el("span", { style: "display:flex;align-items:center" }, t("abSimilar"), ask), el("input", { type: "checkbox", class: "sw", "aria-label": t("abSimilar"), checked: prefs.similar !== false, onchange: (ev) => save({ similar: ev.target.checked }) }));
    return W.part(t("abTitle"), ...[state.phone && line(t("abOn"), t("abOnHelp"), prefs.notify.mention ?? true, (mention) => save({ notify: { ...prefs.notify, mention } })),
      S.settings().on && line(t("sdMention"), t("sdMentionHelp"), S.settings().mention, (mention) => this._keepSound({ mention })),
      state.mentions?.length > 0 && el("div", { class: "stack" }, el("span", { class: "muted" }, `${t("abOwn")}:`), el("div", { class: "mark" }, state.mentions.map((name) => el("span", { class: "auto" }, name)))),
      el("div", { class: "stack" }, el("span", { class: "muted" }, `${t("abWords")} (${words.length} ${t("ndOf")} 10):`),
        words.length > 0 && el("div", { class: "mark" }, words.map((word) => el("button", { class: "chip", type: "button", "aria-label": `${t("remove")}: ${word}`, onclick: () => save({ words: words.filter((item) => item !== word) }) }, word, el("span", { "aria-hidden": "true" }, "✕")))),
        words.length < 10 && el("div", { class: "mark" }, field, el("button", { class: "b", type: "button", onclick: add }, t("add"))), error, el("span", { class: "muted" }, t("abHelp"))),
      similar, place].filter(Boolean));
  }

  _drawPrefs() {
    const { state } = this._client;
    const { prefs } = state;
    const save = async (change, redraw = true) => {
      await this._client.setPrefs(change).catch(() => {});
      if (redraw) this._drawPrefs();
    };
    const toggle = (key, label, help) => el("label", { class: "row" }, el("span", {}, t(label), help && el("span", { class: "muted" }, el("br"), t(help))), el("input", { type: "checkbox", class: "sw", checked: prefs[key], onchange: (ev) => save({ [key]: ev.target.checked }) }));
    const choice = (label, value, options, change) => el("label", { class: "row" }, el("span", {}, label), el("select", { class: "field", onchange: (ev) => change(ev.target.value) }, options.map(([id, name]) => el("option", { value: id, selected: id === value }, name))));
    const size = el("span", {}, `${t("size")}: ${prefs.size} px`);
    const moveGroup = (id, step) => {
      const groups = [...prefs.groups], from = groups.indexOf(id), to = from + step;
      if (to < 0 || to >= groups.length) return;
      [groups[from], groups[to]] = [groups[to], groups[from]];
      save({ groups });
    };
    // Kolor startowy w okienku wyboru: to, co widać teraz
    const shown = (key) => {
      const probe = el("span", { style: `color:var(--c-${key})` });
      this._prefs.append(probe);
      const values = getComputedStyle(probe).color;
      probe.remove();
      return W.toHex(values);
    };
    const hidden = state.convs.filter((item) => W.modeOf(prefs, item) === "hidden").length;
    const box = (...rows) => el("div", { class: "set" }, rows.filter(Boolean));
    const items = [["look", t("ndLook"), box(
      el("label", { class: "stack" }, size, el("input", { type: "range", min: 14, max: 24, value: prefs.size, oninput: (ev) => { size.textContent = `${t("size")}: ${ev.target.value} px`; }, onchange: (ev) => save({ size: Number(ev.target.value) }) })),
      this._hasBackdrop() && toggle("backdrop", "backdrop", "backdropHelp"), toggle("details", "showDetails"), toggle("distance", "showDistance", "showDistanceHelp"), toggle("signal", "showSignal", "showSignalHelp"),
      ...["mine", "other", "new", "alarm"].map((key) => el("label", { class: "row" }, el("span", {}, `${t("color")}: ${t(`c_${key}`)}`), el("input", { type: "color", value: shown(key), onchange: (ev) => save({ colors: { ...prefs.colors, [key]: ev.target.value } }) }))),
      Object.keys(prefs.colors).length > 0 && el("button", { class: "b", type: "button", onclick: () => save({ colors: {} }) }, t("themeColors")),
      el("div", { class: "stack" }, el("b", { class: "nm" }, t("myIcons")), el("span", { class: "muted" }, t("iconsHelp")),
        el("div", { class: "mark" }, W.ownIcons(this._client).map((sign, index, all) => el("button", { class: "chip", type: "button", "aria-label": `${t("iconDrop")} ${sign}`, title: t("iconDrop"), onclick: () => save({ icons: all.filter((_, at) => at !== index).join(" ") }) }, sign, el("span", { "aria-hidden": "true" }, "✕"))), W.iconAdder(this._client, () => this._drawPrefs()))),
    )], ["list", t("ndList"), box(
      toggle("collapse", "collapse", "collapseHelp"), toggle("enter", "enterSend", "enterHelp"),
      choice(t("startFilter"), prefs.filter, ["all", "new", "private"].map((id) => [id, t(id)]), (filter) => save({ filter })),
      el("label", { class: "stack" }, el("span", {}, t("badge")), el("select", { class: "field", onchange: (ev) => save({ badge: ev.target.value }) }, ["all", "important", "private", "off"].map((id) => el("option", { value: id, selected: id === prefs.badge }, t(`b_${id}`)))), el("span", { class: "muted" }, t("badgeHelp"))),
    )], ...(this._fixed ? [["side", t("pnSide"), this._fixed.section()]] : []), ["order", t("ndOrder"), this._ordering(save, moveGroup)], ["talks", t("rmTitle"), this._talks(save)], ["notify", t("ndNotify"), this._alerts(save)]];
    if (prefs.hide?.length) items.push(["put", t("hiddenPeople"), box(...prefs.hide.map((name) => el("div", { class: "row" }, el("span", {}, name), el("button", { class: "chip", type: "button", onclick: () => save({ hide: prefs.hide.filter((item) => item !== name) }) }, t("show")))))]);
    const list = W.parts("mine", items);
    list.status("look", `${prefs.size} px`);
    if (this._fixed) list.status("side", this._fixed.status);
    list.status("order", state.prefs.groups.filter((id) => state.convs.some((item) => W.groupOf(state, item) === id)).map((id) => t(`g_${id}`)).join(", "));
    list.status("notify", `${t("sdTitle")}: ${t(S.settings().on ? "sdOnNow" : "sdOffNow")}`);
    list.status("talks", hidden ? `${t("rmGone")}: ${hidden}` : "");
    if (prefs.hide?.length) list.status("put", String(prefs.hide.length));
    const top = this._prefs.scrollTop;
    this._prefs.replaceChildren(el("div", { class: "side-top" }, el("h2", {}, t("mine")), el("button", { type: "button", title: t("close"), "aria-label": t("close"), onclick: () => this._mine.click() }, "✕")), list.root, el("div", { class: "foot" }, el("button", { class: "b", type: "button", onclick: () => this._mine.click() }, t("close"))));
    this._prefs.scrollTop = top;
  }
}
if (!customElements.get("mesh-radio-chat-panel")) customElements.define("mesh-radio-chat-panel", Panel);
