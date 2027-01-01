// Działy przekaźnika „Zasilanie i płytka” oraz „Kto ma dostęp”.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

export const PLYTKA_CSS = `
.pills{align-items:center}.neigh .tag{margin-left:8px;font-size:12px}.neigh td:last-child{width:1%}.save.rg{grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr))}.pick{display:flex;align-items:center;gap:8px;min-height:44px;padding-right:8px;cursor:pointer}.pick input{width:18px;height:18px;margin:0;accent-color:var(--primary-color)}
.volts{display:grid;grid-template-columns:minmax(90px,140px) auto;gap:8px;justify-content:start}`;

// Powody restartu i wyłączenia, tak jak nazywa je firmware
const REASONS = { "Cold Boot": "rsCold", "Soft Reset": "rsSoft", Watchdog: "rsDog", "Reset Pin": "rsPin", "CPU Lockup": "rsLock", "Wake from LPCOMP": "rsVolt", "Wake from VBUS": "rsUsb", "Wake from GPIO": "rsWake", "Debug Interface": "rsDebug" };
const ENDS = { None: "none", "Low Voltage": "rsLow", "User Request": "rsUser", "Boot Protection": "rsGuard" };
// Tak firmware pisze, gdy płytka czegoś nie podaje
const GONE = "Not available";
const KINDS = { voltage: ["snVolt", "V"], temperature: ["ms_temperature", "°C"], humidity: ["ms_humidity", "%"], barometer: ["ms_pressure", "hPa"], current: ["snCurrent", "A"], power: ["snPower", "W"], altitude: ["snAltitude", "m"], illuminance: ["snLight", "lx"], percentage: ["snPercent", "%"], gps: ["dvGps", ""] };
const say = (names, text) => (names[text] ? t(names[text]) : text);

const volts = (relay) => relay.status?.v.bat && Math.round(relay.status.v.bat / 10) / 100;

const sensor = (row) => {
  const [name, unit] = KINDS[row.type] || [null, ""];
  const value = row.value && typeof row.value === "object" ? Object.values(row.value).map((item) => (typeof item === "number" ? W.decimal(item) : item)).join(", ") : typeof row.value === "number" ? W.decimal(Math.round(row.value * 100) / 100) : String(row.value ?? "–");
  // Kanał 1 to sama płytka, czujniki mają następne
  return el("tr", {}, el("td", {}, name ? t(name) : row.type, el("span", { class: "muted" }, ` · ${row.channel === 1 ? t("snBoard") : `${t("snChannel")} ${row.channel}`}`)), el("td", {}, `${value}${unit && ` ${unit}`}`));
};

export const deviceParts = ({ relay, values, run, set, ask, stamp, power, mains }) => {
  const has = (name) => values[name] !== undefined, [, reset, end] = /^Reset: (.+); Shutdown: (.+)$/.exec(values["pwrmgt.bootreason"] || "") || [];
  const facts = [["board", "dvBoard", values.board], ["pwrmgt.source", "dvSource", t(values["pwrmgt.source"] === "external" ? "dvExternal" : "dvBattery")], ["pwrmgt.bootreason", "dvReason", reset !== GONE && reset && say(REASONS, reset)],
    ["pwrmgt.bootreason", "dvEnd", end !== GONE && end && say(ENDS, end)], ["pwrmgt.bootmv", "dvStartV", has("pwrmgt.bootmv") && `${W.decimal(Math.round(parseInt(values["pwrmgt.bootmv"], 10) / 10) / 100)} V`], ["bootloader.ver", "dvBoot", values["bootloader.ver"] === "unknown" ? t("unknown") : values["bootloader.ver"]]].filter(([name, , value]) => has(name) && value);
  const { sensors, ota } = relay, field = el("input", { class: "field", inputMode: "decimal", placeholder: "4,12", "aria-label": t("dvMeter") }), wrong = el("p", { class: "error", role: "alert" });
  const fix = () => {
    const value = Number(field.value.trim().replace(",", "."));
    wrong.textContent = value > 0 ? "" : t("e_bad_value");
    if (value > 0) run("battery", { value });
  };
  return [
    facts.length > 0 && el("div", { class: "facts" }, facts.map(([, name, value]) => el("span", {}, el("span", { class: "muted" }, t(name)), el("b", {}, value)))),
    facts.length > 0 && !has("pwrmgt.source") && el("p", { class: "muted" }, t("dvNoPower")),
    reset === "Cold Boot" && el("p", { class: "muted" }, t("dvColdHelp")),
    power,
    W.part(t("snTitle"), el("p", { class: "muted" }, sensors ? stamp(sensors.t) : t("snHelp")), sensors && (sensors.v.length ? el("table", {}, sensors.v.map(sensor)) : el("p", { class: "muted" }, t("snNone"))), el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => run("sensors") }, t("snRead")))),
    !mains && has("adc.multiplier") && W.part([t("dvAdc"), W.raw("adc.multiplier")], el("p", { class: "muted" }, `${volts(relay) ? `${t("dvShows")} ${W.decimal(volts(relay))} V. ` : ""}${t("dvAdcHelp")}`), el("label", { class: "stack" }, t("dvMeter"), el("div", { class: "volts" }, field, el("button", { class: "b", type: "button", onclick: fix }, t("dvFix")))), wrong,
      el("div", { class: "pills" }, el("span", { class: "muted" }, `${t("dvNow")}: ${W.decimal(Number(values["adc.multiplier"]))}`), ask(t("dvFactory"), () => run("battery", { value: 0 }), t("sureShort"), "link"))),
    has("gps") && W.part([t("dvGps"), W.raw("gps")], el("label", { class: "row" }, el("span", {}, t("dvGpsOn"), el("span", { class: "muted" }, el("br"), t("dvGpsHelp"))), el("input", { type: "checkbox", class: "sw", checked: values.gps === "on", onchange: (ev) => set("gps")(ev.target.checked ? "on" : "off") })),
      values.gps === "on" && el("div", { class: "pills" }, ask(t("dvGpsPlace"), () => run("gps_place"), t("sureShort")))),
    W.part(t("dvCounters"), el("p", { class: "muted" }, t("dvCountersHelp")), el("div", { class: "pills" }, ask(t("dvClear"), () => run("clear_stats"), t("dvClearSure")))),
    W.part([t("dvOta"), W.raw("start ota")], ota ? el("div", { class: "soft" }, el("b", {}, `${t("dvOtaOn")} ${W.clock(ota.t)}.`), ` ${ota.v}`, el("div", {}, t("dvOtaEnd"))) : el("p", { class: "muted" }, t("dvOtaHelp")),
      el("div", { class: "pills" }, ota ? ask(t("rebootRelay"), () => run("reboot"), t("rebootSure")) : ask(t("dvOtaGo"), () => run("ota"), t("dvOtaSure")))),
  ].filter(Boolean);
};

export const accessParts = ({ access, run, ask }) => [
  el("p", { class: "muted" }, t("acHelp")),
  access && (access.v.length ? el("table", {}, access.v.map((row) => el("tr", {}, el("td", {}, row.name || row.key, el("br"), el("span", { class: "muted" }, [row.name && row.key, row.own && t("acOwn")].filter(Boolean).join(" · "))), el("td", {}, t(`ac${row.level}`)), el("td", {}, !row.own && ask(t("acDrop"), () => run("revoke", { name: row.key }), t("sureShort"), "link"))))) : el("p", { class: "muted" }, t("acNone"))),
  access && el("p", { class: "muted" }, t("acPassword")),
].filter(Boolean);
