"use strict";
// Reads raw `tofu show -json` output (plan or state) and renders it. Mirrors src/infrakit/summary.py.

const ACTIONS = ["create", "update", "delete", "replace", "read", "no-op"];
const data = { plan: null, state: null, source: { plan: "", state: "" } };
let view = "plan";

const $ = (id) => document.getElementById(id);

function classify(actions) {
  const s = new Set(actions || []);
  if (s.has("delete") && s.has("create")) return "replace";
  for (const k of ["create", "delete", "update", "read"]) if (s.has(k)) return k;
  return "no-op";
}

function planItems(plan) {
  return (plan.resource_changes || []).map((rc) => ({
    address: rc.address, type: rc.type, module: rc.module_address || "root",
    action: classify(rc.change && rc.change.actions),
  }));
}

function walk(mod, out) {
  for (const r of mod.resources || []) {
    out.push({ address: r.address, type: r.type, module: r.address.includes(".") && r.address.startsWith("module.")
      ? r.address.split(".").slice(0, 2).join(".") : "root", action: r.mode === "data" ? "read" : "no-op" });
  }
  for (const c of mod.child_modules || []) walk(c, out);
  return out;
}

function stateItems(state) {
  return walk(((state.values || {}).root_module) || {}, []);
}

function detect(json) {
  if (json && Array.isArray(json.resource_changes)) return "plan";
  if (json && json.values) return "state";
  return null;
}

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function render() {
  const json = data[view];
  document.querySelectorAll(".tabs button").forEach((b) =>
    b.setAttribute("aria-selected", String(b.dataset.view === view)));
  $("source").textContent = data.source[view] || "no data";

  const items = json ? (view === "plan" ? planItems(json) : stateItems(json)) : [];
  const counts = {};
  items.forEach((i) => { counts[i.action] = (counts[i.action] || 0) + 1; });

  const summary = $("summary");
  summary.replaceChildren();
  const keys = view === "plan" ? ACTIONS : ["total"];
  for (const k of keys) {
    const card = el("div", "card");
    card.append(el("b", "", String(k === "total" ? items.length : counts[k] || 0)), el("span", "", k));
    summary.append(card);
  }

  const sel = $("filter");
  const current = sel.value || "all";
  sel.replaceChildren(new Option("All actions", "all"));
  [...new Set(items.map((i) => i.action))].forEach((a) => sel.append(new Option(a, a)));
  sel.value = [...sel.options].some((o) => o.value === current) ? current : "all";

  const q = $("search").value.trim().toLowerCase();
  const shown = items.filter((i) => (sel.value === "all" || i.action === sel.value) &&
    (!q || (i.address || "").toLowerCase().includes(q) || (i.type || "").toLowerCase().includes(q)));

  const list = $("list");
  list.replaceChildren();
  for (const i of shown) {
    const li = el("li", "item a-" + i.action.replace("no-op", "noop"));
    li.append(el("div", "addr", i.address || ""));
    const meta = el("div", "meta");
    meta.append(el("span", "tag", i.action), el("span", "", i.type || ""), el("span", "", i.module));
    li.append(meta);
    list.append(li);
  }
  $("empty").hidden = shown.length > 0;
}

async function load(kind, urls) {
  for (const [url, label] of urls) {
    try {
      const res = await fetch(url, { cache: "no-store" });
      if (res.ok) { data[kind] = await res.json(); data.source[kind] = label; return; }
    } catch (_) { /* try next */ }
  }
}

function openFile(file) {
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const json = JSON.parse(reader.result);
      const kind = detect(json);
      if (!kind) { alert("This does not look like tofu/terraform plan or state JSON."); return; }
      data[kind] = json; data.source[kind] = file.name; view = kind; render();
    } catch (_) { alert("Could not read that file as JSON."); }
  };
  reader.readAsText(file);
}

async function init() {
  await Promise.all([
    load("plan", [["data/plan.json", "live plan"], ["sample-plan.json", "sample plan"]]),
    load("state", [["data/state.json", "live state"], ["sample-state.json", "sample state"]]),
  ]);
  document.querySelectorAll(".tabs button").forEach((b) =>
    b.addEventListener("click", () => { view = b.dataset.view; render(); }));
  $("search").addEventListener("input", render);
  $("filter").addEventListener("change", render);
  $("file").addEventListener("change", (e) => e.target.files[0] && openFile(e.target.files[0]));
  render();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
}

init();
