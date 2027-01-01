// Karty na dashboard: nowe wiadomości, rozmowa, węzeł i radio.
// Ten plik wczytuje się na każdej stronie, więc reszta dopiero wtedy, gdy karta jest użyta.
(() => {
  const FROM = new URL(import.meta.url), V = FROM.search;
  // Z listy zasobów dashboardu przychodzi sam ten plik, reszta jest zawsze w jednym miejscu
  const BASE = FROM.pathname.startsWith("/mesh_radio_chat_karta/") ? "/mesh_radio_chat_files/" : "./";
  if (customElements.get("mesh-radio-chat-new-card")) return;
  const pl = () => (document.querySelector("home-assistant")?.hass?.language || navigator.language || "").startsWith("pl");
  const say = (a, b) => (pl() ? a : b);
  const convs = () => (window.meshRadioChat?.state?.convs || []).map((conv) => ({ value: conv.id, label: conv.name }));
  let loading;
  const shared = () => (loading ||= Promise.all(["wspolne", "rozmowa", "ustawienia"].map((name) => import(`${BASE}${name}.js${V}`))).then(([W, , S]) => ({ W, S })));
  // Karta bywa na stronie wcześniej niż integracja: „start”, „broken” albo nic
  const waiting = ({ config: { components, state } = {} }) => (!components || components.includes("mesh_radio_chat") ? "" : state === "RUNNING" ? "broken" : "start");

  const LABELS = {
    look: ["Wygląd", "Look"], chats: ["Co liczyć (puste = wszystko, czego nie wyciszyłeś)", "What to count (empty = everything not muted)"],
    last: ["Ile ostatnich wiadomości", "How many recent messages"], quiet: ["Pokazuj wyciszone osobno", "Show muted separately"],
    empty: ["Gdy nie ma nowych", "When there is nothing new"], tap: ["Dotknięcie otwiera czat", "Tap opens the chat"],
    conv: ["Kanał lub kontakt", "Channel or contact"], count: ["Ile wiadomości", "How many messages"], write: ["Pisanie", "Writing"], height: ["Wysokość", "Height"],
    to: ["Dokąd prowadzi dotknięcie (puste = pełny czat)", "Where a tap leads (empty = the full chat)"],
    start: ["Kanał startowy", "First channel"], back: ["Powrót do kanału startowego bez dotykania (0 = nigdy)", "Return to the first channel when idle (0 = never)"],
    only: ["Pisanie tylko na (puste = wszędzie)", "Writing only on (empty = everywhere)"], tall: ["Wysokość (0 = do dołu ekranu)", "Height (0 = to the bottom of the screen)"],
    show: ["Co pokazać", "What to show"], node: ["Węzeł", "Node"], chart: ["Wykres przekaźników", "Repeater chart"], hours: ["Zakres wykresu", "Chart range"],
  };
  const list = (options, multiple = false) => ({ select: { options: options.map(([value, a, b]) => ({ value, label: say(a, b) })), mode: "dropdown", multiple } });
  const slider = (min, max, unit) => ({ number: { min, max, mode: "slider", unit_of_measurement: unit } });
  const form = (schema) => ({ schema, computeLabel: (field) => say(...(LABELS[field.name] || [field.name, field.name])) });

  class Base extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      // Ukryta karta też musi dostawać wiadomości, żeby wiedzieć, kiedy się pokazać
      this.connectedWhileHidden = true;
    }

    setConfig(config) {
      this._config = { ...this.constructor.defaults, ...config };
      if (this._W) this._update();
    }

    set hass(hass) {
      this._hass = hass;
      if (this._W) { this._W.Client.get(hass); this._states?.(); return; }
      const wait = waiting(hass);
      if (wait) this._wait(wait);
      else this._load();
    }

    connectedCallback() { if (this._W) this._start(); }
    disconnectedCallback() { this._stop?.(); this._stop = null; }

    async _load() {
      if (this._loading) return;
      this._loading = true;
      let found;
      try {
        found = await shared();
      } catch (err) {
        loading = null;
        setTimeout(() => { this._loading = false; if (!this._W && this.isConnected) this._load(); }, 5000);
        return;
      }
      const { W, S } = found;
      this._hide(false);
      this._W = W;
      this._S = S;
      this._client = W.Client.get(this._hass);
      if (this.isConnected) this._start();
    }

    _start() {
      this._stop ||= this._client.listen((event) => { if (event.type !== "failed" || !this._client.state) this._update(event); });
      this._update();
    }

    // Bez reszty plików, bo podaje je dopiero działająca integracja
    _wait(wait) {
      if (this._waiting === wait) return;
      this._waiting = wait;
      const make = (tag, className, ...children) => { const node = Object.assign(document.createElement(tag), { className }); node.append(...children); return node; };
      const broken = wait === "broken", say = (a, b) => ((this._hass.language || "").startsWith("pl") ? a : b);
      const status = make("span", "muted", broken ? say("Nie działa", "Not working") : say("Uruchamianie", "Starting"));
      if (broken) status.style.color = "var(--error-color,#c62828)";
      const text = broken ? say("Integracja się nie wczytała. Sprawdź ją w Ustawieniach.", "The integration did not load. Check it in Settings.")
        : say("Trwa uruchamianie Home Assistant", "Home Assistant is starting");
      this.shadowRoot.replaceChildren(make("style", "", `${CSS}.muted{color:var(--secondary-text-color);font-size:14px;font-weight:400}`),
        make("ha-card", "", make("div", "title", say("Czat radiowy", "Radio chat"), status), make("div", "rule"), make("p", "muted", text)));
      this._hide(!broken && this._config?.empty === "hide" && !this.preview);
    }

    _card(...children) {
      const { W } = this;
      const { state } = this._client;
      if (state) W.applyColors(this, state.prefs);
      this.shadowRoot.replaceChildren(W.el("style", {}, `${W.CSS}${CSS}`), W.el("ha-card", {}, ...children));
    }

    get W() { return this._W; }

    _hide(hidden) {
      if (this.hidden === hidden) return;
      this.hidden = hidden;
      this.dispatchEvent(new Event("card-visibility-changed", { bubbles: true, composed: true }));
    }

    _open(id, to) {
      // Tylko widok tego Home Assistanta
      const place = /^\/[^/\\]/.test(to || "") ? to.split("#")[0] : "/mesh-radio-chat";
      history.pushState(null, "", `${place}${id ? `#${encodeURIComponent(id)}` : ""}`);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    }

    // Podpowiedź zamiast pustej karty, gdy czat nie działa albo konto nic nie widzi
    _trouble() {
      const { W } = this;
      if (this._client.state?.convs.length) return false;
      this._card(W.el("p", { class: "muted" }, W.t(this._client.state ? "noAccess" : this._client.failed ? "noNode" : "loading")));
      return true;
    }
  }

  const CSS = `
:host{display:block}:host([hidden]){display:none!important}
ha-card{display:flex;flex-direction:column;padding:14px 16px;height:100%;overflow:hidden}p{margin:0}
.title{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:17px;font-weight:500;background:none;border:0;padding:0;min-height:32px;width:100%;text-align:left}
.line{display:flex;justify-content:space-between;gap:12px;width:100%;background:none;border:0;border-top:1px solid var(--divider-color);padding:9px 0;text-align:left;min-height:40px}.line b{color:var(--c-new)}
.note{border-top:1px solid var(--divider-color);padding-top:9px}.last{display:block;line-height:1.4}
.rule{border-top:2px solid var(--divider-color);margin:6px 0 10px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}.chips b{color:var(--c-new);margin-left:6px}
.new{background:none;border:0;padding:5px 0;text-align:left;width:100%;min-height:40px;overflow-wrap:anywhere}.alarm{background:var(--c-alarm);color:var(--c-alarm-text);border:0;border-radius:8px;padding:9px 12px;text-align:left;margin-bottom:10px;min-height:40px}
.small{font-size:13px}
.values{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:12px;margin-top:10px}.values b{display:block;font-size:21px;font-weight:500}.values button{background:none;border:0;padding:0;text-align:left}
.relay{display:grid;grid-template-columns:minmax(0,1fr) 110px 70px;align-items:center;gap:12px;min-height:34px}.relay b{text-align:right;font-weight:500}
.dot{width:12px;height:12px;border-radius:50%;background:var(--error-color,#c62828)}.dot.on{background:var(--success-color,#43a047)}
mesh-radio-chat-conversation{flex:1;margin:0 -16px -14px}`;

  class NewCard extends Base {
    static defaults = { look: "normal", chats: [], last: 1, quiet: true, empty: "hide", tap: true, to: "" };
    static getStubConfig() { return { ...NewCard.defaults, empty: "text" }; }
    static getConfigForm() {
      return form([
        { name: "look", selector: list([["small", "mały (tylko liczba)", "small (just the number)"], ["normal", "zwykły", "normal"]]) },
        { name: "last", selector: slider(0, 5) },
        { name: "chats", selector: { select: { options: convs(), multiple: true, custom_value: true } } },
        { name: "empty", selector: list([["hide", "ukryj kartę", "hide the card"], ["text", "pokaż „Brak nowych”", "show “No new messages”"]]) },
        { name: "quiet", selector: { boolean: {} } }, { name: "tap", selector: { boolean: {} } },
        { name: "to", selector: { navigation: {} } },
      ]);
    }

    // Co karta śledzi. Bez nazwisk z rozmów prywatnych, bo dashboard bywa na ekranie w domu
    _watched(convs) {
      const names = convs.filter((conv) => !conv.private).map((conv) => conv.name);
      const rest = names.length - 4;
      const { W } = this;
      if (names.length < convs.length) names.push(W.t("privateChats"));
      return rest > 1 ? `${names.slice(0, 4).join(", ")} ${W.others(names.length - 4)}` : names.join(", ");
    }

    getCardSize() { return 3; }
    getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

    _update() {
      if (!this._client || this._trouble()) return;
      const { W, _config: config } = this;
      const { state } = this._client;
      const chosen = config.chats || [];
      const counted = state.convs.filter((conv) => (chosen.length ? chosen.includes(conv.id) : W.modeOf(state.prefs, conv) === "normal"));
      const fresh = counted.filter((conv) => conv.unread > 0).sort((a, b) => b.unread - a.unread);
      const quiet = state.convs.filter((conv) => conv.unread > 0 && !counted.includes(conv) && W.modeOf(state.prefs, conv) !== "hidden");
      const alarms = state.convs.filter((conv) => W.alarmFresh(state, conv) && conv.unread > 0);
      this._hide(!fresh.length && !alarms.length && config.empty === "hide" && !this.preview);
      const total = fresh.reduce((sum, conv) => sum + conv.unread, 0);
      const go = (id) => (config.tap ? () => this._open(id, config.to) : null);
      const small = config.look === "small";
      const channels = fresh.filter((conv) => !alarms.includes(conv));
      const last = channels.filter((conv) => conv.last).sort((a, b) => b.last.t - a.last.t).slice(0, config.last);
      const { el } = W;
      this._card(
        el("button", { class: "title", type: "button", onclick: go() }, W.t("title"), total ? el("span", { class: "badge" }, W.newCount(total)) : el("span", { class: "muted" }, W.t("noNew"))),
        (!small || alarms.length > 0 || last.length > 0) && el("div", { class: "rule" }),
        ...alarms.map((conv) => el("button", { class: "alarm", type: "button", onclick: go(conv.id) }, `${conv.name}: ${W.body(conv.last)}`)),
        !small && channels.length > 0 && el("div", { class: "chips" }, ...channels.map((conv) => el("button", { class: "chip", type: "button", onclick: go(conv.id) }, conv.name, el("b", {}, String(conv.unread))))),
        last.length > 0 && el("p", { class: "muted small" }, W.t("recentMsgs")),
        ...last.map((conv) => el("button", { class: "new", type: "button", onclick: go(conv.id) }, el("span", { class: "last" }, el("span", { class: "muted small" }, `${W.when(conv.last.t)}, ${conv.name}`), el("br"), `${W.author(conv.last, state.user.id)}: ${W.body(conv.last)}`))),
        !small && !total && !alarms.length && el("p", { class: "muted" }, this._watched(counted)),
        config.quiet && !small && quiet.length > 0 && el("p", { class: "muted small", style: "margin-top:6px" }, `${W.t("mutedSep")}: ${quiet.map((conv) => `${conv.name} ${conv.unread}`).join(", ")}`),
      );
    }
  }

  class ChatCard extends Base {
    static defaults = { conv: "", count: 20, write: true, height: 420 };
    static getStubConfig() { return { ...ChatCard.defaults, conv: (window.meshRadioChat?.state?.convs.find((conv) => !conv.public && !conv.private) || {}).id || "" }; }
    static getConfigForm() {
      return form([
        { name: "conv", selector: { select: { options: convs(), custom_value: true, mode: "dropdown" } } },
        { name: "count", selector: slider(3, 50) }, { name: "height", selector: slider(250, 900, "px") }, { name: "write", selector: { boolean: {} } },
      ]);
    }

    getCardSize() { return Math.round((this._config?.height || 420) / 50); }
    getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

    _update(event) {
      if (!this._client || this._trouble()) { this._talk = null; return; }
      const { W, _config: config } = this;
      const { state } = this._client;
      const conv = this._client.conv(config.conv) || state.convs.find((item) => !item.public && !item.private) || state.convs[0];
      // Rozmowa odświeża się sama. Karta rysuje ją od nowa tylko po zmianie ustawień
      const stamp = JSON.stringify([config, conv.id]);
      W.applyColors(this, state.prefs);
      if (event && this._talk && this._stamp === stamp) return;
      if (this._talk && this._stamp === stamp) return;
      this._stamp = stamp;
      this._talk = document.createElement("mesh-radio-chat-conversation");
      this._talk.setup(this._client, { count: config.count, writable: config.write });
      this._card(W.el("button", { class: "title", type: "button", onclick: () => this._open(conv.id) }, conv.name), this._talk);
      this.shadowRoot.querySelector("ha-card").style.height = `${config.height}px`;
      this._talk.open(conv.id);
    }
  }

  // Cały czat jak w menu bocznym: lista kanałów i rozmowa. Ten sam element, tylko bez nagłówka i zakładek
  class FullCard extends Base {
    static defaults = { start: "", back: 2, only: [], tall: 0 };
    static getStubConfig() { return { ...FullCard.defaults, tall: 600 }; }
    static getConfigForm() {
      return form([
        { name: "start", selector: { select: { options: convs(), custom_value: true, mode: "dropdown" } } }, { name: "back", selector: slider(0, 30, "min") },
        { name: "only", selector: { select: { options: convs(), multiple: true, custom_value: true } } }, { name: "tall", selector: slider(0, 1200, "px") },
      ]);
    }

    getCardSize() { return Math.round((this._config?.tall || 600) / 50); }
    getGridOptions() { return { columns: "full", min_columns: 6, rows: "auto" }; }
    connectedCallback() { super.connectedCallback(); this._fit ||= () => this._size(); window.addEventListener("resize", this._fit); }
    disconnectedCallback() { super.disconnectedCallback(); window.removeEventListener("resize", this._fit); }

    async _update() {
      if (!this._client || this._trouble()) { this._chat = null; return; }
      const { start, back, only } = this._config;
      const stamp = JSON.stringify([start, back, only]);
      if (!this._chat) {
        if (!customElements.get("mesh-radio-chat-panel")) {
          try { await (this._panel ||= import(`${BASE}panel.js${V}`)); } catch (err) { this._panel = null; setTimeout(() => { if (this.isConnected) this._update(); }, 5000); return; }
          if (this._chat || !this._client.state?.convs.length) return;
        }
        this._chat = document.createElement("mesh-radio-chat-panel");
        this._chat.embed = { start, back, write: only };
        this._chat.hass = this._hass;
        this._stamp = stamp;
        this._card(this._chat);
        this.shadowRoot.querySelector("ha-card").style.padding = "0";
      } else if (this._stamp !== stamp) {
        this._stamp = stamp;
        this._chat.embed = { start, back, write: only };
      }
      this._size();
    }

    // Do dołu ekranu liczymy od miejsca, w którym karta naprawdę stoi
    _size() {
      const card = this._chat && this.shadowRoot.querySelector("ha-card");
      if (!card) return;
      const { tall } = this._config;
      requestAnimationFrame(() => {
        const top = Math.max(0, Math.round(this.getBoundingClientRect().top + window.scrollY));
        card.style.height = tall ? `${tall}px` : `max(300px,calc(100dvh - ${top}px - var(--safe-area-inset-bottom,0px)))`;
      });
    }
  }

  const VALUES = [["battery_percentage", "battery"], ["noise_floor", "noise"], ["last_snr", "lastSnr"], ["last_rssi", "lastRssi"], ["nb_recv", "received"], ["nb_sent", "sentCount"]];
  class NodeCard extends Base {
    static defaults = { show: ["battery_percentage", "noise_floor", "last_snr", "nb_recv"], chart: true, hours: "24" };
    static getStubConfig() { return { ...NodeCard.defaults }; }
    static getConfigForm() {
      return form([
        { name: "show", selector: list([["battery_percentage", "Bateria", "Battery"], ["noise_floor", "Szum tła", "Noise floor"], ["last_snr", "Ostatni SNR", "Last SNR"], ["last_rssi", "Ostatni RSSI", "Last RSSI"], ["nb_recv", "Odebrane", "Received"], ["nb_sent", "Nadane", "Sent"]], true) },
        ...((window.meshRadioChat?.state?.nodes || []).length > 1 ? [{ name: "node", selector: list(window.meshRadioChat.state.nodes.map((node) => [node.tag, node.name, node.name])) }] : []),
        { name: "chart", selector: { boolean: {} } }, { name: "hours", selector: list([["24", "24 godziny", "24 hours"], ["72", "3 dni", "3 days"], ["168", "7 dni", "7 days"]]) },
      ]);
    }

    getCardSize() { return 5; }
    getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

    connectedCallback() { super.connectedCallback(); this._timer = setInterval(() => this._relays(), 300000); }
    disconnectedCallback() { super.disconnectedCallback(); clearInterval(this._timer); }

    get _node() { const nodes = this._client.state?.nodes; return nodes?.find((node) => node.tag === this._config.node) || nodes?.[0]; }

    // Stany encji zmieniają się często, więc rysujemy tylko, gdy zmieniła się pokazywana wartość
    _states() {
      const ids = this._node?.entities;
      const stamp = ids && JSON.stringify(Object.values(ids).map((id) => this._hass.states[id]?.state));
      if (stamp && stamp !== this._last) { this._last = stamp; this._draw(); }
    }

    _update(event) {
      if (!this._client || (event && !["state", "prefs"].includes(event.type))) return;
      this._draw();
      this._relays();
    }

    async _relays() {
      if (!this._client?.state || !this._config.chart) return;
      try { this._rows = await this._client.call("radio", { hours: Number(this._config.hours), node: this._node.tag }); this._noise = await this._S.noiseOf(this._client, this._node.tag, Number(this._config.hours)); } catch (err) { this._rows = null; }
      this._draw();
    }

    _draw() {
      const { W, _config: config } = this;
      const { state } = this._client;
      const { el } = W;
      if (!state) { this._trouble(); return; }
      const values = VALUES.filter(([key]) => config.show.includes(key) && !(key === "battery_percentage" && this._node.mains) && this._hass.states[this._node.entities[key]]).map(([key, label]) => {
        const entity = this._hass.states[this._node.entities[key]];
        return el("button", { type: "button", onclick: () => this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: entity.entity_id } })) },
          el("span", { class: "muted" }, W.t(label)), el("b", {}, this._hass.formatEntityState?.(entity) ?? entity.state));
      });
      this._card(
        el("div", { class: "title" }, el("span", {}, `${this._node.name || W.t("radio")}`), el("span", { class: "muted", style: "display:flex;align-items:center;gap:8px" }, el("span", { class: `dot${this._node.online ? " on" : ""}` }), W.t(this._node.online ? "online" : "offline"))),
        values.length > 0 && el("div", { class: "values" }, values),
        config.chart && this._rows && el("div", { style: "margin-top:12px" }, el("p", { class: "muted" }, `${W.t("snr")}. ${W.t("snrNodeHears")} ${this._node.name || W.t("snrYourNode")}.`), this._S.relayRows(this._rows, Number(config.hours), undefined, this._node.tag, this._noise)),
      );
    }
  }

  // Liczba nowych przy nazwie w menu bocznym. Home Assistant nie ma na to miejsca dla integracji,
  // więc używamy jego własnego stylu z „Powiadomień”. Gdy menu się zmieni, liczba zniknie i nic więcej
  const PANEL = "mesh-radio-chat";
  let W, client, watched;
  const watcher = new MutationObserver(() => draw());
  const badge = (item, slot, text) => {
    let mark = item.querySelector(`:scope > .badge.mrc[slot=${slot}]`);
    if (!text) { mark?.remove(); return; }
    if (!mark) {
      mark = Object.assign(document.createElement("span"), { className: "badge mrc", slot });
      if (slot === "start") mark.style.cssText = "position:absolute;top:4px;left:26px;font-size:.65em;line-height:2;padding:0 4px;border-radius:8px";
      else mark.setAttribute("aria-hidden", "true");
      item.append(mark);
    }
    if (mark.textContent !== text) mark.textContent = text;
  };
  function draw() {
    const root = document.querySelector("home-assistant")?.shadowRoot?.querySelector("home-assistant-main")?.shadowRoot?.querySelector("ha-sidebar")?.shadowRoot;
    if (!root || !client?.state) return;
    if (watched !== root) { watcher.disconnect(); watcher.observe(root, { childList: true, subtree: true, attributeFilter: ["id", "href", "data-panel"] }); watched = root; }
    const item = root.querySelector(`#sidebar-panel-${PANEL}, [data-panel="${PANEL}"], a[href="/${PANEL}"]`);
    // Podczas startu Home Assistant potrafi oddać naszą pozycję innemu widokowi, razem z liczbą
    for (const mark of root.querySelectorAll(".badge.mrc")) if (mark.parentElement !== item) mark.remove();
    if (!item) return;
    const count = W.badgeCount(client.state), text = count > 99 ? "99+" : count ? String(count) : "";
    badge(item, "start", text);
    badge(item, "end", text);
  }
  const begin = async () => {
    const hass = document.querySelector("home-assistant")?.hass;
    if (!hass?.connection || !hass.panels?.[PANEL]) { setTimeout(begin, 3000); return; }
    W = await import(`${BASE}wspolne.js${V}`);
    client = W.Client.get(hass);
    client.listen(draw);
    // Menu bywa rysowane od nowa, np. po obróceniu telefonu
    setInterval(draw, 5000);
    draw();
  };
  begin().catch(() => {});

  window.customCards ||= [];
  for (const [type, card, a, b, helpA, helpB] of [
    ["mesh-radio-chat-new-card", NewCard, "Czat radiowy – nowe wiadomości", "Radio chat – new messages", "Liczba nowych wiadomości na Twoich kanałach.", "New messages on your channels."],
    ["mesh-radio-chat-conversation-card", ChatCard, "Czat radiowy – rozmowa", "Radio chat – conversation", "Jeden kanał z polem do pisania.", "One channel with a text field."],
    ["mesh-radio-chat-full-card", FullCard, "Czat radiowy – cały czat", "Radio chat – full chat", "Lista kanałów i rozmowa, jak w menu bocznym.", "Channel list and conversation, as in the sidebar."],
    ["mesh-radio-chat-node-card", NodeCard, "Czat radiowy – węzeł i radio", "Radio chat – node and radio", "Stan węzła i siła odbioru przekaźników.", "Node state and repeater signal."],
  ]) {
    customElements.define(type, card);
    window.customCards.push({ type, get name() { return say(a, b); }, get description() { return say(helpA, helpB); }, preview: true, documentationURL: "https://github.com/agrestbobo/ha-mesh-radio-chat" });
  }
})();
