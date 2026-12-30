// Karta „Zegar” jednego przekaźnika.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

export const span = (sec) => {
  const size = Math.abs(sec), number = (value) => Math.round(value).toLocaleString(W.locale());
  if (size < 90) return `${number(size)} s`;
  if (size < 5400) return `${number(size / 60)} min`;
  return size < 172800 ? `${number(size / 3600)} ${t("hoursShort")}` : `${number(size / 86400)} ${t("u_d")}`;
};

// Kiedy ruszył zegar: dziś i wczoraj z godziną, żeby było widać, co padło razem, wcześniej sama data
export const startText = (ago) => {
  const at = Date.now() / 1000 - ago, now = new Date(), then = new Date(at * 1000), yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);
  const word = then.toDateString() === now.toDateString() ? "today" : then.toDateString() === yesterday.toDateString() ? "yesterday" : "";
  if (word) return `${t(word).toLowerCase()} ${t("zgAbout")} ${W.clock(at)}`;
  return then.toLocaleDateString(W.locale(), { day: "2-digit", month: "2-digit", ...(then.getFullYear() !== now.getFullYear() && { year: "numeric" }) });
};

// Różnica zegara słowami. Widać tylko datę sprzed lat, więc restart jest wnioskiem
export const offText = ({ off, reset }) => (typeof reset === "number" ? `${t("zgReset")} ${startText(reset)}` : `${t(off > 0 ? "tfFast" : "tfSlow")} ${span(off)}`);

// run(polecenie, dane) idzie w radio, ask(napis, działanie, pytanie) pyta przed wykonaniem
export const clockParts = (client, relay, run, ask) => {
  const { clock } = relay, { home } = clock, problem = el("p", { class: "error", role: "alert" });
  const save = async (settings) => { problem.textContent = ""; try { await client.call("settings", { settings }); return true; } catch (err) { problem.textContent = W.problem(err); return false; } };
  const chosen = () => client.state.settings.clock_relays;
  const watch = el("input", { type: "checkbox", class: "sw", checked: clock.on, onchange: async (ev) => {
    const on = ev.target.checked;
    if (await save({ clock_relays: on ? [...new Set([...chosen(), relay.key])] : chosen().filter((key) => key !== relay.key) })) clock.on = on; else watch.checked = !on;
  } });
  const state = clock.off === null ? t("zgUnknown") : `${clock.bad ? offText(clock) : t("zgGood")}, ${t("zgChecked")} ${W.when(clock.at)}.`;
  // Pytanie dopiero wtedy, gdy sprawdzenie już było i się nie udało
  const unsure = home.state === "unsure" && home.tried, force = unsure ? { value: 1 } : {};
  const server = el("input", { class: "field", value: client.state.settings.time_server, placeholder: home.server || "pool.ntp.org", "aria-label": t("zgServer"), maxLength: 100, onchange: () => save({ time_server: server.value.trim() }) });
  return [el("h2", {}, t("zgTitle")),
    el("label", { class: "row" }, el("span", {}, t("zgWatch"), el("span", { class: "muted" }, el("br"), t("zgWatchHelp"))), watch),
    el("p", { class: clock.bad ? "error state" : "state" }, state[0].toUpperCase() + state.slice(1)),
    clock.bad && clock.ahead && el("p", { class: "muted" }, t("zgAhead")),
    clock.spent && el("p", {}, `${t("zgSpent")} (${clock.spent}), ${t("zgSpentHelp")}`),
    clock.why && el("p", { class: "muted" }, `${t("zgFailed")} ${W.problem({ code: clock.why })}`),
    home.state === "wrong" && el("p", { class: "error" }, `${t("e_clock_home")} ${t("zgDiffers")} ${span(home.off)}.`),
    unsure && el("p", { class: "muted" }, t("e_clock_unsure")),
    el("div", { class: "pills" }, el("button", { class: "b", type: "button", onclick: () => run("clock_ask") }, t("zgAsk")),
      clock.bad && clock.ahead ? ask(t("zgRepair"), () => run("clock_repair", force), t("zgRepairSure"))
        : unsure ? ask(t("setClock"), () => run("clock", force), t("zgForce")) : el("button", { class: "b", type: "button", onclick: () => run("clock") }, t("setClock"))),
    el("details", {}, el("summary", {}, t("zgHow")), el("p", { class: "muted" }, t("zgHowHelp")), home.at && el("p", { class: "muted" }, `${t("zgHome")} ${W.decimal(home.off)} s (${home.server}, ${W.when(home.at)}).`), el("label", { class: "stack" }, t("zgServer"), server)),
    problem].filter(Boolean);
};
