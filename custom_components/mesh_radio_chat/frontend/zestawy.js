// Dział „Zestawy ustawień”: zapis z nazwą, porównanie i przywracanie. Ten sam dla węzła i przekaźnika.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { radioText } = await import(`./nastawy.js${V}`);
const { t, el } = W;

const LABELS = { radio: ["raTitle", ""], password: ["lgPass", ""], name: ["nodeName", "name"], tx: ["tx", "tx"], lat: ["lat", "lat"], lon: ["lon", "lon"], position: ["sPosition", ""], share: ["share", ""], auto: ["auto", ""], region: ["ndRegion", "default scope"], "advert.loc": ["avLoc", "advert.loc"], "adc.multiplier": ["dvAdc", "adc.multiplier"], gps: ["dvGps", "gps"], board: ["dvBoard", "board"], "bootloader.ver": ["dvBoot", "bootloader.ver"], "pwrmgt.source": ["dvSource", "pwrmgt.source"], "pwrmgt.bootreason": ["dvReason", "pwrmgt.bootreason"], "pwrmgt.bootmv": ["dvStartV", "pwrmgt.bootmv"], repeat: ["repeat", "repeat"], "flood.max": ["floodMax", "flood.max"], "flood.max.unscoped": ["floodUnscoped", "flood.max.unscoped"],
  "path.hash.mode": ["hash", "path.hash.mode"], hash: ["hash", "path.hash.mode"], "loop.detect": ["loop", "loop.detect"], "flood.advert.interval": ["floodAdvert", "flood.advert.interval"], "advert.interval": ["nearAdvert", "advert.interval"], dutycycle: ["avDuty", "dutycycle"], "radio.rxgain": ["avRxgain", "radio.rxgain"],
  "radio.fem.rxgain": ["avFemRx", "radio.fem.rxgain"], "radio.fem.txgain": ["avFemTx", "radio.fem.txgain"], cad: ["avCad", "cad"], "int.thresh": ["avThresh", "int.thresh"], "agc.reset.interval": ["avAgc", "agc.reset.interval"], "flood.max.advert": ["avAdvert", "flood.max.advert"], txdelay: ["avTx", "txdelay"],
  "direct.txdelay": ["avDirect", "direct.txdelay"], rxdelay: ["avRx", "rxdelay"], "multi.acks": ["avAcks", "multi.acks"], acks: ["avAcks", "multi.acks"], "owner.info": ["avOwner", "owner.info"], powersaving: ["avSave", "powersaving"], "region.home": ["avHome", "region home"], "region.default": ["avDefault", "region default"],
  telemetry_base: ["te_base", ""], telemetry_loc: ["te_loc", ""], telemetry_env: ["te_env", ""], antenna: ["stAntenna", ""] };
const TELE = ["teNo", "teChosen", "teAll"], AUTO = { all: "autoAll", people: "autoPeople", none: "autoNone", other: "autoOther" };
const HASHES = ["hash1", "hash2", "hash3"], LOOPS = { off: "off", minimal: "loop1", moderate: "loop2", strict: "loop3" };

export const nameOf = (name) => {
  if (name.startsWith("channel:")) return [`${t("lgChannel")} ${name.slice(8)}`];
  if (name.startsWith("region:")) return [name.slice(7) === "*" ? t("unscoped") : `${t("stArea")} ${name.slice(7)}`];
  const [label, raw] = LABELS[name] || [null, name];
  return [label ? t(label) : name, raw && W.raw(raw)].filter(Boolean).flatMap((part, index) => (index ? [" ", part] : [part]));
};
const valueOf = (name, value) => {
  if (value === null || value === undefined || value === "") return "–";
  if (name === "antenna") return `${value.gain || "–"} ${value.unit === "dbd" ? "dBd" : "dBi"}`;
  if (name === "radio") return radioText(value);
  if (name.startsWith("channel:")) return t(value ? "lgThere" : "lgNot");
  if (name === "position") return value.map((part) => Number(part).toFixed(3)).join(", ");
  if (name === "loop.detect") return t(LOOPS[value] || "unknown");
  if (name === "path.hash.mode" || name === "hash") return t(HASHES[value] || "unknown");
  if (name.startsWith("telemetry_")) return t(TELE[value] || "unknown");
  if (name === "auto") return AUTO[value] ? t(AUTO[value]) : value.split("+").map((kind) => t(`auk_${kind}`)).join(", ");
  if (name === "advert.loc") return t(`loc_${value}`);
  if (name === "multi.acks" || name === "acks") return t(Number(value) ? "on" : "off");
  if (value === true || value === "on") return t("on");
  if (value === false || value === "off") return t("off");
  if (name === "tx") return `${value} dBm`;
  if (name === "dutycycle") return `${value}%`;
  return String(value);
};

const titled = (row) => (row.auto && row.changes.length ? W.before(row.changes.map(({ name }) => nameOf(name)[0])) : row.name);
const moment = (sec) => `${new Date(sec * 1000).toLocaleDateString(W.locale(), { day: "2-digit", month: "2-digit", year: "numeric" })}, ${W.clock(sec)}`;
const count = (number) => `${t("stDiffers")}: ${number}`;

export const ZESTAWY_CSS = `
.log{margin:4px 0;overflow-wrap:anywhere}.sets{display:flex;flex-direction:column}.sets>div{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:10px 0}.sets>div+div{border-top:1px solid var(--divider-color)}.sets .who{flex:1 1 220px;min-width:0;overflow-wrap:anywhere}
.sets .dot{display:inline-block;margin-right:8px}.sets .dot.off{background:#fb8c00}.cmp td:first-child{width:34px}.cmp td{white-space:normal!important;overflow-wrap:anywhere}`;

// call(dane) pyta serwer i zwraca listę. busy(true) blokuje dział na czas wysyłania
export class Zestawy {
  constructor({ call, relay, told, after }) {
    Object.assign(this, { call, relay, told, after });
    this.root = el("section", { class: "card" }, el("p", { class: "muted" }, t("loading")));
    this.open = "";
  }

  async load() {
    try { this.data = await this.call({}); } catch (err) { this.root.replaceChildren(el("h2", {}, t("stTitle")), el("p", { class: "error" }, W.problem(err)), el("button", { class: "b", type: "button", onclick: () => this.load() }, t("retry"))); return; }
    this.draw();
  }

  async run(data, wait = "") {
    if (this.busy) return false;
    this.busy = true;
    this.problem = "";
    this.draw(wait);
    let done = true;
    try { this.data = await this.call(data); } catch (err) {
      done = false;
      this.problem = W.problem(err);
      await this.call({}).then((rows) => { this.data = rows; }, () => {});
    }
    this.busy = false;
    if (done) this.open = "";
    this.draw();
    if (["restore", "finish"].includes(data.action)) this.after?.();
    return done;
  }

  // Co się zmieni. choose = można odznaczyć i wysłać
  compare(row, choose) {
    if (!row.diff.length) return el("p", { class: "muted" }, t("stSame"));
    const marks = new Map();
    const lines = row.diff.map((item) => {
      const mark = choose && el("input", { type: "checkbox", checked: true, "aria-label": nameOf(item.name)[0], onchange: () => update() });
      if (mark) marks.set(item.name, mark);
      return el("tr", {}, choose && el("td", {}, mark), el("td", { style: "text-align:left" }, nameOf(item.name)), el("td", {}, valueOf(item.name, item.now)), el("td", {}, el("b", {}, valueOf(item.name, item.then))));
    });
    const chosen = () => [...marks].filter(([, mark]) => mark.checked).map(([name]) => name);
    const go = choose && el("button", { class: "go", type: "button", onclick: () => this.run({ action: "restore", set_id: row.id, items: chosen() }, t(this.relay ? "waitingRelay" : "loading")) });
    const risky = el("p", { class: "soft" });
    const update = () => {
      const names = chosen();
      go.textContent = `${t("stRestore")} (${names.length})`;
      go.disabled = !names.length;
      const then = Object.fromEntries(row.diff.map((item) => [item.name, item.then]));
      const lower = names.includes("tx") && Number(then.tx) < Number(row.diff.find((item) => item.name === "tx").now);
      risky.textContent = [t("stFirst"), this.relay && names.includes("tx") && t(lower ? "stLower" : "stPower"), names.includes("repeat") && then.repeat === "off" && t("stRepeat")].filter(Boolean).join(" ");
    };
    const table = el("table", { class: choose ? "cmp" : "" }, el("tr", {}, choose && el("td"), el("td", { class: "muted", style: "text-align:left" }, t("stSetting")), el("td", { class: "muted" }, t("raNow")), el("td", { class: "muted" }, t(choose ? "raNext" : "stIn"))), lines);
    if (!choose) return el("div", {}, table);
    update();
    return el("div", { class: "stack", style: "gap:10px" }, table, risky, el("div", { class: "end" }, el("button", { class: "b", type: "button", onclick: () => { this.open = ""; this.draw(); } }, t("cancel")), go));
  }

  draw(wait = "") {
    const { rows, left, stale } = this.data;
    const mine = rows.filter((row) => !row.auto).length, name = el("input", { class: "field", maxLength: 40, placeholder: t("stHint"), "aria-label": t("stName") });
    const add = () => name.value.trim() && this.run({ action: "add", name: name.value.trim() }, t(this.relay && stale.length ? "stReading" : "loading"));
    const line = (row) => {
      const state = row.diff.length ? count(row.diff.length) : t("stNow"), show = (kind) => { const id = `${kind}:${row.id}`; this.open = this.open === id ? "" : id; this.draw(); };
      const [kind, id] = this.open.split(":"), mineOpen = id === row.id, title = el("input", { class: "field", maxLength: 40, value: row.name, "aria-label": t("stName") });
      const sure = el("button", { class: "b", type: "button", onclick: () => { if (sure.dataset.sure) { this.run({ action: "remove", set_id: row.id }); return; } sure.dataset.sure = "1"; sure.textContent = t("sureShort"); sure.classList.add("danger"); } }, t("stRemove"));
      return [el("div", {}, el("div", { class: "who" }, el("b", { class: "nm" }, el("span", { class: `dot ${row.diff.length ? "off" : "on"}` }), titled(row)), el("div", { class: "muted" }, [row.auto && (row.by || t("stAuto")), moment(row.at), state].filter(Boolean).join(", ")), row.auto && row.changes.length > 0 && W.changed(row.changes, (name) => nameOf(name)[0], valueOf), !row.auto && row.radio && el("div", { class: "muted" }, `${t("raTitle")}: ${radioText(row.radio)}`)),
        el("div", { class: "pills" }, el("button", { class: "b", type: "button", "aria-expanded": String(mineOpen && kind === "look"), onclick: () => show("look") }, t("stCompare")), row.diff.length > 0 && el("button", { class: "b", type: "button", "aria-expanded": String(mineOpen && kind === "back"), onclick: () => show("back") }, t("stRestore")), el("button", { class: "b", type: "button", "aria-expanded": String(mineOpen && kind === "more"), onclick: () => show("more") }, t("stMore")))),
        mineOpen && el("div", {}, el("div", { style: "flex:1;min-width:0" }, kind === "more" ? el("div", { class: "pills" }, title, el("button", { class: "b", type: "button", onclick: () => title.value.trim() && this.run({ action: "rename", set_id: row.id, name: title.value.trim() }) }, t("stRename")), sure) : this.compare(row, kind === "back")))];
    };
    const stopped = left && el("div", { class: "soft" }, el("b", {}, `${t("stLeft")} „${left.set}”: ${left.total - left.items.length} ${t("ndOf")} ${left.total}.`),
      left.items.length > 0 && el("div", {}, `${t("rdMissing")}: `, left.items.flatMap(([item], index) => [index ? ", " : "", nameOf(item)[0]]), "."), left.bad.length > 0 && el("div", {}, `${t("stBad")}: `, left.bad.flatMap((item, index) => [index ? ", " : "", nameOf(item)[0]]), "."),
      el("div", { class: "pills" }, left.items.length > 0 && el("button", { class: "go", type: "button", onclick: () => this.run({ action: "finish" }, t("waitingRelay")) }, t("rdFinish")), el("button", { class: "b", type: "button", onclick: () => this.run({ action: "drop" }) }, t("stDrop"))));
    this.root.classList.toggle("busy", !!this.busy);
    this.root.replaceChildren(...[el("h2", {}, t("stTitle")), el("p", { class: "muted" }, t("stHelp")), stopped,
      W.part(t("stSave"), el("div", { class: "save" }, name, el("button", { class: "b", type: "button", disabled: mine >= 10, onclick: add }, t("save"))), this.relay && stale.length > 0 && el("p", { class: "muted" }, t("stStale"))),
      W.part(`${t("stSaved")} (${mine} ${t("ndOf")} 10)`, mine ? el("div", { class: "sets" }, rows.filter((row) => !row.auto).flatMap(line).filter(Boolean)) : el("p", { class: "muted" }, t("stEmpty"))),
      W.part(t("lgTitle"), el("p", { class: "muted" }, t("lgHelp")), rows.length > mine ? el("div", { class: "sets log-list" }, rows.filter((row) => row.auto).reverse().flatMap(line).filter(Boolean)) : el("p", { class: "muted" }, t("lgEmpty"))),
      wait && el("p", { class: "muted", role: "status" }, wait), this.problem && el("p", { class: "error", role: "alert" }, this.problem)].filter(Boolean));
    const now = rows.find((row) => !row.diff.length && !row.auto);
    this.told?.(left ? t("stBroken") : now ? now.name : mine ? `${t("stSaved")}: ${mine}` : t("stNone"), left ? "warn" : "");
  }
}
