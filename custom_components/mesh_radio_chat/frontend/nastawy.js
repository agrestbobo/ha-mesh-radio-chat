// Dział „Zaawansowane”: ustawienia, które rzadko się zmienia, i parametry radia z podwójnym ostrzeżeniem.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { bandFor } = await import(`./moc.js${V}`);
const { t, el } = W;

const WIDTHS = [7.8, 10.4, 15.6, 20.8, 31.25, 41.7, 62.5, 125, 250, 500];
const parse = (text) => (Array.isArray(text) ? text : String(text || "").split(",")).map(Number);
const same = (one, two) => one.length === 4 && one.every((value, index) => Math.abs(value - two[index]) < 0.0005);
const NAMES = ["raFreq", "raWidth", "raSf", "raCr"], UNITS = ["MHz", "kHz", "", ""];
const shown = (value, index) => (index === 2 ? `SF${value}` : index === 3 ? `4/${value}` : `${W.decimal(value)} ${UNITS[index]}`);
export const radioText = (radio) => parse(radio).map(shown).join(", ");

export const NASTAWY_CSS = `
.raw{color:var(--secondary-text-color);font-size:13px;font-weight:400;font-family:var(--ha-font-family-code,monospace);overflow-wrap:anywhere}
.four{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px}.end{display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-end}
.set{display:grid;grid-template-columns:minmax(0,1fr) minmax(120px,190px);gap:4px 12px;align-items:center;padding:10px 0}.set+.set{border-top:1px solid var(--divider-color)}
@media (max-width:480px){.set{grid-template-columns:minmax(0,1fr)}}
.set .field{min-height:40px}.set .wide{grid-column:1/-1}.b.stop{border-color:var(--error-color,#c62828);color:var(--st-bad)}
.warned{border:1px solid #fb8c00;border-radius:10px;padding:12px 14px;display:flex;flex-direction:column;gap:10px}.warned.last{border-color:var(--error-color,#c62828)}`;

// Parametry radia. act("try" | "keep" | "back", wartość, nazwa) wysyła zmianę
export const radioBox = ({ radio, own, trial, name, node, country, act }) => {
  const now = parse(radio), box = el("div", { class: "stack" }), steps = el("div", { class: "stack" });
  if (trial) {
    const back = `${t("raTrial")} ${W.clock(trial.until)}.`;
    return [el("div", { class: "soft" }, el("b", {}, back), el("div", {}, `${radioText(trial.new)}. ${t(node ? "raTrialNode" : "raTrialRelay")}`), node && el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => act("back") }, t("raBack"))))];
  }
  const freq = el("input", { class: "field", inputMode: "decimal", value: String(now[0]).replace(".", W.locale().startsWith("pl") ? "," : "."), "aria-label": t("raFreq") });
  const pick = (label, value, options) => el("select", { class: "field", "aria-label": t(label) }, [...new Set([...options, value])].sort((a, b) => a - b).map((item) => el("option", { value: item, selected: item === value }, label === "raCr" ? `4/${item}` : W.decimal(item))));
  const fields = [freq, pick("raWidth", now[1], WIDTHS), pick("raSf", now[2], [5, 6, 7, 8, 9, 10, 11, 12]), pick("raCr", now[3], [5, 6, 7, 8])];
  const read = () => fields.map((field) => Number(field.value.trim().replace(",", ".")));
  const problem = el("p", { class: "error", role: "alert" });
  const table = (next) => el("table", {}, el("tr", {}, el("td"), el("td", { class: "muted" }, t("raNow")), el("td", { class: "muted" }, t("raNext"))),
    next.map((value, index) => Math.abs(value - now[index]) >= 0.0005 && el("tr", {}, el("td", {}, t(NAMES[index])), el("td", {}, shown(now[index], index)), el("td", {}, el("b", {}, shown(value, index))))));
  const close = () => steps.replaceChildren();
  const cancel = () => el("button", { class: "go", type: "button", onclick: close }, t("cancel"));
  const last = (next) => {
    const sure = el("input", { type: "checkbox" }), typed = el("input", { class: "field", "aria-label": t("raType"), autocomplete: "off", spellcheck: false });
    const go = el("button", { class: "b stop", type: "button", disabled: true, onclick: () => { close(); act("keep", next.join(","), typed.value.trim()); } }, t(node ? "raKeepNode" : "raKeepRelay"));
    const check = () => { go.disabled = !(sure.checked && typed.value.trim() === name); };
    sure.addEventListener("change", check);
    typed.addEventListener("input", check);
    steps.replaceChildren(el("div", { class: "warned last", role: "alertdialog", "aria-label": t("raLast") }, el("b", {}, t(node ? "raLastNode" : "raLast")), el("span", {}, t(node ? "raLastNodeHelp" : "raLastHelp")), table(next),
      el("label", { class: "row", style: "justify-content:flex-start" }, sure, el("span", {}, t(node ? "raSureNode" : "raSure"))), el("label", { class: "stack" }, el("span", { class: "muted" }, `${t("raType")}: ${name}`), typed), el("div", { class: "end" }, cancel(), go)));
    typed.focus();
  };
  const first = (kind) => {
    const next = read();
    problem.textContent = next.some((value) => !Number.isFinite(value)) || next[0] < 150 || next[0] > 2500 ? t("e_bad_value") : same(next, now) ? t("raSame") : "";
    if (problem.textContent) { close(); return; }
    // Poza pasmem bez licencji ostrzegamy, ale decyzja należy do właściciela
    const odd = !bandFor(next, country);
    steps.replaceChildren(el("div", { class: "warned", role: "alertdialog", "aria-label": t("raWarn") }, el("b", {}, t(node ? "raWarnNode" : "raWarn")), el("span", {}, t(node ? "raWarnNodeHelp" : "raWarnHelp")), odd && el("span", { class: "error" }, t("erpNoBand")), table(next),
      el("div", { class: "end" }, cancel(), el("button", { class: "b", type: "button", onclick: () => { if (kind === "keep") { last(next); return; } close(); act("try", next.join(",")); } }, t(kind === "keep" ? "raGo" : "raTry")))));
  };
  box.append(el("p", { class: "muted" }, `${t("raNow")}: ${radioText(now)}${own && !node ? `, ${t(same(now, parse(own)) ? "raMatch" : "raDiffer")}` : ""}.`),
    el("div", { class: "four" }, fields.map((field, index) => el("label", { class: "stack" }, el("span", { class: "muted" }, `${t(NAMES[index])}${UNITS[index] && ` (${UNITS[index]})`}`), field))),
    el("div", { class: "end" }, el("button", { class: "b", type: "button", onclick: () => first("try") }, t("raTry")), el("button", { class: "b stop", type: "button", onclick: () => first("keep") }, t("raKeep"))), problem, steps);
  return [box];
};

const pair = (options, value) => (options.some(([id]) => String(id) === String(value)) ? options : [[value, W.decimal(Number(value)) === "NaN" ? String(value) : W.decimal(Number(value))], ...options]);

// Jeden wiersz: nazwa, nazwa z firmware, opis z wartością fabryczną i wybór
export const line = (label, raw, help, value, options, save, extra) => el("div", { class: "set" }, el("div", {}, el("b", { class: "nm" }, label), raw && [" ", W.raw(raw)], el("div", { class: "muted" }, help)),
  el("select", { class: "field", "aria-label": label, onchange: (ev) => save(ev.target.value) }, pair(options, value).map(([id, name]) => el("option", { value: id, selected: String(id) === String(value) }, name))), extra && el("div", { class: "wide" }, extra));

const numbers = (list, unit = "") => list.map((value) => [String(value), `${W.decimal(value)}${unit}`]);

// Działy przekaźnika. values = odczytane ustawienia, brakujących ta płytka albo firmware nie zna
export const relayAdvanced = (values, set, { band, regions }) => {
  const onoff = [["on", t("on")], ["off", t("off")]], has = (name) => values[name] !== undefined;
  const plain = (text) => `${t("byFactory")} ${text}`;
  const row = (name, key, options, factory, more = "", extra = null) => has(name) && line(t(key), name, [more, plain(factory)].filter(Boolean).join(" "), values[name], options, set(name), extra);
  const places = regions?.v?.map((item) => [item.name, item.name === "*" ? t("unscoped") : item.name]) || [];
  const duty = Number(values.dutycycle), over = band && duty > band.duty;
  const owner = has("owner.info") && (() => {
    const field = el("input", { class: "field", value: values["owner.info"].replaceAll("|", ", "), maxLength: 100, "aria-label": t("avOwner"), placeholder: t("avOwnerHint") });
    return el("div", { class: "set" }, el("div", { class: "wide" }, el("b", { class: "nm" }, t("avOwner")), " ", W.raw("owner.info"), el("div", { class: "muted" }, t("avOwnerHelp"))), el("div", { class: "wide save" }, field, el("button", { class: "b", type: "button", onclick: () => set("owner.info")(field.value.trim()) }, t("save"))));
  })();
  const groups = [
    ["avRadio", [
      row("dutycycle", "avDuty", numbers([1, 5, 10, 20, 33, 50, 100], "%"), "50%", band ? `${t("avDutyLimit")} ${W.decimal(band.duty)}%.` : "", over && el("p", { class: "error" }, t("avDutyOver"))),
      row("radio.rxgain", "avRxgain", onoff, t("on"), t("avRxgainHelp")), row("radio.fem.rxgain", "avFemRx", onoff, "–", t("avFemHelp")), row("radio.fem.txgain", "avFemTx", onoff, "–", t("avFemTxHelp")),
      row("cad", "avCad", onoff, t("off"), t("avCadHelp")), row("int.thresh", "avThresh", [["0", t("off")], ...numbers([10, 14, 20], " dB")], t("off"), t("avThreshHelp")),
      row("agc.reset.interval", "avAgc", [["0", t("never")], ...numbers([60, 300, 500, 1000], " s")], t("never"), t("avAgcHelp"))]],
    ["avPass", [
      row("flood.max.advert", "avAdvert", numbers([0, 2, 4, 6, 8, 12, 16, 32, 64]), "8", t("avAdvertHelp")), row("txdelay", "avTx", numbers([0, 0.25, 0.5, 0.75, 1, 1.5, 2]), W.decimal(0.5), t("avTxHelp")),
      row("direct.txdelay", "avDirect", numbers([0, 0.1, 0.2, 0.3, 0.5, 1, 2]), W.decimal(0.3), t("avDirectHelp")), row("rxdelay", "avRx", numbers([0, 1, 3, 5, 10, 20]), "0", t("avRxHelp")),
      row("multi.acks", "avAcks", [["1", t("on")], ["0", t("off")]], t("off"), t("avAcksHelp"))]],
    ["avDevice", [owner, row("powersaving", "avSave", onoff, t("off"), t("avSaveHelp")),
      places.length > 0 && has("region.home") && line(t("avHome"), "region home", t("avHomeHelp"), values["region.home"], places, set("region.home")),
      places.length > 0 && has("region.default") && line(t("avDefault"), "region default", t("avDefaultHelp"), values["region.default"], [["<null>", t("none")], ...places.filter(([id]) => id !== "*")], set("region.default"))]],
  ];
  return groups.map(([title, rows]) => [title, rows.filter(Boolean)]).filter(([, rows]) => rows.length).map(([title, rows]) => W.part(t(title), el("div", {}, rows)));
};

// Własny węzeł. Zapis jest od razu, bez radia
export const nodeAdvanced = (info, save) => {
  const has = (name) => info[name] !== undefined && info[name] !== null, tele = [["0", t("teNo")], ["1", t("teChosen")], ["2", t("teAll")]];
  const rows = [
    has("hash") && info.hash >= 0 && line(t("hash"), "path.hash.mode", t("hashHelp"), info.hash, [["0", `${t("hash1")} (0)`], ["1", `${t("hash2")} (1)`], ["2", `${t("hash3")} (2)`]], (value) => save("hash", Number(value))),
    has("acks") && line(t("avAcks"), "multi.acks", t("avAcksHelp"), info.acks, [["1", t("on")], ["0", t("off")]], (value) => save("acks", Number(value))),
    has("region") && (() => {
      const field = el("input", { class: "field", value: info.region, maxLength: 30, placeholder: t("none"), "aria-label": t("ndRegion"), autocomplete: "off", spellcheck: false });
      return el("div", { class: "set" }, el("div", { class: "wide" }, el("b", { class: "nm" }, t("ndRegion")), " ", W.raw("default scope"), el("div", { class: "muted" }, t("ndRegionHelp"))), el("div", { class: "wide save" }, field, el("button", { class: "b", type: "button", onclick: () => save("region", field.value.trim()) }, t("save"))));
    })()].filter(Boolean);
  const data = ["base", "loc", "env"].filter((part) => has(`telemetry_${part}`)).map((part) => line(t(`te_${part}`), "", t(`te_${part}Help`), info[`telemetry_${part}`], tele, (value) => save(`telemetry_${part}`, Number(value))));
  return [rows.length > 0 && W.part(t("avPass"), el("div", {}, rows)), data.length > 0 && W.part(t("teTitle"), el("p", { class: "muted" }, t("teHelp")), el("div", {}, data))].filter(Boolean);
};
