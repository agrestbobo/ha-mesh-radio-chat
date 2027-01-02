// Jedna rozmowa: wiadomości i pole do pisania. Używa jej widok i karta „Rozmowa”.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { GROUPS } = await import(`./ikonki.js${V}`);
const { span } = await import(`./zegar.js${V}`);
const { places } = await import(`./szukaj.js${V}`);
const { t, el, bytes } = W;
const RECENT = "mesh-radio-chat-ikonki";
const split = (text) => String(text || "").split(/\s+/).filter(Boolean);
const recent = () => { try { return JSON.parse(localStorage.getItem(RECENT)) || []; } catch (err) { return []; } };

const CSS = `${W.CSS}
/* Pomarańczowy, w ciemnym motywie jaśniejszy, w jasnym ciemniejszy. Czerwony znaczy tu błąd i alarm */
.public{--open:color-mix(in srgb,#f26a00 72%,var(--primary-text-color))}.warn.public{display:flex;align-items:center;gap:8px;font-weight:500;color:var(--open)}.public svg{width:20px;height:20px;flex:none;fill:currentColor}textarea.public{border:2px solid var(--open)}
/* Podczas pisania jedna ramka, a nie dwie obok siebie. Na prywatnych szara, bo kolor motywu bywa podobny do pomarańczowego */
textarea.field:focus-visible{outline-color:color-mix(in srgb,var(--primary-text-color) 60%,transparent);outline-offset:-1px}textarea.public:focus-visible{outline-color:var(--open);outline-offset:-2px}
:host{display:flex;flex-direction:column;min-height:0;min-width:0}
.list{flex:1;min-height:0;overflow-y:auto;padding:14px 16px;display:flex;flex-direction:column;gap:10px;overscroll-behavior:contain}
.day{align-self:center;font-size:13px;color:var(--secondary-text-color);padding:4px 0}.day.fresh{align-self:stretch;text-align:center;color:var(--primary-text-color);font-weight:500;border-bottom:1px solid var(--primary-color)}
.down{position:relative;height:0;z-index:1}.down button{position:absolute;right:14px;bottom:10px;box-shadow:0 3px 12px rgba(0,0,0,.4);border-radius:22px}
.msg{max-width:min(620px,88%);align-self:flex-start}.msg.mine{align-self:flex-end}
.bubble{border:2px solid transparent;border-radius:14px;padding:8px 13px;line-height:1.4;background:var(--c-other);color:var(--c-other-text);overflow-wrap:anywhere;white-space:pre-wrap}
.mine .bubble{background:var(--c-mine);color:var(--c-mine-text)}.bubble{transition:border-color 1.2s}.new .bubble{border-color:var(--c-new)}.about .bubble{border-color:var(--primary-color)}.bubble mark{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff));border-radius:5px;padding:1px 5px;font-weight:600}.alarm .bubble{background:var(--c-alarm);color:var(--c-alarm-text)}
.bubble b{display:block;font-weight:600}.bubble .who{display:block;font:inherit;font-weight:600;color:inherit;background:none;border:0;padding:6px 13px 4px;margin:-8px -13px -2px;text-align:left;text-decoration:underline dotted;text-underline-offset:3px;max-width:calc(100% + 26px);overflow-wrap:anywhere}
/* Neutralna szarość, żeby menu odcinało się od dymków w każdym motywie */
.person{--grey:color-mix(in srgb,#8a8a8a 42%,var(--card-background-color,#fff));width:min(340px,100%);margin:6px 0 8px;overflow:hidden;background:var(--grey);border:1px solid color-mix(in srgb,#8a8a8a 75%,var(--card-background-color,#fff));border-radius:10px;box-shadow:0 6px 18px rgba(0,0,0,.35)}
.person>*{display:block;padding:10px 14px}.person>*+*{border-top:1px solid color-mix(in srgb,currentColor 18%,transparent)}.person>.error:empty{display:none}
.person .b{width:100%;text-align:left;background:none;border-width:0;border-radius:0}.person>.b+.b,.person>.muted+.b{border-top-width:1px}.person .b:hover:enabled{background:color-mix(in srgb,currentColor 12%,transparent);border-color:color-mix(in srgb,currentColor 18%,transparent)}
.through{font-weight:400;font-size:12px;opacity:.75;margin-left:6px}.relay{background:none;border:0;padding:4px 0;color:inherit;text-decoration:underline;text-underline-offset:3px;text-align:left;overflow-wrap:anywhere}.relay[aria-expanded=true]{color:var(--primary-color)}.relay-info:not(:empty){background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:10px;padding:8px 12px;margin:4px 0;color:var(--primary-text-color)}
.person .muted{font-size:13px;color:var(--primary-text-color);opacity:.85}.person .error{background:var(--card-background-color)}
.bubble a{color:inherit}
.meta{display:flex;flex-wrap:wrap;align-items:center;gap:0 12px;font-size:13px;color:var(--secondary-text-color);padding:0 4px;min-height:28px}.mine .meta{justify-content:flex-end}
.more{font-size:13px;line-height:1.5;color:var(--secondary-text-color);padding:0 4px 4px}
${W.TIP_CSS}
.meta .fold[aria-expanded=true]{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff));border-radius:14px;padding:2px 10px;min-height:28px;text-decoration:none;font-weight:600}
.more.tip{padding:10px 50px 10px 14px;color:var(--primary-text-color)}.mine .tip{margin-left:auto}
.tip .line{display:grid;grid-template-columns:minmax(76px,auto) 1fr;gap:0 10px;align-items:baseline;padding:2px 0}.tip .line>:first-child{color:var(--secondary-text-color)}.tip .line .relay-info{grid-column:2}
.tip .foot{display:flex;flex-wrap:wrap;gap:0 20px;margin:6px -36px 0 0;padding-top:4px;border-top:1px solid var(--divider-color)}
.quote{display:block;width:100%;box-sizing:border-box;margin:2px 0 6px;padding:5px 10px;border:0;border-left:3px solid currentColor;border-radius:6px;background:color-mix(in srgb,currentColor 10%,transparent);font:inherit;font-size:.88em;color:inherit;text-align:left;white-space:normal;overflow-wrap:anywhere}.quote>span{font-weight:600}
.reacts{display:flex;flex-wrap:wrap;gap:4px;margin:-6px 8px 0;position:relative}.mine .reacts{justify-content:flex-end}.reacts span{background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:14px;padding:2px 9px;font-size:15px;line-height:1.4}
.answer{display:flex;align-items:center;gap:10px;border-left:3px solid var(--primary-color);padding:2px 0 2px 10px;font-size:14px}.answer[hidden]{display:none}.answer>div{flex:1;min-width:0}.answer b,.answer>div>span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.answer>div>span{color:var(--secondary-text-color)}
.older{align-self:center}
form{border-top:1px solid var(--divider-color);padding:12px 16px;display:flex;flex-direction:column;gap:8px}
.line{display:flex;gap:10px;align-items:flex-end}textarea.field{flex:1;padding:10px 12px;resize:none;line-height:1.35;max-height:160px}
.under{display:flex;align-items:center;gap:6px 12px;flex-wrap:wrap;font-size:13px;color:var(--secondary-text-color)}.under .count{margin-left:auto}.over{color:var(--st-bad);font-weight:700}
.via{background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:18px;padding:0 10px;min-height:36px;font-size:14px;min-width:0;max-width:min(100%,230px);text-overflow:ellipsis}.region{white-space:nowrap}
.icons{border:1px solid var(--divider-color);border-radius:12px;padding:8px;display:flex;flex-direction:column;gap:6px}
.tabs{display:flex;flex-wrap:wrap;gap:4px}.tabs button{font-size:19px;padding:0 9px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(44px,1fr));max-height:180px;overflow-y:auto;overscroll-behavior:contain}.grid button{background:none;border:0;min-height:44px;font-size:22px;padding:0}
.warn{font-size:14px}.adder{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.bubble mark.hit{background:color-mix(in srgb,var(--primary-color) 45%,transparent);color:inherit;padding:1px 0;font-weight:inherit}.hitnow .bubble{border-color:var(--primary-color)}.hitnow .bubble mark.hit{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff))}
/* Tło motywu: małe napisy stoją na nim wprost, więc dostają podkładkę */
:host([backdrop]) .meta,:host([backdrop]) .day:not(.fresh){width:fit-content;max-width:100%;box-sizing:border-box;border-radius:10px;padding:0 8px;background:color-mix(in srgb,var(--primary-background-color) 78%,transparent)}:host([backdrop]) .mine .meta{margin-left:auto}:host([backdrop]) form,:host([backdrop]) .hid{background:color-mix(in srgb,var(--primary-background-color) 85%,transparent)}
.hid{flex:none;display:flex;align-items:center;justify-content:center;gap:10px;padding:2px 16px;border-top:1px solid var(--divider-color)}.hid .link{min-height:40px}.dim{opacity:.55}.found .bubble{outline:3px solid var(--primary-color);outline-offset:2px}.person .b{height:auto;padding-top:8px;padding-bottom:8px}.person .b .muted{font-size:13px}`;

class Conversation extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    // Kliknięcie obok zamyka okienko przekaźnika
    this.shadowRoot.addEventListener("click", (ev) => { if (this._opened && !ev.target.closest(".relay,.relay-info")) this._closeRelay(); });
    this._rows = new Map();
    this._open = new Set();
    this._group = null;
    this._seen = () => { this._markRead(); this._calm(); };
  }

  // writable: false ukrywa pole do pisania, count ogranicza liczbę wiadomości (karta)
  setup(client, options = {}) {
    this._client = client;
    this._options = options;
    if (!this._built) this._build();
    this._listen();
  }

  connectedCallback() { if (this._client) { this._listen(); if (this._id) this.open(this._id); } }
  disconnectedCallback() {
    this._saveDraft();
    this._stop?.();
    this._stop = null;
    document.removeEventListener("visibilitychange", this._seen);
    clearTimeout(this._reading);
    clearTimeout(this._fading);
    this._closePerson();
  }

  _listen() {
    if (this._stop) return;
    this._stop = this._client.listen((event) => this._event(event));
    document.addEventListener("visibilitychange", this._seen);
  }

  get conv() { return this._client.conv(this._id); }

  _build() {
    this._built = true;
    this._list = el("div", { class: "list", role: "log", "aria-label": t("chat"), onscroll: () => { this._bottom = this._atBottom(); this._jump(); clearTimeout(this._reading); this._reading = setTimeout(() => this._markRead(), 250); } });
    this._latest = el("button", { class: "go", type: "button", hidden: true, onclick: () => { this._list.scrollTop = this._list.scrollHeight; this._bottom = true; this._markRead(); this._jump(); } });
    // Ikonki, klawiatura telefonu i dłuższe pole zmniejszają listę. Najnowsza wiadomość ma zostać widoczna
    this._size = new ResizeObserver(() => { if (this._bottom) this._list.scrollTop = this._list.scrollHeight; });
    this._size.observe(this._list);
    this._text = el("textarea", { class: "field", rows: 1, oninput: () => { this._typed(); this._saveDraft(); }, onkeydown: (ev) => this._key(ev), "aria-label": t("write") });
    this._go = el("button", { class: "go", type: "submit" }, t("send"));
    this._count = el("span", { class: "count" });
    this._info = el("span");
    this._via = el("select", { class: "via", "aria-label": t("via"), onchange: (ev) => this._client.setPrefs({ via: { ...this._client.state.prefs.via, [this._id]: ev.target.value } }).catch(() => {}) });
    this._warn = el("span", { class: "warn muted" });
    this._error = el("span", { class: "error", role: "alert" });
    this._answer = el("div", { class: "answer", hidden: true });
    this._iconsButton = el("button", { class: "chip", type: "button", "aria-pressed": "false", onclick: () => this._toggleIcons() }, `😊 ${t("icons")}`);
    this._icons = el("div", { class: "icons", hidden: true });
    // Kursor zostaje w polu, więc ikonka trafia tam, gdzie się pisze
    for (const type of ["pointerdown", "mousedown"]) this._icons.addEventListener(type, (ev) => { if (!ev.target.closest("input")) ev.preventDefault(); });
    this._form = el("form", { onsubmit: (ev) => { ev.preventDefault(); this._send(); } },
      this._warn, this._answer, el("div", { class: "line" }, this._text, this._go), this._icons,
      el("div", { class: "under" }, this._iconsButton, this._via, this._info, this._count), this._error);
    this._hiddenBar = el("div", { class: "hid muted", hidden: true });
    this.shadowRoot.append(el("style", {}, CSS), this._list, el("div", { class: "down" }, this._latest), this._hiddenBar, this._form);
  }

  // target: wiadomość z wyszukiwania, do której trzeba przewinąć. Bez niej rozmowa otwiera się przy pierwszej nieprzeczytanej
  async open(id, target) {
    if (this._id !== id) {
      this._shownHidden = false;
      this._query = "";
      this._hit = null;
      this._saveDraft();
      this._id = id;
      this._error.textContent = "";
      this._answerTo(null);
      this._open.clear();
      this._text.value = this._client.drafts.get(id) || "";
      this._since = this.conv?.since ?? Infinity;
      this._read = this._calmed = 0;
    }
    // Karta z kilkoma ostatnimi wiadomościami zawsze pokazuje najnowsze
    const fresh = !target && !this._options.count && this.conv?.unread > 0;
    if (fresh) this._since = this.conv.since;
    this._closePerson();
    this._reset();
    this._compose();
    try {
      await (target ? this._client.reach(id, target) : this._client.load(id, fresh ? this._since : undefined));
    } catch (err) {
      if (this._id === id) this._list.replaceChildren(el("div", { class: "error" }, W.problem(err)));
      return;
    }
    if (this._id !== id) return;
    this._draw(true);
    this._point(target);
    if (fresh) this._toFresh();
    this._markRead();
    this._jump();
  }

  // Gdy nieprzeczytane mieszczą się na ekranie, najlepiej widać je z samego dołu
  _toFresh() {
    const list = this._list, mark = this._rows.get("fresh") || list.querySelector(".msg.new");
    if (!mark) return;
    const top = (node) => node.getBoundingClientRect().top - list.getBoundingClientRect().top + list.scrollTop;
    if (list.scrollHeight - top(mark) <= list.clientHeight) return;
    let before = mark.previousElementSibling;
    while (before && !before.classList.contains("msg")) before = before.previousElementSibling;
    // Bardzo długa wcześniejsza wiadomość zepchnęłaby nowe poza ekran
    const from = before && top(mark) - top(before) < list.clientHeight / 2 ? before : mark;
    this._bottom = false;
    list.scrollTop = top(from) - 8;
  }

  // Przycisk na dół, gdy ktoś jest wyżej
  _jump() {
    const list = this._list, left = list.scrollHeight - list.scrollTop - list.clientHeight, unread = this.conv?.unread || 0;
    this._latest.hidden = !!this._options.count || left < 80 || !(unread || left > list.clientHeight / 2);
    this._latest.textContent = `↓ ${t("latest")}${unread ? ` (${unread})` : ""}`;
  }

  _point(target) {
    const row = target && this._rows.get(target);
    if (!row) return;
    this._bottom = false;
    row.scrollIntoView({ block: "center" });
    row.classList.add("found");
    setTimeout(() => row.classList.remove("found"), 4000);
  }

  // Szukanie w tej rozmowie: podświetl tekst i pokaż wskazaną wiadomość, także starszą, jeszcze niewczytaną
  async mark(query, id) {
    const conv = this._id;
    this._query = query;
    this._hit = id;
    if (!this._client.cache.has(conv)) return;
    if (id) { try { await this._client.reach(conv, id); } catch (err) { return; } }
    if (this._id !== conv || this._hit !== id) return;
    this._draw();
    const row = id && this._rows.get(id);
    if (row) { this._bottom = false; row.scrollIntoView({ block: "center" }); }
  }

  _saveDraft() { if (this._id) this._client.drafts.set(this._id, this._text.value); }
  _reset() { this._rows.clear(); this._list.replaceChildren(el("div", { class: "muted day" }, t("loading"))); }

  // Stały panel: przeczytane dopiero po dotknięciu albo pisaniu
  touch() { this._markRead(true); }
  focusText() { if (!this._form.hidden) this._text.focus(); }

  _markRead(touched = false) {
    if (this._options.passive && !touched) return;
    const { conv } = this, cached = this._client.cache.get(this._id);
    if (!this.isConnected || !conv?.unread || document.visibilityState !== "visible" || !cached) return;
    if (this._options.count || this._atBottom()) {
      conv.unread = 0;
      conv.mention = false;
      this._read = cached.list.at(-1)?.t || 0;
      this._client.call("read", { conv: this._id }).catch(() => {});
    } else {
      // Przeczytane jest to, do czego ktoś doszedł
      const end = this._list.getBoundingClientRect().bottom + 4;
      const seen = cached.list.findLast((msg) => { const row = this._rows.get(msg.i); return row && row.getBoundingClientRect().bottom <= end; });
      if (!seen || seen.t <= conv.since) return;
      const me = this._client.state.user.id;
      conv.since = this._read = seen.t;
      conv.unread = cached.list.filter((msg) => msg.t > seen.t && W.isUnread(msg, me) && !W.isHidden(this._client.state, this._id, msg)).length;
      this._client.call("read", { conv: this._id, until: seen.t }).catch(() => {});
    }
    this._calm();
    this._jump();
  }

  // Ramka nowej wiadomości łagodnie gaśnie chwilę po przeczytaniu. Przy schowanej karcie czeka
  _calm() {
    if (!(this._read > this._calmed) || document.visibilityState !== "visible") return;
    clearTimeout(this._fading);
    this._fading = setTimeout(() => {
      if (document.visibilityState !== "visible") return;
      this._calmed = this._read;
      for (const msg of this._client.cache.get(this._id)?.list || []) if (msg.t <= this._calmed) this._rows.get(msg.i)?.classList.remove("new");
    }, 2000);
  }

  _event(event) {
    if (!this._id) return;
    if (event.type === "failed") return;
    if (event.type === "state" || event.type === "prefs") { this._compose(); if (this._client.cache.has(this._id)) { this._draw(); this._jump(); } return; }
    if (event.type === "delete") { this._draw(); this._jump(); return; }
    if (event.conv !== this._id) return;
    if (event.type === "read") { this._jump(); return; }
    this._draw();
    if (event.type !== "update") this._markRead();
    this._jump();
  }

  _atBottom() { return this._list.scrollHeight - this._list.scrollTop - this._list.clientHeight < 80; }

  // Rysuje tylko to, co się zmieniło: rozwinięte szczegóły i miejsce przewinięcia zostają
  _draw(jump = false) {
    const cached = this._client.cache.get(this._id);
    if (!cached || !this.conv) return;
    const list = this._list;
    const bottom = jump || this._atBottom();
    const isHidden = (msg) => W.isHidden(this._client.state, this._id, msg);
    const count = cached.list.filter(isHidden).length;
    this._hiddenBar.hidden = !count;
    if (count) this._hiddenBar.replaceChildren(`${t("hiddenMsgs")}: ${count}`, el("button", { class: "link", type: "button", onclick: () => { this._shownHidden = !this._shownHidden; this._draw(); } }, t(this._shownHidden ? "hideAgain" : "showHidden")));
    const visible = this._shownHidden ? cached.list : cached.list.filter((msg) => !isHidden(msg));
    const messages = this._options.count ? visible.slice(-this._options.count) : visible;
    const nodes = [];
    if (cached.more && !this._options.count) nodes.push(this._olderButton ||= el("button", { class: "b older", type: "button", onclick: () => this._older() }, t("older")));
    const keep = new Set();
    const put = (key, make) => {
      keep.add(key);
      if (!this._rows.has(key)) this._rows.set(key, make());
      nodes.push(this._rows.get(key));
    };
    const me = this._client.state.user.id;
    let last = null, marked = false;
    for (const msg of messages) {
      if (!last || !W.sameDay(last.t, msg.t)) put(`day${new Date(msg.t * 1000).toDateString()}`, () => el("div", { class: "day" }));
      const date = this._rows.get(`day${new Date(msg.t * 1000).toDateString()}`);
      if (date.textContent !== W.day(msg.t)) date.textContent = W.day(msg.t);
      if (!marked && msg.t > this._since && W.isUnread(msg, me)) {
        marked = true;
        if (last) put("fresh", () => el("div", { class: "day fresh" }, t("newOnes")));
      }
      put(msg.i, () => el("div", { class: "msg" }));
      this._row(this._rows.get(msg.i), msg, me);
      last = msg;
    }
    if (!messages.length) nodes.push(el("div", { class: "muted day" }, t("nothing")));
    for (const key of [...this._rows.keys()]) if (!keep.has(key)) this._rows.delete(key);
    nodes.forEach((node, index) => { if (list.children[index] !== node) list.insertBefore(node, list.children[index] || null); });
    while (list.children.length > nodes.length) list.lastChild.remove();
    if (bottom) { list.scrollTop = list.scrollHeight; this._bottom = true; }
  }

  _row(node, msg, me) {
    const { state } = this._client;
    const details = state.prefs.details, open = this._open.has(msg.i), mine = W.isMine(msg, me);
    const stamp = JSON.stringify([this._query, this._hit === msg.i, msg.x, msg.c, msg.st, msg.z, msg.p, details, open, W.locale(), W.day(msg.t), state.prefs.size, state.prefs.distance, state.prefs.signal, state.nodes[0]?.sf, msg.km, msg.rx, msg.t > this._since, W.isHidden(state, this._id, msg), state.mentions, state.prefs.words, state.prefs.similar]);
    if (node.stamp === stamp) return;
    node.stamp = stamp;
    const alarm = W.isAlarm(state, this.conv) && !msg.o && Date.now() / 1000 - msg.t < state.alarm.hours * 3600;
    const wanted = this._query ? places(W.body(msg), this._query) : [];
    const about = W.about(state, this._id, msg), marks = this._query ? wanted.map((place) => [...place, "hit"]) : about;
    node.className = `msg${W.isUnread(msg, me) ? "" : " mine"}${msg.t > Math.max(this._since, this._calmed || 0) && W.isUnread(msg, me) ? " new" : ""}${W.isAbout(state, this._id, msg) ? " about" : ""}${this._hit === msg.i ? " hitnow" : ""}${alarm ? " alarm" : ""}${W.isHidden(state, this._id, msg) ? " dim" : ""}`;
    const meta = el("div", { class: "meta" }, el("span", {}, msg.st ? `${t("sentAt")} ${W.sameDay(msg.st, msg.t) ? "" : `${W.day(msg.st)} `}${W.clock(msg.st)}, ${t("gotAt")} ${W.clock(msg.t)}` : W.clock(msg.t)));
    const turn = () => {
      if (!this._open.delete(msg.i)) this._open.add(msg.i);
      this._row(node, msg, me);
      node.querySelector(".fold")?.focus({ preventScroll: true });
      // Rozwinięte szczegóły ostatniej wiadomości byłyby pod polem do pisania
      if (this._open.has(msg.i)) node.scrollIntoView({ block: "nearest" });
    };
    const toggle = (text) => el("button", { class: "link fold", type: "button", "aria-expanded": String(open), onclick: turn, onkeydown: (ev) => { if (open && ev.key === "Escape") turn(); } }, text);
    let more = [], map = null;
    if (msg.o) {
      const [text, retry, extra] = this._status(msg);
      if (text) meta.append(extra ? toggle(text) : el("span", {}, text));
      if (retry && (mine || state.user.admin)) meta.append(this._again(msg));
      more = extra || [];
    } else {
      if (details && msg.h !== undefined) meta.append(toggle(msg.h ? W.hopCount(msg.h) : t(this.conv.private && !msg.v ? "known" : "direct")));
      const hops = (item) => (item.h === undefined ? "" : `, ${item.h ? W.hopCount(item.h) : t("known")}`);
      if (msg.c) {
        meta.append(toggle(`${t("came")} ${msg.c.length + 1}×`));
        more.push([t("cameWhen"), ...[msg, ...msg.c].map((item) => el("div", {}, `${W.sameDay(item.t, msg.t) ? "" : `${W.day(item.t)} `}${W.clock(item.t)}${hops(item)}`))]);
      }
      for (const [key, text] of [["net", "viaNet"], ["late", "storedLate"]]) if (msg[key]) { meta.append(el("span", {}, t(text))); more.push(el("div", {}, t(`${text}Help`))); }
      if (state.prefs.distance && msg.km) meta.append(el("span", {}, W.distance(msg.km)));
      if (this._canWrite()) meta.append(el("button", { class: "link", type: "button", onclick: () => this._reply(msg) }, t("reply")));
      if (msg.r?.length) more.push([`${t("route")}: `, ...msg.r.flatMap((name, index) => [this._relay(name, msg.p?.[index]), " → "]), W.heardAs(state.prefs.signal === false ? null : msg.d, state, msg.w, W.me(state, msg.w))]);
      else if (!this._mc) { if (msg.h) more.push(el("div", {}, t("hopsOnly"))); }
      else if (msg.h) more.push(el("div", {}, t(msg.off ? "rtOff" : "rtLost")));
      else if (this.conv.private && !msg.v && msg.h !== undefined) more.push(el("div", {}, t("rtKnown")));
      if (msg.km) more.push(W.distance(msg.km, true));
      if (msg.r?.length || msg.p?.length) map = el("button", { class: "link", type: "button", onclick: () => this._route(msg) }, t("rtShow"));
      if (msg.z) more.push(el("div", {}, `${t("senderClock")}: ${t(msg.z > 0 ? "tfFast" : "tfSlow")} ${span(msg.z)}`));
      if (msg.d !== undefined && !msg.r?.length) more.push(el("div", {}, ...(msg.h === 0 ? [`${msg.s} → `, W.heardAs(msg.d, state, msg.w, W.me(state, msg.w))] : ["… → ", W.heardAs(msg.d, state, msg.w, W.me(state, msg.w))])));
    }
    if (msg.rs) more.push(`RSSI: ${msg.rs} dBm`);
    meta.append(el("button", { class: "link", type: "button", onclick: (ev) => this._copy(ev.currentTarget, msg) }, t("copyMsg")));
    if (msg.w && (msg.o || state.nodes.length > 1)) more = [...more, `${t(msg.o ? "sentBy" : "heardBy")}: ${W.nodeName(state, msg.w)}`];
    if (msg.rn) more = [...more, `${t("ruleOf")}: ${msg.rn}`];
    // Usuwanie musi być dostępne także bez hopów i stanu
    if (state.user.admin && !meta.querySelector("[aria-expanded]")) meta.append(toggle(t("details")));
    const parts = [el("div", { class: "bubble", style: `font-size:${state.prefs.size}px` }, this._author(node, msg, me), this._quote(msg), ...W.linkify(W.body(msg), marks)), this._reactions(msg), meta].filter(Boolean);
    if (open) parts.push(this._tip(node, more, map, state.user.admin && this._remove(msg), turn));
    if (this._person?.node === node) parts.push(this._person.box);
    node.replaceChildren(...parts);
  }

  get _mc() { return W.netOf(this._id) === "mc"; }

  // Na co to odpowiedź. Kliknięcie przewija do tamtej wiadomości
  _quote({ re }) {
    if (!re) return null;
    if (!re.i) return el("span", { class: "quote" }, t("answerLost"));
    return el("button", { class: "quote", type: "button", onclick: async () => {
      try { await this._client.reach(this._id, re.i); } catch (err) { return; }
      this._draw();
      this._point(re.i);
    } }, el("span", {}, re.s), ` ${re.m}`);
  }

  // Ta sama ikonka od kilku osób to jeden znaczek z liczbą. Nazwy są w podpowiedzi i dla czytników
  _reactions({ rx }) {
    if (!rx?.length) return null;
    const who = new Map();
    for (const [icon, name] of rx) who.set(icon, [...(who.get(icon) || []), name]);
    return el("div", { class: "reacts", role: "group", "aria-label": t("reactions") }, [...who].map(([icon, names]) => el("span", { title: names.join(", "), role: "img", "aria-label": `${icon} ${names.join(", ")}` }, names.length > 1 ? `${icon} ${names.length}` : icon)));
  }

  // Dymek ze szczegółami. Dzióbek stoi pod przyciskiem, który go otworzył
  _tip(node, more, map, remove, close) {
    const line = (item) => {
      if (typeof item === "string" && item.includes(": ")) { const cut = item.indexOf(": ") + 2; return el("div", { class: "line" }, el("span", {}, item.slice(0, cut)), el("div", {}, item.slice(cut))); }
      // Wiersz zaczynający się od nazwy przekaźnika nie ma podpisu, więc zajmuje całą szerokość
      if (Array.isArray(item) && typeof item[0] !== "string") return el("div", {}, el("div", {}, item), el("div", { class: "relay-info", role: "status" }));
      return Array.isArray(item) ? el("div", { class: "line" }, el("span", {}, item[0]), el("div", {}, item.slice(1)), el("div", { class: "relay-info", role: "status" })) : el("div", {}, item);
    };
    return W.tip(() => node.querySelector(".fold"), close, ...more.map(line), (map || remove) && el("div", { class: "foot" }, map, remove));
  }

  async _copy(button, msg) {
    const note = el("div", { class: "more" });
    await W.copy(W.body(msg), note);
    if (note.firstElementChild) { button.closest(".msg").append(note); note.firstElementChild.select(); return; }
    button.textContent = t("copied");
    setTimeout(() => { button.textContent = t("copyMsg"); }, 2000);
  }

  // Nazwa cudzej osoby otwiera menu, o ile jest w nim co pokazać
  _author(node, msg, me) {
    const name = W.author(msg, me);
    const { state } = this._client;
    // Przy jednym węźle i człowieku nazwa węzła tylko by się powtarzała
    const through = msg.o && msg.w && (msg.b || state.nodes.length > 1) && el("span", { class: "through" }, `${msg.fw ? `${t("fwBy")} · ` : ""}${t("through")} ${W.nodeName(state, msg.w)}`);
    if (msg.o || !(state.user.admin || this._options.onMessages)) return el("b", {}, name, through);
    return el("button", { class: "who", type: "button", "aria-expanded": String(this._person?.node === node), onclick: () => this._openPerson(node, msg) }, name);
  }

  _closePerson() {
    this._person?.node.querySelector(".who")?.setAttribute("aria-expanded", "false");
    this._person?.box.remove();
    this._person = null;
  }

  async _openPerson(node, msg) {
    const again = this._person?.node === node;
    this._closePerson();
    if (again) return;
    const box = el("div", { class: "person", onkeydown: (ev) => { if (ev.key === "Escape") { this._closePerson(); node.querySelector(".who")?.focus(); } } });
    const person = this._person = { node, box };
    node.querySelector(".who").setAttribute("aria-expanded", "true");
    node.append(box);
    const error = el("span", { class: "error", role: "alert" });
    const report = (text) => { error.textContent = text; };
    const messages = this._options.onMessages && el("button", { class: "b", type: "button", onclick: () => { this._closePerson(); this._options.onMessages(msg.s); } }, t("herMessages"));
    const { prefs } = this._client.state, name = msg.s.trim(), gone = prefs.hide?.includes(name);
    const hide = !this.conv.private && name && el("button", { class: "b", type: "button", title: t("hidePersonHelp"), onclick: async () => {
      try { await this._client.setPrefs({ hide: gone ? prefs.hide.filter((item) => item !== name) : [...(prefs.hide || []), name] }); this._closePerson(); } catch (err) { report(W.problem(err)); }
    } }, gone ? t("show") : t("hidePerson"), !gone && el("span", { class: "muted" }, el("br"), t("hidePersonHelp")));
    let map = null, last = [];
    const show = (...parts) => {
      if (this._person !== person) return;
      last = parts;
      box.replaceChildren(...[...parts, map, messages, hide, error].filter(Boolean));
      box.scrollIntoView({ block: "nearest" });
    };
    // Bez znanego miejsca nie ma też przycisku
    this._client.call("route", { conv: this._id, message: msg.i }).then((route) => {
      if (!route.where) return;
      map = el("button", { class: "b", type: "button", onclick: async () => {
        const { openPlace } = await import(`./trasa.js${V}`);
        openPlace(this.shadowRoot, this._client, route, name);
      } }, t("rtShow"), route.where.kind === "near" && el("span", { class: "muted" }, ` (${t("whAbout")})`));
      show(...last);
    }).catch(() => {});
    if (!this._client.state.user.admin) { show(); return; }
    show(el("span", { class: "muted" }, t("loading")));
    let people;
    try { people = await this._client.call("people"); } catch (err) { show(); report(W.problem(err)); return; }
    // Na kanale jest tylko nazwa, w rozmowie prywatnej także klucz
    const mine = people.filter((item) => W.netOf(item.conv || "mc") === W.netOf(this._id));
    const found = mine.filter((item) => (msg.k ? msg.k.startsWith(item.key) || item.key.startsWith(msg.k) : item.name.trim() === msg.s.trim()));
    // Kto napisał prywatnie, ten ma już nasz klucz
    const advert = this._mc && !(found.length && found.every((item) => item.knows)) && W.advertButton(this._client, report);
    if (advert && found.length) advert.append(el("span", { class: "muted" }, ` (${t("advertWhy")})`));
    // Drugie kliknięcie potwierdza
    const drop = (item) => {
      let sure = false;
      const button = el("button", { class: "b", type: "button", onclick: async () => {
        if (!sure) { sure = true; button.firstChild.textContent = t("cdSure"); return; }
        button.disabled = true;
        report("");
        try {
          if (!await this._client.call("contacts_remove", { keys: [item.key], node: item.node })) throw { code: "failed" };
          item.added = false;
          draw();
        } catch (err) { report(W.problem(err)); button.disabled = false; }
      } }, el("span", {}, t("cdDrop")), found.length > 1 && el("span", { class: "muted" }, ` (${t("key")} ${item.key.slice(0, 8)})`), el("span", { class: "muted" }, el("br"), t("cdHelp")));
      return button;
    };
    const draw = () => show(found.length > 1 && el("span", { class: "muted" }, t("samePerson")), ...found.flatMap((item) => {
      if (item.added) return [!this.conv.private && this._options.onWrite && el("button", { class: "b", type: "button", onclick: () => { this._closePerson(); this._options.onWrite(item); } }, t("writeTo"), found.length > 1 && el("span", { class: "muted" }, ` (${t("key")} ${item.key.slice(0, 8)})`)), this._mc && drop(item)];
      const button = el("button", { class: "b", type: "button", onclick: async () => {
        button.disabled = true;
        report("");
        try { await this._client.call("node", { action: "add_contact", key: item.key, node: item.node }); } catch (err) { report(W.problem(err)); button.disabled = false; return; }
        item.added = true;
        draw();
      } }, t("addContact"), el("span", { class: "muted" }, ` (${t("key")} ${item.key.slice(0, 8)})`));
      return button;
    }), ...(found.length ? [] : [el("span", { class: "muted" }, t("notHeard"))]), advert);
    draw();
  }

  // [tekst, czy można wysłać ponownie, szczegóły]
  _status(msg) {
    const state = msg.x || {};
    const tries = state.of > 1 && `${state.n} ${t("tryOf")} ${state.of}`;
    // Sieć bez listy powtórzeń: wiadomo tylko tyle, że ktoś powtórzył albo odbiorca potwierdził
    const why = state.why && state.why !== "TIMEOUT" && [el("div", {}, W.reason(state.why))];
    if (state.heard !== undefined) return [t(state.heard ? "someone" : "nobody"), !state.heard, state.heard ? [el("div", {}, t("someoneHelp"))] : why];
    if (why) return [t("noAck"), true, why];
    if (state.ack !== undefined) return [t(state.ack ? "delivered" : "noAck"), !state.ack, tries && [`${t(state.ack ? "confirmedTry" : "triesMade")}: ${tries}`]];
    if (state.by?.length) return [W.repeatCount(state.by.length), false, [`${t("snrHeard")} ${W.me(this._client.state, msg.w) === t("you") ? t("snrYourNode") : W.me(this._client.state, msg.w)}:`, ...state.by.map(([name, snr, code]) => [this._relay(name, code), ...(snr === null ? [] : [", ", W.snr(snr, this._client.state, msg.w, "")])])]];
    if (state.old) return [""];
    if (!state.end && state.n > 1) return [`${t("attempt")} ${tries}, ${state.all ? `${t("allWays")}, ` : ""}${t("waitingAck")}`];
    if (!state.end) return [t(this.conv.private || !this._mc ? "waitingAck" : "waiting")];
    if (state.blind) return [t("blind")];
    return state.by ? [t("nobody"), true] : [""];
  }

  // Podkreślona nazwa albo kod. Kliknięcie mówi, kto to i skąd to wiadomo
  _relay(name, code = name) {
    return el("button", { class: "relay", type: "button", "aria-expanded": "false", onclick: async (ev) => {
      const button = ev.currentTarget, box = button.parentElement.nextElementSibling, open = button.getAttribute("aria-expanded") === "true";
      this._closeRelay();
      if (open) return;
      button.setAttribute("aria-expanded", "true");
      this._opened = { button, box };
      let who;
      try { who = await this._client.call("relay_who", { code }); } catch (err) { box.textContent = W.problem(err); return; }
      if (this._opened?.button !== button) return;
      const source = (item) => t(item.heard ? "rwKnown" : "rwMap"), short = /^([0-9a-f]{2}){1,4}$/.test(code) ? `${t("rwCode")} ${code}, ` : "";
      box.replaceChildren(...(who.count === 1 ? [el("b", {}, who.found[0].name), el("div", {}, `${short}${t("rwKey")} ${who.found[0].key}`), who.found[0].km != null && el("div", {}, `${W.distance(["line", who.found[0].km])} ${t("kmFromMe")}`), el("div", {}, source(who.found[0]))]
        : who.count ? [el("b", {}, code), el("div", {}, `${t("rwMany")}: ${who.found.map((item) => item.name).join(", ")}${who.count > who.found.length ? ` ${t("rwMore")} ${who.count - who.found.length}` : ""}.`)]
          : [el("b", {}, code), el("div", {}, t("rwNone"))]));
      box.scrollIntoView({ block: "nearest" });
    } }, name);
  }

  async _route(msg) {
    this._error.textContent = "";
    try {
      const route = await this._client.call("route", { conv: this._id, message: msg.i });
      const { openRoute } = await import(`./trasa.js${V}`);
      openRoute(this.shadowRoot, this._client, route, `${msg.s}, ${W.when(msg.t)}`);
    } catch (err) { this._error.textContent = W.problem(err); }
  }

  _closeRelay() {
    this._opened?.button.setAttribute("aria-expanded", "false");
    this._opened?.box.replaceChildren();
    this._opened = null;
  }

  _again(msg) {
    const button = el("button", { class: "link", type: "button", onclick: async () => {
      button.disabled = true;
      button.textContent = t("sending");
      try {
        await this._client.call("send", { conv: this._id, again: msg.i });
      } catch (err) {
        this._error.textContent = W.problem(err);
        button.disabled = false;
        button.textContent = t("again");
      }
    } }, t("again"));
    return button;
  }

  _remove(msg) {
    let sure = false;
    const button = el("button", { class: "link", type: "button", onclick: () => {
      if (sure) this._client.call("delete", { ids: [msg.i] }).catch((err) => { this._error.textContent = W.problem(err); });
      sure = true;
      button.textContent = t("sure");
    } }, t("delete"));
    return button;
  }

  async _older() {
    const { scrollHeight, scrollTop } = this._list;
    this._olderButton.disabled = true;
    try { await this._client.older(this._id); } catch (err) { this._error.textContent = W.problem(err); }
    this._olderButton.disabled = false;
    this._draw();
    this._list.scrollTop = this._list.scrollHeight - scrollHeight + scrollTop;
  }

  _canWrite() { return this._options.writable !== false && !!this.conv?.writable; }

  _compose() {
    const { conv } = this;
    const { state } = this._client;
    if (!conv || !state) return;
    this._form.hidden = this._options.writable === false;
    this._text.placeholder = `${t("write")}: ${conv.name}`;
    this._text.disabled = !conv.writable;
    this._iconsButton.disabled = !conv.writable;
    // Od razu, a nie dopiero po napisaniu całej wiadomości
    const node = state.nodes.find((item) => item.tag === conv.via) || state.nodes[0];
    this._down = !!node && !node.online;
    this._warn.classList.toggle("error", this._down);
    const open = !!(conv.writable && !this._down && conv.public); // bez !! „toggle” przełączałby na zmianę
    this._warn.classList.toggle("public", open);
    this._text.classList.toggle("public", open);
    this._warn.textContent = !conv.writable ? t(conv.why ? `lfWhy_${conv.why}` : conv.private ? "noContact" : "noChannel")
      : this._down ? `${t("node1")} ${node.name} ${t("nodeDown")}` : conv.open ? t("cmOpen") : conv.public ? t("publicWarn") : "";
    this._warn.hidden = !this._warn.textContent;
    if (open) this._warn.prepend(W.horn());
    this._info.replaceChildren(...[
      !conv.private && W.netOf(conv.id) === "mc" && (conv.region ? `${t("region")}: ${conv.region}` : t("noRegion")),
      state.signature && `${t("sign")}: ${state.signature}`,
    ].filter(Boolean).flatMap((text, index) => [...(index ? [" · "] : []), el("span", { class: "region" }, text)]));
    const nodes = conv.nodes || [];
    // Przy kilku sieciach zawsze widać, czym i gdzie się nadaje
    this._via.hidden = nodes.length < (W.many(state) ? 1 : 2);
    this._via.disabled = nodes.length < 2;
    this._via.replaceChildren(...nodes.map((tag) => el("option", { value: tag, selected: tag === conv.via }, `${t("via")}: ${W.nodeLabel(state, tag)}`)));
    this._typed();
  }

  _typed() {
    const { conv } = this;
    if (!conv) return;
    const text = this._text.value.trim();
    const sign = this._client.state.signature;
    const used = bytes(sign ? `${sign} ${text}` : text);
    const over = used > conv.limit;
    this._count.textContent = `${used} / ${conv.limit}`;
    this._count.classList.toggle("over", over);
    this._go.disabled = over || !text || !conv.writable || this._down || !!this._sending;
    this._text.style.height = "auto";
    this._text.style.height = `${Math.min(160, Math.max(44, this._text.scrollHeight + 2))}px`;
  }

  // Enter wysyła tylko po włączeniu i tylko tam, gdzie jest mysz i zwykła klawiatura
  _key(ev) {
    if (ev.key !== "Enter" || ev.shiftKey || ev.isComposing || !this._client.state.prefs.enter || !matchMedia("(hover:hover) and (pointer:fine)").matches) return;
    ev.preventDefault();
    this._send();
  }

  async _send() {
    const text = this._text.value.trim(), id = this._id;
    if (this._go.disabled || !text) return;
    this._sending = true;
    this._go.textContent = t("sending");
    this._error.textContent = "";
    this._typed();
    try {
      await this._client.call("send", { conv: id, text, ...(this._answered ? { reply: this._answered.i } : {}) });
      this._client.drafts.delete(id);
      if (this._id === id) { this._text.value = ""; this._answerTo(null); this._list.scrollTop = this._list.scrollHeight; }
    } catch (err) {
      // Treść zostaje w polu, nic nie ginie
      if (this._id === id) this._error.textContent = W.problem(err);
    }
    this._sending = false;
    this._go.textContent = t("send");
    this._typed();
  }

  // Sieć z numerami wiadomości: odpowiedź wskazuje wiadomość, więc w treści nie ma nazwy
  _answerTo(msg) {
    this._answered = msg;
    this._answer.hidden = !msg;
    if (msg) this._answer.replaceChildren(el("div", {}, el("b", {}, `${t("answering")}: ${W.author(msg, this._client.state.user.id)}`), el("span", {}, W.body(msg))), el("button", { class: "b", type: "button", title: t("answerDrop"), "aria-label": t("answerDrop"), onclick: () => { this._answerTo(null); this._text.focus(); } }, "✕"));
  }

  _reply(msg) {
    if (!this._mc && msg.e) { this._answerTo(msg); this._text.focus(); return; }
    const tag = this.conv.private ? "" : `@[${msg.s}] `;
    if (!this._text.value.startsWith(tag)) this._text.value = tag + this._text.value;
    this._typed();
    this._text.focus();
  }

  // Dopisz przygotowany tekst, nie kasując tego, co już jest w polu
  write(text) {
    this._text.value = [this._text.value.trim(), text].filter(Boolean).join(" ");
    this._typed();
    this._saveDraft();
    this._text.focus();
  }

  _insert(icon) {
    const { selectionStart: start, selectionEnd: end, value } = this._text;
    this._text.value = value.slice(0, start) + icon + value.slice(end);
    this._text.setSelectionRange(start + icon.length, start + icon.length);
    try { localStorage.setItem(RECENT, JSON.stringify([icon, ...recent().filter((x) => x !== icon)].slice(0, 24))); } catch (err) { /* tryb prywatny */ }
    this._typed();
  }

  _toggleIcons() {
    this._icons.hidden = !this._icons.hidden;
    this._iconsButton.setAttribute("aria-pressed", String(!this._icons.hidden));
    if (!this._icons.hidden) this._drawIcons();
  }

  _drawIcons() {
    const groups = [["🕘", t("recent"), recent()], ["⭐", t("own"), W.ownIcons(this._client)],
      ...GROUPS.map(([sign, names, set]) => [sign, names[W.locale() === "pl" ? 0 : 1], split(set)])].filter((group) => group[0] === "⭐" || group[2].length);
    const group = groups[this._group] || groups.find((item) => item[2].length);
    this._icons.replaceChildren(
      el("div", { class: "tabs" }, groups.map((item, index) => el("button", { class: "chip", type: "button", title: item[1], "aria-label": item[1], "aria-pressed": String(item === group), onclick: () => { this._group = index; this._drawIcons(); } }, item[0]))),
      el("div", { class: "grid" }, group[2].map((icon) => el("button", { type: "button", "aria-label": `${t("insert")} ${icon}`, onclick: () => this._insert(icon) }, icon))),
      ...(group[0] === "⭐" ? [el("div", { class: "adder" }, !group[2].length && el("span", { class: "muted" }, t("iconsNone")), W.iconAdder(this._client, () => { this._group = groups.indexOf(group); this._drawIcons(); }))] : []),
    );
  }
}
if (!customElements.get("mesh-radio-chat-conversation")) customElements.define("mesh-radio-chat-conversation", Conversation);
