// Moc promieniowana (ERP) z anteną i kablem oraz porównanie z limitem.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

// Urządzenia ze wzmacniaczem: ustawienie mocy i moc na złączu to dwie różne liczby.
// Heltec V4: tabela producenta, pomiary dają do 1–1,5 dB mniej, więc wynik jest po bezpiecznej stronie:
// https://github.com/meshcore-dev/MeshCore/issues/1708
// Pozostałe: orientacyjne wartości z firmware i FAQ MeshCore, wzmocnienie i moc, której nie przekroczą
const DEVICES = {
  plain: {},
  heltec4: { name: "Heltec V4", table: [[1, 12.2], [5, 15.8], [10, 21.3], [14, 24.6], [16, 26.6], [18, 27.9], [20, 28.6], [22, 29]] },
  tracker2: { name: "Heltec Tracker V2", boost: 13, top: 28 },
  t096: { name: "Heltec T096", boost: 13, top: 28 },
  tower2: { name: "Heltec Tower V2", boost: 13, top: 29 },
  station2: { name: "Station G2", rough: true, table: [[1, 22], [9, 30], [15, 34.5], [16, 35], [19, 36.5]] },
  w12: { name: "Meshnology W12", boost: 17, top: 28 },
  other: {},
};
// Tłumienie kabla w dB na metr przy 868 MHz, wartości przybliżone
const CABLES = { rg174: 0.9, rg58: 0.5, lmr200: 0.33, lmr400: 0.13 };
// ERC/REC 70-03, załącznik 1: [od MHz, do MHz, mW ERP, najwyżej % czasu]
const BANDS = [[433.05, 434.79, 10, 10], [863, 865, 25, 0.1], [865, 868, 25, 1], [868, 868.6, 25, 1], [868.7, 869.2, 25, 0.1], [869.4, 869.65, 500, 10], [869.7, 870, 25, 1]];
const EUROPE = "AT BE BG CH CY CZ DE DK EE ES FI FR GB GR HR HU IE IS IT LI LT LU LV MT NL NO PL PT RO SE SI SK".split(" ");
const DIPOLE = 2.15, PLUG = 0.2;

const fromTable = (table, value) => {
  const next = table.findIndex(([x]) => x >= value);
  if (next <= 0) return table.at(next)[1];
  const [[x0, y0], [x1, y1]] = [table[next - 1], table[next]];
  return y0 + ((value - x0) / (x1 - x0)) * (y1 - y0);
};
const toDbm = (mw) => 10 * Math.log10(mw);
export const toMw = (dbm) => 10 ** (dbm / 10);

export const guessDevice = (model = "") => {
  const known = Object.entries(DEVICES).find(([, { name }]) => name && model.toLowerCase().startsWith(name.toLowerCase()));
  if (known) return known[0];
  return !model || /station|ikoka|1w|33s|30s/i.test(model) ? "" : "plain";
};

// Cały kanał musi zmieścić się w zakresie, a nie tylko jego środek
export const bandFor = ([freq, width] = [], country) => {
  if (!freq || (country && !EUROPE.includes(country))) return null;
  const half = (width || 0) / 2000, found = BANDS.find(([low, high]) => freq - half >= low - 1e-6 && freq + half <= high + 1e-6);
  return found ? { mw: found[2], duty: found[3] } : null;
};

const number = (value) => (value === "" || value === null || value === undefined || Number.isNaN(Number(value)) ? null : Number(value));

// Kolejne kroki od złącza urządzenia do anteny. Zwraca null, dopóki brakuje danych
export const power = (setup, tx) => {
  const gain = number(setup.gain), device = DEVICES[setup.device];
  if (gain === null || !device || (setup.device === "other" && number(setup.boost) === null)) return null;
  const boost = setup.device === "other" ? number(setup.boost) : device.boost || 0;
  const out = device.table ? fromTable(device.table, tx) : Math.min(tx + boost, device.top ?? Infinity);
  const steps = [];
  let level = out;
  const add = (key, value) => { if (value) { steps.push([key, value]); level += value; } };
  add("stepAmp", Math.max(0, Math.min(level + (number(setup.amp) || 0), number(setup.amp_max) ?? Infinity) - level));
  add("stepFilter", -(number(setup.filter) || 0));
  add("erpCableShort", -(setup.cable === "own" ? number(setup.loss) || 0 : (CABLES[setup.cable] || 0) * (number(setup.metres) || 0)));
  add("stepPlugs", -(number(setup.plugs) || 0) * PLUG);
  add("erpAntenna", gain);
  if (setup.unit !== "dbd") add("stepErp", -DIPOLE);
  return { out, steps, erp: level, rough: !!(device.rough || device.boost) };
};

// Największe ustawienie mocy, które mieści się w limicie
export const highest = (setup, band, max) => {
  for (let tx = max; tx >= 1; tx -= 1) if (power(setup, tx).erp <= toDbm(band.mw) + 0.005) return tx;
  return null;
};

const MORE = ["amp", "amp_max", "filter", "plugs"];

export const powerBox = ({ client, id, model, radio, tx, max = 22, told = () => {} }) => {
  const setup = { device: guessDevice(model), boost: "", gain: "", unit: "dbi", cable: "", metres: "", loss: "", amp: "", amp_max: "", filter: "", plugs: "", ...client.state.settings?.antennas?.[id] };
  const band = bandFor(radio, client.hass.config?.country);
  const one = (value) => W.decimal(Math.round(value * 10) / 10);
  const mw = (value) => (value < 10 ? one(value) : String(Math.round(value)));
  const result = el("div", { class: "stack", role: "status" }), error = el("p", { class: "error", role: "alert" });
  const fields = el("div", { class: "stack", hidden: true }), steps = el("p", { class: "muted" }), brief = el("span");
  const cables = [["", t("erpNoCable")], ["rg174", "RG174 / RG316"], ["rg58", "RG58"], ["lmr200", "LMR-200 / H155"], ["lmr400", "LMR-400 / RF-10"], ["own", t("erpOwnLoss")]];
  let now = tx;

  const show = () => {
    const found = power(setup, now), given = number(setup.gain) !== null && setup.device;
    const cable = setup.cable === "own" ? number(setup.loss) && `${one(number(setup.loss))} dB` : setup.cable && number(setup.metres) && `${one(number(setup.metres))} m`;
    brief.textContent = given ? [DEVICES[setup.device].name, `${t("erpAntenna")} ${one(number(setup.gain))} ${setup.unit === "dbd" ? "dBd" : "dBi"}`, cable && `${t("erpCableShort")} ${cable}`].filter(Boolean).join(", ") : "";
    brief.hidden = !given;
    edit.textContent = t(!fields.hidden ? "erpDone" : given ? "erpEdit" : "erpGive");
    if (now === tx) told({ known: !!(found && band), over: !!(found && band && found.erp > toDbm(band.mw) + 0.005) });
    if (!found) { result.replaceChildren(el("span", { class: "muted" }, t(setup.device ? "erpNeed" : "erpDevice"))); steps.textContent = ""; return; }
    const over = band && found.erp > toDbm(band.mw) + 0.005;
    const parts = [el("b", { class: over ? "over" : "" }, `${t("erp")}: ${one(found.erp)} dBm ERP (${mw(toMw(found.erp))} mW)`)];
    if (over) {
      const top = highest(setup, band, max);
      parts.push(el("b", { class: "over" }, `${t("erpOver")} ${one(found.erp - toDbm(band.mw))} dB. ${top ? `${t("erpSet")} ${top} dBm.` : t("erpNever")}`));
    } else if (band) parts.push(el("span", {}, `${t("erpOk")} ${one(toDbm(band.mw) - found.erp)} dB.`));
    parts.push(el("span", { class: "muted" }, band ? `${t("erpLimit")}: ${band.mw} mW ERP, ${t("erpDuty")} ${W.decimal(band.duty)} %.` : t("erpNoBand")));
    if (found.rough) parts.push(el("span", { class: "muted" }, t("erpRough")));
    result.replaceChildren(...parts);
    steps.textContent = `${t("erpSteps")}: ${one(found.out)} dBm${found.steps.map(([key, value]) => ` ${value < 0 ? "−" : "+"} ${W.decimal(Math.round(Math.abs(value) * 100) / 100)} ${t(key)}`).join("")} = ${one(found.erp)} dBm ERP`;
  };
  const edit = el("button", { class: "link", type: "button", onclick: () => { fields.hidden = !fields.hidden; show(); } });
  const store = async () => {
    error.textContent = "";
    try { await client.call("settings", { settings: { antennas: { ...client.state.settings?.antennas, [id]: setup } } }); } catch (err) { error.textContent = W.problem(err); }
  };
  const field = (key, label, min, top, help) => el("label", { class: "stack" }, label, el("input", { class: "field", type: "number", min, max: top, step: "any", value: setup[key], oninput: (ev) => { setup[key] = ev.target.value; show(); }, onchange: store }), help && el("span", { class: "muted" }, help));
  const pick = (key, label, options) => el("label", { class: "stack" }, label, el("select", { class: "field", onchange: (ev) => { setup[key] = ev.target.value; draw(); show(); store(); } }, options.map(([value, name]) => el("option", { value, selected: value === setup[key] }, name))));
  const draw = () => {
    const open = fields.querySelector("details")?.open ?? MORE.some((key) => number(setup[key]));
    fields.replaceChildren(...[
      pick("device", t("erpBoard"), [["", t("erpChoose")], ["plain", t("erpPlain")], ...Object.entries(DEVICES).filter(([, { name }]) => name).map(([key, { name }]) => [key, name]), ["other", t("erpOther")]]),
      setup.device === "other" && field("boost", t("erpBoost"), 0, 30, t("erpBoostHelp")),
      el("div", { class: "pair" }, field("gain", t("erpGain"), -10, 20), pick("unit", t("erpUnit"), [["dbi", "dBi"], ["dbd", "dBd"]])), el("span", { class: "muted" }, t("erpGainHelp")),
      pick("cable", t("erpCable"), cables),
      setup.cable === "own" ? field("loss", t("erpLossField"), 0, 30) : setup.cable && field("metres", t("erpMetres"), 0, 100),
      el("details", { open }, el("summary", {}, t("erpMore")), el("div", { class: "stack" }, field("amp", t("erpAmp"), 0, 40), field("amp_max", t("erpAmpMax"), 0, 50, t("erpAmpMaxHelp")), field("filter", t("erpFilter"), 0, 20), field("plugs", t("erpPlugs"), 0, 20), steps)),
      el("p", { class: "muted" }, t("erpHelp"))].filter(Boolean));
  };
  draw();
  show();
  return { box: el("div", { class: "stack erp" }, result, el("div", { class: "brief" }, brief, edit), fields, error), update: (value) => { now = value; show(); } };
};
