// Pasek „szukaj w tej rozmowie” pod nagłówkiem: pole, licznik, strzałki i zamknięcie.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { plain } = await import(`./wzmianka.js${V}`);
const { t, el } = W;

export const SZUKAJ_CSS = `
.lens{flex:none;display:grid;place-items:center;width:44px;height:44px;padding:0;border:1px solid var(--divider-color);border-radius:50%;background:var(--secondary-background-color)}.lens[aria-pressed=true]{background:var(--primary-color);border-color:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff))}.lens svg{width:20px;height:20px}
.seekbar{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:10px 12px;border-bottom:1px solid var(--divider-color);background:var(--ha-card-background,var(--card-background-color))}.seekbar[hidden]{display:none}.seekbar .field{flex:1 1 130px;width:auto;min-width:0}.seekbar .many{font-size:14px;color:var(--secondary-text-color);white-space:nowrap}
.seekbar .b{flex:none;width:44px;min-height:44px;padding:0}.seekbar .none{flex:1 0 100%;display:flex;flex-wrap:wrap;gap:0 14px;align-items:center;justify-content:center}`;

// Miejsca szukanego tekstu, bez wielkości liter i polskich znaków. Tak samo szuka serwer
export const places = (text, query) => {
  const inside = plain(text).toLowerCase(), wanted = plain(query).toLowerCase(), found = [];
  if (!wanted || inside.length !== text.length) return found;
  for (let at = inside.indexOf(wanted); at >= 0; at = inside.indexOf(wanted, at + wanted.length)) found.push([at, at + wanted.length]);
  return found;
};

// everywhere(tekst) = to samo szukanie we wszystkich rozmowach
export class Seek {
  constructor({ client, talk, everywhere, told }) {
    Object.assign(this, { client, talk, everywhere, told, hits: [], at: 0, turn: 0 });
    this.field = el("input", { class: "field", type: "text", enterKeyHint: "search", autocomplete: "off", placeholder: t("skHere"), "aria-label": t("skHere"), maxLength: 80, oninput: () => this.typed(), onkeydown: (ev) => {
      if (ev.key === "Escape") { ev.preventDefault(); this.close(); }
      if (ev.key === "Enter") { ev.preventDefault(); this.step(ev.shiftKey ? 1 : -1); }
    } });
    this.many = el("span", { class: "many", role: "status" });
    const arrow = (sign, name, step) => el("button", { class: "b", type: "button", title: t(name), "aria-label": t(name), onclick: () => this.step(step) }, sign);
    [this.up, this.down] = [arrow("▲", "skOlder", -1), arrow("▼", "skNewer", 1)];
    this.none = el("div", { class: "none muted", hidden: true });
    this.root = el("div", { class: "seekbar", role: "search", hidden: true }, this.field, this.many, this.up, this.down, el("button", { class: "b", type: "button", title: t("skClose"), "aria-label": t("skClose"), onclick: () => this.close() }, "✕"), this.none);
    this.draw();
  }

  get on() { return !this.root.hidden; }
  open() { this.root.hidden = false; this.told?.(); this.field.focus(); }
  close() {
    if (!this.on) return;
    this.root.hidden = true;
    this.field.value = "";
    this.typed();
    this.told?.();
  }

  typed() {
    clearTimeout(this.timer);
    const query = this.field.value.trim(), turn = ++this.turn, conv = this.talk._id;
    if (query.length < 2) { this.hits = []; this.query = ""; this.talk.mark("", null); this.draw(); return; }
    this.timer = setTimeout(async () => {
      let found;
      try { found = await this.client.call("find", { conv, text: query }); } catch (err) { found = []; }
      if (turn !== this.turn || conv !== this.talk._id) return;
      Object.assign(this, { hits: found, query, at: found.length - 1 }); // od najnowszej
      this.show();
    }, 250);
  }

  step(by) {
    if (!this.hits.length) return;
    this.at = Math.min(this.hits.length - 1, Math.max(0, this.at + by));
    this.show();
  }

  show() { this.draw(); this.talk.mark(this.query, this.hits[this.at] ?? null); }

  draw() {
    const { hits, at, query } = this;
    this.many.textContent = !query ? "" : hits.length ? `${at + 1} ${t("ndOf")} ${hits.length}` : t("skNone");
    this.up.disabled = !hits.length || at <= 0;
    this.down.disabled = !hits.length || at >= hits.length - 1;
    this.none.hidden = !query || hits.length > 0;
    if (!this.none.hidden) this.none.replaceChildren(el("span", {}, `${t("skNothing")} „${query}”.`), el("button", { class: "link", type: "button", onclick: () => { const text = query; this.close(); this.everywhere(text); } }, t("skAll")));
  }
}
