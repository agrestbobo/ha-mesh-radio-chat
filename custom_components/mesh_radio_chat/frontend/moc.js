// Moc promieniowana (ERP) z anteną i kablem oraz porównanie z limitem.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

// Heltec V4 ma wzmacniacz: ustawienie mocy i moc na złączu to dwie różne liczby.
// Tabela producenta. Pomiary dają do 1–1,5 dB mniej, więc wynik jest po bezpiecznej stronie:
// https://github.com/meshcore-dev/MeshCore/issues/1708
const HELTEC = [[1, 12.2], [5, 15.8], [10, 21.3], [14, 24.6], [16, 26.6], [18, 27.9], [20, 28.6], [22, 29]];
// Tłumienie kabla w dB na metr przy 868 MHz, wartości przybliżone
const CABLES = { rg174: 0.9, rg58: 0.5, lmr200: 0.33, lmr400: 0.13 };
// ERC/REC 70-03, załącznik 1: [od MHz, do MHz, mW ERP, najwyżej % czasu]
const BANDS = [[433.05, 434.79, 10, 10], [863, 865, 25, 0.1], [865, 868, 25, 1], [868, 868.6, 25, 1], [868.7, 869.2, 25, 0.1], [869.4, 869.65, 500, 10], [869.7, 870, 25, 1]];
const EUROPE = "AT BE BG CH CY CZ DE DK EE ES FI FR GB GR HR HU IE IS IT LI LT LU LV MT NL NO PL PT RO SE SI SK".split(" ");
const DIPOLE = 2.15;

const fromTable = (table, value) => {
  const next = table.findIndex(([x]) => x >= value);
  if (next <= 0) return table.at(next)[1];
  const [[x0, y0], [x1, y1]] = [table[next - 1], table[next]];
  return y0 + ((value - x0) / (x1 - x0)) * (y1 - y0);
};
const toDbm = (mw) => 10 * Math.log10(mw);
export const toMw = (dbm) => 10 ** (dbm / 10);

export const guessDevice = (model = "") => (/heltec v4/i.test(model) ? "heltec4" : /station|ikoka|t096|tracker v2|tower|w12|1w|33s|30s/i.test(model) || !model ? "" : "plain");

// Cały kanał musi zmieścić się w zakresie, a nie tylko jego środek
export const bandFor = ([freq, width] = [], country) => {
  if (!freq || (country && !EUROPE.includes(country))) return null;
  const half = (width || 0) / 2000, found = BANDS.find(([low, high]) => freq - half >= low - 1e-6 && freq + half <= high + 1e-6);
  return found ? { mw: found[2], duty: found[3] } : null;
};

// Zwraca null, dopóki brakuje danych
export const power = (setup, tx) => {
  const number = (value) => (value === "" || value === null || value === undefined || Number.isNaN(Number(value)) ? null : Number(value));
  const gain = number(setup.gain), boost = setup.device === "other" ? number(setup.boost) : 0;
  if (gain === null || boost === null || !setup.device) return null;
  const out = setup.device === "heltec4" ? fromTable(HELTEC, tx) : tx + boost;
  const loss = setup.cable === "own" ? number(setup.loss) || 0 : (CABLES[setup.cable] || 0) * (number(setup.metres) || 0);
  return { out, loss, erp: out - loss + gain - DIPOLE };
};

// Największe ustawienie mocy, które mieści się w limicie
export const highest = (setup, band, max) => {
  for (let tx = max; tx >= 1; tx -= 1) if (power(setup, tx).erp <= toDbm(band.mw) + 0.005) return tx;
  return null;
};

export const powerBox = ({ client, id, model, radio, tx, max = 22 }) => {
  const saved = client.state.settings?.antennas || {};
  const setup = { device: guessDevice(model), boost: "", gain: "", cable: "", metres: "", loss: "", ...saved[id] };
  const band = bandFor(radio, client.hass.config?.country);
  const one = (value) => W.decimal(Math.round(value * 10) / 10);
  const mw = (value) => (value < 10 ? one(value) : String(Math.round(value)));
  const result = el("div", { class: "stack", role: "status" }), error = el("p", { class: "error", role: "alert" });
  const fields = el("div", { class: "stack" });
  let now = tx;

  const show = () => {
    const found = power(setup, now);
    if (!found) { result.replaceChildren(el("span", { class: "muted" }, t(setup.device ? "erpNeed" : "erpDevice"))); return; }
    const over = band && found.erp > toDbm(band.mw) + 0.005;
    const parts = [el("b", { class: over ? "over" : "" }, `${t("erp")}: ${one(found.erp)} dBm ERP (${mw(toMw(found.erp))} mW)`)];
    if (over) {
      const top = highest(setup, band, max);
      parts.push(el("b", { class: "over" }, `${t("erpOver")} ${one(found.erp - toDbm(band.mw))} dB. ${top ? `${t("erpSet")} ${top} dBm.` : t("erpNever")}`));
    } else if (band) parts.push(el("span", {}, `${t("erpOk")} ${one(toDbm(band.mw) - found.erp)} dB.`));
    parts.push(el("span", { class: "muted" }, band ? `${t("erpLimit")}: ${band.mw} mW ERP, ${t("erpDuty")} ${W.decimal(band.duty)} %.` : t("erpNoBand")),
      el("span", { class: "muted" }, `${t("erpOut")}: ${one(found.out)} dBm (${mw(toMw(found.out))} mW), ${t("erpLoss")}: ${one(found.loss)} dB.`));
    result.replaceChildren(...parts);
  };
  const store = async () => {
    error.textContent = "";
    try { await client.call("settings", { settings: { antennas: { ...client.state.settings?.antennas, [id]: setup } } }); } catch (err) { error.textContent = W.problem(err); }
  };
  const number = (key, label, min, top, help) => el("label", { class: "stack" }, label, el("input", { class: "field", type: "number", min, max: top, step: "any", value: setup[key], oninput: (ev) => { setup[key] = ev.target.value; show(); }, onchange: store }), help && el("span", { class: "muted" }, help));
  const pick = (key, label, options) => el("label", { class: "stack" }, label, el("select", { class: "field", onchange: (ev) => { setup[key] = ev.target.value; draw(); show(); store(); } }, options.map(([value, name]) => el("option", { value, selected: value === setup[key] }, name))));
  const draw = () => {
    fields.replaceChildren(...[
      pick("device", t("erpBoard"), [["", t("erpChoose")], ["plain", t("erpPlain")], ["heltec4", "Heltec V4"], ["other", t("erpOther")]]),
      setup.device === "other" && number("boost", t("erpBoost"), 0, 30, t("erpBoostHelp")),
      number("gain", t("erpGain"), -10, 20, t("erpGainHelp")),
      pick("cable", t("erpCable"), [["", t("erpNoCable")], ["rg174", "RG174 / RG316"], ["rg58", "RG58"], ["lmr200", "LMR-200 / H155"], ["lmr400", "LMR-400 / RF-10"], ["own", t("erpOwnLoss")]]),
      setup.cable === "own" ? number("loss", t("erpLossField"), 0, 30) : setup.cable && number("metres", t("erpMetres"), 0, 100),
      el("p", { class: "muted" }, t("erpHelp")), error].filter(Boolean));
  };
  draw();
  show();
  const box = el("div", { class: "stack erp" }, result, el("details", { open: !saved[id] }, el("summary", {}, t("erpData")), fields));
  return { box, update: (value) => { now = value; show(); } };
};
