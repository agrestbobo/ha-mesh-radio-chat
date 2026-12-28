// Karta z przypomnieniem o kopii: węzła albo klucza prywatnego przekaźnika. Samej kopii ani kluczy czat nie widzi.
const V = new URL(import.meta.url).search;
const W = await import(`./wspolne.js${V}`);
const { t, el } = W;

const day = (sec) => new Date(sec * 1000).toLocaleDateString(W.locale(), { day: "2-digit", month: "2-digit", year: "numeric" });

const nodeText = (copy) => {
  if (!copy.at) return t("kpNone");
  const from = `${t("kpFrom")} ${day(copy.at)}`;
  if (!copy.due) return `${from}, ${t("kpFresh")}.`;
  const { channels, changed } = copy;
  return [channels.length ? `${from} ${t(channels.length > 1 ? "kpNoChannels" : "kpNoChannel")} ${channels.join(", ")}.` : `${from}.`,
    changed.length && `${t("kpChanged")}: ${changed.map((name) => t(`kp_${name}`)).join(", ")}.`, t("kpNew")].filter(Boolean).join(" ");
};
const keyText = (copy) => (copy.at ? `${t("kpKeySaved")} ${day(copy.at)}.` : t("kpKeyNone"));

// Krótko, pod nazwą działu
export const copyBrief = (copy) => (!copy.at ? t("ndNoCopy") : `${t("ndFrom")} ${day(copy.at)}, ${t(copy.due ? "ndOldCopy" : "kpFresh")}`);

// act(action, value) zapisuje i rysuje kartę od nowa
export const copyParts = (copy, act, relay = false) => {
  const problem = el("p", { class: "error", role: "alert" }), run = async (...data) => { problem.textContent = ""; try { await act(...data); } catch (err) { problem.textContent = W.problem(err); } };
  const name = t(relay ? "kpKeyDone" : "kpDone");
  let sure = false;
  const done = el("button", { class: "b", type: "button", onclick: () => {
    if (sure) { run("done"); return; }
    sure = true;
    done.textContent = t(relay ? "kpKeySure" : "kpSure");
  } }, name);
  return [el("h2", {}, t(relay ? "kpKeyTitle" : "kpTitle")),
    el("label", { class: "row" }, el("span", {}, t("kpRemind")), el("input", { type: "checkbox", class: "sw", checked: copy.remind, onchange: (ev) => run("remind", ev.target.checked) })),
    el("p", { class: copy.due ? (copy.remind ? "error state" : "muted state") : "state" }, relay ? keyText(copy) : nodeText(copy)),
    copy.people?.length > 0 && el("p", { class: "muted" }, `${t("kpPeople")}: ${copy.people.join(", ")}`),
    el("div", {}, done),
    el("details", {}, el("summary", {}, t(relay ? "kpKeyHow" : "kpHow")), el("ol", { class: "how" }, (relay ? ["kpKey1", "kpKey2", "kpKey3", "kpKey4"] : ["kp1", "kp2", "kp3", "kp4"]).map((key) => el("li", {}, t(key))))),
    relay && el("p", { class: "muted" }, t("kpKeyRest")), problem].filter(Boolean);
};
