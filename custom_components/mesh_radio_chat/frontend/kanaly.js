// Dział „Kanały i regiony” jednego węzła. Każdy węzeł ma własną listę kanałów i własne regiony.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

export const KANALY_CSS = `
.drop{display:flex;flex-direction:column;gap:10px;padding:12px!important;background:var(--secondary-background-color);border-radius:10px}.drop label{display:flex;gap:8px;align-items:center;min-height:36px}
.channel .link{min-height:40px}.channel{display:grid;grid-template-columns:minmax(0,1fr) 150px auto;align-items:center;gap:12px;min-height:52px}.channel span{overflow-wrap:anywhere}
.add{display:flex;gap:8px}.add+.muted{min-height:0}label.tick{display:flex;gap:8px;align-items:center;min-height:40px}@media(max-width:480px){.channel{grid-template-columns:minmax(0,1fr) 110px}.channel .link{justify-self:end}}`;

// Nazwa i klucz nowego kanału według tych samych zasad, co w węźle. Klucza nie powtarzamy w opisie błędu, tylko miejsce znaku
// there = kanały, które ten węzeł już ma
export const newChannel = (typed, key, there) => {
  const secret = key !== null, text = typed.split(/\s+/).filter(Boolean).join(" "), low = text.toLowerCase(), size = W.bytes(text);
  const name = secret ? text : !low || low.startsWith("#") || low === "public" ? low : `#${low}`;
  const taken = there.some((item) => item.toLowerCase() === name.toLowerCase());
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

export class Kanaly {
  constructor({ client, tag, told }) {
    Object.assign(this, { _client: client, _tag: tag, told });
    this._note = el("p", { class: "error", role: "alert" });
    this._lines = el("div", { class: "lines" });
    this._base = el("div");
    this.root = el("section", { class: "card" }, el("h2", {}, t("secNodeChannels")), el("p", { class: "muted" }, t("regionHelp")), this._note, this._lines,
      W.part(t("defaultRegion"), this._base), W.part(t("sNewChannel"), this._newChannel(), el("p", { class: "muted" }, t("channelsHelp"))));
    this.draw();
  }

  _say(text) { this._note.textContent = text; }
  _here() { return this._client.state.convs.filter((conv) => !conv.private && conv.nodes.includes(this._tag)); }
  _net() { return this._client.state.nodes.find((node) => node.tag === this._tag)?.net || "mc"; }
  // Pozostałe węzły bez tego kanału
  _others(name) {
    const has = this._client.state.convs.find((conv) => !conv.private && conv.name === name && W.netOf(conv.id) === this._net())?.nodes || [];
    return this._client.state.nodes.filter((node) => (node.net || "mc") === this._net()).map((node) => node.tag).filter((tag) => tag !== this._tag && !has.includes(tag));
  }

  // Węzeł bez własnych regionów ma te wspólne ze starszej wersji. Pierwsza zmiana przepisuje je do niego
  _mine() {
    const { settings } = this._client.state;
    return settings.node_regions?.[this._tag] || { default: settings.default_region, channels: settings.regions };
  }
  async _save(change) {
    try { await this._client.call("settings", { settings: { node_regions: { [this._tag]: { ...this._mine(), ...change } } } }); this._say(""); } catch (err) { this._say(W.problem(err)); }
  }

  // Nie przerysowujemy pod palcami osoby, która właśnie coś wpisuje, ani otwartego pytania o usunięcie
  refresh() {
    if (this.root.querySelector(".drop") || this.root.getRootNode().activeElement?.matches?.(".channel input,.base input")) this._states(); else this.draw();
  }

  draw() {
    const mine = this._mine(), regionOf = (name) => mine.channels[name] ?? mine.default;
    const here = this._here();
    this._lines.replaceChildren(...(here.length ? here.map((conv) => el("div", { class: "channel" }, el("span", {}, conv.name),
      this._region(regionOf(conv.name), `${t("region")}: ${conv.name}`, (region) => this._save({ channels: { ...this._mine().channels, [conv.name]: region } })),
      el("button", { class: "link", type: "button", "aria-label": `${t("chRemove")}: ${conv.name}`, onclick: (ev) => this._drop(ev.currentTarget, conv) }, t("chRemove")))) : [el("p", { class: "muted" }, t("empty"))]));
    this._base.className = "base";
    this._base.replaceChildren(this._region(mine.default, t("defaultRegion"), (region) => this._save({ default: region })));
    this._states();
  }

  _states() {
    const mine = this._mine(), here = this._here(), pl = W.locale() === "pl", n = here.length, region = here.filter((conv) => mine.channels[conv.name] ?? mine.default).length;
    const word = n === 1 ? t("stChannel") : pl && n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? t("stChannels") : t("stChannelsMany");
    this.told?.(`${n} ${word}${region ? `, ${t("stRegion")}: ${region}` : ""}`);
  }

  _region(value, label, save) {
    return el("input", { class: "field", value, placeholder: t("noRegion"), "aria-label": label, maxLength: 30, onchange: (ev) => save(ev.target.value.trim().replace(/^#/, "").toLowerCase()) });
  }

  // Błąd widać od razu przy polu, a nie dopiero po odmowie węzła
  _newChannel() {
    const box = el("div", { class: "stack", style: "gap:10px" });
    const also = this._client.state.nodes.filter((node) => (node.net || "mc") === this._net()).length > 1 && el("input", { type: "checkbox" });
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
          for (const node of also?.checked ? [this._tag, ...this._others(data.name)] : [this._tag]) await this._client.call("node", { ...data, node });
          name.value = "";
          check();
          add.textContent = `${t("add")} ✓`;
        } catch (err) { check(); refused.textContent = W.problem(err); }
      } }, t("add"));
      const check = () => {
        const found = newChannel(name.value, key ? key.value : null, this._here().map((conv) => conv.name));
        add.disabled = !found.ok;
        add.textContent = t("add");
        refused.textContent = "";
        say(aboutName, ...found.aboutName);
        if (key) say(aboutKey, ...found.aboutKey);
        return found;
      };
      box.replaceChildren(...[el("div", { class: "pills" }, [false, true].map((kind) => el("button", { class: "chip", type: "button", "aria-pressed": String(kind === secret), onclick: () => draw(kind) }, t(kind ? "chSecret" : "chPublic")))),
        ...(secret ? [name, aboutName, el("div", { class: "add" }, key, add), aboutKey] : [el("div", { class: "add" }, name, add), aboutName]), also && el("label", { class: "tick" }, also, ` ${t("chAlso")}`), refused, el("p", { class: "muted" }, t(secret ? "chKeyHelp" : "chPublicHelp"))].filter(Boolean));
      check();
    };
    draw(false);
    return box;
  }

  // Pytanie pod kanałem, bo usunięcia prywatnego nie da się cofnąć bez klucza
  _drop(button, conv) {
    const row = button.closest(".channel"), open = row.nextElementSibling?.classList.contains("drop");
    this.root.querySelectorAll(".drop").forEach((item) => item.remove());
    if (open) return;
    const history = el("input", { type: "checkbox" }), also = conv.nodes.length > 1 && el("input", { type: "checkbox", onchange: () => { past.hidden = !also.checked; about.textContent = gone(); } });
    // Historia jest wspólna, więc znika dopiero razem z ostatnim takim kanałem
    const past = el("label", { hidden: !!also }, history, ` ${t("chHistory")}`);
    const gone = () => t(also && !also.checked ? "chStays" : conv.public ? "chGone" : "chGoneSecret"), about = el("p", {}, gone());
    const remove = el("button", { class: "b danger", type: "button", onclick: async () => {
      remove.disabled = true;
      try {
        for (const node of also?.checked ? conv.nodes : [this._tag]) await this._client.call("node", { action: "remove_channel", name: conv.name, node, history: history.checked });
        this._say("");
        this.root.querySelector(".drop")?.remove();
        this.draw();
      } catch (err) { this._say(W.problem(err)); remove.disabled = false; }
    } }, `${t("chRemoveSure")}: ${conv.name}`);
    row.after(el("div", { class: "drop" }, about, also && el("label", {}, also, ` ${t("chAlso")}`), past,
      el("div", { class: "pills" }, remove, el("button", { class: "b", type: "button", onclick: (ev) => ev.currentTarget.closest(".drop").remove() }, t("cancel")))));
  }
}
