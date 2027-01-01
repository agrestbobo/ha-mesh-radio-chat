// Okienko „Nowa rozmowa lub osoba”: do kogo napisać i kogo dodać do węzła.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { MapDialog } = await import(`./mapa.js${V}`);
const { t, el } = W;
const MANY = 30;
const idOf = (person) => person.conv || `mc:d:${person.key}`;

const CSS = `${W.CSS}
dialog{width:min(560px,calc(100vw - 16px));max-width:none;height:min(720px,calc(100dvh - 40px));max-height:none;border:1px solid var(--divider-color);border-radius:14px;padding:0;background:var(--card-background-color);color:var(--primary-text-color)}dialog[open]{display:flex;flex-direction:column}
dialog::backdrop{background:rgba(0,0,0,.55)}@media (max-width:600px){dialog{width:100vw;height:100dvh;border:0;border-radius:0}}
.head{flex:none;display:flex;align-items:center;gap:12px;padding:12px 16px;border-bottom:1px solid var(--divider-color)}.head h2{flex:1;margin:0;font-size:19px;font-weight:600}.x{flex:none;width:44px;height:44px;border:0;border-radius:50%;background:var(--secondary-background-color);font-size:17px}
.body{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding:14px 16px;display:flex;flex-direction:column;gap:14px}.st-box{flex:none;gap:0;padding-bottom:4px}.st-box>.muted{margin:0;padding:10px 0}
.who{display:flex;align-items:center;gap:12px;width:100%;min-height:52px;padding:4px 0;border:0;background:none;text-align:left}.who+.who{border-top:1px solid var(--divider-color)}.who b{flex:1;min-width:0;font-weight:500;overflow-wrap:anywhere}.who .muted{flex:none}
.who .name{flex:1;min-width:0;min-height:44px;display:flex;align-items:center;gap:12px;padding:0;border:0;background:none;text-align:left}.pin{flex:none;width:44px;height:44px;border:1px solid transparent;border-radius:50%;background:none;font-size:17px;filter:grayscale(1);opacity:.6}.pin[aria-pressed=true]{filter:none;opacity:1;border-color:var(--primary-color)}
.foot{display:flex;flex-direction:column;gap:8px;align-items:flex-start}.foot p{margin:0}`;

class People extends MapDialog {
  // write: co zrobić z wybraną osobą
  open(client, write) {
    Object.assign(this, { _client: client, _write: write, _people: null });
    this._field = el("input", { class: "field", type: "search", placeholder: t("findPerson"), "aria-label": t("findPerson"), oninput: () => this._show() });
    this._error = el("p", { class: "error", role: "alert", style: "margin:0" });
    this._lists = el("div", { style: "display:contents" }, el("p", { class: "muted" }, t("loading")));
    this._dialog = el("dialog", { "aria-label": t("newChat"), onclose: () => this.remove(), onclick: (ev) => { if (ev.target === this._dialog) this._dialog.close(); } },
      el("div", { class: "head" }, el("h2", {}, t("newChat")), el("button", { class: "x", type: "button", title: t("close"), "aria-label": t("close"), onclick: () => this._dialog.close() }, "✕")),
      el("div", { class: "body" }, this._field, this._error, this._lists,
        el("div", { class: "foot" }, el("p", { class: "muted" }, t("advertChat")), W.advertButton(client, (text) => { this._error.textContent = text; }))));
    this.shadowRoot.replaceChildren(el("style", {}, CSS), this._dialog);
    this._dialog.showModal();
    this._remember();
    this._load();
    // Nowa osoba pojawia się sama, bez ponownego otwierania
    this._timer = setInterval(() => this._load(true), 10000);
  }

  disconnectedCallback() { clearInterval(this._timer); super.disconnectedCallback(); }

  async _load(quiet) {
    try {
      const people = await this._client.call("people");
      if (JSON.stringify(people) === JSON.stringify(this._people)) return;
      this._people = people;
      this._show();
    } catch (err) { if (!quiet) { this._lists.replaceChildren(); this._error.textContent = W.problem(err); } }
  }

  // Okienko to krok w historii. Rozmowę otwieramy dopiero, gdy ten krok zniknie
  _choose(person) {
    let done = false;
    const go = () => { if (!done) { done = true; this._write(person); } };
    window.addEventListener("popstate", () => setTimeout(go), { once: true });
    setTimeout(go, 600);
    this._dialog.close();
  }

  async _add(person, button) {
    button.disabled = true;
    this._error.textContent = "";
    try { await this._client.call("node", { action: "add_contact", key: person.key, node: person.node }); } catch (err) { this._error.textContent = W.problem(err); button.disabled = false; return; }
    person.added = true;
    this._show();
  }

  // Przypięty stoi na liście „Prywatne”, zanim ktokolwiek coś napisze. Zapis na koncie
  async _pin(id, on) {
    const pins = (this._client.state.prefs.pins || []).filter((item) => item !== id);
    this._error.textContent = "";
    try { await this._client.setPrefs({ pins: on ? [...pins, id] : pins }); } catch (err) { this._error.textContent = W.problem(err); }
    this._show();
    this._lists.querySelector(`.pin[value="${id}"]`)?.focus();
  }

  _show() {
    if (!this._people) return;
    const text = this._field.value.trim().toLowerCase(), found = this._people.filter((person) => person.name.toLowerCase().includes(text));
    // Przypięty bez wiadomości zostaje tutaj, żeby dało się go odpiąć
    const talks = (person) => this._client.state.convs.some((conv) => conv.id === idOf(person) && conv.last);
    const pin = (person) => {
      const id = idOf(person), on = !!this._client.state.prefs.pins?.includes(id), name = `${t(on ? "ppUnpin" : "ppPin")}: ${person.name}`;
      return !talks(person) && el("button", { class: "pin", type: "button", title: t(on ? "ppUnpin" : "ppPin"), "aria-label": name, "aria-pressed": String(on), value: id, onclick: () => this._pin(id, !on) }, "📌");
    };
    // Z kim rozmowa już jest, ten stoi na liście obok. Tu wraca dopiero przy szukaniu
    const known = found.filter((person) => person.added && (text || !talks(person)));
    const fresh = found.filter((person) => !person.added).sort((a, b) => (b.heard || 0) - (a.heard || 0) || a.name.localeCompare(b.name));
    const list = (rows, make, none) => (rows.length ? [...rows.slice(0, MANY).map(make), ...(rows.length > MANY ? [el("p", { class: "muted" }, `${W.others(rows.length - MANY)}. ${t("ppMore")}`)] : [])] : [el("p", { class: "muted" }, none)]);
    const same = (person) => found.filter((item) => item.name === person.name).length > 1 && el("span", { class: "muted" }, person.key.slice(0, 8));
    this._lists.replaceChildren(
      W.part(t("ppWrite"), known.some((person) => !talks(person)) && el("p", { class: "muted" }, t("ppPinHelp")), ...list(known, (person) => el("div", { class: "who" }, el("button", { class: "name", type: "button", onclick: () => this._choose(person) }, el("b", {}, person.name), same(person), W.netMark(this._client.state, idOf(person)), el("span", { class: "muted" }, talks(person) ? t("ppOpen") : "", " ›")), pin(person)), t(text ? "ppNobody" : "ppAll"))),
      W.part(t("ppNew"), ...list(fresh, (person) => el("div", { class: "who" }, el("b", {}, person.name), same(person), W.netMark(this._client.state, idOf(person)), person.heard && el("span", { class: "muted" }, W.when(person.heard)), el("button", { class: "b", type: "button", "aria-label": `${t("addToNode")}: ${person.name}`, onclick: (ev) => this._add(person, ev.currentTarget) }, t("add"))), t(text ? "ppNobody" : "ppNoNew"))));
  }
}
if (!customElements.get("mesh-radio-chat-people")) customElements.define("mesh-radio-chat-people", People);

export const openPeople = (root, client, write) => {
  root.querySelector("mesh-radio-chat-people")?.remove();
  const box = document.createElement("mesh-radio-chat-people");
  root.append(box);
  box.open(client, write);
};
