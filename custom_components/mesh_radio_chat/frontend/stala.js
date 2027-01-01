// Stały panel z prawej na szerokim ekranie: jedna rozmowa albo widok z Home Assistanta.
// Wybór pamięta urządzenie, a nie konto, bo ekrany są różne.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;
const KEY = "mesh-radio-chat-stala";

export const STALA_CSS = `
.pin,.fixed{display:none}.wide .pin{display:grid;place-items:center;flex:none;width:44px;height:44px;border:0;border-radius:50%;background:none;font-size:18px}.pin:hover,.fixed .bar button:hover{background:color-mix(in srgb,var(--primary-text-color) 12%,transparent)}
.wide>.fixed{display:flex;flex-direction:column;grid-column:2;grid-row:1/-1;min-width:0;min-height:0;border-left:1px solid var(--divider-color)}.wide>.fixed[hidden]{display:none}.wide>.prefs{z-index:2}
.fixed .bar{display:flex;align-items:center;gap:4px;min-height:44px;padding:10px 12px 10px 16px;border-bottom:1px solid var(--divider-color)}.fixed .bar h2{flex:1;min-width:0}.fixed .bar button{width:44px;height:44px;flex:none;border:0;border-radius:50%;background:none;font-size:18px}.fixed .bar button[aria-expanded=true]{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff))}
.fixed .which{display:flex;flex-direction:column;gap:10px;padding:12px 16px;border-bottom:1px solid var(--divider-color);background:var(--ha-card-background,var(--card-background-color))}.fixed .which[hidden]{display:none}.fixed .which .field{width:100%}:is(.fixed,.prefs) .pills{display:flex;flex-wrap:wrap;gap:8px}
.fixed mesh-radio-chat-conversation{flex:1;min-height:0}.fixed mesh-radio-chat-conversation[hidden]{display:none}.fixed iframe{flex:1;min-height:0;width:100%;border:0}.backdrop .fixed .bar{background:color-mix(in srgb,var(--primary-background-color) 85%,transparent)}`;

const load = () => {
  try {
    const { talk, view, name } = JSON.parse(localStorage.getItem(KEY)) || {};
    if (typeof talk === "string") return { talk };
    // Tylko widok tego Home Assistanta
    if (typeof view === "string" && /^\/[\w-]+(\/[^/\\?#]+)?$/.test(view)) return { view, name: String(name || "") };
  } catch (err) { /* tryb prywatny albo cudzy zapis */ }
  return null;
};

// Dashboardy i widoki, które może otworzyć to konto
const views = async (hass) => {
  const boards = Object.values(hass.panels || {}).filter((panel) => panel.component_name === "lovelace" && /^[\w-]+$/.test(panel.url_path));
  const lists = await Promise.all(boards.map(async ({ url_path: path, title }) => {
    const board = (title && hass.localize?.(`panel.${title}`)) || title || path;
    const config = await hass.callWS({ type: "lovelace/config", url_path: path === "lovelace" ? null : path, force: false }).catch(() => null);
    const mine = (view) => !Array.isArray(view.visible) || view.visible.some((item) => item.user === hass.user?.id);
    const found = (config?.views || []).map((view, index) => ({ view, index })).filter(({ view }) => !view.subview && view.visible !== false && mine(view));
    // Dashboard tworzony samoczynnie nie ma listy widoków, więc jest cały
    return found.length ? found.map(({ view, index }) => ({ path: `/${path}/${view.path || index}`, name: `${board}: ${view.title || view.path || index + 1}` })) : [{ path: `/${path}`, name: board }];
  }));
  return lists.flat();
};

export class Fixed {
  // changed: zmieniło się, co tu widać. options: przyciski w menu osoby
  constructor({ client, changed, options }) {
    Object.assign(this, { client, changed, chosen: load(), wide: false, left: null });
    this.title = el("h2");
    this.swap = el("button", { type: "button", title: t("pnChange"), "aria-label": t("pnChange"), "aria-expanded": "false", onclick: () => this.choose(this.which.hidden) }, "⇄");
    this.which = el("div", { class: "which", hidden: true });
    this.note = el("div", { class: "center muted", hidden: true });
    this.root = el("section", { class: "fixed", hidden: true, "aria-label": t("pnTitle") },
      el("div", { class: "bar" }, this.title, this.swap, el("button", { type: "button", title: t("pnClose"), "aria-label": t("pnClose"), onclick: () => this.set(null) }, "✕")), this.which, this.note);
    this.options = options;
  }

  // Druga rozmowa powstaje dopiero, gdy ktoś ją przypnie
  make() {
    const talk = this.talk = document.createElement("mesh-radio-chat-conversation");
    this.root.append(talk);
    talk.setup(this.client, { ...this.options, passive: true });
    talk.toggleAttribute("backdrop", !!this.back);
    // Sam widok panelu to za mało, żeby uznać wiadomość za przeczytaną
    for (const type of ["pointerdown", "keydown"]) talk.addEventListener(type, () => talk.touch());
  }

  backdrop(on) { this.back = on; this.talk?.toggleAttribute("backdrop", on); }

  button(conv) { return el("button", { class: "pin", type: "button", title: t("pnPin"), "aria-label": t("pnPin"), onclick: () => { if (conv()) this.set({ talk: conv() }); } }, "📌"); }

  set(chosen) {
    this.chosen = chosen;
    this.kind = null;
    try { if (chosen) localStorage.setItem(KEY, JSON.stringify(chosen)); else localStorage.removeItem(KEY); } catch (err) { /* tryb prywatny: do zamknięcia strony */ }
    this.choose(false);
    this.changed();
    this.draw();
  }

  // Czy ta rozmowa jest teraz w panelu, a nie tylko wybrana
  holds(id) { return !!id && this.wide && this.chosen?.talk === id && this.left !== id && !!this.client.conv(id); }

  // wide: jest miejsce z prawej, left: rozmowa otwarta obok
  place({ wide = this.wide, left = this.left }) {
    if (wide === this.wide && left === this.left) return;
    Object.assign(this, { wide, left });
    this.draw();
  }

  show(target) {
    if (target) this.talk.open(this.chosen.talk, target);
    this.talk.touch();
    this.talk.focusText();
  }

  draw() {
    const { chosen, client } = this, on = !!chosen && this.wide;
    this.root.hidden = !on;
    if (!on) { this.frame?.remove(); this.frame = null; clearInterval(this.trim); return; }
    const conv = chosen.talk && client.conv(chosen.talk), same = !!conv && this.left === chosen.talk;
    const name = `📌 ${chosen.talk ? conv?.name || "–" : chosen.name || t("pnView")}`;
    if (this.title.textContent !== name) this.title.textContent = name;
    this.note.hidden = !chosen.talk || (!!conv && !same);
    this.note.textContent = t(same ? "pnSame" : "pnGone");
    const held = this.holds(chosen.talk);
    if (held && !this.talk) this.make();
    if (this.talk) this.talk.hidden = !held;
    if (held && this.talk._id !== chosen.talk) this.talk.open(chosen.talk);
    if (chosen.view) this.embed(chosen.view); else { this.frame?.remove(); this.frame = null; clearInterval(this.trim); }
  }

  embed(path) {
    if (this.frame?.dataset.path === path) return;
    this.frame?.remove();
    this.frame = el("iframe", { title: this.chosen.name || t("pnView") });
    this.frame.dataset.path = path;
    this.frame.src = path;
    this.root.append(this.frame);
    clearInterval(this.trim);
    this.trim = setInterval(() => this.bare(), 500);
  }

  // Pasek dashboardu i menu boczne (wraca przy szerokim panelu) tylko zabierają miejsce. Gdy Home Assistant zmieni budowę strony, po prostu zostanie
  bare() {
    try {
      const deep = (node, name) => node?.shadowRoot?.querySelector(name);
      const main = deep(this.frame?.contentDocument?.querySelector("home-assistant"), "home-assistant-main"), board = deep(main, "ha-panel-lovelace"), root = deep(board, "hui-root")?.shadowRoot;
      if (!root || root.querySelector("style.bare")) return;
      const add = (where, css) => { const style = document.createElement("style"); style.className = "bare"; style.textContent = css; where.append(style); };
      add(root, ".header{display:none!important}hui-view-container,#view{padding-top:0!important;min-height:100vh!important}");
      if (!main.shadowRoot.querySelector("style.bare")) add(main.shadowRoot, "ha-sidebar{display:none!important}ha-drawer{--mdc-drawer-width:0px!important;--ha-sidebar-width:0px!important}");
    } catch (err) { clearInterval(this.trim); }
  }

  choose(open) {
    this.which.hidden = !open;
    this.swap.setAttribute("aria-expanded", String(open));
    if (open) this.fill(this.which);
  }

  // To samo w panelu (⇄) i w „Mój czat”, tylko tam jest jeszcze „Nic”
  section() {
    const box = el("div", { class: "stack" });
    this.fill(box, true);
    return el("div", { class: "set" }, el("p", { class: "muted", style: "margin:0" }, t("pnHelp")), box, !this.wide && el("p", { class: "muted", style: "margin:0" }, t("pnNarrow")));
  }

  get status() {
    const { chosen } = this;
    return !chosen ? t("pnNone") : chosen.talk ? this.client.conv(chosen.talk)?.name || "–" : chosen.name || t("pnView");
  }

  async fill(box, none = false) {
    const { state } = this.client, kind = this.kind || (this.chosen?.view ? "view" : this.chosen || !none ? "talk" : "none");
    const pill = (id, name) => el("button", { class: "chip", type: "button", "aria-pressed": String(kind === id), onclick: () => { this.kind = id === "none" ? null : id; if (id === "none" && this.chosen) this.set(null); else this.fill(box, none); } }, t(name));
    const pills = el("div", { class: "pills" }, none && pill("none", "pnNone"), pill("talk", "pnTalk"), pill("view", "pnView"));
    if (kind === "none") { box.replaceChildren(pills); return; }
    const pick = el("select", { class: "field", "aria-label": t(kind === "view" ? "pnWhichView" : "pnWhichTalk") }, el("option", { value: "" }, t("loading")));
    box.replaceChildren(pills, pick);
    const rows = kind === "view" ? await views(this.client.hass).catch(() => []) : W.filterConvs(state, "all").map((conv) => ({ path: conv.id, name: W.fullName(state, conv) }));
    // W tym czasie ktoś mógł wybrać inny rodzaj
    if (!box.contains(pick)) return;
    const now = kind === "view" ? this.chosen?.view : this.chosen?.talk;
    pick.replaceChildren(el("option", { value: "", selected: !rows.some((row) => row.path === now) }, t(rows.length ? "pnPick" : "empty")), ...rows.map((row) => el("option", { value: row.path, selected: row.path === now }, row.name)));
    pick.onchange = () => {
      const row = rows.find((item) => item.path === pick.value);
      this.kind = null;
      if (row) this.set(kind === "view" ? { view: row.path, name: row.name } : { talk: row.path });
    };
  }

  stop() { clearInterval(this.trim); }
}
