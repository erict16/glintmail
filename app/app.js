// glintmail desktop app. Talks to glintmail_app.py over /api/<name> (JSON, X-Token header).
import {
  account, tabs, controlLabels, timePicker, remindersView, composeView, menuView, mountWelcome, scopeView, searchPanel, selectionView,
  settingsView, setupView, sheetView, shortcuts, threadView, toastView,
} from "./components.js";
import { ICONS } from "./icons.js";
import { REMIX } from "./icons-remix.js";
import { FILE_ICONS, FILE_EXT } from "./fileicons.js";
import { LANGS, LANG_NAMES } from "./i18n.js";
import * as K from "./compose-kit.js";

// ---------------------------------------------------------------- basics

const TOKEN = (() => {
  const t = new URLSearchParams(location.hash.slice(1)).get("t");
  try {
    if (t) sessionStorage.setItem("glintmail-token", t);
    return t || sessionStorage.getItem("glintmail-token") || "";
  } catch { return t || ""; }
})();
if (location.hash) history.replaceState(null, "", location.pathname);

const MAC = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
const WIN = /Win/.test(navigator.platform || navigator.userAgent);
const MOD = MAC ? "⌘" : "Ctrl+";
// the app's own shortcuts: Cmd on a Mac (its Ctrl keys stay the system's text keys), Ctrl elsewhere
const isMod = K.modOf(MAC);

// language: a saved choice, or the system's when it is one of ours
let LANG = "en", LOCALE = undefined, TZ = undefined, STR = LANGS.en;
const SYS_TZ = (() => { try { return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC"; } catch { return "UTC"; } })();
function systemLang() {
  for (const l of navigator.languages?.length ? navigator.languages : [navigator.language || "en"]) {
    const x = l.toLowerCase();
    if (x.startsWith("zh")) return /hant|-tw|-hk|-mo/.test(x) ? "zh-Hant" : "zh-Hans";
    const base = x.split("-")[0];
    if (LANGS[base]) return base;
  }
  return "en";
}
function setLocale(prefs = {}) {
  const pick = prefs.lang && prefs.lang !== "system" && LANGS[prefs.lang] ? prefs.lang : systemLang();
  LANG = pick;
  STR = { ...LANGS.en, ...LANGS[pick] };
  controlLabels.set(STR);
  // the system's own regional format when it speaks this language (en-GB, es-MX); else the language itself
  const sys = navigator.language || "";
  LOCALE = sys.toLowerCase().startsWith(pick.split("-")[0].toLowerCase()) && !pick.startsWith("zh") ? sys : pick;
  TZ = prefs.tz && prefs.tz !== "system" ? prefs.tz : undefined;
  try { new Intl.DateTimeFormat(LOCALE, { timeZone: TZ }); } catch { TZ = undefined; }
  FMT.clear();
  document.documentElement.lang = pick;
}
const t = (k, ...a) => { let s = STR[k] ?? k; for (const x of a) s = s.replace("%s", x); return s; };

// a sentence from the server or the send check, in the chosen language when we know it
const MSGS = [
  [/^The app's background service/, "err_bg"],
  [/^Sign-in failed\./, "err_signin"], [/^No password saved\./, "err_no_pw"], [/^No account yet\./, "err_no_account"],
  [/^Can't find the mail server\./, "err_dns"], [/^The mail server did not answer in time\./, "err_timeout"],
  [/^Secure connection failed \((.*)\)\. Check/, "err_ssl"], [/^The mail server refused the connection\./, "err_refused"],
  [/^Can't reach the mail server \((.*)\)\.$/, "err_reach"], [/^The mail server said: (.*)$/s, "err_server"],
  [/^This mail is older than what is kept/, "err_not_kept"], [/^This mail is no longer here/, "err_gone"], [/^The folder (.*) is no longer on the server\.$/, "err_no_folder"], [/^The draft is gone\./, "err_draft_gone"],
  [/^Give the folder a name\./, "err_folder_name"], [/^That folder name is too long\./, "err_folder_long"],
  [/^A folder name can't have (.*) in it\.$/, "err_folder_char"], [/^There is already a folder called (.*)\.$/, "err_folder_exists"],
  [/^(.*) still has mail in it\./, "err_folder_mail"], [/^(.*) has folders inside it\./, "err_folder_kids"],
  [/^An attachment is missing: (.*)$/, "err_att_missing"], [/^That time has already passed\./, "err_past"],
  [/^To is empty/, "p_to_empty"], [/^the sender is also a recipient/, "p_self"], [/^(.*) is not in To or Cc/, "p_not_cc"],
  [/^the subject is empty/, "p_no_subject"], [/^garbled characters \(.\) in: (.*)$/, "p_garbled"],
  [/^placeholder\(s\) left in the text: ([^;]*)/, "p_holes"], [/^the text mentions an attachment/, "p_att"],
  [/^(\d+) image\(s\) in the mail have no image part/, "p_img"],
  [/^(.*) is a program, so it was not opened\./, "att_program"],
  [/^The connection broke while the mail was going out/, "err_maybe_sent"],
  [/^This mail is going out right now, so the change was not saved\./, "err_going_out_unsaved"],
  [/^This mail is going out right now\./, "err_going_out"],
];
// 0.11 group D_SYNC: sync, connection, sign-in and settings messages
MSGS.push(
  [/^Waiting for another sync to finish\./, "err_busy"], [/^The settings file can't be read\. Sign in/, "err_cfg"],
  [/^The settings file (.*) can't be read, and no copy/s, "err_cfg_nocopy"],
  [/^Secure connection failed\. Check/, "err_ssl2"], [/^Can't reach the mail server\. Check/, "err_reach2"],
  [/^The connection to the mail server dropped\./, "err_dropped"], [/^The mail server refused the request\./, "err_refused_req"],
  [/^Can't open the folder (.*) on the server\.$/s, "err_folder_open"],
  [/^The server refused to move the mail \((\d+) moved/, "err_move_refused"],
  [/^Enter a full email address\./, "err_need_addr"], [/^Enter the password\./, "err_need_pw"],
  [/^Incoming server: sign-in failed\./, "err_in_signin"], [/^Outgoing server: sign-in failed\./, "err_out_signin"],
  [/^Incoming server: (.*)$/s, "err_in"], [/^Outgoing server: (.*)$/s, "err_out"],
);
function tr(msg) {
  msg = String(msg ?? "");
  // a part it holds ("Incoming server: <a known sentence>") is put in the chosen language too
  for (const [re, k] of MSGS) { const m = msg.match(re); if (m) return t(k, ...m.slice(1).map((x) => (x && x.length < msg.length ? tr(x) : x ?? ""))); }
  return msg;
}

const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// Reply, reply all and forward: Remix arrow shapes drawn as a hollow, rounded outline (Apple Mail style); every other icon is Lucide.
// Each arrow's frame holds the whole shape, its sharp tip and the outline's half width included, so nothing
// is drawn outside the frame (WebKit cuts off what is); reply and forward share one size.
// reply all is wider than tall: its frame keeps reply's height, and its box is wider (style.css .i-wide), so its
// arrows are drawn at the very size of reply's
const ARROW_BOX = { "reply": "0.1 1.1 21.8 21.8", "forward": "2.1 1.1 21.8 21.8", "reply-all": "-1.9 1.1 25.3 21.8" };
const svg = (n) => REMIX[n] ? `<svg xmlns="http://www.w3.org/2000/svg" class="arrowshape" viewBox="${ARROW_BOX[n]}" fill="none" stroke="currentColor" stroke-linejoin="round" aria-hidden="true">${REMIX[n]}</svg>`
  : `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[n] || ""}</svg>`;
const icon = (n, cls = "") => `<span class="i ${cls}${n === "reply-all" ? " i-wide" : ""}">${svg(n)}</span>`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "html") e.innerHTML = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(k));
  return e;
}
// a box's scrollbar shows while it scrolls and goes 0.8s after it stops (style.css: .scrolling)
const scrollQuiet = new WeakMap();
addEventListener("scroll", (e) => {
  const n = e.target === document ? document.scrollingElement : e.target;
  if (!n?.classList) return;
  n.classList.add("scrolling");
  clearTimeout(scrollQuiet.get(n));
  scrollQuiet.set(n, setTimeout(() => n.classList.toggle("scrolling", false), 800));
}, { capture: true, passive: true });

function iconBtn(name, tip, onclick, extra = {}) {
  return el("button", { class: "icon-btn" + (extra.cls ? " " + extra.cls : ""), "data-tip": tip, "data-key": extra.key, html: icon(name), onclick, disabled: extra.disabled, "aria-label": tip });
}

async function api(name, args = {}) {
  let r;
  try {
    r = await fetch("/api/" + name, { method: "POST", headers: { "X-Token": TOKEN, "Content-Type": "application/json" }, body: JSON.stringify(args) });
  } catch {
    throw new Error(t("err_bg"));
  }
  let j;
  try { j = await r.json(); } catch { throw new Error(t("error")); }
  if (!j.ok) throw new Error(tr(j.error) || t("error"));
  return j.data;
}

// ---------------------------------------------------------------- state

const S = {
  boot: null, folder: "inbox", rows: [], more: false, query: "", loadingMore: false,
  sel: null, thread: null, focus: null, compose: null, rev: 0, update: null, error: null,
  theme: "system", showImages: new Set(), attsOpen: new Set(), syncing: false, unfetched: false, sched: null, multi: new Set(), anchor: null,
  filter: {}, newsN: 0,
  scope: "all", person: null, personFiles: false, finds: null,     // search: which kind, a person's view (#139)
};
let PREFS = {};
const undoSeconds = () => (Number.isInteger(PREFS.undo) ? PREFS.undo : 5);
// reading text size and the default font for new mail
const TEXT_SIZES = [12, 13, 14, 15, 16, 18, 20];
const textSize = () => (TEXT_SIZES.includes(PREFS.text_size) ? PREFS.text_size : 14);
const FONT_SIZES = [12, 13, 14, 16, 18];
const FONTS = [
  ["system", ""], ["arial", "Arial, Helvetica, sans-serif"], ["helvetica", "Helvetica, Arial, sans-serif"],
  ["georgia", "Georgia, serif"], ["times", "'Times New Roman', Times, serif"], ["verdana", "Verdana, Geneva, sans-serif"],
  ["courier", "'Courier New', Courier, monospace"], ["yahei", "'Microsoft YaHei', 微软雅黑, sans-serif"],
  ["pingfang", "'PingFang SC', 苹方, sans-serif"], ["simsun", "SimSun, 宋体, serif"],
];
const FONT_NAMES = { arial: "Arial", helvetica: "Helvetica", georgia: "Georgia", times: "Times New Roman", verdana: "Verdana",
  courier: "Courier New", yahei: "Microsoft YaHei", pingfang: "PingFang SC", simsun: "SimSun" };
const SAFE_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', Helvetica, Arial, sans-serif";
const fontStack = (k) => FONTS.find(([x]) => x === k)?.[1] || SAFE_FONT;
const fontLabel = (k) => FONT_NAMES[k] || t("system");
const mailFont = () => fontStack(PREFS.font || "system");
const mailSize = () => (FONT_SIZES.includes(PREFS.font_size) ? PREFS.font_size : 14);
const savePref = (patch) => { Object.assign(PREFS, patch); api("prefs", patch).catch(() => {}); };
const FOLDER_ICON = { inbox: "inbox", flagged: "star", drafts: "file", scheduled: "clock", sent: "send", archive: "archive", junk: "archive-x", trash: "trash-2" };
// the server's other folders keep their own names; only the built-in ones are translated
const otherFolder = (key) => S.boot?.folders.find((f) => f.key === key && f.other);
const folderName = (key) => otherFolder(key)?.label || (FOLDER_ICON[key] ? t(key) : key);
const backLabel = (folder) => t(folder === "junk" ? "not_junk" : "restore");

// ---------------------------------------------------------------- theme

const darkMQ = matchMedia("(prefers-color-scheme: dark)");
const isDark = () => document.documentElement.dataset.theme === "dark";
function applyTheme(theme) {
  S.theme = theme || "system";
  const dark = S.theme === "dark" || (S.theme === "system" && darkMQ.matches);
  const root = document.documentElement, was = root.dataset.theme, now = dark ? "dark" : "light";
  const swap = () => {
    root.dataset.theme = now;
    if (was && was !== now) restyleFrames();
    syncWindowTheme();
  };
  if (!was || was === now || REDUCED.matches || document.hidden) return swap();
  // the whole window, open mails included, cross-fades from one picture to the other (WebKit on macOS 15+,
  // WebView2); elsewhere the colours ease over (.theming)
  if (document.startViewTransition) {
    try { document.startViewTransition(swap); return; } catch { /* the fade below */ }
  }
  root.classList.add("theming");
  clearTimeout(applyTheme.timer);
  applyTheme.timer = setTimeout(() => root.classList.remove("theming"), 320);
  swap();
}
// the accent colour (Settings, Appearance): blue is the stylesheet's own, the others a data-accent on the root
const ACCENTS = ["blue", "teal", "green", "olive", "orange", "pink", "purple", "graphite"];
function applyAccent(k) {
  const root = document.documentElement;
  if (ACCENTS.includes(k) && k !== "blue") root.dataset.accent = k; else delete root.dataset.accent;
}
// the native title bar (Windows caption, macOS traffic lights) follows the app theme, not only the system's
function syncWindowTheme() {
  if (!window.pywebview) return;
  const css = getComputedStyle(document.documentElement);
  api("window_theme", {
    dark: document.documentElement.dataset.theme === "dark",
    // System: the window follows macOS again, so the page hears it switch (darkMQ below)
    system: S.theme === "system",
    bg: css.getPropertyValue("--bg").trim(),
    text: css.getPropertyValue("--text").trim(),
  }).catch(() => {});
}
darkMQ.addEventListener("change", () => applyTheme(S.theme));

// ---------------------------------------------------------------- time and size

const FMT = new Map();
function fmt(ts, opts) {
  const key = JSON.stringify(opts);
  let f = FMT.get(key);
  if (!f) {
    try { f = new Intl.DateTimeFormat(LOCALE, { ...opts, timeZone: TZ }); } catch { f = new Intl.DateTimeFormat(undefined, opts); }
    FMT.set(key, f);
  }
  return f.format(new Date(ts * 1000));
}
// the wall clock in the chosen time zone: {y, m, d, h, mi, wd (0 = Sunday)}
function zparts(ms) {
  const key = "parts";
  let f = FMT.get(key);
  if (!f) { f = new Intl.DateTimeFormat("en-US", { timeZone: TZ || SYS_TZ, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric", weekday: "short" }); FMT.set(key, f); }
  const p = Object.fromEntries(f.formatToParts(new Date(ms)).map((x) => [x.type, x.value]));
  return { y: +p.year, m: +p.month, d: +p.day, h: +p.hour % 24, mi: +p.minute, wd: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(p.weekday) };
}
// Unix seconds for a wall-clock time in the chosen time zone
function zepoch(y, m, d, h, mi) {
  const want = Date.UTC(y, m - 1, d, h, mi);
  let guess = want;
  for (let k = 0; k < 3; k++) {
    const p = zparts(guess);
    guess = want - (Date.UTC(p.y, p.m - 1, p.d, p.h, p.mi) - guess);
  }
  return Math.round(guess / 1000);
}
const dayKey = (ms) => { const p = zparts(ms); return p.y * 10000 + p.m * 100 + p.d; };
const HM = { hour: "2-digit", minute: "2-digit" };
function shortTime(ts) {
  if (!ts) return "";
  const ms = ts * 1000, now = Date.now(), k = dayKey(ms);
  if (k === dayKey(now)) return fmt(ts, HM);
  if (k === dayKey(now - 86400e3)) return t("yesterday");
  if (now - ms < 6 * 86400e3 && ms < now) return fmt(ts, { weekday: "short" });
  if (zparts(ms).y === zparts(now).y) return fmt(ts, { month: "short", day: "numeric" });
  return fmt(ts, { year: "numeric", month: "numeric", day: "numeric" });
}
// a time to come (a scheduled send): "18:00", "Tomorrow 08:00", "Mon 08:00", "12 Dec 08:00"
function laterTime(ts) {
  const ms = ts * 1000, now = Date.now(), k = dayKey(ms);
  if (k === dayKey(now)) return fmt(ts, HM);
  if (k === dayKey(now + 86400e3)) return t("tomorrow") + " " + fmt(ts, HM);
  if (ms - now < 6 * 86400e3) return fmt(ts, { weekday: "short", ...HM });
  return fmt(ts, { month: "short", day: "numeric", ...HM });
}
// an open message shows the full date, or the short one when its header is narrow (see .d-short in style.css)
const openDate = (ts) => `<span class="d-long">${esc(openTime(ts))}</span><span class="d-short">${esc(shortTime(ts))}</span>`;
// an open message's date, as short as it can be and still say the time: "15:18", "Yesterday 15:18", "Thu 15:18",
// "19 Nov, 15:18", "19 Nov 2025, 15:18"; the whole date shows when the mouse rests on it
function openTime(ts) {
  if (!ts) return "";
  const ms = ts * 1000, now = Date.now(), k = dayKey(ms), hm = fmt(ts, HM);
  if (k === dayKey(now)) return hm;
  if (k === dayKey(now - 86400e3)) return t("yesterday") + " " + hm;
  if (now - ms < 6 * 86400e3 && ms < now) return fmt(ts, { weekday: "short" }) + " " + hm;
  const day = zparts(ms).y === zparts(now).y ? { month: "short", day: "numeric" } : { year: "numeric", month: "short", day: "numeric" };
  return fmt(ts, day) + ", " + hm;
}
function longTime(ts) {
  if (!ts) return "";
  return fmt(ts, { weekday: "short", year: "numeric", month: "short", day: "numeric", ...HM });
}
function size(n) {
  if (n < 1024) return n + " B";
  if (n < 1024 * 1024) return Math.round(n / 1024) + " KB";
  return (n / 1024 / 1024).toFixed(n < 10 * 1024 * 1024 ? 1 : 0) + " MB";
}
// an attachment's icon: Word, Excel, PowerPoint, PDF, drawings, pictures, archives and more each have
// their own coloured file icon (Material Design Icons, in fileicons.js)
function fileTile(name) {
  const x = (name.includes(".") ? name.split(".").pop() : "").toLowerCase();
  return { class: "att-icon file", html: FILE_ICONS[Object.hasOwn(FILE_EXT, x) ? FILE_EXT[x] : "file"] };
}
const nameOf = (p) => (p && (p.name || p.addr)) || "";
function who(p) { return p && p.addr === S.boot?.user ? t("me") : nameOf(p); }
function initials(p) {
  const s = (p?.name || p?.addr || "?").trim();
  if (/^[㐀-鿿]/.test(s)) return s[0];
  const parts = s.replace(/[^\p{L}\p{N} ]/gu, " ").split(/\s+/).filter(Boolean);
  return ((parts[0]?.[0] || "?") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

// ---------------------------------------------------------------- toasts, tips, menus, sheets

// motion: everything leaves with a short fade; nothing waits when the system asks for less motion
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)");
const EASE = "cubic-bezier(.2, .8, .2, 1)";
function leave(node, ms = 150) {
  if (!node || !node.isConnected || node.classList.contains("out")) return;
  if (REDUCED.matches) return node.remove();
  node.classList.add("out");
  setTimeout(() => node.remove(), ms);
}

// A pill that closes by itself: its time runs only while somebody can read it. It stops while the pointer is on
// it, while focus is in it, and while the window is hidden or behind another one; after a stop it keeps at least
// a second and a half, so it never vanishes the moment the pointer leaves. A ring on the pill (follow: its
// animation) shows that same time: it stops when the clock stops and shows what is left when it runs again.
const CLOCKS = new Set();
const looking = () => document.hasFocus() && !document.hidden;
function clock(node, ms, done, follow = null, seen = looking) {
  let left = ms, at = 0, id = 0;
  const holds = new Set();
  const span = follow ? follow.effect.getTiming().duration : 0;
  const show = () => { if (follow) follow.currentTime = Math.min(span, Math.max(0, span - left)); };
  const run = () => {
    at = performance.now(); clearTimeout(id); id = setTimeout(() => { CLOCKS.delete(c); done(); }, left);
    if (follow) { show(); follow.play(); }
  };
  const c = {
    hold(why) {
      if (holds.has(why)) return;
      if (!holds.size) { clearTimeout(id); left -= performance.now() - at; follow?.pause(); show(); }
      holds.add(why);
    },
    free(why) {
      if (!holds.delete(why) || holds.size) return;
      left = Math.max(left, 1500);
      run();
    },
    again(n = ms) { left = n; CLOCKS.add(c); if (!holds.size) run(); else show(); },
    stop() { clearTimeout(id); CLOCKS.delete(c); },
    seen,
  };
  node.addEventListener("pointerenter", () => c.hold("hover"));
  node.addEventListener("pointerleave", () => c.free("hover"));
  node.addEventListener("focusin", () => c.hold("focus"));
  node.addEventListener("focusout", (e) => { if (!node.contains(e.relatedTarget)) c.free("focus"); });
  CLOCKS.add(c);
  if (seen()) run(); else { holds.add("away"); follow?.pause(); show(); }
  return c;
}
// a pill that only says something (a draft is ready) counts down while the window is on screen, even when another
// app has the focus: a draft made in a terminal beside the app would otherwise wait there, its ring stopped (#216)
const onScreen = () => !document.hidden;
const awayAll = () => { for (const c of CLOCKS) if (c.seen()) c.free("away"); else c.hold("away"); };
addEventListener("blur", awayAll);
addEventListener("focus", awayAll);
document.addEventListener("visibilitychange", awayAll);

// When a pill comes or goes the others glide to their new places (FLIP), so nothing jumps.
function glide(box, change) {
  const kids = [...box.children].filter((n) => !n.classList.contains("out"));
  const was = new Map(kids.map((n) => [n, n.getBoundingClientRect().top]));
  change();
  if (REDUCED.matches) return;
  for (const [n, top] of was) {
    if (!n.isConnected) continue;
    const dy = top - n.getBoundingClientRect().top;
    if (Math.abs(dy) > 0.5) n.animate([{ transform: `translateY(${dy}px)` }, { transform: "none" }], { duration: 280, easing: EASE, composite: "add" });
  }
}
// a pill whose words change eases to its new width instead of jumping
function morph(node, change) {
  const w = node.offsetWidth;
  change();
  if (REDUCED.matches || !node.isConnected) return;
  const to = node.offsetWidth;
  if (Math.abs(to - w) > 1) node.animate([{ width: w + "px" }, { width: to + "px" }], { duration: 260, easing: EASE });
}
// Esc closes the pill that has focus; the mailbox's own single keys do not act while focus is in one
function pillKeys(node, close) {
  node.addEventListener("keydown", (e) => {
    if (K.isIME(e) || isMod(e)) return;
    if (e.key === "Escape") { e.preventDefault(); close(); $("#rows")?.focus(); }
    if (e.key !== "Tab") e.stopPropagation();
  });
}
// the pause before a send, counted down by a ring where the pill's icon goes: Undo works until it is empty
function ring(ms) {
  const n = el("span", { class: "toast-lead toast-ring", html: '<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7" class="track"/><circle cx="10" cy="10" r="7" class="left" pathLength="100"/></svg>' });
  if (!REDUCED.matches) n.ring = n.querySelector(".left").animate([{ strokeDashoffset: 0 }, { strokeDashoffset: 100 }], { duration: ms, easing: "linear", fill: "forwards" });
  return n;
}
const lead = (name) => el("span", { class: "toast-lead", html: icon(name, name === "loader-circle" ? "spin" : "") });

// Short messages: a dark pill at the foot of the window, centred in it; a sync problem waits in the sidebar
// (drawProblem). opts: icon (one of the app's icons, for what happened), sub (what it happened to, a subject),
// action { label, run }, ms (how long it stays; 0: until closed), bar (the pause before a send, in ms: a ring counts
// it down), error, id (a pill with the same id takes the place of the one before it, in the same spot)
const PILLS = new WeakMap();    // a pill on screen -> what toast() gave back for it
function toast(text, opts = {}) {
  const box = $("#toasts");
  // the same words again (an error that repeats, a second click) do not stack a twin: the pill there stays
  const say = text + "\u0001" + (opts.sub || "");
  const twin = !opts.id && $$(".toast", box).find((n) => !n.classList.contains("out") && n.dataset.say === say && PILLS.has(n));
  if (twin) { PILLS.get(twin).again(); return PILLS.get(twin); }
  const old =opts.id ? $$(`.toast[data-id="${opts.id}"]`, box).filter((n) => !n.classList.contains("out")) : [];
  const first = opts.error ? lead("triangle-alert") : opts.bar ? ring(opts.bar) : opts.icon ? lead(opts.icon) : null;
  const node = toastView({ id: opts.id, say, text, sub: opts.sub, error: !!opts.error, hasLead: !!first });
  if (first) node.prepend(first);
  let shut = false, c = null;
  const close = () => {
    if (shut) return;
    shut = true; c?.stop();
    if (!node.isConnected || node.classList.contains("out")) return;
    if (REDUCED.matches) { node.remove(); return; }
    node.classList.add("out");
    setTimeout(() => { if (node.parentNode) glide(node.parentNode, () => node.remove()); }, 220);
  };
  let act = opts.action ? el("button", { class: "toast-act", onclick: () => { close(); opts.action.run(); } }, opts.action.label) : null;
  if (act) { node.append(act); node.classList.add("has-act"); }
  pillKeys(node, close);
  if (old.length) {
    const w = old[0].offsetWidth;
    node.classList.add("swap");
    old.forEach((n) => PILLS.get(n)?.stop());
    old[0].replaceWith(node);
    old.slice(1).forEach((n) => n.remove());
    if (!REDUCED.matches) node.animate([{ width: w + "px" }, { width: node.offsetWidth + "px" }], { duration: 260, easing: EASE });
  } else glide(box, () => box.append(node));
  const ms = opts.ms ?? (opts.error ? 7000 : 3200);
  if (ms) c = clock(node, ms, close, first?.ring, opts.seen === "screen" ? onScreen : looking);
  const swapLead = (n) => { const was = node.querySelector(".toast-lead"); if (was) was.replaceWith(n); else node.prepend(n); node.classList.add("has-lead"); };
  const dropAct = () => { act?.remove(); act = null; node.classList.remove("has-act"); };
  const h = {
    close, node,
    stop: () => c?.stop(),
    // shown again: its time starts over; the pill stays still
    again: () => { if (ms) c?.again(ms); },
    set: (s) => morph(node, () => { node.querySelector(".toast-main").textContent = s; }),
    // the send has started: Undo goes, the ring turns into a spinner
    settle: () => morph(node, () => { dropAct(); swapLead(lead("loader-circle")); }),
    // it went: the same pill says so with a tick, then goes by itself
    done: (s) => {
      if (shut) return toast(s, { icon: "check" });
      morph(node, () => { dropAct(); swapLead(lead("check")); node.querySelector(".toast-main").textContent = s; });
      node.querySelector(".toast-lead").classList.add("pop");
      c?.stop(); c = clock(node, 2600, close);
    },
  };
  PILLS.set(node, h);
  return h;
}
const fail = (e) => toast(e?.message || String(e), { error: true });

let tipEl = null, tipTimer = null;
// narrow windows: the sidebar is a drawer, opened from the folder button in the list header (see style.css)
const RAIL = matchMedia("(max-width: 860px)");
const sideOpen = (on) => { $("#app").classList.add("side-moves"); $("#app").classList.toggle("side-open", on); };
function placeCompose() {
  const app = $("#app"), drawer = RAIL.matches;
  app.classList.remove("side-open", "side-moves");     // no slide when the window only changes width
  app.classList.toggle("drawer", drawer);
}
RAIL.addEventListener("change", placeCompose);
document.addEventListener("mouseover", (e) => {
  const b = e.target.closest?.("[data-tip]");
  clearTimeout(tipTimer);
  if (tipEl) { tipEl.remove(); tipEl = null; }
  if (!b || b.disabled) return;
  const side = b.dataset.rail != null;
  if (side) return;
  tipTimer = setTimeout(() => {
    const r = b.getBoundingClientRect();
    tipEl = el("div", { class: "tip" + (b.dataset.tip ? "" : " key-only"), html: esc(b.dataset.tip) + (b.dataset.key ? `<kbd>${esc(b.dataset.key)}</kbd>` : "") });
    document.body.append(tipEl);
    const w = tipEl.offsetWidth;
    tipEl.style.left = Math.max(6, Math.min(innerWidth - w - 6, r.left + r.width / 2 - w / 2)) + "px";
    tipEl.style.top = (r.bottom + 6 + 24 > innerHeight ? r.top - 30 : r.bottom + 6) + "px";
    if (side) { tipEl.style.left = r.right + 8 + "px"; tipEl.style.top = r.top + r.height / 2 - tipEl.offsetHeight / 2 + "px"; }
  }, side ? 250 : 550);
});
document.addEventListener("mousedown", () => { clearTimeout(tipTimer); if (tipEl) { tipEl.remove(); tipEl = null; } }, true);

function closeLayer() {
  if (SP) { clearTimeout(SP.timer); SP = null; }       // the search panel goes with the rest, and can be opened again
  for (const n of [...$("#layer").children]) leave(n, 160);
  for (const n of $$(".row.ctx")) n.classList.remove("ctx");
}
// keys while a menu is open: arrows walk it, Enter runs the item, and the letter shown beside an item runs that item
function menuKey(e) {
  const m = $("#layer .menu:not(.out)");
  if (!m) return false;
  const items = $$("button", m), k = items.indexOf(document.activeElement);
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    const d = e.key === "ArrowDown" ? 1 : -1;
    items[k < 0 ? (d > 0 ? 0 : items.length - 1) : (k + d + items.length) % items.length]?.focus();
    return true;
  }
  if (e.key === "Home" || e.key === "End") { e.preventDefault(); items[e.key === "Home" ? 0 : items.length - 1]?.focus(); return true; }
  if (e.metaKey || e.ctrlKey || e.altKey || e.key.length !== 1) return false;
  const hit = items.find((b) => b.dataset.k === e.key.toUpperCase());
  if (hit) { e.preventDefault(); hit.click(); return true; }
  return false;
}
function menu(anchor, items, { above = false } = {}) {
  closeLayer();
  const m = menuView({ items, above, close: closeLayer, icon });
  const catcher = el("div", { style: "position:fixed;inset:0", onmousedown: closeLayer });
  $("#layer").append(catcher, m);
  const r = anchor.getBoundingClientRect();
  m.style.left = Math.max(8, Math.min(r.left, innerWidth - m.offsetWidth - 8)) + "px";
  const top = above ? r.top - m.offsetHeight - 6 : r.bottom + 6;
  m.style.top = Math.max(8, Math.min(top, innerHeight - m.offsetHeight - 8)) + "px";
}
// a menu that opens where the mouse is (right-click)
const atPoint = (e) => ({ getBoundingClientRect: () => ({ left: e.clientX, right: e.clientX, top: e.clientY, bottom: e.clientY - 6 }) });
function sheet(node, { wide = false, onclose } = {}) {
  closeLayer();
  const scrim = sheetView({ wide });
  const box = $(".sheet", scrim);
  box.append(node);
  scrim.addEventListener("mousedown", (e) => { if (e.target === scrim) { closeLayer(); onclose?.(); } });
  $("#layer").append(scrim);
  return box;
}
const layerOpen = () => !!$("#layer > :not(.out)");

// ---------------------------------------------------------------- sidebar

let navSig = "", navKeys = null;
function renderNav() {
  drawUpdate();
  const nav = $("#nav");
  const own = ownFolders();
  const folders = [...S.boot.folders.filter((f) => !f.other), ...own];
  for (const [key, at] of [["flagged", 1], ["scheduled", 3]]) {
    if (S.folder === key && !folders.some((f) => f.key === key)) folders.splice(Math.min(at, folders.length), 0, { key, total: 0, unread: 0 });
  }
  // most calls come from the 5 second check and change nothing: leave the page alone then
  const sig = JSON.stringify([folders, S.folder, S.query.startsWith("label:") ? S.query : !!S.query, t("inbox"), S.boot.user, S.boot.name, S.update?.version, labelList()]);
  if (sig === navSig) return;
  navSig = sig;
  const was = navKeys;
  navKeys = new Set(folders.map((f) => f.key));
  nav.replaceChildren();
  const here = folders.find((f) => f.key === S.folder);
  const unread = folders.find((f) => f.key === "inbox")?.unread;
  $("#here-btn").className = "here-btn" + (unread && S.folder !== "inbox" ? " dot" : "");
  $("#here-btn").innerHTML = icon(here?.other ? "folder-open" : FOLDER_ICON[S.folder] || "folder-open") + `<span class="label" dir="auto">${esc(folderName(S.folder))}</span>`;
  syncFilterUI();
  emptyBtn(here);
  let seenOther = false;
  for (const [i, f] of folders.entries()) {
    if (f.other && !seenOther) nav.append(navSection());
    const kids = f.other && folders[i + 1]?.other && folders[i + 1].depth > (f.depth || 0);
    // Starred keeps no count: it is mail kept, not mail to deal with (as in Gmail and Outlook)
    const n = f.key === "inbox" || f.other ? f.unread : ["drafts", "scheduled"].includes(f.key) ? f.total : 0;
    const name = f.other ? f.label : t(f.key);
    const b = el("button", { class: "nav-item" + (f.other ? " other" : "") + (f.key === S.folder && !S.query ? " on" : "") + (was && !was.has(f.key) && f.other ? " new" : ""),
      style: f.other && f.depth ? `--depth:${f.depth}` : null, "data-folder": f.key, "data-tip": f.other ? f.key : name, "data-rail": "", onclick: () => { sideOpen(false); openFolder(f.key); },
      "data-depth": f.other ? f.depth || 0 : null, "data-n": f.other ? n || 0 : null,
      html: icon(f.other ? "folder-open" : FOLDER_ICON[f.key] || "folder-open") + `<span class="label" dir="auto">${esc(name)}</span>` + (n || f.other ? `<span class="count">${n || ""}</span>` : "") +
        (f.other ? `<span class="nav-more" role="button" aria-label="${esc(t("folder_menu"))}">${icon("ellipsis", "small")}</span>` : "") +
        (kids ? `<span class="nav-fold" role="button" aria-label="${esc(t("fold"))}">${icon("chevron-right", "small")}</span>` : "") });
    if (kids) $(".nav-fold", b).addEventListener("click", (e) => { e.stopPropagation(); toggleFold(f.key); });
    if (f.other) {
      seenOther = true;
      b.addEventListener("contextmenu", (e) => { e.preventDefault(); folderMenu(b, f); });
      $(".nav-more", b).addEventListener("click", (e) => { e.stopPropagation(); folderMenu(b, f); });
      folderDrag(b, f, own);
    } else if (READ_ALL_IN.includes(f.key)) {
      b.addEventListener("contextmenu", (e) => { e.preventDefault(); folderMenu(b, f); });
    }
    if (["archive", "trash", "inbox", "junk"].includes(f.key) || f.other) {
      b.addEventListener("dragover", (e) => { if (e.dataTransfer.types.includes("x-glintmail/ids")) { e.preventDefault(); b.classList.add("drop"); } });
      b.addEventListener("dragleave", () => b.classList.remove("drop"));
      b.addEventListener("drop", (e) => { b.classList.remove("drop"); const ids = JSON.parse(e.dataTransfer.getData("x-glintmail/ids") || "[]").filter((i) => rowOf(i)?.folder !== f.key); if (ids.length) moveMail(ids, f.key); });
    }
    nav.append(b);
  }
  navLabels(nav);
  applyFold();
  const who_ = S.boot.demo ? t("demo") : S.boot.user;
  const label = S.boot.demo ? t("demo") : (S.boot.name || (S.boot.user || "").split("@")[0]);
  account.update((old) => ({ ...old,
    address: who_, label, glyph: icon("chevron-down"),
  }));
  const footSet = $("#foot-settings"), footKey = $("#foot-shortcuts");
  if (footSet) footSet.innerHTML = icon("settings") + `<span class="label">${esc(t("settings"))}</span>`;
  if (footKey) footKey.innerHTML = icon("keyboard") + `<span class="label">${esc(t("shortcuts"))}</span>`;
}
// the sidebar's update button: Update to v…, then the download's progress, then Restart (#76)
function drawUpdate() {
  const up = $("#update"), u = S.update;
  up.hidden = !u;
  if (!u) return;
  const pct = u.total ? Math.min(99, Math.floor((100 * (u.done || 0)) / u.total)) + "%" : "";
  const [ic, text] = u.step === "downloading" ? ["loader-circle", t("upd_downloading", pct)]
    : u.step === "ready" ? ["refresh-cw", t("upd_restart")]
    : u.step === "restarting" ? ["loader-circle", t("upd_restarting")]
    : ["download", t("update_to", "v" + u.version)];
  const html = icon(ic, ic === "loader-circle" ? "spin" : "") + `<span id="update-label">${esc(text)}</span>`;
  if (up.innerHTML !== html) up.innerHTML = html;
  drawUpdSheet();
}

// the owner's own folders sit under a heading that folds them away; a folder with folders inside has
// its own arrow. A folded folder adds the unread mail inside it to its own count. The open folder stays.
// A folder dropped on the heading goes to the top level, first in it.
function navSection() {
  const sec = el("div", { class: "nav-sec" },
    el("button", { class: "nav-sec-btn", "aria-label": t("fold"), onclick: () => toggleFold("@mine"),
      html: `<span class="label">${esc(t("my_folders"))}</span>` + icon("chevron-right", "small") + `<span class="count"></span>` }),
    el("button", { class: "icon-btn tiny nav-sec-add", "data-tip": t("new_folder"), "aria-label": t("new_folder"), onclick: () => newFolder(), html: icon("plus", "small") }));
  sec.addEventListener("dragover", (e) => { if (!dragF) return; e.preventDefault(); e.dataTransfer.dropEffect = "move"; clearDrop(); sec.classList.add("drop"); });
  sec.addEventListener("dragleave", (e) => { if (!sec.contains(e.relatedTarget)) sec.classList.remove("drop"); });
  sec.addEventListener("drop", (e) => {
    if (!dragF) return;
    e.preventDefault();
    const g = dragF.f;
    dragF = null; clearDrop();
    const first = ownFolders().find((x) => !x.up && x.key !== g.key);
    if (g.up) moveFolder(g, null, { at: (key) => first && placeFolder(key, first.key, "before") });
    else if (first) { const snap = navRects(); placeFolder(g.key, first.key, "before"); renderNav(); flipNav(snap); }
  });
  return sec;
}
function toggleFold(key) {
  const s = new Set(PREFS.folded || []);
  if (s.has(key)) s.delete(key); else s.add(key);
  savePref({ folded: [...s] });
  applyFold();
}
function unfold(key) {
  if (PREFS.folded?.includes(key)) savePref({ folded: PREFS.folded.filter((k) => k !== key) });
}
function applyFold() {
  const folded = new Set(PREFS.folded || []), all = folded.has("@mine");
  const items = $$("#nav .nav-item.other"), sum = new Map(items.map((b) => [b, +b.dataset.n]));
  const stack = [], moving = [];
  let secSum = 0;
  for (const b of items) {
    const d = +b.dataset.depth;
    while (stack.length && +stack.at(-1).dataset.depth >= d) stack.pop();
    const up = stack.find((x) => folded.has(x.dataset.folder));
    if (up) sum.set(up, sum.get(up) + +b.dataset.n);
    if (all) secSum += +b.dataset.n;
    const gone = (all || !!up) && !b.classList.contains("on");
    if (gone !== b.classList.contains("gone")) moving.push([b, gone]);
    b.classList.toggle("gone", gone);
    b.classList.toggle("folded", folded.has(b.dataset.folder));
    stack.push(b);
  }
  // the rows come in one after another from the top, and go from the bottom up (a short step, eight at most)
  moving.forEach(([b, gone], k) => b.style.setProperty("--k", Math.min(gone ? moving.length - 1 - k : k, 8)));
  for (const [b, n] of sum) $(".count", b).textContent = n || "";
  const sec = $("#nav .nav-sec");
  if (sec) { sec.classList.toggle("folded", all); $(".count", sec).textContent = all && secSum ? secSum : ""; }
}

// The owner's own folders in the sidebar's order: each folder's own folders right under it. At each level the
// order the owner dragged them into comes first (PREFS.folder_order), the rest A-Z as the chosen language sorts
// (Chinese by pinyin, 2 before 10). Each comes with `up`, the folder it is in (null at the top level).
let collator = null;
function ownFolders() {
  if (collator?.lang !== LOCALE) collator = { lang: LOCALE, c: new Intl.Collator(LOCALE, { numeric: true, sensitivity: "base" }) };
  const order = new Map((PREFS.folder_order || []).map((k, i) => [k, i]));
  const cmp = (a, b) => order.has(a.key) && order.has(b.key) ? order.get(a.key) - order.get(b.key)
    : order.has(a.key) ? -1 : order.has(b.key) ? 1 : collator.c.compare(a.label, b.label) || (a.key < b.key ? -1 : 1);
  const root = [], stack = [];
  for (const f of S.boot.folders) {
    if (!f.other) continue;
    const d = f.depth || 0;
    while (stack.length && (stack.at(-1).depth || 0) >= d) stack.pop();
    const n = { ...f, up: stack.at(-1)?.key ?? null, kids: [] };
    (stack.at(-1)?.kids || root).push(n);
    stack.push(n);
  }
  const out = [];
  const walk = (list) => { for (const { kids, ...f } of list.sort(cmp)) { out.push(f); walk(kids); } };
  walk(root);
  return out;
}
// a folder and the folders inside it, from ownFolders()
function subtreeOf(list, key) {
  const i = list.findIndex((f) => f.key === key);
  if (i < 0) return [];
  let j = i + 1;
  while (j < list.length && (list[j].depth || 0) > (list[i].depth || 0)) j++;
  return list.slice(i, j);
}
// "Projects / Acme": the folders a folder is in, for the search in the move menus
function whereOf(f, list) {
  const by = new Map(list.map((x) => [x.key, x])), out = [];
  for (let up = by.get(f.up); up; up = by.get(up.up)) out.unshift(up.label);
  return out.join(" / ");
}

// A renamed or moved folder: the open folder, the selection, the fold state, the order and the recent
// folders follow it to its new name, and so do the folders inside it (old + sep + ...).
function followFolder(old, nu, sep) {
  if (old === nu) return false;
  const map = (k) => (k === old ? nu : typeof k === "string" && k.startsWith(old + sep) ? nu + k.slice(old.length) : k);
  const mapId = (i) => { const c = i.lastIndexOf(":"); return c < 0 ? i : map(i.slice(0, c)) + i.slice(c); };
  const was = S.folder;
  S.folder = map(S.folder);
  if (S.sel) S.sel = mapId(S.sel);
  if (S.anchor) S.anchor = mapId(S.anchor);
  if (S.focus) S.focus = mapId(S.focus);
  S.multi = new Set([...S.multi].map(mapId));
  const patch = {};
  for (const k of ["folded", "folder_order", "folder_recent"]) if (PREFS[k]?.some((x) => map(x) !== x)) patch[k] = [...new Set(PREFS[k].map(map))];
  if (Object.keys(patch).length) savePref(patch);
  return S.folder !== was || !!S.thread?.rows.some((r) => mapId(r.id) !== r.id);
}
// deleted folders leave nothing behind in the prefs
function forgetFolders(keys) {
  const gone = new Set(keys), patch = {};
  for (const k of ["folded", "folder_order", "folder_recent"]) if (PREFS[k]?.some((x) => gone.has(x))) patch[k] = PREFS[k].filter((x) => !gone.has(x));
  if (Object.keys(patch).length) savePref(patch);
}
// after a rename or move that reached the open folder or the open mail: the list and the mail are shown
// again under their new names, the selection kept
async function showMoved() {
  await loadList({ quiet: true });
  if (S.thread && !S.compose && S.focus) openThread(S.focus);
}

// the sidebar's rows glide from where they were to where they are now (a folder moved, renamed or reordered)
function navRects() {
  return new Map($$("#nav .nav-item.other").map((b) => [b.dataset.folder, b.getBoundingClientRect().top]));
}
function flipNav(snap, rename = (k) => k) {
  if (REDUCED.matches) return;
  const was = new Map([...snap].map(([k, y]) => [rename(k), y]));
  for (const b of $$("#nav .nav-item.other")) {
    const y = was.get(b.dataset.folder);
    if (y == null || b.classList.contains("gone")) continue;
    const dy = y - b.getBoundingClientRect().top;
    if (Math.abs(dy) < 1) continue;
    b.classList.remove("new");
    b.animate([{ transform: `translateY(${dy}px)` }, { transform: "none" }], { duration: 280, easing: EASE });
  }
}
const renamer = (old, nu, sep) => (k) => (k === old ? nu : k.startsWith(old + sep) ? nu + k.slice(old.length) : k);

// The owner's own order: `key` goes right before or after `target` among the folders beside it.
function placeFolder(key, target, where) {
  const keys = ownFolders().map((f) => f.key).filter((k) => k !== key);
  const at = keys.indexOf(target);
  if (at < 0) return;
  keys.splice(where === "after" ? at + 1 : at, 0, key);
  savePref({ folder_order: keys });
}
// Put a folder in another one (parent null: the top level). It is a rename on the server: the mail and the
// folders inside go along; the open folder, the selection and the fold state follow. at(newKey) places it
// among its new neighbours. Undo puts it back.
async function moveFolder(f, parent, { at } = {}) {
  const snap = navRects();
  let r;
  try { r = await api("folder_move", parent == null ? { key: f.key, top: true } : { key: f.key, parent }); } catch (e) { fail(e); return; }
  const shown = followFolder(f.key, r.key, r.sep);
  if (parent != null) unfold(parent);
  at?.(r.key);
  await refreshCounts();
  renderNav();
  flipNav(snap, renamer(f.key, r.key, r.sep));
  if (shown) showMoved();
  if (r.key === f.key) return;
  toast(parent == null ? t("moved_top") : t("moved_to", folderName(parent)), { ms: 6000, action: { label: t("undo"), run: async () => {
    const back = navRects();
    try { await api("folder_move", { key: r.key, parent: r.was }); } catch (e) { return fail(e); }
    const again = followFolder(r.key, f.key, r.sep);
    await refreshCounts();
    renderNav();
    flipNav(back, renamer(r.key, f.key, r.sep));
    if (again) showMoved();
  } } });
}

// Dragging an own folder: onto another one puts it inside (the folder lights up as for mail); near the top
// or bottom edge of one puts it before or after it (a line shows where). Not into itself or a folder inside
// it, and not onto the built-in folders (they take mail only). The heading takes it to the top level.
let dragF = null;
function clearDrop() {
  for (const n of $$("#nav .drop, #nav .drop-before, #nav .drop-after")) n.classList.remove("drop", "drop-before", "drop-after");
}
function folderZone(b, f, e, list) {
  if (!dragF || dragF.inside.has(f.key)) return null;
  const r = b.getBoundingClientRect(), y = (e.clientY - r.top) / r.height;
  const open = list[list.findIndex((x) => x.key === f.key) + 1]?.up === f.key && !PREFS.folded?.includes(f.key);
  const z = y < 0.3 ? "before" : y > 0.7 && !open ? "after" : "inside";
  return z === "inside" && dragF.f.up === f.key ? null : z;
}
function folderDrag(b, f, list) {
  b.draggable = true;
  b.addEventListener("dragstart", (e) => {
    dragF = { f, inside: new Set(subtreeOf(list, f.key).map((x) => x.key)) };
    e.dataTransfer.setData("x-glintmail/folder", f.key);
    e.dataTransfer.effectAllowed = "move";
    requestAnimationFrame(() => { for (const x of $$("#nav .nav-item.other")) x.classList.toggle("dragging", !!dragF?.inside.has(x.dataset.folder)); });
  });
  b.addEventListener("dragend", () => { dragF = null; clearDrop(); for (const x of $$("#nav .dragging")) x.classList.remove("dragging"); });
  b.addEventListener("dragover", (e) => {
    if (!dragF) return;
    const z = folderZone(b, f, e, list);
    if (!z) return clearDrop();
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
    const cls = z === "inside" ? "drop" : "drop-" + z;
    if (!b.classList.contains(cls)) { clearDrop(); b.classList.add(cls); }
  });
  b.addEventListener("dragleave", (e) => { if (!b.contains(e.relatedTarget)) b.classList.remove("drop-before", "drop-after"); });
  b.addEventListener("drop", (e) => {
    if (!dragF) return;
    e.preventDefault();
    const z = folderZone(b, f, e, list), g = dragF.f;
    dragF = null; clearDrop();
    if (!z) return;
    const parent = z === "inside" ? f.key : f.up;
    const at = z === "inside" ? null : (key) => placeFolder(key, f.key, z);
    if (parent !== g.up) return moveFolder(g, parent, { at });
    const snap = navRects();
    at(g.key);
    renderNav();
    flipNav(snap);
  });
}

// A menu of folders with a box on top to find one: typing narrows it (Chinese too, once the input method is
// done), arrows walk it, Enter takes the first one found. entries: "-" or {key, label, depth, icon, run, on (a
// tick), off (shown, can't be picked), where (the folders it is in), find: false (left out of a search)}.
// make(name): the "New folder" that ends a search, with the words typed.
function pickMenu(anchor, entries, { make, makeLabel, makeIcon, empty } = {}) {
  closeLayer();
  const input = el("input", { type: "text", spellcheck: "false", autocomplete: "off", dir: "auto", placeholder: t("search"), "aria-label": t("search") });
  const list = el("div", { class: "pick-list" });
  const m = el("div", { class: "menu pick", role: "menu" }, el("label", { class: "pick-find", html: icon("search", "small") }, input), list);
  const item = (x, hint) => el("button", { role: "menuitem", disabled: !!x.off, style: x.depth ? `--depth:${x.depth}` : null,
    onclick: () => { closeLayer(); x.run(); },
    "data-c": x.color || null,
    html: icon(x.icon || "folder-open") + `<span class="label" dir="auto">${esc(x.label)}</span>` +
      (x.on ? icon("check", "small on-mark") : hint ? `<span class="grow"></span><span class="hint" dir="auto">${esc(hint)}</span>` : "") });
  const draw = () => {
    const q = input.value.trim().toLocaleLowerCase();
    list.replaceChildren();
    if (!q) {
      for (const x of entries) list.append(x === "-" ? el("hr") : item(x));
      if (!entries.length && empty) list.append(el("div", { class: "menu-note" }, empty));
      return;
    }
    const seen = new Set();
    const hits = entries.filter((x) => x !== "-" && x.find !== false && !x.off && !seen.has(x.key) && seen.add(x.key) &&
      x.label.toLocaleLowerCase().includes(q));
    for (const x of hits) list.append(item({ ...x, depth: 0 }, x.where));
    const exact = entries.some((x) => x !== "-" && x.label.toLocaleLowerCase() === q);
    if (!hits.length && !makeLabel) list.append(el("div", { class: "menu-note" }, t("no_results")));
    if (make && !(makeLabel && exact)) list.append(...(hits.length || !makeLabel ? [el("hr")] : []), item({ icon: makeIcon || "folder-plus",
      label: makeLabel ? makeLabel(input.value.trim()) : t("new_folder"), run: () => make(input.value.trim()) }));
  };
  input.addEventListener("input", draw);
  // the keys stay in the menu: the page's own shortcuts don't see them (Escape still closes it)
  m.addEventListener("keydown", (e) => {
    if (e.isComposing || e.keyCode === 229) return e.stopPropagation();
    if (e.key === "Escape") return;
    e.stopPropagation();
    const items = $$("button:not(:disabled)", list), k = items.indexOf(document.activeElement);
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const d = e.key === "ArrowDown" ? 1 : -1;
      if (k < 0) items[d > 0 ? 0 : items.length - 1]?.focus();
      else if (k + d < 0) input.focus();
      else items[(k + d) % items.length]?.focus();
    } else if (e.target === input && e.key === "Enter") {
      e.preventDefault();
      items[0]?.click();
    } else if (e.target !== input && (e.key === "Home" || e.key === "End")) {
      e.preventDefault();
      items[e.key === "Home" ? 0 : items.length - 1]?.focus();
    } else if (e.target !== input && (e.key === "Backspace" || (e.key.length === 1 && !e.metaKey && !e.ctrlKey && !e.altKey))) {
      input.focus();      // typing on an item goes on in the box
    }
  });
  draw();
  const catcher = el("div", { style: "position:fixed;inset:0", onmousedown: closeLayer });
  $("#layer").append(catcher, m);
  m.style.width = Math.min(360, Math.max(240, m.offsetWidth)) + "px";      // the menu keeps its width while it narrows
  const r = anchor.getBoundingClientRect();
  m.style.left = Math.max(8, Math.min(r.left, innerWidth - m.offsetWidth - 8)) + "px";
  const top = Math.max(8, Math.min(r.bottom + 6, innerHeight - m.offsetHeight - 8));
  m.style.top = top + "px";
  m.style.maxHeight = innerHeight - top - 8 + "px";
  input.focus();
}

// the folders mail was moved to last come first in the move menu
function noteRecent(key) {
  savePref({ folder_recent: [key, ...(PREFS.folder_recent || []).filter((k) => k !== key)].slice(0, 5) });
}

// a question before something that can't be taken back, or that moves a lot of mail
function confirmSheet({ title, text, ok, run, safe = false }) {
  const go = el("button", { class: "btn primary danger", onclick: async () => {
    go.disabled = true;
    go.innerHTML = icon("loader-circle", "small spin") + esc(ok);
    try { await run(); closeLayer(); } catch (e) { go.disabled = false; go.textContent = ok; fail(e); }
  } }, ok);
  const no = el("button", { class: "btn", onclick: closeLayer }, t("cancel"));
  sheet(el("div", {}, el("h2", {}, title), el("p", { class: "sheet-sub" }, text), el("div", { class: "sheet-acts" }, no, go)));
  (safe ? no : go).focus();
}

// the owner's own folders: make one (inside another too), rename, move, delete one with its mail going to Trash
// ---------------------------------------------------------------- labels
// Kept in the mail index by Message-ID (glintmail.py, labels_all), so the command line sees the same ones.
const labelList = () => S.boot?.labels || [];
const labelOf = (n) => labelList().find((x) => x.name.toLocaleLowerCase() === String(n).toLocaleLowerCase());
const LABEL_COLORS = ["blue", "teal", "green", "olive", "orange", "pink", "purple", "graphite"];
const sameLabel = (a, b) => a.toLocaleLowerCase() === b.toLocaleLowerCase();
// a list row's labels: up to two chips, then "+N"
function chips(names, max = 2) {
  const ns = (names || []).map(labelOf).filter(Boolean);
  if (!ns.length) return "";
  return `<span class="lchips">` + ns.slice(0, max).map((l) => `<span class="lchip" data-c="${esc(l.color)}" dir="auto">${esc(l.name)}</span>`).join("") +
    (ns.length > max ? `<span class="lchip more">+${ns.length - max}</span>` : "") + `</span>`;
}
const labelQuery = (name) => "label:" + (/[\s"]/.test(name) ? `"${name.replace(/"/g, "")}"` : name);
function openLabel(name) {
  sideOpen(false);
  $("#search").value = labelQuery(name);
  syncSearchUI();
  runSearch();
}
async function setLabels(ids, add = [], remove = []) {
  let r;
  try { r = await api("label", { ids, add, remove }); } catch (e) { return fail(e); }
  S.boot.labels = r.labels;
  for (const [id, names] of Object.entries(r.mails)) {
    const row = rowOf(id); if (row) row.labels = names;
    const tr = S.thread?.rows.find((x) => x.id === id); if (tr) tr.labels = names;
  }
  labelsChanged();
  if (S.query.startsWith("label:")) loadList({ quiet: true });
}
function labelsChanged() {
  renderRows(); renderNav(); drawDocLabels();
  if (S.thread) renderToolbar();
}
// L: every label, ticked where all the picked mails have it; typing a new name makes it
function labelMenu(anchor, ids) {
  ids = ids.filter(Boolean);
  if (!ids.length) return;
  const mail = (id) => rowOf(id) || S.thread?.rows.find((x) => x.id === id);
  const has = (n) => ids.every((id) => (mail(id)?.labels || []).some((x) => sameLabel(x, n)));
  const entries = labelList().map((l) => ({ key: l.name, label: l.name, icon: "tag", color: l.color, on: has(l.name),
    run: () => has(l.name) ? setLabels(ids, [], [l.name]) : setLabels(ids, [l.name]) }));
  pickMenu(anchor || $("#tools"), entries, { make: (name) => name && setLabels(ids, [name]), makeIcon: "plus",
    makeLabel: (name) => name ? t("new_label") + ": " + name : t("new_label"), empty: t("no_labels") });
}
const labelKey = (ids) => labelMenu($('#tools .icon-btn[data-key="L"]:not(:disabled)'), ids);
// a label in the sidebar: rename, colour, delete
function labelItemMenu(anchor, l) {
  const after = (r) => { S.boot.labels = r.labels; labelsChanged(); };
  menu(anchor, [
    { icon: "pencil", label: t("rename_label"), run: () => nameSheet(t("rename_label"), l.name, async (name) => {
      const r = await api("labels", { rename: l.name, to: name });
      const fix = (x) => { if (x.labels) x.labels = x.labels.map((n) => sameLabel(n, l.name) ? name : n); };
      S.rows.forEach(fix); S.thread?.rows.forEach(fix);
      if (S.query === labelQuery(l.name)) { $("#search").value = labelQuery(name); runSearch(); }
      after(r);
    }) },
    "-",
    ...LABEL_COLORS.map((c) => ({ icon: "tag", label: t("accent_" + c), color: c, on: l.color === c, run: async () => {
      try { after(await api("labels", { recolor: l.name, color: c })); } catch (e) { fail(e); }
    } })),
    "-",
    { icon: "trash-2", label: t("delete_label"), run: async () => {
      let r;
      try { r = await api("labels", { delete: l.name }); } catch (e) { return fail(e); }
      const drop = (x) => { if (x.labels) x.labels = x.labels.filter((n) => !sameLabel(n, l.name)); };
      S.rows.forEach(drop); S.thread?.rows.forEach(drop);
      if (S.query === labelQuery(l.name)) { $("#search").value = ""; runSearch(); }
      after(r);
    } },
  ]);
}
// the open mail's labels, under its subject, each with a cross that takes it off
function drawDocLabels(doc = $("#pane > .doc:not(.pane-ghost)")) {
  if (!doc || !S.thread) return;
  const id = moveId(), r = S.thread.rows.find((x) => x.id === id);
  const ls = (r?.labels || []).map(labelOf).filter(Boolean);
  let box = $(".doc-labels", doc);
  if (!ls.length) { box?.remove(); return; }
  if (!box) { box = el("div", { class: "doc-labels" }); $(".doc-subject", doc)?.after(box); }
  box.replaceChildren(...ls.map((l) => el("span", { class: "lchip big", "data-c": l.color, dir: "auto" },
    el("button", { class: "lchip-name", onclick: () => openLabel(l.name) }, l.name),
    el("button", { class: "lchip-x", "aria-label": t("delete") + " " + l.name, html: icon("x", "small"),
      onclick: (e) => { e.stopPropagation(); setLabels([id], [], [l.name]); } }))));
}
// the sidebar's Labels: a heading with +, then each label with its colour and how many mails have it.
// No labels, no heading: the first one is made from a mail (L, or the tag button), and the heading comes with it.
function navLabels(nav) {
  const ls = labelList();
  if (!ls.length) return;
  const add = () => nameSheet(t("new_label"), "", async (name) => { S.boot.labels = (await api("labels", { new: name })).labels; renderNav(); });
  nav.append(el("div", { class: "nav-sec lab-sec" },
    el("span", { class: "nav-sec-btn", html: `<span class="label">${esc(t("labels"))}</span>` }),
    el("button", { class: "icon-btn tiny nav-sec-add", "data-tip": t("new_label"), "aria-label": t("new_label"), onclick: add, html: icon("plus", "small") })));
  for (const l of ls) {
    const on = S.query === labelQuery(l.name);
    const b = el("button", { class: "nav-item lab" + (on ? " on" : ""), "data-c": l.color, "data-tip": l.name, "data-rail": "",
      onclick: () => openLabel(l.name),
      html: icon("tag") + `<span class="label" dir="auto">${esc(l.name)}</span><span class="count">${l.count || ""}</span>` });
    b.addEventListener("contextmenu", (e) => { e.preventDefault(); labelItemMenu(b, l); });
    b.addEventListener("dragover", (e) => { if (e.dataTransfer.types.includes("x-glintmail/ids")) { e.preventDefault(); b.classList.add("drop"); } });
    b.addEventListener("dragleave", () => b.classList.remove("drop"));
    b.addEventListener("drop", (e) => { b.classList.remove("drop"); const ids = JSON.parse(e.dataTransfer.getData("x-glintmail/ids") || "[]"); if (ids.length) setLabels(ids, [l.name]); });
    nav.append(b);
  }
}

function nameSheet(title, value, run) {
  const input = el("input", { type: "text", value, maxlength: "60", dir: "auto", spellcheck: "false", autocomplete: "off", "aria-label": title });
  let busy = false;
  const go = async () => {
    const name = input.value.trim();
    if (!name || busy) return input.focus();
    busy = true;
    try { await run(name); closeLayer(); } catch (e) { fail(e); input.focus(); }
    busy = false;
  };
  input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !K.isIME(e)) { e.preventDefault(); go(); } });
  sheet(el("div", {}, el("h2", {}, title), el("div", { class: "form" }, input),
    el("div", { class: "sheet-acts" }, el("button", { class: "btn", onclick: closeLayer }, t("cancel")),
      el("button", { class: "btn primary", onclick: go }, t("ok")))));
  requestAnimationFrame(() => { input.focus(); input.select(); });
}
// then: what to do with the new folder (the move menu puts the mail in it); parent: the folder to make it in
function newFolder(then, parent = null, value = "") {
  nameSheet(t(parent ? "new_subfolder" : "new_folder"), value, async (name) => {
    const r = await api("folder_new", parent ? { name, parent } : { name });
    if (parent) unfold(parent);
    await refreshCounts();
    then?.(r.key);
  });
}
function renameFolder(f) {
  nameSheet(t("rename_folder"), f.label, async (name) => {
    const snap = navRects();
    const r = await api("folder_rename", { key: f.key, name });
    const shown = followFolder(f.key, r.key, r.sep);
    await refreshCounts();
    flipNav(snap, renamer(f.key, r.key, r.sep));
    if (shown) showMoved(); else loadList({ quiet: true });
  });
}
// an empty folder goes at once; one with mail or folders inside asks first, then its mail (and the mail of
// the folders inside) goes to Trash, never deleted for good, and the folders go
async function deleteFolder(f) {
  let use;
  try { use = await api("folder_delete", { key: f.key, check: true }); } catch (e) { return fail(e); }
  const go = async (trash) => {
    const r = await api("folder_delete", trash ? { key: f.key, trash } : { key: f.key });
    const gone = r.deleted || [f.key];
    forgetFolders(gone);
    if (gone.includes(S.folder)) await openFolder("inbox");
    await refreshCounts();
    if (trash) toast(t("folder_gone_trash", f.label));
  };
  if (!use.mails && !use.folders) return go(false).catch(fail);
  const text = [use.mails ? t(use.mails === 1 ? "del_mails_1" : "del_mails_n", use.mails) : "",
    use.folders ? t(use.folders === 1 ? "del_kids_1" : "del_kids_n", use.folders) : ""].filter(Boolean).join(" ");
  confirmSheet({ title: t("del_folder_q", f.label), text, ok: t("delete_folder"), run: () => go(true) });
}
// every mail in Trash or Junk deleted for good, after a question that says how many
async function emptyFolder(key) {
  for (const job of [...pendingMoves]) if (job.to === key) await job.commit();
  let n;
  try { n = (await api("folder_empty", { key, check: true })).count; } catch (e) { return fail(e); }
  if (!n) return toast(t("empty_none"));
  confirmSheet({ title: t("empty_q_" + key), text: t(n === 1 ? "empty_text_1" : "empty_text_n", n), ok: t("empty_" + key), safe: true, run: async () => {
    await api("folder_empty", { key });
    if (S.sel?.startsWith(key + ":") || S.thread?.rows.some((r) => r.folder === key)) { S.sel = null; S.thread = null; showEmpty(); }
    if (S.folder === key && !S.query) await loadList({ quiet: true });
    await refreshCounts();
    toast(t("emptied_" + key));
  } });
}
// the list header of Trash and Junk has a button for it
function emptyBtn(here) {
  const on = (S.folder === "trash" || S.folder === "junk") && !S.query;
  let b = $("#empty-btn");
  if (!b) {
    if (!on) return;
    b = el("button", { class: "icon-btn", id: "empty-btn", onclick: () => emptyFolder(S.folder) });
    $("#filter-btn").before(b);
  }
  b.hidden = !on;
  if (!on) return;
  b.innerHTML = icon("trash-2");
  b.dataset.tip = t("empty_" + S.folder);
  b.setAttribute("aria-label", b.dataset.tip);
  b.disabled = !here?.total;
}
// every unread mail of a folder becomes read; the list on screen follows at once
async function readAll(key) {
  try {
    await api("mark_all_read", { folder: key });
    if (S.folder === key && !S.query) await loadList({ quiet: true });
    await refreshCounts();
  } catch (e) { fail(e); }
}
const READ_ALL_IN = ["inbox", "flagged", "archive", "junk", "trash"];
function folderMenu(anchor, f) {
  const all = { icon: "mail-open", label: t("read_all"), run: () => readAll(f.key) };
  if (f.key === "trash" || f.key === "junk") {
    return menu(anchor, f.total ? [all, "-", { icon: "trash-2", label: t("empty_" + f.key), run: () => emptyFolder(f.key) }] : [all]);
  }
  if (!f.other) return menu(anchor, [all]);
  const me = ownFolders().find((x) => x.key === f.key) || f;
  menu(anchor, [
    all,
    "-",
    { icon: "folder-plus", label: t("new_subfolder"), run: () => newFolder(null, f.key) },
    { icon: "pencil", label: t("rename_folder"), run: () => renameFolder(f) },
    { icon: "folder-input", label: t("move_to"), run: () => moveFolderMenu(anchor, me) },
    { icon: "trash-2", label: t("delete_folder"), run: () => deleteFolder(f) },
    "-",
    { icon: "folder-plus", label: t("new_folder"), run: () => newFolder() },
  ]);
}
// where a folder can go: the top level or any own folder but itself and the folders inside it
function moveFolderMenu(anchor, f) {
  const own = ownFolders(), inside = new Set(subtreeOf(own, f.key).map((x) => x.key));
  const entries = [{ key: "@top", label: t("top_level"), icon: "layers", on: !f.up, run: () => f.up && moveFolder(f, null) }, "-"];
  for (const x of own) {
    entries.push({ key: x.key, label: x.label, depth: x.depth, where: whereOf(x, own), off: inside.has(x.key), on: x.key === f.up,
      run: () => x.key !== f.up && moveFolder(f, x.key) });
  }
  pickMenu(anchor, entries);
}
// a sentence from the server about folders, in the chosen language
MSGS.push([/^This invitation can't be answered from here\./, "err_rsvp_here"]);
MSGS.push([/^Can't check for updates right now\./, "err_upd"]);
MSGS.push([/^Can't download the update\./, "err_upd_dl"], [/^The download is damaged\./, "err_upd_bad"],
  [/^Wait until the mail on its way has gone/, "err_upd_busy"], [/^The update is already downloading\./, "err_upd_dling"],
  [/^The update isn't ready yet\./, "err_upd_dling"], [/^Can't start the update\./, "err_upd_start"]);
MSGS.push([/^A folder can't go inside itself\./, "err_folder_self"], [/^A folder can't go inside (.*)\.$/, "err_folder_into"]);

const syncNow = () => api("sync").then(() => toast(t("syncing"), { id: "sync" })).catch(fail);
// the account menu at the top of the sidebar (a pill on Windows, an icon beside Compose on the Mac);
// Settings and Shortcuts are in the sidebar's footer
function accountMenu(anchor) {
  const at = anchor instanceof Element ? anchor : $("#account");
  const accts = (S.boot.accounts || []).filter((x) => x.user || x.active);
  const items = [];
  if (accts.length > 1) {
    for (const ac of accts) {
      items.push({
        icon: "circle-user-round",
        label: ac.user || ac.name, hint: ac.active ? "" : t("account_window"),
        on: !!ac.active,
        run: async () => {
          if (!ac.active) {
            try { await api("switch_account", { name: ac.name }); }
            catch (e) { fail(e); }
          }
        },
      });
    }
    items.push("-");
  } else {
    items.push({ note: S.boot.demo ? t("demo") : S.boot.user });
  }
  items.push(
    { icon: "calendar-clock", label: t("reminders"), run: showReminders },
    { icon: "refresh-cw", label: t("sync_now"), key: MOD + "R", run: syncNow },
    { icon: "folder-plus", label: t("new_folder"), run: () => newFolder() },
  );
  menu(at, items);
}

// ---- C1 pure: start (no page, no app state: tests/test_group_c1.py runs this part in node)
// the words of a search, as the server reads them (glintmail_app.api_search), without its operators (from:, in:,
// is:unread...): these are what the list and the open mail mark; longest first, so "price list" wins over "price"
function searchTerms(q) {
  const strip = (s) => s.replace(/^"+|"+$/g, "");
  const out = [], seen = new Set();
  for (const w of String(q || "").match(/-"[^"]*"|[\p{L}\p{N}_]+:"[^"]*"|"[^"]*"|\S+/gu) || []) {
    const i = w.indexOf(":"), k = i < 0 ? w : w.slice(0, i), v = i < 0 ? "" : strip(w.slice(i + 1));
    if (v && ["from", "to", "in", "folder", "type"].includes(k.toLowerCase())) continue;
    if (v && k.toLowerCase() === "filename") {          // filename:x marks x
      if (!seen.has(v.toLowerCase())) { seen.add(v.toLowerCase()); out.push(v); }
      continue;
    }
    // since: after: before: until: with a date (2026-11-16, 2026-11, 2026): not words to mark
    if (["since", "after", "before", "until"].includes(k.toLowerCase()) && /^\d{4}([-/.]\d{1,2}([-/.]\d{1,2})?)?$/.test(v)) continue;
    if (w.startsWith("-")) continue;     // -word: a word the mail must not have (a lone dash: nothing)
    if (["is:unread", "has:attachment", "has:file"].includes(w.toLowerCase())) continue;
    const term = strip(w).trim();
    if (term && !seen.has(term.toLowerCase())) { seen.add(term.toLowerCase()); out.push(term); }
  }
  return out.sort((a, b) => b.length - a.length).slice(0, 30);
}
// one pattern for all the words: any case, Chinese and Japanese inside a longer run of text (no word edges),
// the space in a quoted phrase matches a line break too
function termsRe(terms) {
  if (!terms?.length) return null;
  return new RegExp(terms.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/\s+/g, "\\s+")).join("|"), "giu");
}
// [text before, the match] pairs; the last pair holds the rest and an empty match
function splitHits(text, re) {
  const out = [];
  let at = 0;
  if (re) for (const m of String(text).matchAll(re)) {
    if (!m[0]) continue;
    out.push([text.slice(at, m.index), m[0]]);
    at = m.index + m[0].length;
  }
  out.push([String(text).slice(at), ""]);
  return out;
}
const escHit = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// text as HTML with the words marked
function hlText(text, re) {
  return splitHits(String(text ?? ""), re).map(([a, m]) => escHit(a) + (m ? `<mark>${escHit(m)}</mark>` : "")).join("");
}
// a key pressed inside an open mail: "keep" lets the mail have it (select its text, scroll a wide table sideways),
// a direction scrolls the reading pane, null hands it on to the app's own keys (J, K, E, R...)
function frameKey(e) {
  const mod = e.metaKey || e.ctrlKey, k = e.key;
  if (mod && ["a", "c"].includes(k.toLowerCase())) return "keep";
  if (k === "ArrowLeft" || k === "ArrowRight") return "keep";
  if (k === "ArrowDown") return mod ? "end" : e.altKey ? "page" : "down";
  if (k === "ArrowUp") return mod ? "home" : e.altKey ? "pageup" : "up";
  if (k === " " && !mod) return e.shiftKey ? "pageup" : "page";
  return { PageDown: "page", PageUp: "pageup", Home: "home", End: "end" }[k] || null;
}
// the mail to open after moving ids: the one beside the open mail (sel), or beside the moved block when several
// selected ones moved (sel null); null when the open mail did not move or nothing is left
function nextAfter(rows, ids, sel) {
  const gone = new Set(ids), at = (id) => rows.findIndex((x) => x.id === id);
  let lo, hi;
  if (sel != null) {
    if (!gone.has(sel) || (lo = hi = at(sel)) < 0) return null;
  } else {
    const ks = ids.map(at).filter((k) => k >= 0);
    if (!ks.length) return null;
    lo = Math.min(...ks); hi = Math.max(...ks);
  }
  const r = rows.slice(hi + 1).find((x) => !gone.has(x.id)) || rows.slice(0, lo).reverse().find((x) => !gone.has(x.id));
  return r ? r.id : null;
}
// how far to scroll after the list was drawn again so the row under the eye stays where it was: a = {id, off,
// after} (off: its distance from the top of the view before; after: the rows below it, in case it went), offs: the
// distances now
function anchorShift(a, ids, offs) {
  if (!a) return null;
  const have = new Set(ids);
  const id = have.has(a.id) ? a.id : (a.after || []).find((x) => have.has(x));
  return id == null ? null : offs[id] - a.off;
}
// ---- C1 pure: end

// ---------------------------------------------------------------- list

// the searched words, ready to mark (one pattern per search)
let hitCache = { q: null, re: null };
function hitRe() {
  if (hitCache.q !== S.query) hitCache = { q: S.query, re: S.query ? termsRe(searchTerms(S.query)) : null };
  return hitCache.re;
}
const hl = (s) => hlText(s, S.person ? null : hitRe());
// the words marked in the open mail: those of the search it was opened from (the panel's), else the list's
let openQ = null;
const openRe = () => (openQ ? termsRe(searchTerms(openQ)) : S.person ? null : hitRe());
const hlOpen = (s) => hlText(s, openRe());

// the star among a row's hover buttons: solid when the mail has a star, so the mark stays in sight while the date fades
const starAct = (on) => `<button class="icon-btn tiny star-act${on ? " on fill" : ""}" tabindex="-1" data-act="star" ` +
  `data-tip="${esc(t(on ? "unflag" : "flag"))}" data-key="S">${icon("star")}</button>`;
function rowTemplate(r) {
  const outgoing = r.folder === "sent" || r.folder === "drafts";
  let name;
  if (outgoing) {
    const names = r.to.map(who);
    name = names.length ? t("to_x", names.slice(0, 3).join(", ") + (names.length > 3 ? " " + t("recipients_more", names.length - 3) : "")) : (r.folder === "drafts" ? t("draft") : "");
  } else name = who(r.from);
  const clip = r.atts.length ? icon("paperclip", "small") : "";
  const when = r.sched ? (r.sched_error ? `<span class="sched err">${icon("triangle-alert", "small")}${esc(laterTime(r.sched))}</span>` : `<span class="sched">${icon("clock", "small")}${esc(laterTime(r.sched))}</span>`) : `<span class="when">${esc(shortTime(r.ts))}</span>`;
  const tag = (S.query || S.folder === "flagged") && r.folder !== "inbox" ? `<span class="tag">${esc(folderName(r.folder))}</span>` : "";
  const flag = r.flagged ? `<span class="flag-ic">${icon("star", "small")}</span>` : "";
  const done = (r.answered ? `<span class="mk mk-a">${icon("reply", "small")}</span>` : "") +
    (r.forwarded ? `<span class="mk mk-f">${icon("forward", "small")}</span>` : "");
  const acts = r.sched
    ? `<button class="icon-btn tiny" tabindex="-1" data-act="unschedule" data-tip="${esc(t("dont_send"))}">${icon("calendar-x")}</button>`
    : (S.folder === "trash" || S.folder === "junk") && !S.query
    ? `<button class="icon-btn tiny" tabindex="-1" data-act="inbox" data-tip="${esc(backLabel(S.folder))}">${icon("inbox")}</button>`
    : starAct(r.flagged) +
      `<button class="icon-btn tiny" tabindex="-1" data-act="archive" data-tip="${esc(t("archive_it"))}" data-key="E">${icon("archive")}</button>` +
      `<button class="icon-btn tiny" tabindex="-1" data-act="trash" data-tip="${esc(t("trash_it"))}" data-key="#">${icon("trash-2")}</button>`;
  // the selection is not part of the row's text (syncSel marks it), so a row is drawn again only when it changed
  return `<div class="row${r.unread ? " unread" : ""}${r.answered ? " has-a" : ""}" data-id="${esc(r.id)}" draggable="true">` +
    `<span class="dot"></span>${done}<span class="who" dir="auto">${hl(name)}</span>` +
    `<span class="meta">${tag}${flag}${clip}${when}</span>` +
    `<span class="subj" dir="auto">${chips(r.labels)}${hl(r.subject || t("no_subject"))}</span>` +
    `<span class="snip" dir="auto">${hl(r.snippet) || "&nbsp;"}</span>` +
    `<span class="hover-acts">${acts}</span></div>`;
}

// rows that were not in the list a moment ago (new mail, an undo) fade in; a new folder fades in as a whole
let shownIds = new Set(), shownKey = null, shownMarks = new Map();
const marksOf = (r) => ({ a: !!r.answered, f: !!r.forwarded, s: !!r.flagged });
// IMAP drafts get a new UID on every save; track replacements so renderRows updates the row in place (#221)
const draftAlias = new Map();       // newId -> rootOldId still in the DOM
const quietAdded = new Set();       // first autosave of a brand-new draft: show without growRows bounce
function noteDraftSaved(oldId, newId) {
  if (!newId || oldId === newId) return;
  if (oldId) {
    if (S.sel === oldId) S.sel = newId;
    if (S.focus === oldId) S.focus = newId;
    if (S.multi.has(oldId)) { S.multi.delete(oldId); S.multi.add(newId); }
    const root = draftAlias.get(oldId) || oldId;
    draftAlias.delete(oldId);
    draftAlias.set(newId, root);
  } else {
    quietAdded.add(newId);
  }
}
function renderRows() {
  syncWelcome();
  const box = $("#rows");
  const key = S.folder + "\n" + S.query + "\n" + JSON.stringify(filterArgs()) + "\n" + S.scope + "\n" + (S.person?.addr || "") + (S.personFiles ? "+" : "");
  const same = key === shownKey && shownIds.size > 0;
  const lead = findsNode();
  const oldMarks = same ? shownMarks : new Map();
  shownIds = new Set(S.rows.map((x) => x.id)); shownKey = key;
  shownMarks = new Map(S.rows.map((x) => [x.id, marksOf(x)]));
  if (!S.rows.length) {
    if (S.loading) { box.replaceChildren(); return; }
    if (lead) { box.replaceChildren(lead); return; }
    const filtered = filterOn();
    // the spinner and its words go together, and only while a sync can still bring mail here: the Inbox, or a
    // folder the sync has not opened yet. Any other empty folder is simply empty (#187)
    const waiting = !S.query && !filtered && S.syncing && (S.folder === "inbox" || S.unfetched);
    const msg = S.query || filtered ? t("no_results") : waiting ? t("syncing") : t("no_mail");
    box.innerHTML = `<div class="rows-empty">${waiting ? icon("loader-circle", "big spin") : icon(S.query ? "search" : filtered ? "list-filter" : FOLDER_ICON[S.folder] || "folder-open", "big")}<span>${esc(msg)}</span></div>`;
    return;
  }
  const html = S.rows.map(rowTemplate);
  const more = S.more ? `<div class="rows-more">${icon("loader-circle", "spin")}</div>` : "";
  if (!same || !$(".row", box)) {
    draftAlias.clear(); quietAdded.clear();
    box.innerHTML = html.join("") + more;
    if (lead) box.prepend(lead);
    $$(".row", box).forEach((n, k) => { n._h = html[k]; });
    syncSel();
    measureRow(box);
    if (!REDUCED.matches) box.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 160, easing: "ease-out" });
    return;
  }
  // the same list again: only the rows that came, went or changed are touched, the others stay as they are
  // (drawing every row again counted the rows out of sight at a guessed height, and the view jumped)
  const anchor = takeAnchor(box);
  // rows already folding away (a move, an earlier refresh) are left to finish on their own
  const oldNodes = $$(":scope > .row", box).filter((n) => !n._fold);
  const old = new Map(oldNodes.map((n) => [n.dataset.id, n]));
  const want = [], added = [], changed = [], replaced = [];
  S.rows.forEach((r, k) => {
    const alias = draftAlias.get(r.id);
    const matchKey = old.has(r.id) ? r.id : (alias && old.has(alias) ? alias : null);
    const n = matchKey ? old.get(matchKey) : null;
    if (alias) draftAlias.delete(r.id);
    if (n && matchKey === r.id && n._h === html[k]) { want.push(n); old.delete(r.id); return; }
    const m = rowNode(html[k]);
    if (n) {
      old.delete(matchKey);
      replaced.push(n);
      if (n.classList.contains("ctx")) m.classList.add("ctx");
      if (anchor && anchor.id === matchKey) anchor.id = r.id;
      if (matchKey !== r.id && oldMarks.has(matchKey) && !oldMarks.has(r.id)) oldMarks.set(r.id, oldMarks.get(matchKey));
      changed.push(m);
    } else added.push(m);
    want.push(m);
  });
  const was = $(":scope > .finds", box);
  if (!lead) was?.remove();
  else if (!was) box.prepend(lead);
  else if (was._sig !== lead._sig) was.replaceWith(lead);
  // a row that left (moved or deleted elsewhere, out of the filter) folds away like one moved here (#207). One
  // above the row held, or out of sight, simply goes: folding it would move the rows in view
  const gone = [...old.values()];
  let fold = [];
  if (gone.length && !REDUCED.matches) {
    const view = box.getBoundingClientRect();
    const at = anchor ? oldNodes.findIndex((n) => n.dataset.id === anchor.id) : -1;
    fold = gone.filter((n) => {
      if (oldNodes.indexOf(n) <= at) return false;
      const r = n.getBoundingClientRect();
      return r.bottom > view.top && r.top < view.bottom;
    });
  }
  const drop = [...replaced, ...gone.filter((n) => !fold.includes(n)), ...$$(":scope > :not(.row):not(.finds)", box)];
  for (const n of drop) n.remove();
  const skip = (n) => { while (n?._fold || fold.includes(n)) n = n.nextElementSibling; return n; };
  let cur = box.firstElementChild;
  if (cur?.classList.contains("finds")) cur = cur.nextElementSibling;
  cur = skip(cur);
  for (const n of want) {
    if (n === cur) { cur = skip(cur.nextElementSibling); continue; }
    box.insertBefore(n, cur);
  }
  if (fold.length) foldRows(fold).then(() => fold.forEach((n) => n.remove()));
  if (more) box.insertAdjacentHTML("beforeend", more);
  syncSel();
  keepAnchor(box, anchor);
  if (REDUCED.matches) return;
  // a row that came in above the one held would push it while it opens: that one is simply there
  const at = anchor ? want.findIndex((n) => n.dataset.id === anchor.id) : -1;
  growRows(added.filter((n) => !quietAdded.delete(n.dataset.id) && want.indexOf(n) > at));
  for (const n of changed) {
    const was = oldMarks.get(n.dataset.id), now = shownMarks.get(n.dataset.id);
    if (!was || !now) continue;
    if ((now.a && !was.a) || (now.f && !was.f)) showDone(n, now.a && !was.a, now.f && !was.f);
    if (now.s && !was.s) popStar($(".flag-ic", n));
  }
}
const rowTpl = document.createElement("template");
function rowNode(html) {
  rowTpl.innerHTML = html;
  const n = rowTpl.content.firstElementChild;
  n._h = html;
  return n;
}
// the row the eye is on: the one under the pointer, else the open one when it is in view, else the first in view.
// At the very top, with the pointer elsewhere, nothing is held: new mail shows at the top.
function takeAnchor(box) {
  const nodes = $$(":scope > .row", box).filter((n) => !n._fold);
  if (!nodes.length) return null;
  const hover = box.matches(":hover") ? nodes.find((n) => n.matches(":hover")) : null;
  if (!hover && box.scrollTop <= 0) return null;
  const view = box.getBoundingClientRect();
  const inView = (n) => { const r = n.getBoundingClientRect(); return r.bottom > view.top && r.top < view.bottom; };
  const n = hover || nodes.find((x) => x.classList.contains("on") && inView(x)) || nodes[firstInView(box, nodes)];
  const k = nodes.indexOf(n);
  return { id: n.dataset.id, off: n.getBoundingClientRect().top - view.top, after: nodes.slice(k + 1, k + 30).map((x) => x.dataset.id) };
}
function keepAnchor(box, a) {
  if (!a) return;
  const top = box.getBoundingClientRect().top, offs = {};
  for (const id of [a.id, ...a.after]) {
    const n = box.querySelector(`:scope > .row[data-id="${CSS.escape(id)}"]`);
    if (n) offs[id] = n.getBoundingClientRect().top - top;
  }
  const d = anchorShift(a, Object.keys(offs), offs);
  if (d) box.scrollTop += d;
}
// a row's real height, so the rows not drawn yet (content-visibility) are counted at their true size
// the first row in view, by halving: rows are in order
function firstInView(box, nodes) {
  const top = box.getBoundingClientRect().top;
  let lo = 0, hi = nodes.length - 1;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (nodes[mid].getBoundingClientRect().bottom > top) hi = mid; else lo = mid + 1; }
  return lo;
}
// (the size given is the row's content box: padding and border come on top)
function measureRow(box) {
  if (box.style.getPropertyValue("--row-h")) return;
  const n = $(":scope > .row:not(.leaving)", box);
  if (!n) return;
  n.style.contentVisibility = "visible";        // laid out for real, whether in view or not
  const cs = getComputedStyle(n);
  const h = n.getBoundingClientRect().height - ["paddingTop", "paddingBottom", "borderTopWidth", "borderBottomWidth"].reduce((s, k) => s + parseFloat(cs[k]), 0);
  n.style.contentVisibility = "";
  if (h > 20) box.style.setProperty("--row-h", h.toFixed(2) + "px");
}

// the next page goes after the rows already shown, without drawing those again
function appendRows(add) {
  const box = $("#rows"), more = $(".rows-more", box);
  if (!$(".row", box)) return renderRows();
  for (const x of add) { shownIds.add(x.id); shownMarks.set(x.id, marksOf(x)); }
  const nodes = add.map((x) => rowNode(rowTemplate(x)));
  if (more) more.before(...nodes); else box.append(...nodes);
  if (more && !S.more) more.remove();
  syncSel();
}

// the star in a row: makes room and fades in; shrinks away when taken off
const STAR_W = "13px";
function popStar(s) {
  if (!s || REDUCED.matches) return;
  s.animate([{ width: "0px", marginInlineEnd: "-5px", opacity: 0 }, { width: STAR_W, marginInlineEnd: "0px", opacity: 1 }],
    { duration: 200, easing: "ease-out" });
  $(".i", s)?.animate([{ opacity: 0, transform: "scale(.8)" }, { opacity: 1, transform: "none" }], { duration: 180, easing: "ease-out" });
}
function setStar(node, on) {
  $(".star-act", node)?.replaceWith(el("span", { html: starAct(on) }).firstChild);
  const meta = $(".meta", node);
  const s = $(".flag-ic:not(.out)", meta);
  if (on && !s) {
    const n = el("span", { class: "flag-ic", html: icon("star", "small") });
    const tag = $(".tag", meta);
    if (tag) tag.after(n); else meta.prepend(n);
    popStar(n);
  } else if (!on && s) {
    s.classList.add("out");
    if (REDUCED.matches) { s.replaceWith(); return; }
    s.animate([
      { width: STAR_W, marginInlineEnd: "0px", opacity: 1, transform: "none" },
      { width: "0px", marginInlineEnd: "-5px", opacity: 0, transform: "scale(.4) rotate(45deg)" },
    ], { duration: 240, easing: SMOOTH, fill: "forwards" }).finished.then(() => s.replaceWith(), () => {});
  }
}

// a new replied / forwarded arrow comes in the way it points
function showDone(node, replied, forwarded) {
  if (REDUCED.matches) return;
  const come = (n, dx) => n?.animate([{ opacity: 0, transform: `translateX(${dx}px) scale(.7)` }, { opacity: 1, transform: "none" }],
    { duration: 320, easing: "cubic-bezier(.2, .8, .2, 1)" });
  if (replied) come($(".mk-a", node), 5);
  if (forwarded) come($(".mk-f", node), -5);
}

// rows going away fold up before they are dropped
const SMOOTH = "cubic-bezier(.4, 0, .2, 1)";
function foldRows(nodes) {
  nodes = nodes.filter(Boolean);
  if (!nodes.length || REDUCED.matches) return Promise.resolve();
  return Promise.all(nodes.map((n) => {
    n._fold = true;                     // a refresh meanwhile leaves it to finish (renderRows)
    const h = n.offsetHeight + "px";
    n.classList.add("leaving");
    return n.animate([
      { height: h, opacity: 1, transform: "none" },
      { height: h, opacity: 0, transform: "translateX(-10px)", offset: 0.4 },
      { height: "0px", opacity: 0, transform: "translateX(-10px)", paddingTop: "0px", paddingBottom: "0px" },
    ], { duration: 320, easing: SMOOTH, fill: "forwards" }).finished.catch(() => {});
  }));
}

// a row that arrives (undo, new mail) opens its space first, then fades in
function growRows(nodes) {
  if (REDUCED.matches) return;
  for (const n of nodes) {
    const h = n.offsetHeight + "px";
    n.classList.add("leaving");
    const a = n.animate([
      { height: "0px", opacity: 0, transform: "translateY(-4px)", paddingTop: "0px", paddingBottom: "0px" },
      { height: h, opacity: 0, transform: "translateY(-4px)", offset: 0.55 },
      { height: h, opacity: 1, transform: "none" },
    ], { duration: 340, easing: SMOOTH });
    a.finished.finally(() => n.classList.toggle("leaving", false)).catch(() => {});
  }
}

// ---------------------------------------------------------------- filter

const filterArgs = () => {
  const f = S.filter;
  if (S.query || S.folder === "scheduled") return {};
  const out = S.folder === "sent" || S.folder === "drafts";
  return { unread: f.unread || undefined, att: f.att || undefined, starred: (f.starred && S.folder !== "flagged") || undefined,
    to_me: (f.to_me && !out) || undefined, mentions: (f.mentions && !out) || undefined, invite: f.invite || undefined };
};
const filterOn = () => Object.values(filterArgs()).some(Boolean);
function folderUnreadCount() {
  const f = S.boot?.folders?.find((x) => x.key === S.folder);
  if (f && typeof f.unread === "number") return f.unread;
  return S.rows.filter((x) => x.unread).length;
}
const extraFilterOn = () => Object.entries(filterArgs()).some(([k, v]) => k !== "unread" && v);
// The Unread tab stands where new mail comes in: the Inbox and the folders made by hand. In the others the mail is
// dealt with already; the filter menu still has Unread there, and the tab then shows as the way back
const NO_UNREAD_TAB = ["flagged", "drafts", "sent", "archive", "junk", "trash"];
function syncFilterUI() {
  const b = $("#filter-btn");
  b.disabled = !!S.query || S.folder === "scheduled";
  b.classList.toggle("on", extraFilterOn());
  b.dataset.tip = t("filter");
  b.setAttribute("aria-label", t("filter"));
  tabs.set({
    title: folderName(S.folder), label: t("f_unread"), count: folderUnreadCount(),
    hidden: !!S.query || S.folder === "scheduled" || (NO_UNREAD_TAB.includes(S.folder) && !S.filter.unread),
    unread: !!S.filter.unread, select: (unread) => setFilter({ unread }),
  });
}
function setFilter(patch) {
  S.filter = patch ? { ...S.filter, ...patch } : {};
  S.rows = []; S.more = false; S.loading = true;
  renderRows();
  loadList();
}
// the marks a mail can be picked by, as Outlook offers them; in Sent and Drafts the ones about me make no sense
function filterMenu() {
  const f = S.filter, out = S.folder === "sent" || S.folder === "drafts";
  const mark = (key, ic, label) => ({ icon: ic, label: t(label), on: !!f[key], run: () => setFilter({ [key]: !f[key] }) });
  const items = [mark("unread", "mail", "f_unread")];
  if (S.folder !== "flagged") items.push(mark("starred", "star", "flagged"));
  if (!out) items.push(mark("to_me", "send", "f_to_me"));
  items.push(mark("att", "paperclip", "f_att"));
  if (!out) items.push(mark("mentions", "at-sign", "f_mentions"));
  items.push(mark("invite", "calendar", "f_invite"));
  if (filterOn()) items.push("-", { icon: "x", label: t("f_clear"), run: () => setFilter(null) });
  menu($("#filter-btn"), items);
}
$("#filter-btn").innerHTML = icon("list-filter");
$("#filter-btn").addEventListener("click", filterMenu);

let listSeq = 0;
// one page of the list on screen: a folder (with its filter) or a search; the server gives at most 500 at once
const PAGE = 100, MAX_PAGE = 500;
const NO_ROWS = { rows: [], more: false };
// The token belongs to one unmodified first page. It cannot follow a new
// folder, a local edit, a filtered view, or an overlapping append.
let inboxStamp = null;
function watchedInbox() {
  return S.folder === "inbox" && !S.query && !S.person && !filterOn() && !hidden.size &&
    !S.loading && !S.loadingMore && !refreshing() && !S.unfetched && S.rows.length <= PAGE ? inboxStamp : null;
}
const fetchRows = (offset, limit) => (S.person
  ? (S.personFiles ? Promise.resolve(NO_ROWS) : api("search", { q: "", who: S.person.addr, limit, offset }))
  : S.query && (S.scope === "people" || S.scope === "files") ? Promise.resolve(NO_ROWS)
  : S.query
  ? api("search", { q: S.query, limit, offset })
  : api("list", { folder: S.folder, limit, offset, watch_inbox: S.folder === "inbox", ...filterArgs() }));
let moreJob = null;
async function loadList({ quiet = false } = {}) {
  const seq = ++listSeq;
  inboxStamp = null;
  syncFilterUI();
  if (!quiet) { S.loading = true; moreLater = false; }
  refreshAt = quiet ? seq : 0;
  try {
    // a page being added is part of what a refresh keeps
    if (quiet && moreJob) { await moreJob; if (seq !== listSeq) return; }
    // a refresh asks again for every row already loaded, in pages, and for the open mail's row if it slid further
    // down (new mail on top): the list never shrinks under the reader and the open mail stays in it
    const want = quiet ? Math.max(PAGE, S.rows.length + hidden.size) : PAGE;
    // and the last row loaded, so new mail on top does not push rows off the end
    const keep = quiet && !S.filter.unread ? [S.sel && S.rows.some((x) => x.id === S.sel) ? S.sel : null, S.rows.at(-1)?.id].filter(Boolean) : [];
    // people and files come at the same time as the mail, and show with it: nothing jumps in later
    const findsJob = S.query || S.person ? loadFinds().then((v) => ({ v }), (e) => ({ e })) : Promise.resolve({ v: null });
    let rows = [], more = true, offset = 0, unfetched = false, stamp = null;
    const have = new Set();
    while (more && (rows.length < want || (keep.some((id) => !have.has(id)) && rows.length < want + MAX_PAGE))) {
      const r = await fetchRows(offset, Math.min(MAX_PAGE, Math.max(PAGE, want - rows.length)));
      if (seq !== listSeq) return;
      stamp = !offset && !hidden.size ? r.inbox_stamp : null;
      if (!offset) unfetched = r.fetched === false;
      offset += r.rows.length;
      for (const x of r.rows) if (!have.has(x.id)) { have.add(x.id); rows.push(x); }
      more = !!r.more && r.rows.length > 0;
    }
    if (seq !== listSeq) return;
    const found = await findsJob;
    if (seq !== listSeq) return;
    if (found.e) throw found.e;
    S.loading = false;
    rows = rows.filter((x) => !hidden.has(x.id));
    // with "unread" on, the mail being read stays in the list until another one is opened
    if (quiet && S.filter.unread && filterOn()) {
      const cur = S.rows.find((x) => x.id === S.sel);
      if (cur && !rows.some((x) => x.id === cur.id)) {
        const at = rows.findIndex((x) => x.ts < cur.ts);
        rows.splice(at < 0 ? rows.length : at, 0, cur);
      }
    }
    inboxStamp = hidden.size ? null : stamp;
    if (quiet && JSON.stringify(rows) === JSON.stringify(S.rows) && more === S.more && unfetched === S.unfetched && JSON.stringify(found.v) === JSON.stringify(S.finds)) return;
    S.rows = rows; S.more = more; S.finds = found.v; S.unfetched = unfetched;
    renderRows();                       // a refresh keeps the row under the eye in place (renderRows)
    if (!quiet) $("#rows").scrollTop = 0;
  } catch (e) { if (seq === listSeq && S.loading) { S.loading = false; renderRows(); } if (!quiet) fail(e); }
  finally {
    if (refreshAt === seq) refreshAt = 0;
    // the end of the list was reached while the refresh was on its way: the next page comes now
    if (seq === listSeq && moreLater) { moreLater = false; loadMore(); }
  }
}

// the next page, when the list is scrolled near its end; a page for an older list (another folder, another
// search) is dropped, and during a refresh it waits for it
let moreLater = false;
async function loadMore() {
  if (filesPaged()) return moreFiles();
  if (!S.more || S.loadingMore || S.loading) return;
  if (refreshing()) { moreLater = true; return; }
  const seq = listSeq;
  S.loadingMore = true;
  const job = (async () => {
    try {
      const r = await fetchRows(S.rows.length + hidden.size, PAGE);
      if (seq !== listSeq) return;
      const have = new Set(S.rows.map((x) => x.id));
      const add = r.rows.filter((x) => !have.has(x.id) && !hidden.has(x.id));
      inboxStamp = null;
      S.rows.push(...add);
      S.more = !!r.more && r.rows.length > 0;
      appendRows(add);
    } catch (e) { if (seq === listSeq) fail(e); }
  })();
  moreJob = job;
  try { await job; } finally { S.loadingMore = false; if (moreJob === job) moreJob = null; }
}
// the newest loadList is a quiet refresh still on its way
let refreshAt = 0;
const refreshing = () => refreshAt !== 0 && refreshAt === listSeq;

function markRow(id, patch) {
  inboxStamp = null;
  const r = S.rows.find((x) => x.id === id);
  if (r) Object.assign(r, patch);
  const tr = S.thread?.rows.find((x) => x.id === id);
  if (tr) Object.assign(tr, patch);
  const node = $(`.row[data-id="${CSS.escape(id)}"]`);
  if (!node || !r) return;
  if ("flagged" in patch) setStar(node, r.flagged);
  else if ("unread" in patch) { node.classList.toggle("unread", patch.unread); syncWelcome(); }
}

// ---------------------------------------------------------------- several mails at once

const isSel = (id) => (S.multi.size > 1 ? S.multi.has(id) : id === S.sel);
function syncSel() {
  let prev = null;
  const joined = [];
  for (const n of $$("#rows .row")) {
    const on = isSel(n.dataset.id);
    if (on && S.multi.size > 1 && !n.classList.contains("on") && n._h) joined.push(n);
    n.classList.toggle("on", on);
    prev?.classList.toggle("on-next", on);
    prev = n;
  }
  prev?.classList.remove("on-next");
  joinRows(joined);
}
// a row that joins a selection of several: its grey grows out from inside the row to the block's edges, with the
// corners it shares with a selected neighbour already square, so the rows read as merging into one block
function joinRows(nodes) {
  if (REDUCED.matches || nodes.length > 40) return;
  for (const n of nodes) {
    const up = n.previousElementSibling?.classList.contains("on"), down = n.classList.contains("on-next");
    const r = (a, b) => `${a ? 0 : 9}px ${a ? 0 : 9}px ${b ? 0 : 9}px ${b ? 0 : 9}px`;
    n.animate([{ clipPath: `inset(${up ? 0 : 5}px 5px ${down ? 0 : 5}px 5px round ${r(up, down)})` },
      { clipPath: `inset(0px 0px 0px 0px round ${r(up, down)})` }], { duration: 180, easing: "cubic-bezier(.2, .8, .2, 1)" });
  }
}
// the mail E, # and V (and their toolbar buttons) move: the row selected in the list, not an older message of
// its conversation that was opened in the pane
const moveId = () => (S.sel && S.thread?.rows.some((x) => x.id === S.sel) ? S.sel : S.focus || S.sel);
// the mails the next action works on: the selection, or the open mail
function targets() {
  if (S.multi.size > 1) return [...S.multi];
  const id = S.focus || S.sel;
  return id ? [id] : [];
}
const rowOf = (id) => S.rows.find((x) => x.id === id) || S.thread?.rows.find((x) => x.id === id);
async function pickRow(id, e) {
  if (!(isMod(e) || e.shiftKey)) return selectRow(id);
  if (S.compose && !(await leaveCompose())) return;
  if (e.shiftKey && (S.anchor || S.sel)) {
    const ids = S.rows.map((x) => x.id);
    let a = ids.indexOf(S.anchor || S.sel), b = ids.indexOf(id);
    if (a < 0) a = b;
    const range = ids.slice(Math.min(a, b), Math.max(a, b) + 1);
    S.multi = new Set(isMod(e) ? [...S.multi, ...range] : range);
  } else {
    if (!S.multi.size && S.sel) S.multi.add(S.sel);
    if (S.multi.has(id)) S.multi.delete(id); else S.multi.add(id);
    S.anchor = id;
  }
  if (S.multi.size === 1) return selectRow([...S.multi][0]);
  if (!S.multi.size) { S.sel = null; syncSel(); return showEmpty(); }
  showMulti();
}
function selectAll() {
  if (!S.rows.length || S.folder === "scheduled") return;
  S.multi = new Set(S.rows.map((x) => x.id));
  if (S.multi.size === 1) return selectRow(S.rows[0].id);
  showMulti();
}
function clearMulti() {
  if (S.multi.size < 2) return false;
  const keep = S.sel && S.multi.has(S.sel) ? S.sel : [...S.multi][0];
  S.multi.clear();
  selectRow(keep);
  return true;
}
function showMulti() {
  S.thread = null; S.focus = null; S.sched = null;
  threadSeq++; schedSeq++;
  syncSel();
  const ids = [...S.multi], rows = ids.map(rowOf).filter(Boolean);
  const anyUnread = rows.some((r) => r.unread), allFlagged = rows.length && rows.every((r) => r.flagged);
  const inTrash = rows.length && rows.every((r) => r.folder === "trash");
  const inJunk = rows.length && rows.every((r) => r.folder === "junk");
  // moves first, as equal buttons on one line; the marks on their own line below, in the same button box (#214)
  const b = (ic, label, run, key, cls = "btn") => el("button", { class: cls, onclick: run, "data-tip": key ? "" : null, "data-key": key,
    html: icon(ic, "small") + `<span>${esc(label)}</span>` });
  const acts = el("div", { class: "multi-acts" },
    el("div", { class: "multi-moves" },
      inTrash || inJunk ? b("inbox", backLabel(inJunk ? "junk" : "trash"), () => moveMail(ids, "inbox")) : b("archive", t("archive_it"), () => moveMail(ids, "archive"), "E"),
      inTrash ? null : b("trash-2", t("trash_it"), () => moveMail(ids, "trash"), "#"),
      b("folder-input", t("move_to"), (e) => moveMenu(e.currentTarget, ids), "V"),
      b("tag", t("label_it"), (e) => labelMenu(e.currentTarget, ids), "L")),
    el("div", { class: "multi-marks" },
      b(anyUnread ? "mail-open" : "mail", anyUnread ? t("read") : t("unread"), () => markMail(ids, "seen", anyUnread), "U"),
      b(allFlagged ? "star-off" : "star", allFlagged ? t("unflag") : t("flag"), () => markMail(ids, "flagged", !allFlagged), "S")));
  const title = t("n_selected", ids.length), cards = Math.min(3, ids.length);
  const was = $("#pane > .multi:not(.pane-ghost)");
  if (was) {
    // more or fewer selected: the count ticks and a card joins or leaves the stack; the rest stays
    const h2 = $("h2", was), stack = $(".multi-stack", was);
    if (h2.textContent !== title) {
      const up = ids.length > (parseInt(h2.dataset.n, 10) || 0);
      h2.textContent = title; h2.dataset.n = ids.length;
      if (!REDUCED.matches) h2.animate([{ opacity: 0.2, transform: `translateY(${up ? 5 : -5}px)` }, { opacity: 1, transform: "none" }], { duration: 200, easing: "cubic-bezier(.2, .8, .2, 1)" });
    }
    for (let k = stack.children.length; k < cards; k++) stack.prepend(el("span", { class: "multi-card", style: `--k:${k}` }));
    while (stack.children.length > cards) stack.firstElementChild.remove();
    $(".multi-acts", was).replaceWith(acts);
  } else {
    const box = selectionView({ count: ids.length, title });
    box.append(acts);
    swapPane(box);
  }
  fitMoves();
  renderToolbar();
}
// the three move buttons stand side by side, all as wide as the widest; when the pane is too narrow for that line
// in this language they stand one above the other, full width
function fitMoves() {
  const box = $("#pane > .multi:not(.pane-ghost)"), moves = box && $(".multi-moves", box);
  if (!moves) return;
  moves.classList.remove("stack");
  moves.style.width = "max-content";
  const w = moves.offsetWidth;
  moves.style.width = "";
  moves.classList.toggle("stack", w > box.clientWidth - 48);
}
new ResizeObserver(() => fitMoves()).observe($("#pane"));
// the reading pane changes between one mail and several selected: the old view fades and draws back a little
// while the new one comes in (only the fade with reduced motion). The old view keeps its place in the page (an
// open mail's frames would load again if they were moved) and goes once it has faded.
function swapPane(node) {
  const pane = $("#pane"), old = [...pane.children].find((n) => !n.classList.contains("pane-ghost"));
  const kind = (n) => (n?.classList.contains("multi") ? "multi" : n?.classList.contains("doc") ? "doc" : null);
  const a = kind(old), b = kind(node);
  if (!a || !b || a === b) { pane.replaceChildren(node); return; }
  const top = pane.scrollTop;
  for (const g of $$(":scope > .pane-ghost", pane)) g.remove();
  old.classList.add("pane-ghost");
  old.style.top = -top + "px";
  old.style.transformOrigin = `50% ${top + pane.clientHeight / 2}px`;
  pane.insertBefore(node, old);
  pane.scrollTop = 0;
  old.animate(REDUCED.matches ? [{ opacity: 1 }, { opacity: 0 }] : [{ opacity: 1, transform: "none" }, { opacity: 0, transform: "scale(.97)" }],
    { duration: 180, easing: "cubic-bezier(.4, 0, .2, 1)", fill: "forwards" }).finished.then(() => old.remove(), () => old.remove());
}

// read / unread and flags, for one mail or many
async function markMail(ids, flag, on) {
  if (!ids.length) return;
  const key = flag === "seen" ? "unread" : "flagged", val = flag === "seen" ? !on : on;
  const before = ids.map((id) => [id, rowOf(id)?.[key]]);
  ids.forEach((id) => markRow(id, { [key]: val }));
  if (S.multi.size > 1) showMulti(); else renderToolbar();
  if (key === "flagged" && (ids.includes(S.sel) || S.multi.size > 1)) popToolStar(val);   // only the star that changed
  try {
    await api("mark", { ids, flag, on });
    refreshCounts();
    if (S.folder === "flagged" && flag === "flagged" && !on) loadList({ quiet: true });
  } catch (e) {
    before.forEach(([id, v]) => markRow(id, { [key]: v }));
    if (S.multi.size > 1) showMulti(); else renderToolbar();
    fail(e);
  }
}
function popToolStar(on) {
  const i = $('#tools .icon-btn[data-key="S"] .i');
  if (!i || REDUCED.matches) return;
  i.animate([{ opacity: .4, transform: "scale(.85)" }, { opacity: 1, transform: "none" }], { duration: 160, easing: "ease-out" });
}
function toggleFlag() {
  const ids = targets(), rows = ids.map(rowOf).filter(Boolean);
  if (rows.length) markMail(ids, "flagged", !rows.every((r) => r.flagged));
}

async function openFolder(key) {
  if (!(await leaveCompose())) return;
  S.folder = key; S.query = ""; $("#search").value = ""; syncSearchUI();
  S.scope = "all"; S.person = null; S.personFiles = false; S.finds = null; drawScopes();
  S.filter = {};
  S.sel = null; S.rows = []; S.more = false; S.loading = true;
  renderNav(); renderRows(); showEmpty();
  await loadList();
}

$("#rows").addEventListener("click", async (e) => {
  const row = e.target.closest(".row");
  if (!row) return;
  const act = e.target.closest("[data-act]");
  if (act) {
    e.stopPropagation();
    if (act.dataset.act === "unschedule") return dontSend(S.rows.find((x) => x.id === row.dataset.id));
    const id = row.dataset.id;
    const ids = S.multi.size > 1 && S.multi.has(id) ? [...S.multi] : [id];
    if (act.dataset.act === "star") return markMail(ids, "flagged", !rowOf(id)?.flagged);
    return moveMail(S.multi.size > 1 && S.multi.has(id) ? [...S.multi] : [id], act.dataset.act);
  }
  pickRow(row.dataset.id, e);
});
// right-click on a row: the actions of the toolbar, for that row (or the selection it is part of)
$("#rows").addEventListener("contextmenu", (e) => {
  const row = e.target.closest(".row");
  if (!row) return;
  e.preventDefault();
  const id = row.dataset.id, at = atPoint(e);
  const ids = S.multi.size > 1 && S.multi.has(id) ? [...S.multi] : [id];
  // the menu is about this row; it is not opened (that would mark it read and close a mail being written)
  const mark = () => { if (!isSel(id)) row.classList.add("ctx"); };
  const rows = ids.map(rowOf).filter(Boolean);
  if (!rows.length) return;
  const one = rows.length === 1 ? rows[0] : null;
  if (one?.sched) { menu(at, [{ icon: "calendar-x", label: t("dont_send"), run: () => dontSend(one) }]); return mark(); }
  const items = [];
  if (one && one.folder !== "drafts") items.push(
    { icon: "reply", label: t("reply"), key: "R", run: () => openCompose({ mode: "reply", id }) },
    { icon: "reply-all", label: t("replyall"), key: "A", run: () => openCompose({ mode: "replyall", id }) },
    { icon: "forward", label: t("forward"), key: "F", run: () => openCompose({ mode: "forward", id }) }, "-");
  const anyUnread = rows.some((x) => x.unread), allFlagged = rows.every((x) => x.flagged);
  const back = rows.every((x) => x.folder === "trash") ? "trash" : rows.every((x) => x.folder === "junk") ? "junk" : null;
  items.push(
    { icon: anyUnread ? "mail-open" : "mail", label: anyUnread ? t("read") : t("unread"), key: "U", run: () => markMail(ids, "seen", anyUnread) },
    { icon: allFlagged ? "star-off" : "star", label: allFlagged ? t("unflag") : t("flag"), key: "S", run: () => markMail(ids, "flagged", !allFlagged) }, "-",
    back ? { icon: "inbox", label: backLabel(back), run: () => moveMail(ids, "inbox") }
      : { icon: "archive", label: t("archive_it"), key: "E", run: () => moveMail(ids, "archive") });
  if (back !== "trash") items.push({ icon: "trash-2", label: t("trash_it"), key: "#", run: () => moveMail(ids, "trash") });
  items.push({ icon: "folder-input", label: t("move_to"), key: "V", run: () => moveMenu(at, ids) },
    { icon: "tag", label: t("label_it"), key: "L", run: () => labelMenu(at, ids) });
  menu(at, items);
  mark();
});
// a Shift-click picks a range, not text
$("#rows").addEventListener("mousedown", (e) => { if (e.shiftKey && e.target.closest(".row")) e.preventDefault(); });
// near the bottom, the next page loads; checked once per frame, not on every scroll event
let scrollTick = 0;
$("#rows").addEventListener("scroll", () => {
  if (scrollTick) return;
  scrollTick = requestAnimationFrame(() => {
    scrollTick = 0;
    const b = $("#rows");
    if (b.scrollTop + b.clientHeight > b.scrollHeight - 600) loadMore();
  });
}, { passive: true });
$("#rows").addEventListener("dragstart", (e) => {
  const row = e.target.closest(".row");
  if (!row) return;
  const id = row.dataset.id;
  e.dataTransfer.setData("x-glintmail/ids", JSON.stringify(S.multi.size > 1 && S.multi.has(id) ? [...S.multi] : [id]));
  e.dataTransfer.effectAllowed = "move";
});

async function selectRow(id, { keepFocus = false, q = null } = {}) {
  if (S.compose && !(await leaveCompose())) return;
  S.sel = id; S.anchor = id; S.multi.clear();
  syncSel();
  const node = $(`.row[data-id="${CSS.escape(id)}"]`);
  node?.scrollIntoView({ block: "nearest" });
  if (!keepFocus) $("#rows").focus({ preventScroll: true });
  const r = S.rows.find((x) => x.id === id);
  if (r && r.sched) return openScheduled(r);
  if (r && r.folder === "drafts") return openCompose({ mode: "draft", id });
  openThread(id, q);
}

function step(d) {
  if (!S.rows.length) return;
  if (d < 0 && S.sel === S.rows[0].id && focusFind(-1)) return;
  let k = S.rows.findIndex((x) => x.id === S.sel);
  k = k < 0 ? 0 : Math.max(0, Math.min(S.rows.length - 1, k + d));
  selectRow(S.rows[k].id);
}

// "Move to…": the inbox, the server's other folders, and junk
// where mail can go: Inbox, the owner's folders nested as in the sidebar (the ones used last on top when
// there are many), Junk, a new folder; a box on top finds one by name
function moveMenu(anchor, ids) {
  if (!anchor || !ids.length) return;
  const from = new Set(ids.map((i) => rowOf(i)?.folder));
  const here = (key) => from.size === 1 && from.has(key);
  const go = (key) => { noteRecent(key); moveMail(ids, key); };
  const own = ownFolders(), hasJunk = S.boot.folders.some((f) => f.key === "junk");
  const entry = (key) => key === "inbox" ? { key, label: t("inbox"), icon: "inbox", run: () => go(key) }
    : { key, label: t("junk"), icon: "archive-x", run: () => go(key) };
  const tree = [];
  if (!here("inbox")) tree.push(entry("inbox"));
  for (const f of own) tree.push({ key: f.key, label: f.label, depth: f.depth, where: whereOf(f, own), off: here(f.key), run: () => go(f.key) });
  const recent = own.length > 5 ? (PREFS.folder_recent || []).filter((k) => !here(k) && (k === "inbox" || (k === "junk" && hasJunk) || own.some((f) => f.key === k)))
    .slice(0, 3).map((k) => { const f = own.find((x) => x.key === k); return f ? { key: k, label: f.label, where: whereOf(f, own), run: () => go(k) } : entry(k); }) : [];
  const items = [...recent, ...(recent.length ? ["-"] : []), ...tree];
  if (hasJunk && !here("junk")) items.push(...(items.length ? ["-"] : []), entry("junk"));
  if (items.length) items.push("-");
  items.push({ key: "@new", icon: "folder-plus", label: t("new_folder"), find: false, run: () => newFolder(go) });
  pickMenu(anchor, items, { make: (name) => newFolder(go, null, name) });
}
const moveKey = (ids) => moveMenu($('#tools .icon-btn[data-key="V"]:not(:disabled)'), ids);

// Moves wait a few seconds so Undo is free; until then the rows are only hidden.
const hidden = new Set();
const pendingMoves = new Set();
function moveMail(ids, to) {
  if (!ids.length) return;
  // the pane changes only when what it shows moved: the open mail's own row, or the several selected ones. The
  // next mail is the one beside the open row (or beside the moved block). Another mail of the open conversation
  // that moved only leaves the conversation; mails moved outside a selection of several leave the selection.
  const sel = S.sel, many = S.multi.size > 1;
  const allSel = many && ids.every((i) => S.multi.has(i));
  const rest = many && !allSel ? [...S.multi].filter((i) => !ids.includes(i)) : null;
  const wasSel = allSel || (!many && ids.includes(sel));
  const next = wasSel ? nextAfter(S.rows, ids, allSel ? null : sel) : null;
  S.multi.clear();
  ids.forEach((i) => hidden.add(i));
  S.rows = S.rows.filter((x) => !ids.includes(x.id));
  shownIds = new Set(S.rows.map((x) => x.id));
  const gone = ids.map((i) => $(`.row[data-id="${CSS.escape(i)}"]`));
  foldRows(gone).then(() => { gone.forEach((n) => n?.remove()); if (!S.rows.length) renderRows(); });
  let leftThread = false;
  if (wasSel) { if (next) selectRow(next); else { S.sel = null; syncSel(); showEmpty(); } }
  else if (rest) { S.multi = new Set(rest); if (rest.length > 1) showMulti(); else if (rest.length) selectRow(rest[0]); else { S.sel = null; syncSel(); showEmpty(); } }
  else if (S.thread && ids.some((i) => S.thread.rows.some((r) => r.id === i))) {
    leftThread = true;
    S.thread.rows = S.thread.rows.filter((r) => !ids.includes(r.id));
    if (ids.includes(S.focus)) S.focus = sel;
    for (const n of $$("#pane > .doc:not(.pane-ghost) > .msg").filter((x) => ids.includes(x.dataset.id))) {
      if (REDUCED.matches) { n.remove(); continue; }
      n.style.overflow = "hidden";
      n.animate([{ height: n.offsetHeight + "px", opacity: 1 }, { height: "0px", opacity: 0, marginTop: "0px", marginBottom: "0px", paddingTop: "0px", paddingBottom: "0px" }],
        { duration: 260, easing: SMOOTH, fill: "forwards" }).finished.then(() => n.remove(), () => n.remove());
    }
    renderToolbar();
  }
  const job = { ids, to, done: false };
  const unhide = () => { ids.forEach((i) => hidden.delete(i)); pendingMoves.delete(job); };
  job.commit = async () => {
    if (job.done) return;
    job.done = true; clearTimeout(job.timer);
    // the server's answer names the move, so Cmd+Z can still bring it back later (undoMove)
    job.sent = api("move", { ids, to }).then((r) => { job.token = r?.undo; refreshCounts(); }, fail);
    await job.sent;
    unhide(); loadList({ quiet: true });
  };
  job.timer = setTimeout(job.commit, 5000);
  pendingMoves.add(job);
  job.undo = async () => {
    if (job.done) return;
    job.done = true; clearTimeout(job.timer); unhide();
    await loadList({ quiet: true });
    if (wasSel && sel && S.rows.some((x) => x.id === sel)) selectRow(sel);
    else if (leftThread && S.sel === sel && S.thread) openThread(sel);
  };
  UNDO.push(job);
  if (UNDO.length > 10) UNDO.shift();
  job.toast = toast(to === "archive" ? t("archived") : to === "trash" ? t("trashed") : to === "inbox" ? t("restored") : t("moved_to", folderName(to)), {
    icon: to === "archive" ? "archive" : to === "trash" ? "trash-2" : to === "inbox" ? "inbox" : "folder-input", ms: 5000,
    action: { label: t("undo"), run: () => { UNDO.splice(UNDO.indexOf(job) >>> 0, 1); job.undo(); } },
  });
}
// Cmd+Z (Ctrl+Z): the last move. While it waits it is called off; once on the server it is moved back.
const UNDO = [];                // the last 10 moves, newest last
async function undoMove() {
  const job = UNDO.pop();
  if (!job) return toast(t("nothing_undo"), { id: "undo" });
  if (!job.done) { job.toast?.close(); return job.undo(); }
  await job.sent;
  if (!job.token) return toast(t("nothing_undo"), { id: "undo" });
  try { await api("unmove", { token: job.token }); } catch (e) { return fail(e); }
  toast(t("moved_back"), { id: "undo" });
  refreshCounts();
  loadList({ quiet: true });
}
// The window is closing: send the waiting moves now.
window.addEventListener("pagehide", () => {
  for (const job of pendingMoves) {
    if (job.done) continue;
    job.done = true;
    fetch("/api/move", { method: "POST", keepalive: true, headers: { "X-Token": TOKEN, "Content-Type": "application/json" }, body: JSON.stringify({ ids: job.ids, to: job.to }) });
  }
});

function toggleUnread() {
  const ids = targets(), rows = ids.map(rowOf).filter(Boolean);
  if (rows.length) markMail(ids, "seen", rows.some((r) => r.unread));
}

// ---------------------------------------------------------------- search

let searchTimer = null;
// Search is a panel over the window (openSearch below, #228). The list itself is searched only for a label, a
// sender or "Show in list"; its header then holds those words, and a click on them opens the panel with them.
// Closing plays the shrink (style.css) before the box goes.
let searchShut = 0;
function showSearch(on) {
  const head = $(".list-head");
  if (on) { clearTimeout(searchShut); searchShut = 0; head.classList.remove("closing"); head.classList.add("searching"); return; }
  if (!head.classList.contains("searching") || searchShut) return;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return head.classList.remove("searching");
  head.classList.add("closing");
  searchShut = setTimeout(() => { searchShut = 0; head.classList.remove("searching", "closing"); }, 160);
}
function syncSearchUI() {
  if (dragFocus.held) return;         // a column is being dragged: the search stays as it is
  const v = $("#search").value;
  $("#search-clear").hidden = !v;
  showSearch(!!v);
}
function clearSearch() { $("#search").value = ""; onSearch(true); $("#rows").focus({ preventScroll: true }); }
$("#search-btn").innerHTML = icon("search");
$("#search-btn").addEventListener("click", () => openSearch());
$("#search").placeholder = t("search");
$("#search-clear").innerHTML = icon("x");
$("#search-clear").addEventListener("click", clearSearch);
$("#search").addEventListener("click", () => openSearch(S.query));
$("#search").addEventListener("keydown", (e) => {
  if (K.isIME(e)) return;
  if (e.key === "Enter") { e.preventDefault(); openSearch(S.query); }
  else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); if (S.person) closePerson(); else clearSearch(); }
});
let searchRun = null;         // the search on its way: [query, promise]
function runSearch() {
  clearTimeout(searchTimer);
  const q = $("#search").value.trim();
  if (q === S.query) return searchRun && searchRun[0] === q ? searchRun[1] : Promise.resolve();
  S.query = q;
  S.person = null; S.personFiles = false;
  if (!q) { S.scope = "all"; S.finds = null; }      // the scope stays while the words change, and goes with the search
  drawScopes();
  renderNav();
  const job = [q, loadList().finally(() => { if (searchRun === job) searchRun = null; })];
  searchRun = job;
  markOpen();
  return job[1];
}
function onSearch(now = false) {
  syncSearchUI();
  clearTimeout(searchTimer);
  searchTimer = setTimeout(runSearch, now ? 0 : 220);
}

// ---------------------------------------------------------------- people and files in search (#139)

// the scope row under the search box: All, Mail, People, Files; it shows only while searching
const SCOPES = ["all", "mail", "people", "files"];
let scopeBar = null, syncScopes = null;
function drawScopes() {
  if (!scopeBar) {
    scopeBar = el("div", { class: "scopes", role: "tablist", "aria-label": t("search") });
    $(".list-head").after(scopeBar);
    syncScopes = scopeView(scopeBar, SCOPES, MOD, setScope);
    // left and right move between the tabs, as in any tab row
    scopeBar.addEventListener("keydown", (e) => {
      if (K.isIME(e)) return;
      const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!d) return;
      e.preventDefault();
      const k = (SCOPES.indexOf(e.target.dataset.scope) + d + SCOPES.length) % SCOPES.length;
      setScope(SCOPES[k]);
      scopeBar.children[k].focus();
    });
  }
  scopeBar.hidden = !(S.query || S.person);
  if (scopeBar.hidden) return leadHeight();
  syncScopes(S.person ? "people" : S.scope, SCOPES.map((k) => t("scope_" + k)));
  leadHeight();
}
// the scope row pushes the list down: the empty reading pane's icon goes down with it, so the two empty icons
// stay on one line while searching too (#188)
function leadHeight() {
  $("#app").style.setProperty("--list-lead", (scopeBar && !scopeBar.hidden ? scopeBar.offsetHeight : 0) + "px");
}
function setScope(k) {
  if (!S.query && !S.person) return;
  if (k === S.scope && !S.person) return;
  S.scope = k; S.person = null; S.personFiles = false;
  S.rows = []; S.more = false; S.finds = null;
  drawScopes();
  loadList();
}

// what the search finds besides mail: up to 3 people and 4 files in All, all of one kind in its scope,
// or the person's files in a person's view
const loadFinds = () => findsFor(S);
async function findsFor({ query, scope, person, personFiles }) {
  if (person) {
    const f = await api("search_files", { q: "", who: person.addr, limit: personFiles ? 100 : 4 });
    return { people: [], files: f.rows, filesMore: f.more };
  }
  if (!query || scope === "mail") return null;
  const [p, f] = await Promise.all([
    scope === "files" ? null : api("search_people", { q: query, limit: scope === "people" ? 100 : 3 }),
    scope === "people" ? null : api("search_files", { q: query, limit: scope === "files" ? 100 : 4 }),
  ]);
  return { people: p?.rows || [], peopleMore: !!p?.more, files: f?.rows || [], filesMore: !!f?.more };
}
// the Files scope (or a person's files) gives the next 100 when the list is scrolled to its end
const filesPaged = () => !!S.finds?.filesMore && (S.person ? S.personFiles : S.query && S.scope === "files");
let filesBusy = false;
async function moreFiles() {
  const f = S.finds, seq = listSeq;
  if (filesBusy) return;
  filesBusy = true;
  try {
    const r = await api("search_files", S.person ? { q: "", who: S.person.addr, limit: 100, offset: f.files.length }
      : { q: S.query, limit: 100, offset: f.files.length });
    if (seq !== listSeq || f !== S.finds) return;
    f.files.push(...r.rows);
    f.filesMore = r.more;
    renderRows();
  } catch (e) { fail(e); } finally { filesBusy = false; }
}

const listHl = hl;
const findHead = (label, more) => el("div", { class: "find-head" }, el("span", {}, label),
  more ? el("button", { class: "link-btn", onclick: more }, t("show_all")) : null);
function findsNode() {
  const f = S.finds;
  if (!f || !(S.query || S.person)) return null;
  const box = el("div", { class: "finds" });
  if (S.person) {
    box.append(personCard(S.person));
    if (f.files.length) {
      if (!S.personFiles) box.append(findHead(t("scope_files"), f.filesMore ? () => { S.personFiles = true; loadList(); } : null));
      box.append(...f.files.map(fileRow));
    }
    if (!S.personFiles && S.rows.length) box.append(findHead(t("scope_mail")));
  } else {
    const all = S.scope === "all";
    if (f.people.length) {
      if (all) box.append(findHead(t("scope_people"), f.peopleMore ? () => setScope("people") : null));
      box.append(...f.people.map(personRow));
    }
    if (f.files.length) {
      if (all) box.append(findHead(t("scope_files"), f.filesMore ? () => setScope("files") : null));
      box.append(...f.files.map(fileRow));
    }
    if (!box.childElementCount) return null;
    if (all && S.rows.length) box.append(findHead(t("scope_mail"), () => setScope("mail")));
  }
  box._sig = JSON.stringify([S.query, S.scope, S.person, S.personFiles, f, S.rows.length > 0, LANG]);
  return box;
}

// inPanel ({ open, hl }): the same row in the search panel, with its own words marked and its own way to open
function personRow(p, _k, _all, inPanel) {
  const hl = inPanel?.hl || listHl;
  return el("div", { class: "find-row", role: "button", tabindex: "-1", onclick: () => (inPanel ? inPanel.open() : openPerson(p)),
    oncontextmenu: (e) => { e.preventDefault(); if (!inPanel) personMenu(atPoint(e), p); } },
  el("div", { class: "avatar" }, initials(p)),
  el("div", { class: "find-text" }, el("div", { class: "find-name", dir: "auto", html: hl(p.name || p.addr) }),
    p.name ? el("div", { class: "find-sub", html: hl(p.addr) }) : null),
  el("div", { class: "find-meta" }, el("span", {}, p.mails === 1 ? t("mails_1") : t("mails_n", p.mails)), el("span", {}, shortTime(p.last))));
}
function personMenu(at, p) {
  menu(at, [
    { icon: "square-pen", label: t("write_to"), run: () => openCompose({ mode: "new", to: [{ name: p.name, addr: p.addr }] }) },
    { icon: "copy", label: t("copy_addr"), run: () => copyText(p.addr) },
    { icon: "search", label: t("search_from"), run: () => { S.person = null; S.scope = "mail"; $("#search").value = "from:" + p.addr; onSearch(true); } },
  ]);
}
function personCard(p) {
  return el("div", { class: "person-card" },
    iconBtn("arrow-left", t("back"), closePerson, { key: "Esc" }),
    el("div", { class: "avatar" }, initials(p)),
    el("div", { class: "find-text" }, el("div", { class: "find-name", dir: "auto" }, p.name || p.addr), p.name ? el("div", { class: "find-sub" }, p.addr) : null),
    el("div", { class: "person-acts" },
      iconBtn("square-pen", t("write_to"), () => openCompose({ mode: "new", to: [{ name: p.name, addr: p.addr }] })),
      iconBtn("copy", t("copy_addr"), () => copyText(p.addr))));
}
// a person's view: who they are, their files, then all mail from or to them
function openPerson(p) {
  S.person = p; S.personFiles = false;
  S.rows = []; S.more = false; S.finds = null;
  drawScopes();
  loadList().then(() => { if (S.person === p) $(".person-card .icon-btn", $("#rows"))?.focus({ preventScroll: true }); });
}
function closePerson() {
  if (!S.person) return;
  if (S.personFiles) S.personFiles = false;
  else S.person = null;
  S.rows = []; S.more = false; S.finds = null;
  drawScopes();
  loadList().then(() => focusFind(0) || $("#rows").focus());
}

function fileRow(f, _k, _all, inPanel) {
  const hl = inPanel?.hl || listHl, show = () => (inPanel ? inPanel.open() : showFile(f));
  const act = (ic, tip, run) => iconBtn(ic, tip, (e) => { e.stopPropagation(); run(); }, { cls: "tiny" });
  return el("div", { class: "find-row file", role: "button", tabindex: "-1", title: f.name, onclick: show },
    el("div", fileTile(f.name)),
    el("div", { class: "find-text" }, el("div", { class: "find-name", dir: "auto", html: hl(f.name) }),
      el("div", { class: "find-sub", dir: "auto" }, [who(f.from), shortTime(f.ts), f.subject || t("no_subject")].filter(Boolean).join(" · "))),
    el("div", { class: "find-meta" }, f.size ? size(f.size) : ""),
    el("div", { class: "find-acts" }, act("external-link", t("open"), () => openFile(f)), act("download", t("download"), () => saveFile(f)),
      act("mail", t("show_mail"), show)));
}
// open and save as the reader does (api_attachment), without opening the mail; a program is never opened
async function openFile(f) {
  try {
    const r = await api("attachment", { id: f.id, i: f.i, name: f.name, action: "open" });
    if (r.program) toast(t("att_program", r.name), { error: true, ms: 10000, action: { label: t("show_in_folder"), run: () => api("attachment", { id: f.id, i: f.i, name: f.name, action: "show" }).catch(fail) } });
  } catch (e) { fail(e); }
}
async function saveFile(f) {
  try {
    const r = await api("attachment", { id: f.id, i: f.i, name: f.name, action: "save" });
    toast(t("saved_to") + " · " + r.name, { action: { label: t("show"), run: () => api("reveal", { path: r.path }).catch(fail) }, ms: 5000 });
  } catch (e) { fail(e); }
}
// the mail the file came with, opened with the file in view
let attWant = null;
const ATT_FOLD = 6, ATT_SHOWN = 4;     // more files than ATT_FOLD: show ATT_SHOWN until asked (#150)
async function showFile(f, q = null) {
  if (S.compose && !(await leaveCompose())) return;
  attWant = { id: f.id, name: f.name };
  if (S.rows.some((x) => x.id === f.id)) selectRow(f.id, { keepFocus: true, q });
  else { S.sel = null; syncSel(); openThread(f.id, q); }
}

// the keyboard among the people and files: up and down, Enter opens, Esc goes back
function focusFind(at) {
  const all = $$("#rows .find-row");
  const n = all.at(at);
  if (!n) return false;
  n.focus();
  n.scrollIntoView({ block: "nearest" });
  return true;
}
$("#rows").addEventListener("keydown", (e) => {
  const row = e.target.closest?.(".find-row");
  if (!row || K.isIME(e) || isMod(e) || e.altKey) return;
  const all = $$("#rows .find-row"), k = all.indexOf(row);
  if (e.key === "ArrowDown" || e.key === "j") {
    if (k < all.length - 1) focusFind(k + 1);
    else if (S.rows.length) selectRow(S.rows[0].id);
  } else if (e.key === "ArrowUp" || e.key === "k") {
    if (k > 0) focusFind(k - 1);
  } else if (e.key === "Enter") row.click();
  else if (e.key === "Escape") { if (S.person) closePerson(); else clearSearch(); }
  else return;
  e.preventDefault();
  e.stopPropagation();
});

// ---------------------------------------------------------------- the search panel (#228)

// Search opens over the window: words on top, what they find under them, in the same scopes as ever. The mailbox,
// the open mail and a mail being written stay as they are behind it until something is picked.
let SP = null;                  // the open panel
let lastSearch = { q: "", scope: "all" };      // reopened with the last words selected: Enter goes on, typing starts anew
function openSearch(q = lastSearch.q) {
  if (SP) { SP.input.focus(); SP.input.select(); return; }
  if ($("#layer .sheet") && layerOpen()) return;       // a dialog waits for its own answer first
  closeLayer();
  const back = document.activeElement, sel = getSelection();
  const range = back?.isContentEditable && sel.rangeCount ? sel.getRangeAt(0).cloneRange() : null;
  const node = searchPanel({ label: t("search"), clear: t("close_clear"), inList: t("show_in_list"), key: MOD + "↩", icon });
  const p = SP = { node, back, range, q: "", scope: lastSearch.scope, person: null, rows: [], finds: null, more: false, since: 0,
    at: 0, items: [], seq: 0, timer: 0, run: null, input: $("input", node), list: $(".sp-list", node), foot: $(".sp-foot", node) };
  const scopes = $(".scopes", node);
  p.syncScopes = scopeView(scopes, SCOPES, MOD, (k) => spScope(k));
  p.syncScopes(p.scope, SCOPES.map((k) => t("scope_" + k)));
  p.input.value = q;
  $("#layer").append(node);
  node.addEventListener("mousedown", (e) => { if (e.target === node) { e.preventDefault(); closeSearch(); } });
  // a press on a row or a button leaves the caret in the box
  $(".sp", node).addEventListener("mousedown", (e) => { if (e.target !== p.input) e.preventDefault(); });
  // while an input method still has letters open ("bao jia" before it becomes 报价) nothing is searched;
  // the search runs when the words are picked
  p.input.addEventListener("input", (e) => { if (e.isComposing) clearTimeout(p.timer); else spLater(); });
  p.input.addEventListener("compositionend", () => spLater());
  $(".sp-clear", node).addEventListener("click", () => { p.input.value = ""; spRun(); p.input.focus(); });
  $(".sp-all", node).addEventListener("click", spInList);
  p.list.addEventListener("scroll", () => { if (p.list.scrollTop + p.list.clientHeight > p.list.scrollHeight - 400) spMore(); }, { passive: true });
  // only a pointer that moves picks a row: rows that slide under a still one (new results, the arrows) do not
  p.list.addEventListener("mousemove", (e) => {
    const k = p.items.findIndex((x) => x.node === e.target.closest(".sp-item"));
    if (k >= 0 && k !== p.at) spAt(k, false);
  });
  node.addEventListener("keydown", (e) => { if (!K.isIME(e)) spKey(e); });
  p.input.focus({ preventScroll: true });
  p.input.select();
  spRun();
}
// keep: what was open before gets the focus, its caret and nothing else back
function closeSearch(keep = true) {
  const p = SP;
  if (!p) return;
  SP = null;
  clearTimeout(p.timer);
  leave(p.node, 160);
  if (!keep || !p.back?.isConnected) return;
  if (p.back === document.body) return p.input.blur();
  p.back.focus({ preventScroll: true });
  if (p.range) { const s = getSelection(); s.removeAllRanges(); s.addRange(p.range); }
}
function spKey(e) {
  const p = SP;
  if (!p) return;
  const done = () => { e.preventDefault(); e.stopPropagation(); };
  const inBox = e.target === p.input;
  if (e.key === "Escape") { done(); if (p.person) spPerson(null); else closeSearch(); }
  else if (isMod(e) && !e.altKey && !e.shiftKey && /^[1-4]$/.test(e.key)) { done(); spScope(SCOPES[+e.key - 1]); }
  else if (e.key === "Enter" && isMod(e)) { done(); spInList(); }
  else if (e.key === "Enter" && inBox) { done(); if (!e.repeat) spEnter(); }
  else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && !isMod(e) && !e.altKey) {
    done();
    p.input.focus({ preventScroll: true });
    if (p.items.length) spAt(Math.max(0, Math.min(p.items.length - 1, p.at + (e.key === "ArrowDown" ? 1 : -1))));
    if (p.at > p.items.length - 5) spMore();
  } else if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && e.target.dataset?.scope) {
    done();
    const all = $$(".scope", p.node);
    const n = all[(all.indexOf(e.target) + (e.key === "ArrowRight" ? 1 : -1) + all.length) % all.length];
    n.focus(); spScope(n.dataset.scope);
  } else if (e.key === "Tab") {         // Tab stays inside the panel
    const all = $$("input, button", p.node).filter((x) => x.offsetParent && x.tabIndex >= 0);
    const k = all.indexOf(document.activeElement), n = k + (e.shiftKey ? -1 : 1);
    if (n < 0 || n >= all.length) { done(); all.at(e.shiftKey ? -1 : 0)?.focus(); }
  }
}
function spLater() {
  clearTimeout(SP.timer);
  $(".sp-clear", SP.node).hidden = !SP.input.value;
  SP.timer = setTimeout(spRun, 220);
}
function spScope(k) {
  if (!SP || (SP.scope === k && !SP.person)) return;
  SP.scope = k; SP.person = null;
  spRun(true);
}
function spPerson(p) { SP.person = p; SP.input.focus({ preventScroll: true }); spRun(true); }
// one page of what the panel shows: the same calls the list makes, with the panel's own words
const spMail = (p, offset) => (p.person ? api("search", { q: "", who: p.person.addr, limit: PAGE, offset })
  : p.scope === "people" || p.scope === "files" ? Promise.resolve(NO_ROWS) : api("search", { q: p.q, limit: PAGE, offset }));
const spFinds = (p) => findsFor({ query: p.q, scope: p.scope, person: p.person, personFiles: false });
function spRun(force = false) {
  const p = SP;
  if (!p) return Promise.resolve();
  clearTimeout(p.timer); p.timer = 0;
  const q = p.input.value.trim();
  $(".sp-clear", p.node).hidden = !p.input.value;
  if (q === p.q && force !== true) return p.run || Promise.resolve();
  if (q !== p.q) p.person = null;
  p.q = q;
  lastSearch = { q, scope: p.scope };
  p.syncScopes(p.person ? "people" : p.scope, SCOPES.map((k) => t("scope_" + k)));
  const seq = ++p.seq;
  if (!q) { p.rows = []; p.finds = null; p.more = false; p.since = 0; p.run = null; spDraw(); return Promise.resolve(); }
  return p.run = (async () => {
    try {
      const [r, f] = await Promise.all([spMail(p, 0), spFinds(p)]);
      if (SP !== p || seq !== p.seq) return;
      p.rows = r.rows.filter((x) => !hidden.has(x.id)); p.got = r.rows.length; p.more = !!r.more; p.since = r.text_since || 0; p.finds = f;
      spDraw();
    } catch (e) { if (SP === p && seq === p.seq) fail(e); }
  })();
}
async function spMore() {
  const p = SP, seq = p?.seq;
  const files = p && !p.person && p.scope === "files" && p.finds?.filesMore;
  if (!p || p.busy || !(files || p.more)) return;
  p.busy = true;
  try {
    const n = p.items.length;
    if (files) {
      const r = await api("search_files", { q: p.q, limit: 100, offset: p.finds.files.length });
      if (SP !== p || seq !== p.seq) return;
      p.finds.files.push(...r.rows); p.finds.filesMore = r.more;
      for (const f of r.rows) spAdd(p, spFile(p, f));
    } else {
      const r = await spMail(p, p.got);
      if (SP !== p || seq !== p.seq) return;
      const have = new Set(p.rows.map((x) => x.id));
      const add = r.rows.filter((x) => !have.has(x.id) && !hidden.has(x.id));
      p.rows.push(...add); p.got += r.rows.length; p.more = !!r.more && r.rows.length > 0;
      for (const x of add) spAdd(p, spRow(p, x));
    }
    if (!n) spAt(0, false);
  } catch (e) { if (SP === p) { p.more = false; fail(e); } } finally { p.busy = false; }
}
// an item: { node, open }; the arrows walk the items, headings are passed over
function spAdd(p, item) {
  item.node.classList.add("sp-item");
  item.node.id = "sp-" + p.items.length;
  item.node.setAttribute("role", "option");
  p.items.push(item);
  p.list.append(item.node);
}
const spHl = (p) => { const re = p.person ? null : termsRe(searchTerms(p.q)); return (s) => hlText(s, re); };
function spRow(p, r) {
  const h = spHl(p), out = r.folder === "sent" || r.folder === "drafts";
  const name = out ? (r.to.length ? t("to_x", r.to.slice(0, 3).map(who).join(", ")) : t("draft")) : who(r.from);
  const open = () => spOpen(r);
  return { open, node: el("div", { class: "sp-row" + (r.unread ? " unread" : ""), onclick: open, html:
    `<span class="who" dir="auto">${h(name)}</span><span class="meta">${r.folder !== "inbox" ? `<span class="tag">${esc(folderName(r.folder))}</span>` : ""}` +
    `${r.atts.length ? icon("paperclip", "small") : ""}<span>${esc(shortTime(r.ts))}</span></span>` +
    `<span class="line" dir="auto"><span class="subj">${h(r.subject || t("no_subject"))}</span>${r.snippet ? `<span class="snip">${h(r.snippet)}</span>` : ""}</span>` }) };
}
function spFile(p, f) {
  const open = () => { const q = p.q; closeSearch(false); showFile(f, q); };
  return { open, node: fileRow(f, 0, null, { open, hl: spHl(p) }) };
}
function spWho(p, x) {
  const open = () => spPerson(x);
  return { open, node: personRow(x, 0, null, { open, hl: spHl(p) }) };
}
function spDraw() {
  const p = SP, f = p.finds, all = p.scope === "all" && !p.person;
  p.items = [];
  p.list.replaceChildren();
  p.list.scrollTop = 0;
  const some = p.rows.length || f?.people.length || f?.files.length;
  p.node.classList.toggle("blank", !p.q);
  const head = (k, more) => p.list.append(findHead(t("scope_" + k), more ? () => spScope(k) : null));
  if (p.person) p.list.append(el("div", { class: "person-card" }, iconBtn("arrow-left", t("back"), () => spPerson(null), { key: "Esc" }),
    el("div", { class: "avatar" }, initials(p.person)),
    el("div", { class: "find-text" }, el("div", { class: "find-name", dir: "auto" }, p.person.name || p.person.addr), p.person.name ? el("div", { class: "find-sub" }, p.person.addr) : null)));
  if (p.q && !some) p.list.append(el("div", { class: "rows-empty", html: icon("search", "big") + `<span>${esc(t("no_results"))}</span>` }));
  if (f?.people.length) { if (all) head("people", f.peopleMore); for (const x of f.people) spAdd(p, spWho(p, x)); }
  if (f?.files.length) { if (all || p.person) head("files", all && f.filesMore); for (const x of f.files) spAdd(p, spFile(p, x)); }
  if (p.rows.length && (all || p.person) && p.items.length) head("mail", all);
  for (const x of p.rows) spAdd(p, spRow(p, x));
  $(".sp-note", p.foot).textContent = p.since && !p.person ? t("text_since", fmt(p.since, { year: "numeric", month: "short", day: "numeric" })) : "";
  p.at = 0;
  spAt(0, false);
}
function spAt(k, show = true) {
  const p = SP;
  p.items[p.at]?.node.classList.remove("on");
  p.items[p.at]?.node.setAttribute("aria-selected", "false");
  p.at = k;
  const n = p.items[k]?.node;
  if (!n) return p.input.removeAttribute("aria-activedescendant");
  n.classList.add("on");
  n.setAttribute("aria-selected", "true");
  p.input.setAttribute("aria-activedescendant", n.id);
  if (!show) return;
  if (k === 0) p.list.scrollTop = 0; else n.scrollIntoView({ block: "nearest" });
}
// the words typed may not have been searched yet: wait for their results, never open what the old ones found
async function spEnter() {
  const p = SP, q = p.input.value.trim();
  await spRun();
  if (SP === p && p.q === q && p.input.value.trim() === q) p.items[p.at]?.open();
}
async function spOpen(r) {
  const q = SP.person ? null : SP.q;
  closeSearch(false);
  if (S.rows.some((x) => x.id === r.id)) return selectRow(r.id, { q });
  if (S.compose && !(await leaveCompose())) return;
  S.sel = null; S.multi.clear(); syncSel();
  if (r.folder === "drafts") return openCompose({ mode: "draft", id: r.id });
  openThread(r.id, q);
}
// the results as the mail list, where several can be picked, moved or labelled at once
async function spInList() {
  const p = SP, q = p.input.value.trim();
  if (!q) return;
  const { scope, person } = p;
  closeSearch(false);
  $("#search").value = q;
  syncSearchUI();
  S.scope = scope;
  if (S.query === q) { S.person = null; S.personFiles = false; drawScopes(); loadList(); } else runSearch();
  if (person) openPerson(person);
  $("#rows").focus({ preventScroll: true });
}

// ---------------------------------------------------------------- reader

function goBack() {
  if (S.compose) closeCompose();
  else { S.sel = null; syncSel(); showEmpty(); $("#rows").focus({ preventScroll: true }); }
}

// the empty reading pane: drawn like the list's "No mail here", an open-source line icon over one line of words,
// both on the lines of the list's (#188)
function showEmpty() {
  S.thread = null; S.focus = null; S.sched = null; S.multi.clear();
  threadSeq++; schedSeq++;            // a mail or a scheduled one still on its way stays out of the empty pane
  $("#pane").replaceChildren(welcome());
  renderToolbar();
}
// No mail open: a small line drawing (frontend/src/Welcome.svelte), with the unread pill when there is
// unread mail (#218)
function syncWelcome() { syncFilterUI(); }
function welcome() {
  const box = el("div", { class: "pane-empty welcome" });
  const view = mountWelcome(box);
  onRemoval(box, $("#pane"), () => view.dispose());
  return box;
}

function renderToolbar() {
  const tools = $("#tools"), end = $("#tools-end");
  const wasU = unreadState();
  tools.replaceChildren(); end.replaceChildren();
  queueMicrotask(() => easeUnread(wasU));
  $("#toolbar").classList.toggle("lined", $("#pane").scrollTop > 0);
  $("#app").classList.toggle("reading", !!(S.compose || S.sched || S.thread || S.multi.size > 1));
  tools.append(iconBtn("arrow-left", t("back"), goBack, { key: "Esc", cls: "back-btn" }));
  if (S.compose) {
    tools.append(
      iconBtn("send", t("send"), () => sendCompose(), { key: MOD + "↩", disabled: !!S.compose.busy, cls: "accent" }),
      iconBtn("calendar-clock", t("send_later"), (e) => laterMenu(e.currentTarget), { disabled: !!S.compose.busy }),
      el("span", { class: "sep" }),
      iconBtn("paperclip", t("attach"), () => pickFiles()),
      iconBtn("baseline", t("formatting"), toggleFmtBar, { cls: fmtBarOn() ? "on" : "" }),
      // discard sits with the other tools, not alone at the far edge
      el("span", { class: "sep" }),
      iconBtn("trash-2", t("discard"), () => discardCompose(), { disabled: !!S.compose.busy }),
    );
    end.append(el("span", { class: "compose-status", id: "compose-status" }, S.compose.status || ""));
    return;
  }
  if (S.sched) {
    const r = S.sched;
    tools.append(
      iconBtn("send", t("send_now"), () => sendNow(r), { cls: "accent" }),
      iconBtn("square-pen", t("edit"), () => editScheduled(r)),
    );
    end.append(iconBtn("calendar-x", t("dont_send"), () => dontSend(r)));
    return;
  }
  if (S.multi.size > 1) {
    const ids = [...S.multi], rows = ids.map(rowOf).filter(Boolean);
    const inTrash = rows.every((x) => x.folder === "trash"), anyUnread = rows.some((x) => x.unread), allFlagged = rows.every((x) => x.flagged);
    const inJunk = rows.every((x) => x.folder === "junk");
    tools.append(
      inTrash || inJunk ? iconBtn("inbox", backLabel(inJunk ? "junk" : "trash"), () => moveMail(ids, "inbox"))
        : iconBtn("archive", t("archive_it"), () => moveMail(ids, "archive"), { key: "E" }),
      iconBtn("trash-2", t("trash_it"), () => moveMail(ids, "trash"), { key: "#", disabled: inTrash }),
      iconBtn("folder-input", t("move_to"), (e) => moveMenu(e.currentTarget, ids), { key: "V" }),
      iconBtn("tag", t("label_it"), (e) => labelMenu(e.currentTarget, ids), { key: "L" }),
      iconBtn(anyUnread ? "mail-open" : "mail", anyUnread ? t("read") : t("unread"), toggleUnread, { key: "U", cls: anyUnread ? "" : "unread-mark" }),
      iconBtn("star", allFlagged ? t("unflag") : t("flag"), toggleFlag, { key: "S", cls: allFlagged ? "on fill" : "" }),
    );
    return;
  }
  const has = !!S.thread;
  if (!has) return;
  const id = S.focus || S.sel;
  const r = S.thread?.rows.find((x) => x.id === id);
  // moves act on the mail selected in the list (read and star on the message opened last)
  const mv = moveId(), rm = S.thread?.rows.find((x) => x.id === mv);
  const inTrash = rm?.folder === "trash", inJunk = rm?.folder === "junk";
  tools.append(
    inTrash || inJunk
      ? iconBtn("inbox", backLabel(rm.folder), () => moveMail([mv], "inbox"), { disabled: !has })
      : iconBtn("archive", t("archive_it"), () => moveMail([mv], "archive"), { key: "E", disabled: !has || rm?.folder === "archive" }),
    iconBtn("trash-2", t("trash_it"), () => moveMail([mv], "trash"), { key: "#", disabled: !has || inTrash }),
    iconBtn("folder-input", t("move_to"), (e) => moveMenu(e.currentTarget, [mv]), { key: "V", disabled: !has || !rm }),
    iconBtn("tag", t("label_it"), (e) => labelMenu(e.currentTarget, [mv]), { key: "L", disabled: !has || !rm }),
    iconBtn(r && r.unread ? "mail-open" : "mail", r && r.unread ? t("read") : t("unread"), toggleUnread, { key: "U", disabled: !has, cls: r && r.unread ? "" : "unread-mark" }),
    iconBtn("calendar-clock", t("reminders"), (e) => reminderMenu(e.currentTarget, id)),
    iconBtn("printer", t("print"), printMail, { key: MOD + "P", disabled: !has }),
    iconBtn("star", r?.flagged ? t("unflag") : t("flag"), toggleFlag, { key: "S", disabled: !has, cls: r?.flagged ? "on fill" : "" }),
  );
}

// "Mark as unread" carries a dot on the envelope's corner; "Mark as read" has none. When the button turns from one
// into the other, the new button starts as the old one looked and the dot (and the cut round it) grows or shrinks
// away, with the envelope settling, instead of the toolbar swapping it in one frame (style.css, group C1).
function unreadState() {
  const b = $('#tools .icon-btn[data-key="U"]');
  return b ? { dot: b.classList.contains("unread-mark"), multi: S.multi.size > 1, id: S.focus || S.sel } : null;
}
function easeUnread(was) {
  const b = $('#tools .icon-btn[data-key="U"]');
  const now = b && b.classList.contains("unread-mark");
  // only the same mail (or the same selection) changing its mark: a new mail opening just shows its button
  if (!b || !was || was.dot === now || was.multi !== S.multi.size > 1 || (!was.multi && was.id !== (S.focus || S.sel))) return;
  b.classList.toggle("unread-mark", was.dot);
  void b.offsetWidth;
  b.classList.toggle("unread-mark", now);
  if (!REDUCED.matches) $(".i", b)?.animate([{ opacity: 0.4, transform: "scale(.86)" }, { opacity: 1, transform: "none" }], { duration: 200, easing: "cubic-bezier(.2, .8, .2, 1)" });
}

let threadSeq = 0;
// q: the words it was found by in the search panel; the same mail drawn again keeps the ones it has
async function openThread(id, q = S.focus === id ? openQ : null) {
  const seq = ++threadSeq;
  openQ = q;
  S.focus = id; S.sched = null;
  let th;
  try { th = await api("thread", { id }); } catch (e) { if (seq === threadSeq) { fail(e); showEmpty(); } return; }
  if (seq !== threadSeq) return;
  S.thread = th;
  hitScroll = S.query || openQ ? seq : 0;
  const rows = [...th.rows].reverse();
  const multi = rows.length > 1;
  const doc = threadView({ multi, subject: hlOpen(th.subject || t("no_subject")) });
  const openId = rows.some((r) => r.id === id) ? id : rows[0]?.id;
  const act = (ic, label, mode) => el("button", { class: "btn", onclick: () => openCompose({ mode, id: S.focus || id }), html: icon(ic, "small") + esc(label) });
  for (const r of rows) {
    doc.append(msgNode(r, r.id === openId, multi));
    if (r.id === openId) doc.append(el("div", { class: "doc-acts" }, act("reply", t("reply"), "reply"), act("reply-all", t("replyall"), "replyall"), act("forward", t("forward"), "forward")));
  }
  drawDocLabels(doc);
  swapPane(doc);
  $("#pane").scrollTop = 0;
  renderToolbar();
  const open = $(`.msg[data-id="${CSS.escape(id)}"]`, doc);
  if (open && openId !== rows[0].id) requestAnimationFrame(() => { $("#pane").scrollTop = Math.max(0, open.offsetTop - 70); });
}

// a draft waiting to go out: when, and what can still be done with it
let schedSeq = 0;
async function openScheduled(r) {
  const seq = ++schedSeq;
  threadSeq++;
  S.thread = null; S.focus = r.id; S.sched = r;
  const zone = TZ || SYS_TZ;
  const card = el("div", { class: "sched-card" + (r.sched_error ? " err" : "") },
    el("span", { class: "sched-ic", html: icon(r.sched_error ? "triangle-alert" : "calendar-clock") }),
    el("div", { class: "sched-text" },
      el("div", { class: "sched-when" }, t("sends_at", longTime(r.sched))),
      el("div", { class: "sched-sub" }, r.sched_error ? t("not_sent", tr(r.sched_error))
        : r.sched_retry ? t("sched_retry", tr(r.sched_note || ""), shortTime(r.sched_retry)) : zone.replace(/_/g, " ") + " · " + t("keep_open"))),
    el("div", { class: "sched-acts" },
      el("button", { class: "btn", onclick: () => editScheduled(r), html: icon("square-pen", "small") + esc(t("edit")) }),
      el("button", { class: "btn primary", onclick: () => sendNow(r), html: icon("send", "small") + esc(t("send_now")) })));
  const to = [...r.to, ...(r.cc || [])];
  const doc = threadView({ multi: false, subject: esc(r.subject || t("no_subject")) });
  doc.append(card, el("div", { class: "sched-to" }, t("to") + " " + to.map(who).join(", ")));
  const body = el("div", { class: "msg-body" }, el("div", { class: "rows-more" }, el("span", { html: icon("loader-circle", "spin") })));
  doc.append(body);
  $("#pane").replaceChildren(doc);
  $("#pane").scrollTop = 0;
  renderToolbar();
  try {
    const m = await api("message", { id: r.id });
    if (seq === schedSeq && body.isConnected) renderBody(body, m);
  } catch (e) { if (seq === schedSeq) body.replaceChildren(el("div", { class: "form" }, el("div", { class: "msg-err", html: icon("triangle-alert") + esc(e.message) }))); }
}

async function afterSchedule() {
  refreshCounts();
  if (["drafts", "scheduled"].includes(S.folder) || S.query) await loadList({ quiet: true });
}

async function dontSend(r) {
  if (!r) return;
  try { await api("unschedule", { id: r.id }); } catch (e) { return fail(e); }
  if (S.sched?.id === r.id || S.sel === r.id) { S.sel = null; showEmpty(); }
  toast(t("moved_to_drafts"), { action: { label: t("undo"), run: () => api("schedule", { id: r.id, at: r.sched }).then(afterSchedule).catch(fail) } });
  afterSchedule();
}

// the mail stays scheduled while it is changed: what is saved goes out at the time set
function editScheduled(r) {
  openCompose({ mode: "draft", id: r.id });
  toast(t("still_sched", longTime(r.sched)), { ms: 5000 });
}

async function sendNow(r) {
  if (S.sched?.id === r.id) { S.sel = null; showEmpty(); }
  const back = () => { const row = S.rows.find((x) => x.id === r.id); if (row) selectRow(row.id); };
  await sendWithUndo(r.id, back);
}

function msgNode(r, expanded, collapsible = false) {
  const node = el("div", { class: "msg" + (expanded ? "" : " collapsed"), "data-id": r.id });
  const head = el("div", { class: "msg-head" });
  const whoBox = el("div", { class: "msg-who" },
    el("div", { class: "msg-from", html: `<b>${esc(nameOf(r.from))}</b>` + (r.from.name ? `<span class="addr">&lt;${esc(r.from.addr)}&gt;</span>` : "") }));
  // you first ("to me, Gerrick Ong"), then everyone else in the order the mail gives
  const to = [...r.to, ...r.cc].sort((a, b) => (b.addr === S.boot?.user) - (a.addr === S.boot?.user));
  // closed: the first few names, then a count that never gets cut off, and a chevron that says it opens
  const toClosed = () => {
    const names = el("span", { class: "tn" }, t("to") + " " + to.slice(0, 3).map(who).join(", "));
    const more = to.length > 3 ? el("span", { class: "tm" }, t("recipients_more", to.length - 3)) : null;
    toLine.replaceChildren(...[names, more, toArrow()].filter(Boolean));
  };
  const toArrow = () => el("span", { class: "tc", html: icon("chevron-down", "small") });
  // open: one person per chip, so a name and its address never break apart; the arrow turns up to close it
  const toOpen = () => {
    const line = (lab, list) => list.length ? `<span class="pl">${esc(lab)}</span><span class="pv">` +
      list.map((p) => `<span class="pp">${esc(p.name || p.addr)}${p.name ? ` <span class="addr">${esc(p.addr)}</span>` : ""}</span>`).join("") + "</span>" : "";
    toLine.innerHTML = line(t("to"), r.to) + line(t("cc"), r.cc);
    toLine.append(toArrow());
  };
  // the line grows or shrinks to its new height, the names fade in, the arrow turns
  let toAnim = [];
  const toggleTo = () => {
    const open = !toLine.classList.contains("open");
    toAnim.forEach((a) => a.cancel()); toAnim = [];
    const from = toLine.offsetHeight;
    toLine.classList.toggle("open", open);
    toLine.setAttribute("aria-expanded", String(open));
    open ? toOpen() : toClosed();
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const to = toLine.offsetHeight, ease = "cubic-bezier(.2, .8, .2, 1)";
    toLine.style.overflow = "hidden";
    const h = toLine.animate([{ height: from + "px" }, { height: to + "px" }], { duration: open ? 260 : 200, easing: ease });
    h.onfinish = h.oncancel = () => { toLine.style.overflow = ""; };
    toAnim.push(h);
    [...toLine.children].filter((n) => !n.classList.contains("tc")).forEach((n, k) => toAnim.push(
      n.animate([{ opacity: 0, transform: open ? "translateY(-4px)" : "none" }, { opacity: 1, transform: "none" }],
        { duration: open ? 220 : 160, delay: open ? Math.min(k, 6) * 18 : 0, easing: ease, fill: "backwards" })));
    const arrow = toLine.querySelector(".tc");
    if (arrow) toAnim.push(arrow.animate([{ transform: `rotate(${open ? 0 : 180}deg)` }, { transform: `rotate(${open ? 180 : 0}deg)` }],
      { duration: 220, easing: ease }));
    const date = head.querySelector(".msg-date");
    if (!open && date) toAnim.push(date.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, easing: "ease-out" }));
  };
  const toLine = el("div", { class: "msg-to", role: "button", tabindex: "0", "aria-expanded": "false", title: to.map((p) => p.addr).join(", ") });
  toLine.addEventListener("keydown", (e) => { if (K.isIME(e)) return; if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); toggleTo(); } });
  toClosed();
  const snip = el("div", { class: "msg-snip" }, r.snippet);
  whoBox.append(expanded ? toLine : snip);
  // reply / reply all / forward sit on each open message's own header (the top right of the window stays free for
  // the window buttons on Windows); the keys R, A and F act on the message clicked last
  const acts = () => el("div", { class: "msg-acts" },
    iconBtn("reply", t("reply"), () => openCompose({ mode: "reply", id: r.id }), { key: "R" }),
    iconBtn("reply-all", t("replyall"), () => openCompose({ mode: "replyall", id: r.id }), { key: "A" }),
    iconBtn("forward", t("forward"), () => openCompose({ mode: "forward", id: r.id }), { key: "F" }));
  head.append(el("div", { class: "avatar" }, initials(r.from)), whoBox, el("div", { class: "msg-date", title: longTime(r.ts), html: expanded ? openDate(r.ts) : esc(shortTime(r.ts)) }));
  if (expanded) head.append(acts());
  node.append(head);
  let bodyAnim = null;
  const stopBodyAnim = (body) => {
    if (bodyAnim) { bodyAnim.cancel(); bodyAnim = null; }
    if (body) body.style.overflow = "";
  };
  head.addEventListener("click", (e) => {
    if (e.target.closest("button")) return;
    if (node.classList.contains("collapsed")) {
      const existing = node.querySelector(".msg-body");
      stopBodyAnim(existing);
      node.classList.remove("collapsed");
      whoBox.replaceChildren(whoBox.firstChild, toLine);
      head.querySelector(".msg-date").innerHTML = openDate(r.ts);
      if (!head.querySelector(".msg-acts")) head.append(acts());
      if (existing) {
        existing.hidden = false;
        for (const st of frames) if (existing.contains(st.frame)) st.fit?.();
        if (!REDUCED.matches) {
          const to = existing.offsetHeight;
          existing.style.overflow = "hidden";
          bodyAnim = existing.animate([{ height: "0px", opacity: 0 }, { height: to + "px", opacity: 1 }], { duration: 220, easing: EASE });
          bodyAnim.onfinish = bodyAnim.oncancel = () => { existing.style.overflow = ""; bodyAnim = null; };
        }
      } else {
        loadBody(node, r);
      }
      S.focus = r.id; renderToolbar();
    } else if (e.target.closest(".msg-to")) {
      toggleTo();
    } else if (collapsible && !window.getSelection()?.toString()) {
      const body = node.querySelector(".msg-body");
      stopBodyAnim(body);
      if (toLine.classList.contains("open")) {
        toAnim.forEach((a) => a.cancel()); toAnim = [];
        toLine.classList.remove("open");
        toLine.setAttribute("aria-expanded", "false");
        toClosed();
      }
      node.classList.add("collapsed");
      whoBox.replaceChildren(whoBox.firstChild, snip);
      head.querySelector(".msg-date").textContent = shortTime(r.ts);
      head.querySelector(".msg-acts")?.remove();
      if (body) {
        if (REDUCED.matches || !body.offsetHeight) {
          body.hidden = true;
        } else {
          const from = body.offsetHeight;
          body.style.overflow = "hidden";
          const anim = body.animate([{ height: from + "px", opacity: 1 }, { height: "0px", opacity: 0 }], { duration: 180, easing: EASE });
          bodyAnim = anim;
          anim.onfinish = () => { body.hidden = true; body.style.overflow = ""; if (bodyAnim === anim) bodyAnim = null; };
          anim.oncancel = () => { body.style.overflow = ""; if (bodyAnim === anim) bodyAnim = null; };
        }
      }
      S.focus = r.id; renderToolbar();
    } else { S.focus = r.id; renderToolbar(); }
  });
  if (expanded) loadBody(node, r);
  return node;
}

async function loadBody(node, r) {
  let body = node.querySelector(".msg-body");
  if (body) return;
  body = el("div", { class: "msg-body" }, el("div", { class: "rows-more" }, el("span", { html: icon("loader-circle", "spin") })));
  node.append(body);
  // read the moment it opens: the server marks it at once, even while a big mail is still coming in
  const wasUnread = r.unread;
  if (wasUnread) { r.unread = false; markRow(r.id, { unread: false }); if (S.focus === r.id) renderToolbar(); }
  const req = api("message", { id: r.id });
  if (wasUnread) setTimeout(refreshCounts, 150);
  let m;
  try { m = await req; }
  catch (e) {
    if (wasUnread) { r.unread = true; markRow(r.id, { unread: true }); refreshCounts(); if (S.focus === r.id) renderToolbar(); }
    body.replaceChildren(el("div", { class: "form" }, el("div", { class: "msg-err", html: icon("triangle-alert") + esc(e.message) }))); return;
  }
  if (wasUnread) refreshCounts();
  // The user may have switched threads while the body was downloading.
  if (!body.isConnected || !node.contains(body)) return;
  body.replaceChildren();
  node._msg = m;
  renderBody(body, m);
}

// many files: the first ATT_SHOWN show, the rest behind a toggle, so the text stays in sight (#150).
// isOpen/setOpen keep the choice. Returns the toggle, or null when there are too few files to fold.
// Folded: the first ATT_SHOWN; the two chevrons turn up when all show. A click slides the list open or shut
function attsFold(atts, count, isOpen, setOpen) {
  if (count <= ATT_FOLD) return null;
  let folded = false, anim = [];
  const word = el("span");
  const setFolded = (on, smooth = false) => {
    const from = atts.offsetHeight;
    folded = on;
    word.textContent = on ? t("atts_more", count) : t("atts_less");
    more.classList.toggle("open", !on);
    more.setAttribute("aria-expanded", String(!on));
    setOpen(!on);
    anim.forEach((a) => a.cancel()); anim = [];
    atts.classList.toggle("folded", on);
    if (!smooth || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const to = atts.offsetHeight, rest = [...atts.children].slice(ATT_SHOWN);
    const ease = "cubic-bezier(.2, .8, .2, 1)";
    if (on) atts.classList.remove("folded");       // the rest stay in sight while the list closes over them
    atts.style.overflow = "hidden";
    const h = atts.animate([{ height: from + "px" }, { height: to + "px" }], { duration: on ? 220 : 280, easing: ease });
    anim.push(h);
    rest.forEach((n, k) => anim.push(on
      ? n.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 140, easing: "ease-out", fill: "forwards" })
      : n.animate([{ opacity: 0, transform: "translateY(-6px)" }, { opacity: 1, transform: "none" }],
        { duration: 240, delay: Math.min(k, 8) * 22, easing: ease, fill: "backwards" })));
    h.onfinish = h.oncancel = () => {
      atts.style.overflow = "";
      if (folded) atts.classList.add("folded");
      if (on) rest.forEach((n) => n.getAnimations().forEach((a) => a.cancel()));
    };
  };
  const more = el("button", { class: "link-btn atts-more", html: icon("chevrons-down", "small"), onclick: () => setFolded(!folded, true) }, word);
  setFolded(!isOpen());
  return more;
}

function renderBody(body, m) {
  body.replaceChildren();
  if (m.unsub) unsubLink(body.closest(".msg"), m);
  if (m.invite) body.append(inviteCard(m));
  // attachments sit right under the mail's header, above the text; an invitation's .ics is the card above
  const files = m.invite ? m.atts.filter((a) => !/\.ics$/i.test(a.name)) : m.atts;
  if (files.length) {
    const atts = el("div", { class: "atts" });
    for (const a of files) atts.append(attNode(a, m.id));
    body.append(atts);
    const fold = files.length > ATT_FOLD;
    if (attWant?.id === m.id) {
      const k = [...atts.children].findIndex((x) => x.title === attWant.name), n = atts.children[k];
      attWant = null;
      if (fold && k >= ATT_SHOWN) S.attsOpen.add(m.id);     // the file looked for is in the folded part: open it
      if (n) requestAnimationFrame(() => { n.scrollIntoView({ block: "center" }); n.classList.add("found"); n.focus({ preventScroll: true }); });
    }
    const more = attsFold(atts, files.length, () => S.attsOpen.has(m.id), (open) => { if (open) S.attsOpen.add(m.id); else S.attsOpen.delete(m.id); });
    if (files.length > 1) {
      const all = el("button", { class: "link-btn atts-all", html: icon("download", "small") + `<span>${esc(t("save_all"))}</span>`, onclick: async () => {
        all.disabled = true;
        try {
          const r = await api("save_all", { id: m.id });
          toast(t("saved_n", r.count), { action: { label: t("show"), run: () => api("reveal", { path: r.path }).catch(fail) }, ms: 5000 });
        } catch (e) { fail(e); } finally { all.disabled = false; }
      } });
      body.append(more ? el("div", { class: "atts-foot" }, more, all) : all);
    }
  }
  // images from the web load unless Settings > Privacy says no (then a sender can be trusted for good);
  // mail in Junk never loads them by itself
  const junk = m.id.slice(0, m.id.lastIndexOf(":")) === "junk", addr = (m.from?.addr || "").toLowerCase();
  const remote = m.remote && (S.showImages.has(m.id) || (!junk && (PREFS.remote_images !== false || imgSenders().includes(addr))));
  if (m.remote && !remote) {
    body.append(el("div", { class: "imgs-bar" }, el("span", { html: icon("image", "small") }), el("span", {}, t("images_hidden")), el("span", { class: "grow" }),
      el("button", { class: "link-btn", onclick: () => { S.showImages.add(m.id); renderBody(body, m); } }, t("show_images")),
      junk || !addr ? null : el("button", { class: "link-btn", onclick: () => {
        savePref({ img_senders: [...imgSenders(), addr].slice(-2000) });
        rerenderBodies();
      } }, t("img_always"))));
  }
  const frame = mailFrame(m.html, { plain: m.plain, remote, quote: true });
  body.append(frame.node);
}

const imgSenders = () => (Array.isArray(PREFS.img_senders) ? PREFS.img_senders : []);
// the open mails again, after the images setting changed
function rerenderBodies() {
  for (const n of $$(".msg")) { const b = n.querySelector(".msg-body"); if (n._msg && b) renderBody(b, n._msg); }
}

// a mailing list's way out, beside the sender's address, as in Gmail and Apple Mail
function unsubLink(node, m) {
  const from = node?.querySelector(".msg-from");
  if (!from || from.querySelector(".unsub")) return;
  const name = nameOf(m.from);
  from.append(el("button", { class: "unsub", onclick: (e) => {
    e.stopPropagation();
    const box = sheet(el("div", {},
      el("h2", {}, t("unsub_title", name)),
      el("p", { class: "sheet-sub" }, t(m.unsub.one_click ? "unsub_one" : m.unsub.url ? "unsub_web" : "unsub_mail")),
      el("div", { class: "sheet-acts" },
        el("button", { class: "btn", onclick: closeLayer }, t("cancel")),
        el("button", { class: "btn primary", onclick: async (ev) => {
          ev.target.disabled = true;
          try {
            const r = await api("unsubscribe", { id: m.id });
            closeLayer();
            if (r.done) { toast(t("unsub_done", name)); from.querySelector(".unsub")?.remove(); }
            else if (r.mailto) openCompose({ mode: "new", to: [{ name: "", addr: r.mailto.toLowerCase() }], subject: r.subject });
          } catch (err) { ev.target.disabled = false; fail(err); }
        } }, t("unsub")))));
    box.querySelector(".btn.primary").focus();
  } }, t("unsub")));
}

// a meeting invitation: when and where, and a way into the system's calendar. A reply to one says who
// answered and how; a new time proposed says the time. Only an invitation still to come can be added.
// an all-day event's days are the invitation's own dates, the same wherever the reader is
const dayTs = (s) => Date.UTC(+s.slice(0, 4), +s.slice(4, 6) - 1, +s.slice(6, 8)) / 1000;
function fmtUTC(ts, opts) {
  const key = "utc" + JSON.stringify(opts);
  let f = FMT.get(key);
  if (!f) {
    try { f = new Intl.DateTimeFormat(LOCALE, { ...opts, timeZone: "UTC" }); } catch { f = new Intl.DateTimeFormat(undefined, { ...opts, timeZone: "UTC" }); }
    FMT.set(key, f);
  }
  return f.format(new Date(ts * 1000));
}
// seconds the reader's clock is ahead of UTC at ts
function myOffset(ts) {
  const p = zparts(ts * 1000);
  return (Date.UTC(p.y, p.m - 1, p.d, p.h, p.mi) - Math.floor(ts / 60) * 60000) / 1000;
}
const INV_DAY = { weekday: "short", month: "short", day: "numeric" };
// "Wed 25 Nov · 17:00–18:00 · 10:00–11:00 Amsterdam": the reader's time first, the event's own when it differs
function inviteWhen(v) {
  if (v.all_day) {
    const a = fmtUTC(dayTs(v.day0), INV_DAY);
    return (v.day1 && v.day1 !== v.day0 ? a + "–" + fmtUTC(dayTs(v.day1), INV_DAY) : a) + " · " + t("all_day");
  }
  const same = v.end && dayKey(v.end * 1000) === dayKey(v.start * 1000);
  let s = fmt(v.start, INV_DAY) + " · " + fmt(v.start, HM) + (v.end ? "–" + (same ? fmt(v.end, HM) : fmt(v.end, INV_DAY) + " " + fmt(v.end, HM)) : "");
  const z = v.zone;
  if (z?.unknown) s += " · " + t("inv_tz_unknown");
  else if (z && z.offset != null && z.offset !== myOffset(v.start))
    s += " · " + fmtUTC(v.start + z.offset, HM) + (v.end && same ? "–" + fmtUTC(v.end + z.offset, HM) : "") + " " + z.label;
  return s;
}
// "Every Monday · until 30 Dec", from the invitation's RRULE
const WD = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];
function weekdayName(code) {
  const f = new Intl.DateTimeFormat(LOCALE, { weekday: LANG.startsWith("zh") ? "short" : "long", timeZone: "UTC" });
  return f.format(new Date(Date.UTC(2024, 0, 1 + WD.indexOf(code))));       // 1 Jan 2024 was a Monday
}
function listOf(xs) {
  try { return new Intl.ListFormat(LOCALE, { type: "conjunction" }).format(xs); } catch { return xs.join(", "); }
}
function repeatText(v) {
  const r = v.repeat;
  if (!r) return "";
  const n = r.interval || 1;
  const local = v.all_day ? dayTs(v.day0) : v.start + (v.zone?.offset ?? myOffset(v.start));   // the event's own day
  const startWd = WD[(new Date(local * 1000).getUTCDay() + 6) % 7];
  let s;
  if (r.freq === "DAILY") s = n > 1 ? t("rr_days", n) : t("rr_daily");
  else if (r.freq === "WEEKLY") {
    const days = (r.byday.length ? r.byday.map((d) => d.slice(-2)) : [startWd]);
    const sorted = WD.filter((d) => days.includes(d));
    if (n === 1 && sorted.join() === "MO,TU,WE,TH,FR") s = t("rr_weekdays");
    else s = n > 1 ? t("rr_weeks", n, listOf(sorted.map(weekdayName))) : t("rr_weekly", listOf(sorted.map(weekdayName)));
  } else if (r.freq === "MONTHLY") {
    const nth = r.byday.map((d) => d.match(/^([+-]?\d)(MO|TU|WE|TH|FR|SA|SU)$/)).find(Boolean);
    if (n > 1) s = t("rr_months", n);
    else if (nth) s = t("rr_monthly_nth", +nth[1] < 0 ? t("rr_last") : (t("rr_ord").split(",")[+nth[1] - 1] || nth[1]), weekdayName(nth[2]));
    else s = t("rr_monthly_day", r.bymonthday[0] || new Date(local * 1000).getUTCDate());
  } else s = n > 1 ? t("rr_years", n) : t("rr_yearly");
  if (r.until_day) s += " · " + t("rr_until", fmtUTC(dayTs(r.until_day), { month: "short", day: "numeric", year: "numeric" }));
  else if (r.until) s += " · " + t("rr_until", fmt(r.until, { month: "short", day: "numeric", year: "numeric" }));
  else if (r.count) s += " · " + t("rr_count", r.count);
  return s;
}
const REPLY_SAID = { ACCEPTED: "inv_r_accepted", DECLINED: "inv_r_declined", TENTATIVE: "inv_r_tentative", DELEGATED: "inv_r_delegated" };
const invWho = (x) => (x && (x.addr === S.boot?.user ? t("me") : x.name || x.addr)) || "";
function inviteCard(m) {
  const v = m.invite;
  const leafTs = v.all_day ? dayTs(v.day0) : v.start;
  const leafFmt = v.all_day ? fmtUTC : fmt;
  const past = (v.end || v.start) * 1000 < Date.now();
  const kind = v.method === "REPLY" ? "reply" : v.method === "COUNTER" ? "counter" : ["REFRESH", "DECLINECOUNTER"].includes(v.method) ? "note" : "invite";
  const lines = [];
  if (kind === "reply") {
    lines.push(el("b", {}, t(REPLY_SAID[v.reply?.status] || "inv_r_replied", invWho(v.reply))),
      el("span", {}, v.title || t("invite")), el("span", {}, inviteWhen(v)));
    if (v.reply?.comment) lines.push(el("span", { class: "inv-note" }, "“" + v.reply.comment + "”"));
  } else if (kind === "counter") {
    lines.push(el("b", {}, t("inv_counter", invWho(v.reply))), el("span", {}, v.title || t("invite")),
      el("span", {}, t("inv_new_time", inviteWhen(v))));
  } else {
    const tag = v.updated ? t("inv_updated") : v.occurrence && !v.cancelled ? t("inv_one") : "";
    lines.push(el("b", {}, v.title || t("invite"), tag ? el("span", { class: "inv-tag" }, tag) : null),
      el("span", {}, (v.cancelled ? t("inv_cancelled") + " · " : "") + inviteWhen(v)));
    const rep = repeatText(v);
    if (rep) lines.push(el("span", {}, rep));
    if (v.was && v.was.start) lines.push(el("span", { class: "inv-was" }, t("inv_was", wasWhen(v.was))));
    if (v.where) lines.push(el("span", {}, v.where));
    if (v.was && "where" in v.was && v.was.where !== v.where) lines.push(el("span", { class: "inv-was" }, t("inv_was", v.was.where || "—")));
    if (v.organizer) lines.push(el("span", { class: "inv-org" }, t("inv_from", v.organizer)));
    const people = invitePeople(v);
    if (people) lines.push(people);
    if (v.about) lines.push(inviteAbout(v.about));
  }
  // Add for an invitation still to come; a cancelled one leaves the calendar the same way
  const canAdd = kind === "invite" && !past && ["REQUEST", "PUBLISH", "ADD", "CANCEL"].includes(v.method);
  const soon = v.start * 1000 - Date.now() < 15 * 60e3;
  const side = el("div", { class: "inv-side" },
    v.join && kind === "invite" && !past && !v.cancelled ? el("button", { class: "btn" + (soon ? " primary" : ""), html: icon("video", "small") + `<span>${esc(t("inv_join"))}</span>`, onclick: async (e) => {
      e.currentTarget.disabled = true;
      const b = e.currentTarget;
      try { await api("join", { id: m.id }); } catch (err) { fail(err); } finally { b.disabled = false; }
    } }) : null,
    canAdd ? el("button", { class: "btn", onclick: async (e) => {
      e.target.disabled = true;
      try { await api("open_invite", { id: m.id }); } catch (err) { fail(err); } finally { e.target.disabled = false; }
    } }, t(v.cancelled ? "inv_remove_cal" : "add_cal")) : null);
  const card = el("div", { class: "invite" + (v.cancelled ? " cancelled" : "") + (past ? " past" : "") + (kind !== "invite" ? " inv-" + kind : "") },
    el("div", { class: "inv-day" }, el("span", {}, leafFmt(leafTs, { month: "short" })), el("b", {}, leafFmt(leafTs, { day: "numeric" }).replace(/\D+$/, ""))),
    el("div", { class: "inv-text" }, lines),
    side.childElementCount ? side : el("span"));
  if (kind === "invite" && v.can_answer && !past) card.append(rsvpRow(m, card));
  return card;
}
function wasWhen(w) {
  if (w.all_day) return fmt(w.start, INV_DAY);
  const same = w.end && dayKey(w.end * 1000) === dayKey(w.start * 1000);
  return fmt(w.start, INV_DAY) + " · " + fmt(w.start, HM) + (w.end && same ? "–" + fmt(w.end, HM) : "");
}
// "You, Li Ming, Gerrick Ong +3": opens into everyone with their answer
const PART = { ACCEPTED: ["check", "att_yes"], DECLINED: ["x", "att_no"], TENTATIVE: ["circle-help", "att_maybe"] };
function invitePeople(v) {
  const me = (S.boot?.user || "").toLowerCase();
  const all = (v.attendees || []).filter((a) => a.addr !== v.organizer_addr);
  if (!all.length || (all.length === 1 && all[0].addr === me)) return null;
  const sorted = [...all.filter((a) => a.addr === me), ...all.filter((a) => a.addr !== me)];
  const name = (a) => (a.addr === me ? t("inv_you") : a.name || a.addr);
  const shown = sorted.slice(0, 3).map(name).join(", ") + (sorted.length > 3 ? " " + t("inv_more_n", sorted.length - 3) : "");
  const list = el("div", { class: "inv-list" });
  // drawn when it opens: the reader's own answer from here counts too
  const fill = () => list.replaceChildren(...sorted.map((a) => {
    const st = a.addr === me && v.answer ? v.answer : a.status;
    const [ic, word] = PART[st] || [null, "att_none"];
    return el("div", { class: "inv-person" + (st === "ACCEPTED" ? " yes" : "") },
      el("span", { class: "inv-pmark", html: ic ? icon(ic, "small") : "" }), el("span", { class: "inv-pname" }, name(a)),
      el("span", { class: "inv-pst" }, t(word)));
  }));
  const wrap = el("div", { class: "inv-people" });
  const btn = el("button", { class: "inv-ptoggle", "aria-expanded": "false", html: `<span>${esc(shown)}</span>` + icon("chevron-down", "small"), onclick: () => {
    const open = !wrap.classList.contains("open");
    if (open) fill();
    wrap.classList.toggle("open", open);
    btn.setAttribute("aria-expanded", String(open));
  } });
  wrap.append(btn, list);
  return wrap;
}
// the first lines of the description; the rest on a click
function inviteAbout(text) {
  const box = el("div", { class: "inv-about" }, el("div", { class: "inv-about-t" }, text));
  if (text.length > 140 || text.split("\n").length > 2) {
    const more = el("button", { class: "link-btn inv-more", onclick: () => {
      const open = box.classList.toggle("open");
      more.textContent = t(open ? "inv_less" : "inv_more");
    } }, t("inv_more"));
    box.append(more);
  }
  return box;
}
// Accept / Maybe / Decline. The chosen button fills in and spins while the reply waits out the undo pause and
// goes; then the buttons fold into one line ("You accepted · Change") in the same place, so nothing below moves.
// Nothing says "You accepted" before the server took the reply; a reply that fails brings the buttons back.
const RSVP = [["ACCEPTED", "check", "rsvp_accept", "accept"], ["TENTATIVE", "circle-help", "rsvp_maybe", "maybe"], ["DECLINED", "x", "rsvp_decline", "decline"]];
function rsvpRow(m, card) {
  const v = m.invite;
  const row = el("div", { class: "inv-rsvp" });
  const note = el("input", { class: "inv-note-in", type: "text", maxlength: "300", placeholder: t("rsvp_note"), "aria-label": t("rsvp_note") });
  const btns = el("div", { class: "inv-btns" });
  const done = el("div", { class: "inv-done", "aria-live": "polite" });
  let busy = false;
  const mark = (ans) => {
    card.classList.remove("ans-accepted", "ans-tentative", "ans-declined");
    if (ans) card.classList.add("ans-" + ans.toLowerCase());
  };
  const show = (ans, still) => {
    const [, ic] = RSVP.find((x) => x[0] === ans);
    done.replaceChildren(el("span", { class: "inv-mark " + ans.toLowerCase() + (ans !== "TENTATIVE" ? " draw" : ""), html: icon(ic) }),
      el("span", { class: "inv-said" }, t("rsvp_did_" + ans.toLowerCase())),
      el("button", { class: "link-btn inv-change", onclick: change }, t("rsvp_change")));
    if (still) row.classList.add("still");
    row.classList.add("done");
    btns.inert = true;
    done.inert = false;
    mark(ans);
    if (still) requestAnimationFrame(() => requestAnimationFrame(() => row.classList.remove("still")));
  };
  const change = () => {
    row.classList.remove("done");
    btns.inert = false;
    done.inert = true;
    mark(null);
    btns.querySelector(".rsvp-btn")?.focus({ preventScroll: true });
  };
  const settle = (b, html, shake) => {
    busy = false;
    btns.classList.remove("busy");
    b.classList.remove("chosen", "press");
    b.innerHTML = html;
    if (shake && !REDUCED.matches) {
      btns.classList.remove("shake");
      void btns.offsetWidth;
      btns.classList.add("shake");
    }
  };
  const answer = async (ans, b) => {
    if (busy) return;
    busy = true;
    const html = b.innerHTML;
    btns.classList.remove("shake");
    btns.classList.add("busy");
    b.classList.add("chosen", "press");
    b.querySelector(".i").outerHTML = icon("loader-circle", "small spin");
    let r;
    try { r = await api("rsvp", { id: m.id, answer: ans, note: note.value.trim(), subject: t("rsvp_subj_" + ans.toLowerCase()) }); }
    catch (e) { settle(b, html, true); return fail(e); }
    const wait = undoSeconds() * 1000;
    if (wait) {
      try { await api("send", { id: r.draft, delay: wait / 1000 }); }
      catch (e) { settle(b, html, true); return fail(e); }
    }
    let undone = false, rush = false, finish;
    const held = { undo: () => { undone = true; }, now: () => { rush = true; }, quiet: false, ok: false, done: new Promise((res) => { finish = res; }) };
    HELD.set(r.draft, held);
    const tt = toast(t("rsvp_sending"), wait ? { action: { label: t("undo"), run: held.undo }, ms: 0, bar: wait } : { ms: 0, icon: "loader-circle" });
    const end = Date.now() + wait;
    try {
      while (wait && Date.now() < end && !undone && !rush) await sleep(100);
      if (undone) {
        const cr = wait ? await api("send_cancel", { id: r.draft }).catch(() => ({ cancelled: false })) : { cancelled: true };
        if (cr.cancelled) {
          tt.close();
          settle(b, html, false);
          api("delete_draft", { id: r.draft }).catch(fail);
          return;
        }
      }
      tt.settle();
      const res = await api("rsvp_send", { id: m.id, draft: r.draft, answer: ans, wait: !!wait });
      if (res.cancelled) { tt.close(); settle(b, html, false); return; }
      held.ok = true;
      const after = res.problems_after_sending || [];
      if (after.length) { tt.close(); toast(after.map(tr).join(" "), { error: true, ms: 12000 }); }
      else tt.done(t("rsvp_sent"));
      settle(b, html, false);
      v.answer = ans;
      note.value = "";
      show(ans, false);
      if (ans !== "DECLINED") api("open_invite", { id: m.id }).catch(fail);     // into the calendar with the same click
      refreshCounts();
      if (["sent", "drafts"].includes(S.folder)) loadList({ quiet: true });
    } catch (e) {
      tt.close();
      settle(b, html, true);
      fail(e);
    } finally { HELD.delete(r.draft); finish(); }
  };
  for (const [ans, ic, label, cls] of RSVP) {
    const b = el("button", { class: "btn rsvp-btn " + cls, html: icon(ic, "small") + `<span>${esc(t(label))}</span>` });
    b.addEventListener("click", () => answer(ans, b));
    btns.append(b);
  }
  btns.append(note);
  done.inert = true;
  row.append(btns, done);
  if (v.answer) show(v.answer, true);
  return row;
}

function attNode(a, id) {
  // one click at a time: a second one while the first is still on its way only opened a second copy
  const open = async () => {
    if (node.classList.contains("busy")) return;
    node.classList.add("busy");
    try {
      const r = await api("attachment", { id, i: a.i, name: a.name, action: "open" });
      // a program would run if opened: it is never opened, its folder is offered instead
      if (r.program) toast(t("att_program", r.name), { error: true, ms: 10000, action: { label: t("show_in_folder"), run: () => api("attachment", { id, i: a.i, name: a.name, action: "show" }).catch(fail) } });
    } catch (e) { fail(e); } finally { node.classList.remove("busy"); }
  };
  const save = async (e) => {
    e.stopPropagation();
    if (node.classList.contains("busy")) return;
    node.classList.add("busy");
    try {
      const r = await api("attachment", { id, i: a.i, name: a.name, action: "save" });
      toast(t("saved_to") + " · " + r.name, { action: { label: t("show"), run: () => api("reveal", { path: r.path }).catch(fail) }, ms: 5000 });
    } catch (err) { fail(err); } finally { node.classList.remove("busy"); }
  };
  let dragged = false;
  const node = el("div", { class: "att" + (a.program ? " att-program" : ""), role: "button", tabindex: "0", title: a.name,
    onclick: () => { if (dragged) { dragged = false; return; } open(); }, onkeydown: (e) => { if (e.key === "Enter" && !K.isIME(e)) open(); } },
    el("div", fileTile(a.name)),
    el("div", { class: "att-text" }, el("div", { class: "att-name", html: hlOpen(a.name) }),
      a.program ? el("div", { class: "att-size att-warn", html: icon("triangle-alert", "small") + esc(t("program_file") + " · " + size(a.size)) })
        : el("div", { class: "att-size" }, size(a.size))),
    el("div", { class: "att-acts" }, iconBtn("download", t("download"), save)));
  // drag the card out of the window (Mac app): past a few pixels the app hands Finder the file itself
  if (MAC && S.boot.window) {
    node.addEventListener("mousedown", (e) => {
      if (e.button !== 0 || e.target.closest(".att-acts")) return;
      e.preventDefault();                 // no text selection, no drag of the card's picture
      dragged = false;                    // a drag that ended outside the window fired no click: this press is new (#151)
      const x0 = e.clientX, y0 = e.clientY;
      const move = (ev) => {
        if (Math.hypot(ev.clientX - x0, ev.clientY - y0) < 5) return;
        stop();
        dragged = true;
        dragOut = true;                   // the reader is not a place to drop it (#151)
        node.classList.add("busy");
        api("attachment", { id, i: a.i, name: a.name, action: "drag" })
          .then((r) => {
            if (r.dragging) return;
            dragged = false; dragOut = false;
            // the file came from the server after the button was let go: it is ready now
            toast(t("drag_again", r.name));
          }, (err) => { dragged = false; dragOut = false; fail(err); })
          .finally(() => node.classList.toggle("busy", false));
      };
      const stop = () => { removeEventListener("mousemove", move); removeEventListener("mouseup", stop); };
      addEventListener("mousemove", move); addEventListener("mouseup", stop);
    });
  }
  return node;
}

// ---------------------------------------------------------------- mail frames

const FRAME_FONT = getComputedStyle(document.documentElement).getPropertyValue("--font");
const QUOTE_SEL = ".gmail_quote, .gmail_extra, #divRplyFwdMsg, blockquote[type=cite], .rd-quote, #appendonsend, .yahoo_quoted, " +
  "#mail-editor-reference-message-container, .moz-cite-prefix, #isForwardContent, #origbody, .protonmail_quote, div[id^=reply-intro]";
// Quoted history in a mail without known quote markup, line by line (glintmail.py quote_line has the same rules).
// A separator line or "On ... wrote:" always starts it. A "From:" line starts it only as the head of a real header
// block: a separator line just above it, or the next lines carry Sent:, or Subject: with Date:/To:/Cc:, or Date: and
// To: under a From: with an address. A mail's own "From: Shanghai / To: Singapore" is text, not history.
const QUOTE_SEP = /^\s*(-{2,}\s*(原始邮件|原始郵件|Original Message|Forwarded message|转发邮件|轉寄郵件|Ursprüngliche Nachricht|Message d'origine|Mensaje original)|On .{5,160} wrote:|在\s?.{3,80}写道[:：])/i;
const QUOTE_FROM = /^\s*\*?(From|发件人|寄件者|寄件人|Von|De|Từ|差出人|보낸 사람)\*?\s*[:：]/i;
const QUOTE_HEAD = /^\s*\*?(?:(?<sent>Sent|发送时间|發送時間|寄件日期|Gesendet|Envoyé|Enviado|送信日時|보낸 날짜|Gửi lúc)|(?<date>Date|日期|时间|時間|Datum|Fecha|Ngày|日付|날짜)|(?<to>To|收件人|收件者|An|À|Para|Đến|宛先|받는 사람)|(?<cc>Cc|抄送|副本|Kopie|Copie)|(?<subject>Subject|主题|主題|主旨|Betreff|Objet|Asunto|Chủ đề|件名|제목))\*?\s*[:：]/i;
const QUOTE_LINE = /^\s*([-_=*]\s*){5,}$/;
function quoteLine(lines) {
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (QUOTE_SEP.test(line)) return i;
    if (!QUOTE_FROM.test(line)) continue;
    let above = -1;
    for (let k = i - 1; k >= 0 && k >= i - 2; k--) if (lines[k].trim()) { above = k; break; }
    if (above >= 0 && QUOTE_LINE.test(lines[above])) return above;
    const keys = new Set();
    for (const l of lines.slice(i + 1, i + 8)) {
      if (!l.trim() || QUOTE_FROM.test(l)) break;     // the block ends at an empty line or the next block
      const m = l.match(QUOTE_HEAD);
      if (m) keys.add(Object.keys(m.groups).find((g) => m.groups[g] !== undefined));
    }
    if (keys.has("sent") || (keys.has("subject") && (keys.has("date") || keys.has("to") || keys.has("cc"))) ||
        (keys.has("date") && keys.has("to") && line.includes("@"))) return i;
  }
  return -1;
}
// a mail's text as the lines a reader sees, each with the first node on it: a block or a <br> ends a line,
// an <hr> is a separator line; source line breaks count only where the text keeps them (plain text, <pre>)
const LINE_BLOCK = /^(P|DIV|TR|LI|UL|OL|DL|DT|DD|TABLE|TBODY|THEAD|H[1-6]|BLOCKQUOTE|SECTION|ARTICLE|HEADER|FOOTER|PRE|CENTER)$/;
function textLines(root) {
  const lines = [{ text: "", node: null }];
  const cut = () => { const l = lines[lines.length - 1]; if (l.text || l.node) lines.push({ text: "", node: null }); };
  const add = (text, node) => { const l = lines[lines.length - 1]; if (!l.node && text.trim()) l.node = node; l.text += text; };
  const walk = (n, pre) => {
    for (let c = n.firstChild; c; c = c.nextSibling) {
      if (c.nodeType === 3) {
        if (!pre) { add(c.nodeValue.replace(/\s+/g, " "), c); continue; }
        c.nodeValue.split("\n").forEach((part, k) => { if (k) cut(); add(part, c); });
      } else if (c.nodeType === 1) {
        const tag = c.tagName;
        if (tag === "BR") { cut(); continue; }
        if (tag === "HR") { cut(); add("-----", c); cut(); continue; }
        if (/^(STYLE|SCRIPT|TITLE|HEAD|TEMPLATE)$/.test(tag)) continue;
        const block = LINE_BLOCK.test(tag);
        if (block) cut();
        walk(c, pre || tag === "PRE" || c.classList.contains("rd-plain"));
        if (block) cut();
        else if (tag === "TD" || tag === "TH") add(" ", null);
      }
    }
  };
  walk(root, false);
  return lines;
}
const frames = new Set();
// Hidden windows suspend animation frames. Cleanup must not depend on a paint.
// One observer covers reading, compose quotes and signatures, even after a rapid switch.
const frameObserver = new MutationObserver(() => {
  for (const st of frames) if (!st.frame.isConnected) st.dispose();
});
// WebKit (the Mac app) runs no listener inside a sandboxed frame that lacks allow-scripts, not even one this page
// attaches: a click on a link or a picture did nothing there. The mail's own scripts stay off either way: the
// backend strips them (page_html) and the frame's policy has script-src 'none'.
const WEBKIT = /AppleWebKit/.test(navigator.userAgent) && !/Chrome|Chromium|Edg\//.test(navigator.userAgent);
const SANDBOX = "allow-same-origin allow-popups allow-popups-to-escape-sandbox" + (WEBKIT ? " allow-scripts" : "");

// Chinese mail often names Windows fonts (宋体, 等线, 微软雅黑...). A Mac has none of them, and the text fell back to
// the browser's serif. These names are read as the system's Chinese sans font instead (PingFang on a Mac, YaHei on
// Windows): the same shapes as the rest of the app, and no thin serif in long Chinese text.
const CJK_FONTS = ["宋体", "SimSun", "新宋体", "NSimSun", "等线", "DengXian", "等线 Light", "DengXian Light", "微软雅黑", "Microsoft YaHei",
  "黑体", "SimHei", "仿宋", "FangSong", "仿宋_GB2312", "FangSong_GB2312"];
const CJK_FACES = CJK_FONTS.map((n) =>
  `@font-face{font-family:"${n}";font-weight:100 500;src:local("PingFangSC-Regular"),local("PingFang SC Regular"),local("Microsoft YaHei"),local("Noto Sans CJK SC Regular")}` +
  `@font-face{font-family:"${n}";font-weight:600 900;src:local("PingFangSC-Semibold"),local("PingFang SC Semibold"),local("Microsoft YaHei Bold"),local("Noto Sans CJK SC Bold")}`).join("");
// long lines are hard to follow: the text column stops at about 44 characters' width (.rd-root), unless the mail
// needs more room (a wide table or picture, a layout wider than that); then it gets the reader's whole width
function fitColumn(d) {
  const root = d.querySelector(".rd-root");
  if (!root || root.classList.contains("rd-wide")) return;
  const cap = root.clientWidth;
  const cols = (tb) => Math.max(0, ...[...tb.rows].slice(0, 8).map((r) => r.cells.length));
  if (root.scrollWidth > cap + 1 ||
      [...root.querySelectorAll("table")].some((tb) => tb.offsetWidth >= cap - 1 && cols(tb) > 3) ||
      [...d.images].some((i) => i.naturalWidth > cap && i.offsetWidth >= cap - 1)) root.classList.add("rd-wide");
}

function frameDoc(html, { plain, remote, dark }) {
  const csp = `default-src 'none'; script-src 'none'; object-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:${remote ? " https: http:" : ""}; media-src data:`;
  return `<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="${csp}"><base target="_blank"><style id="rd-style">${frameCss({ plain, dark })}</style></head><body><div class="rd-root">${html}</div></body></html>`;
}
// the frame's own look; a new theme changes it in place (restyleFrames), without loading the mail again
function frameCss({ plain, dark }) {
  const fg = dark ? "#e6e6e6" : "#1d1d1f";
  let css = CJK_FACES + `:root{color-scheme:${dark ? "dark" : "light"}}html,body{background:transparent}body{margin:0;font:${textSize()}px/1.6 ${FRAME_FONT};color:${fg};overflow-wrap:anywhere;overflow-x:auto;overflow-y:hidden}
.rd-root{max-width:44em}.rd-root.rd-wide{max-width:none}p,li{text-wrap:pretty}
img{max-width:100%!important;height:auto}table{max-width:100%}pre{white-space:pre-wrap}a{color:${dark ? "#8fb8ff" : "#1a5fb4"}}
blockquote{margin:0 0 0 4px;padding-left:10px;border-left:2px solid ${dark ? "#444" : "#ddd"}}
.rd-plain{white-space:pre-wrap;font-size:${textSize()}px}.rd-quote{color:${dark ? "#9a9a9a" : "#6e6e73"};margin-top:14px;padding-left:10px;border-left:2px solid ${dark ? "#444" : "#ddd"}}
${frameBarCss(dark)}`;
  if (dark && !plain) {
    // #191919 is the reader's dark background and what #e6e6e6 turns into, so the space beside the capped column matches
    css += `html{background:#191919!important}body{background:transparent!important}.rd-root{background:#e6e6e6;color:#1d1d1f;filter:invert(1) hue-rotate(180deg);padding:1px 0}
.rd-root img,.rd-root video,.rd-root picture,.rd-root [background],.rd-root [style*="url("]{filter:invert(1) hue-rotate(180deg)}.rd-root a{color:#1a5fb4}`;
  }
  return css + hitCss(dark, plain);
}

// A mail wider than the reader scrolls sideways. The app's own scrollbar look (style.css) does not reach into the
// frame, so Windows drew its thick grey bar with arrows there. This is the same thin bar as the rest of the app:
// --line-2, darker (--text-3) under the pointer, no arrows; it stays shown, so a wide mail is seen to go on (#153).
// Under it and the text above it 8px of room (html.rd-x, set by mailFrame's fit).
const frameBarCss = (dark) => `::-webkit-scrollbar{width:10px;height:10px;background:transparent}` +
  `::-webkit-scrollbar-button{display:none;width:0;height:0}::-webkit-scrollbar-track,::-webkit-scrollbar-corner{background:transparent}` +
  `::-webkit-scrollbar-thumb{background-color:${dark ? "#333333" : "#e2e2e0"};border-radius:10px;border:2px solid transparent;background-clip:padding-box}` +
  `::-webkit-scrollbar-thumb:hover,::-webkit-scrollbar-thumb:active{background-color:${dark ? "#6f6f6f" : "#a1a1a6"}}` +
  `html.rd-x body{padding-bottom:8px}`;

// a searched word in a mail: a soft amber behind the text. A dark HTML mail is shown inverted (.rd-root's filter),
// so there the light amber is given and the filter turns it into the dark one.
const hitCss = (dark, plain) => `mark.rd-hit{color:inherit;border-radius:3px;padding:0 1px;margin:0 -1px;-webkit-box-decoration-break:clone;box-decoration-break:clone;` +
  `background:${dark && plain ? "rgba(240,190,70,.30)" : "rgba(250,204,80,.42)"}}`;

// a picture worth enlarging: not an icon, a spacer or a tracking pixel
const bigImg = (img) => img.naturalWidth >= 48 && img.naturalHeight >= 32;
// Mail often gives a picture a fixed height (width="900" height="500", or a style in inches); when the reader is
// narrower, max-width shrinks only the width and the picture is squashed. Let the height follow the width again.
function shapeImg(img) {
  if (!img.complete || !bigImg(img)) return;
  img.style.cursor = img.closest("a[href]") ? "" : "zoom-in";
  const w = img.clientWidth, h = img.clientHeight;
  if (!w || !h) return;
  const want = img.naturalWidth / img.naturalHeight;
  if (Math.abs(w / h - want) / want > 0.03) img.style.setProperty("height", "auto", "important");
}
function shapeImgs(d) { for (const img of d.images) shapeImg(img); }
// Mail often sets its own text very small (8pt notes, 7pt tables). Nothing in a mail is shown smaller than this:
// 12px, or the reader's own text size when that is set smaller. Text under 6px is left alone: mail hides lines that way.
function minText(d) {
  const min = Math.min(12, textSize()), seen = new Set(), view = d.defaultView;
  if (!d.body || !view) return;
  const tw = d.createTreeWalker(d.body, NodeFilter.SHOW_TEXT);
  for (let n = tw.nextNode(); n; n = tw.nextNode()) {
    const e = n.parentElement;
    if (!e || seen.has(e) || !n.nodeValue.trim()) continue;
    seen.add(e);
    if (e.closest("sub,sup")) continue;
    const cs = view.getComputedStyle(e), px = parseFloat(cs.fontSize);
    if (!(px >= 6 && px < min)) continue;
    e.style.setProperty("font-size", min + "px", "important");
    // a line height set for the small text would now cut the larger text
    if (parseFloat(cs.lineHeight) < min * 1.25) e.style.setProperty("line-height", "1.4", "important");
  }
}
// a picture at full size over the app: click or Esc closes it; a picture larger than the window opens fitted,
// a click on it shows it at its real size (scroll to look around)
function viewImage(src) {
  if (!src) return;
  const img = el("img", { src, alt: "" });
  const born = Date.now();
  const box = el("div", { class: "img-view", onclick: (e) => {
    if (Date.now() - born < 350) return; // the release of the press that opened it
    if (e.target === img && (img.naturalWidth > innerWidth - 48 || img.naturalHeight > innerHeight - 48)) box.classList.toggle("full");
    else closeLayer();
  } }, img);
  const sync = () => { if (img.naturalWidth <= innerWidth - 48 && img.naturalHeight <= innerHeight - 48) img.style.cursor = "zoom-out"; };
  if (img.complete) sync(); else img.addEventListener("load", sync);
  closeLayer();
  $("#layer").append(box);
}
function mailFrame(html, { plain = false, remote = false, quote = false, sig = false } = {}) {
  const wrap = el("div");
  const frame = el("iframe", { class: "frame" + (sig ? " sig-frame" : ""), sandbox: SANDBOX, referrerpolicy: "no-referrer", title: "mail" });
  wrap.append(frame);
  const st = { html, plain, remote, quote, frame, wrap, hidden: [], toggle: null };
  let resize = null, pending = 0;
  const stopResize = () => {
    resize?.disconnect();
    resize = null;
    cancelAnimationFrame(pending);
    pending = 0;
  };
  st.dispose = () => {
    if (!frames.delete(st)) return;
    stopResize();
    clearTimeout(st.timer);
    cancelAnimationFrame(st.hitFrame);
    frame.removeEventListener("load", loaded);
    if (!frames.size) frameObserver.disconnect();
  };
  if (!frames.size) frameObserver.observe($("#pane"), { childList: true, subtree: true });
  frames.add(st);
  const fit = () => {
    const d = frame.contentDocument;
    if (!d || !d.documentElement) return;
    if (!d.body) return;
    // the body's own height: the document's grows with the frame and would never shrink
    const root = d.querySelector(".rd-root") || d.body, view = d.defaultView;
    // a mail wider than the reader: its sideways bar keeps a little room from the text above and the ••• below
    const wide = d.documentElement.scrollWidth > d.documentElement.clientWidth + 1;
    if (d.documentElement.classList.contains("rd-x") !== wide) d.documentElement.classList.toggle("rd-x", wide);
    if (frame.classList.contains("wide-x") !== wide) frame.classList.toggle("wide-x", wide);
    // a wide mail scrolls sideways: its scrollbar (shown always on Windows, and on a Mac with a mouse) takes room
    // at the bottom, so the frame is that much taller and the last line is not under it
    const bar = view ? Math.max(0, view.innerHeight - d.documentElement.clientHeight, d.body.offsetHeight - d.body.clientHeight) : 0;
    const h = Math.ceil(Math.max(d.body.scrollHeight, root.getBoundingClientRect().bottom + (view?.scrollY || 0)) + bar);
    if (frame.style.height !== h + "px") frame.style.height = h + "px";
  };
  st.fit = fit;
  function loaded() {
    stopResize();
    if (!frame.isConnected) return;
    const d = frame.contentDocument;
    if (!d) return;
    minText(d);
    if (quote) collapseQuote(st);
    if (quote) markFrame(st);
    fitColumn(d);
    fit();
    if (quote) scrollToHit(st);
    // the frame's own observer: it goes away with the frame; one fit per frame at most
    try {
      resize = new d.defaultView.ResizeObserver(() => {
        if (!frame.isConnected || d !== frame.contentDocument) return;
        if (!pending) pending = requestAnimationFrame(() => {
          pending = 0;
          if (frame.isConnected && d === frame.contentDocument) { shapeImgs(d); fitColumn(d); fit(); }
        });
      });
      resize.observe(d.body);
    } catch { /* old engine */ }
    for (const img of d.images) img.addEventListener("load", () => { shapeImg(img); fitColumn(d); fit(); });
    shapeImgs(d);
    const safeDecode = (s) => { try { return decodeURIComponent(s); } catch { return s; } };
    const parseMailto = (href) => {
      const raw = href.slice(7), q = raw.indexOf("?");
      const addr = safeDecode(q < 0 ? raw : raw.slice(0, q));
      const p = new URLSearchParams(q < 0 ? "" : raw.slice(q + 1));
      const people = (s) => (s || "").split(",").map((x) => x.trim().toLowerCase()).filter(Boolean).map((a) => ({ name: "", addr: a }));
      return { addr, to: people(addr), cc: people(p.get("cc")), bcc: people(p.get("bcc")), subject: p.get("subject") || "", body: p.get("body") || "" };
    };
    d.addEventListener("click", (e) => {
      const a = e.target.closest?.("a[href]");
      if (!a) return;
      e.preventDefault();
      const href = a.getAttribute("href") || "";
      if (/^mailto:/i.test(href)) {
        const m = parseMailto(href);
        const seed = { mode: "new", to: m.to };
        if (m.cc.length) seed.cc = m.cc;
        if (m.bcc.length) seed.bcc = m.bcc;
        if (m.subject) seed.subject = m.subject;
        if (m.body) seed.html = m.body.split(/\r?\n/).map((ln) => `<div>${esc(ln) || "<br>"}</div>`).join("");
        openCompose(seed);
      } else if (/^https?:/i.test(href)) api("open_url", { url: a.href }).catch(fail);
    });
    // keys for reading stay in the mail (select its text, scroll it); the app's own keys still work from here
    d.addEventListener("keydown", (e) => {
      const k = frameKey(e);
      if (k === "keep") return;
      if (k) { e.preventDefault(); scrollReader(frame, k); return; }
      onKey(e);
    });
    const linkOf = (e) => {
      const a = e.target.closest?.("a[href]"), href = a?.getAttribute("href") || "";
      if (/^mailto:/i.test(href)) return { mail: safeDecode(href.slice(7).split("?")[0]) };
      return /^https?:/i.test(href) ? { url: a.href } : null;
    };
    d.addEventListener("mouseover", (e) => { const l = linkOf(e); linkTip(frame, l ? l.url || l.mail : ""); });
    d.documentElement.addEventListener("mouseleave", () => linkTip(frame, ""));
    d.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      const l = linkOf(e), img = e.target.tagName === "IMG" && bigImg(e.target) ? e.target : null;
      const sel = String(d.getSelection?.() || "").trim();
      const items = [];
      if (l?.url) items.push({ icon: "external-link", label: t("open_link"), run: () => api("open_url", { url: l.url }).catch(fail) },
        { icon: "copy", label: t("copy_link"), run: () => copyText(l.url) });
      if (l?.mail) items.push({ icon: "square-pen", label: t("compose"), run: () => openCompose({ mode: "new", to: [{ name: "", addr: l.mail.split(",")[0].trim().toLowerCase() }] }) },
        { icon: "copy", label: t("copy_addr"), run: () => copyText(l.mail) });
      if (img) items.push({ icon: "image", label: t("open_picture"), run: () => viewImage(img.currentSrc || img.src) });
      if (sel) items.push({ icon: "copy", label: t("copy"), run: () => copyText(sel) });
      if (!items.length) return;
      const r = frame.getBoundingClientRect();
      linkTip(frame, "");
      menu(atPoint({ clientX: r.left + e.clientX, clientY: r.top + e.clientY }), items);
    });
    // a picture opens on the press: the release inside the frame does not always arrive, so a click would be lost
    d.addEventListener("mousedown", (e) => {
      const img = e.target;
      if (e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || img.tagName !== "IMG" || !bigImg(img) || img.closest("a[href]")) return;
      e.preventDefault();
      viewImage(img.currentSrc || img.src);
    });
  }
  frame.addEventListener("load", loaded);
  st.timer = setTimeout(fit, 400);
  frame.srcdoc = frameDoc(html, { plain, remote, dark: isDark() });
  return { node: wrap, frame, st };
}

// a key for reading pressed inside a mail: the reading pane scrolls (the frame itself is as tall as the mail)
function scrollReader(frame, k) {
  const pane = frame.closest(".pane") || $("#pane"), h = pane.clientHeight;
  const by = { down: 48, up: -48, page: h * 0.85, pageup: -h * 0.85 }[k];
  const how = REDUCED.matches || k === "down" || k === "up" ? "auto" : "smooth";
  if (by != null) pane.scrollBy({ top: by, behavior: how });
  else pane.scrollTo({ top: k === "home" ? 0 : pane.scrollHeight, behavior: how });
}

// the searched words in an open mail, marked for the eye only: replies and forwards are built from the server's
// copy, never from what is on screen. Only text is touched (a mark around a run of text), never the mail's tags.
function markFrame(st) {
  const d = st.frame.contentDocument;
  if (!d?.body) return;
  for (const m of d.querySelectorAll("mark.rd-hit")) { const p = m.parentNode; m.replaceWith(...m.childNodes); p.normalize(); }
  st.hits = [];
  const re = openRe();
  if (!re) return;
  const root = d.querySelector(".rd-root") || d.body;
  const skip = "style,script,title,textarea,noscript,mark";
  const tw = d.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const nodes = [];
  for (let n = tw.nextNode(); n && nodes.length < 20000; n = tw.nextNode()) if (n.nodeValue.trim() && !n.parentElement?.closest(skip)) nodes.push(n);
  for (const n of nodes) {
    const parts = splitHits(n.nodeValue, re);
    if (parts.length < 2) continue;
    const frag = d.createDocumentFragment();
    for (const [a, m] of parts) {
      if (a) frag.append(a);
      if (!m) continue;
      const k = d.createElement("mark");
      k.className = "rd-hit"; k.textContent = m;
      frag.append(k); st.hits.push(k);
    }
    n.replaceWith(frag);
    if (st.hits.length > 2000) break;
  }
  // the only match is in the quoted older mail: the quote opens
  if (st.hits.length && st.toggle && !st.toggle.classList.contains("open") && st.hits.every((h) => st.hidden.some((x) => x.contains(h)))) st.toggle.click();
}
// the first match comes into view once, when a mail is opened from a search
let hitScroll = 0;
function scrollToHit(st) {
  if (!hitScroll || hitScroll !== threadSeq || !st.hits?.length || !st.frame.isConnected) return;
  hitScroll = 0;
  st.hitFrame = requestAnimationFrame(() => {
    const pane = st.frame.closest(".pane");
    const h = st.hits.find((x) => x.getClientRects().length);
    if (!pane || !h) return;
    const p = pane.getBoundingClientRect(), y = st.frame.getBoundingClientRect().top + h.getBoundingClientRect().top;
    if (y < p.top + 60 || y > p.bottom - 60) pane.scrollTo({ top: Math.max(0, pane.scrollTop + y - p.top - p.height / 3), behavior: REDUCED.matches ? "auto" : "smooth" });
  });
}
// the search changed: the marks in what is open follow it, and go when the search is cleared
function markOpen() {
  for (const st of frames) if (st.quote && st.wrap.isConnected) { markFrame(st); st.fit?.(); }
  for (const n of $$("#pane .doc-subject, #pane .att-name")) n.innerHTML = hlOpen(n.textContent);
}

// where a link goes, shown at the foot of the reader while the pointer is on it
let linkTipEl = null;
function linkTip(frame, text) {
  if (linkTipEl) { linkTipEl.remove(); linkTipEl = null; }
  if (!text || !frame?.isConnected) return;
  const r = frame.getBoundingClientRect();
  linkTipEl = el("div", { class: "tip link-tip", style: `left:${Math.max(8, r.left)}px;max-width:${Math.max(160, Math.min(r.width, 620))}px` }, text);
  document.body.append(linkTipEl);
}
document.addEventListener("mousemove", () => { if (linkTipEl) linkTip(null, ""); }, { passive: true });
async function copyText(text) {
  try { await navigator.clipboard.writeText(text); }
  catch {
    const ta = el("textarea", { style: "position:fixed;opacity:0" });
    ta.value = text; document.body.append(ta); ta.select();
    try { document.execCommand("copy"); } finally { ta.remove(); }
  }
  toast(t("copied"));
}

function refreshFrames() {
  for (const st of frames) {
    if (!st.frame.isConnected) { st.dispose(); continue; }
    st.toggle?.remove(); st.toggle = null; st.hidden = [];
    st.frame.srcdoc = frameDoc(st.html, { plain: st.plain, remote: st.remote, dark: isDark() });
  }
}
// a new theme: every open mail takes the new colours where it is (no blank frame, the folded quote stays folded);
// a frame not loaded yet is loaded again
function restyleFrames() {
  for (const st of frames) {
    if (!st.frame.isConnected) { st.dispose(); continue; }
    const s = st.frame.contentDocument?.getElementById("rd-style");
    if (s) s.textContent = frameCss({ plain: st.plain, dark: isDark() });
    else { st.toggle?.remove(); st.toggle = null; st.hidden = []; st.frame.srcdoc = frameDoc(st.html, { plain: st.plain, remote: st.remote, dark: isDark() }); }
  }
}

function collapseQuote(st) {
  const d = st.frame.contentDocument, root = d.querySelector(".rd-root") || d.body;
  let q = root.querySelector(QUOTE_SEL);
  if (!q) {
    const lines = textLines(root), at = quoteLine(lines.map((l) => l.text));
    const n = at >= 0 && lines.slice(at).find((l) => l.node)?.node;
    if (n) q = n.nodeType === 1 && n.tagName === "HR" ? n : n.parentElement.closest("div,p,table,blockquote,tr,section,font,span") || n.parentElement;
    // the box the header block opens (Outlook's line above it) goes with it
    const first = (x) => { let p = x.previousSibling; while (p && !p.textContent.trim() && !p.querySelector?.("img")) p = p.previousSibling; return !p; };
    while (q && q.parentElement && q.parentElement !== root && first(q)) q = q.parentElement;
  }
  if (!q || q === root) return;
  const r = d.createRange();
  r.setStart(root, 0); r.setEndBefore(q);
  const before = r.cloneContents();
  if (!before.textContent.trim() && !before.querySelector?.("img")) return;
  // the quote and everything after it, at every level up to the root
  const hide = [];
  for (let n = q; n && n !== root; n = n.parentElement) {
    for (let s = n === q ? n : n.nextElementSibling; s; s = s.nextElementSibling) hide.push(s);
  }
  const uniq = [...new Set(hide)].filter((x) => x.style);
  if (!uniq.length) return;
  for (const x of uniq) { x.dataset.rdDisplay = x.style.display; x.style.display = "none"; }
  st.hidden = uniq;
  const btn = el("button", { class: "quote-toggle", "data-tip": t("show_quote"), "aria-label": t("show_quote") }, "•••");
  btn.addEventListener("click", () => {
    const on = btn.classList.toggle("open");
    for (const x of uniq) x.style.display = on ? x.dataset.rdDisplay : "none";
    st.fit();
  });
  st.toggle = btn;
  st.wrap.append(btn);
}

// ---------------------------------------------------------------- print (#119)

// ---- print pure: start (no page, no app state: tests/test_print.py runs this part in node)
// the width the mail is laid out at for paper, in CSS pixels: an A4 page less its margins (Letter is a little wider)
const PRINT_W = 672;
const prEsc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// text as a CSS string: quotes and backslashes escaped, "<" written as a CSS escape so it never ends the <style>
const cssStr = (s) => '"' + String(s ?? "").replace(/[\\"]/g, "\\$&").replace(/</g, "\\3c ").replace(/[\r\n\f]+/g, " ") + '"';
const prPerson = (p) => (p ? (p.name && p.name !== p.addr ? `${p.name} <${p.addr}>` : p.addr || p.name || "") : "");
// the top of a printed mail: subject, who, when, and the names of its files; L holds the words in the app's language
function printHead(m, L, when) {
  const row = (k, v) => (v ? `<tr><th>${prEsc(k)}</th><td dir="auto">${prEsc(v)}</td></tr>` : "");
  const people = (ps) => (ps || []).map(prPerson).filter(Boolean).join(", ");
  const files = (m.atts || []).map((a) => a.name).filter(Boolean).join(", ");
  return `<header class="pr-head"><h1 dir="auto">${prEsc(m.subject || L.no_subject)}</h1><table>` +
    row(L.from, prPerson(m.from)) + row(L.to, people(m.to)) + row(L.cc, people(m.cc)) + row(L.bcc, people(m.bcc)) +
    row(L.date, when) + row(L.atts, files) + `</table></header>`;
}
// the paper: its margins, and the subject and page number at the foot of each page (where the engine draws them).
// The empty boxes at the top keep Chromium's own header (the time and the window's name) off the page.
function printPageCss(font, title) {
  const foot = `font:8pt ${font};color:#86868b;vertical-align:top;padding-top:5mm`;
  return `@page{size:auto;margin:16mm 16mm 18mm;@top-left{content:""}@top-center{content:""}@top-right{content:""}` +
    `@bottom-left{content:${cssStr(title)};${foot};text-align:left}` +
    `@bottom-right{content:counter(page) " / " counter(pages);${foot};text-align:right}}`;
}
// paper is always light: dark ink on white whatever the app's theme; pictures and tables stay inside the page
function printCss(font, title) {
  return `:root,:host{color-scheme:light}html,body{background:#fff!important;color:#1d1d1f;margin:0}:host{display:block;background:#fff}
${printPageCss(font, title)}
.pr{font:11pt/1.5 ${font};color:#1d1d1f;background:#fff;overflow-wrap:anywhere;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pr-head{margin:0 0 14pt;padding-bottom:9pt;border-bottom:.75pt solid #d2d2d7;break-inside:avoid}
.pr-head h1{font-size:16pt;line-height:1.25;font-weight:600;margin:0 0 8pt}
.pr-head table{border-collapse:collapse;font-size:9pt;line-height:1.45}
.pr-head th{text-align:start;vertical-align:top;font-weight:400;color:#86868b;padding:1pt 12pt 1pt 0;white-space:nowrap}
.pr-head td{vertical-align:top;padding:1pt 0;color:#1d1d1f}
.pr-body{max-width:100%}.pr-body img{max-width:100%!important}.pr-body table{max-width:100%}.pr-body pre{white-space:pre-wrap}
.pr-body a{color:#1a5fb4}.pr-body img,.pr-body tr,.pr-body li{break-inside:avoid}.pr-body h1,.pr-body h2,.pr-body h3{break-after:avoid}
.pr-body blockquote{margin:0 0 0 4px;padding-left:10px;border-left:2px solid #ddd}
.pr-body .rd-plain{white-space:pre-wrap}.pr-body .rd-quote{color:#6e6e73;margin-top:14px;padding-left:10px;border-left:2px solid #ddd}`;
}
// a page of its own for the print dialog; the mail's own scripts stay off, pictures from the web load only when
// the reader showed them
function printDoc({ head, body, css, remote, title }) {
  const csp = `default-src 'none'; script-src 'none'; object-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:${remote ? " https: http:" : ""}; media-src data:`;
  return `<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="${csp}">` +
    `<title>${prEsc(title)}</title><style>${css}</style></head><body><div class="pr">${head}<div class="pr-body">${body}</div></div></body></html>`;
}
// how much a mail wider than the paper is shrunk so nothing is cut off at the page's edge (never below 30%)
const fitScale = (w, page = PRINT_W) => (w > page + 1 ? Math.max(0.3, Math.floor((page / w) * 1000) / 1000) : 1);
// style sheets with pictures from the web, when the reader kept them hidden
const noWebUrls = (css) => String(css).replace(/url\(\s*(['"]?)\s*(?:https?:)?\/\/[^)]*\)/gi, "none");
// ---- print pure: end

// what the reader shows of a mail: the folded quote stays out (as on screen), search marks go
function printBody(st, m) {
  const root = st?.frame.contentDocument?.querySelector(".rd-root");
  if (!root) return m.html || "";
  const c = root.cloneNode(true);
  for (const x of c.querySelectorAll("[data-rd-display]")) {
    if (x.style.display === "none") x.remove(); else x.removeAttribute("data-rd-display");
  }
  for (const k of c.querySelectorAll("mark.rd-hit")) k.replaceWith(...k.childNodes);
  for (const i of c.querySelectorAll("img[loading]")) i.removeAttribute("loading");
  return c.innerHTML;
}
// pictures in, then a mail wider than the paper shrinks to fit it
async function printFit(root, imgs) {
  const wait = imgs.filter((i) => !i.complete).map((i) => new Promise((ok) => { i.addEventListener("load", ok); i.addEventListener("error", ok); }));
  await Promise.race([Promise.all(wait), new Promise((ok) => setTimeout(ok, 4000))]);
  for (const i of imgs) shapeImg(i);
  // a smaller box can lay itself out again a little wider (a table set to the page's width): measured again
  const shrink = (box, wide) => {
    for (let n = 0, z = 1; n < 8; n++) {
      const k = fitScale(wide(), root.clientWidth || PRINT_W);
      if (k >= 1 || z <= 0.3) break;
      z = Math.max(0.3, Math.floor(z * k * 990) / 1000);
      box.style.zoom = String(z);
    }
  };
  // a wide table shrinks on its own, so the text around it keeps its size; then whatever is still too wide (a
  // layout wider than the paper) shrinks the whole mail
  for (const tb of root.querySelectorAll("table")) {
    if (!tb.parentElement.closest("table") && tb.getBoundingClientRect().width > root.clientWidth + 1) shrink(tb, () => tb.getBoundingClientRect().width);
  }
  shrink(root, () => root.scrollWidth);
}
// Chromium (the Windows app, a browser): a hidden frame of its own goes to the print dialog
async function printInFrame(doc) {
  $(".print-frame")?.remove();
  const f = el("iframe", { class: "print-frame", sandbox: "allow-same-origin allow-modals", "aria-hidden": "true", tabindex: "-1" });
  const loaded = new Promise((ok) => f.addEventListener("load", ok, { once: true }));
  f.srcdoc = doc;
  document.body.append(f);
  await loaded;
  const d = f.contentDocument, root = d?.querySelector(".pr-body");
  if (!root) { f.remove(); return; }
  await printFit(root, [...d.images]);
  f.contentWindow.addEventListener("afterprint", () => setTimeout(() => f.remove(), 0), { once: true });
  f.contentWindow.focus();
  f.contentWindow.print();
}
// WebKit (the Mac app): the system prints the window's own page only, so for the printout that page shows just the
// mail (style.css hides the rest on paper). The mail sits in a shadow root, its styles kept to itself; off screen
// it is clipped and out of reach. It stays until the next print: the Mac print panel draws the page after this returns.
async function printInPage({ head, body, css, remote, title }) {
  $("#print-sheet")?.remove();
  $("#print-page")?.remove();
  // the paper, and the Windows font names of Chinese mail read as the Mac's own (a shadow root takes no @font-face)
  document.head.append(el("style", { id: "print-page" }, CJK_FACES + `@media print{${printPageCss(FRAME_FONT, title)}}`));
  const tpl = document.createElement("template");    // parsed without loading anything
  tpl.innerHTML = body;
  const c = tpl.content;
  for (const x of c.querySelectorAll("script,iframe,object,embed,link,meta,base,form")) x.remove();
  if (!remote) {
    const web = /^\s*(https?:)?\/\//i;
    for (const x of c.querySelectorAll("img,source,image")) {
      if (web.test(x.getAttribute("src") || "")) x.removeAttribute("src");
      if (/(https?:)?\/\//i.test(x.getAttribute("srcset") || "")) x.removeAttribute("srcset");
    }
    for (const x of c.querySelectorAll("[background]")) if (web.test(x.getAttribute("background"))) x.removeAttribute("background");
    for (const x of c.querySelectorAll("[style]")) x.setAttribute("style", noWebUrls(x.getAttribute("style")));
    for (const x of c.querySelectorAll("style")) x.textContent = noWebUrls(x.textContent);
  }
  const host = el("div", { id: "print-sheet", "aria-hidden": "true" });
  const sh = host.attachShadow({ mode: "open" });
  const box = el("div", { class: "pr", html: head });
  const root = el("div", { class: "pr-body" });
  root.append(c);
  box.append(root);
  sh.append(el("style", {}, css), box);
  document.body.append(host);
  document.documentElement.classList.add("printing");
  await printFit(root, [...root.querySelectorAll("img")]);
  // pywebview's Mac window answers window.print() with the native print panel (its browserDelegate handler)
  const mac = window.webkit?.messageHandlers?.browserDelegate;
  if (mac) mac.postMessage("print"); else window.print();
}
let printing = false;
// the open message (the one clicked last in a conversation) to paper or a PDF, through the system's print dialog
async function printMail() {
  if (printing || S.compose || !S.thread) return;
  const msgs = $$("#pane .msg").filter((n) => n._msg);
  const node = msgs.find((n) => n.dataset.id === (S.focus || S.sel)) || msgs[0];
  if (!node) return;
  const m = node._msg, st = [...frames].find((x) => node.contains(x.wrap));
  const head = printHead(m, { no_subject: t("no_subject"), from: t("pr_from"), to: t("to"), cc: t("cc"), bcc: t("bcc"), date: t("date"), atts: t("pr_atts") }, longTime(m.ts));
  const title = m.subject || t("no_subject");
  const parts = { head, body: printBody(st, m), css: CJK_FACES + printCss(FRAME_FONT, title), remote: !!st?.remote, title };
  printing = true;
  try {
    if (WEBKIT) await printInPage(parts); else await printInFrame(printDoc(parts));
  } catch (e) { fail(e); } finally { printing = false; }
}

// ---------------------------------------------------------------- compose

// addresses: commas in quoted names and the full-width ，； of a Chinese input method (compose-kit.js)
const { ADDR_RE, parseAddrs } = K;

async function openCompose(opts) {
  if (S.compose && !(await leaveCompose())) return;
  // the draft just closed is opened again while it saves: wait for that save, and open it under its new id
  const left = opts.mode === "draft" && LEAVING.get(opts.id);
  if (left) { await left.job.catch(() => {}); opts = { ...opts, id: left.c.replace }; }
  const seq = ++threadSeq;            // a mail still loading does not replace the compose view, nor this a later choice
  let c;
  try {
    c = await api("compose", { mode: opts.mode, id: opts.id });
  } catch (e) { return fail(e); }
  if (seq !== threadSeq) return;
  if (opts.to) c.to = [...opts.to, ...c.to];
  if (opts.subject) c.subject = opts.subject;
  if (opts.files) c.pending = opts.files;
  c.showCc = c.cc.length > 0; c.showBcc = c.bcc.length > 0;
  c.dirty = false; c.status = ""; c.busy = false;
  // a draft made elsewhere carries the mail's own HTML: only plain content goes into the editor
  c.html = cleanHTML(c.html || "");
  // a draft we wrote before comes back inside our own font wrapper: take it off
  if (c.html) {
    const d = el("div", { html: c.html });
    const w = d.firstElementChild;
    if (w && w.dataset.rdBody && d.childElementCount === 1 && !d.textContent.replace(w.textContent, "").trim()) c.html = w.innerHTML;
  }
  S.compose = c; S.sched = null;
  renderCompose();
}

function renderCompose() {
  const c = S.compose;
  renderToolbar();
  const box = composeView({
    subject: c.subject, placeholder: t("subject"), hint: t("write"),
    font: mailFont(), size: mailSize(), gap: K.paraGap(mailSize()),
  });
  const subj = $(".subject-input", box), ed = $(".editor", box), atts = $("#compose-atts", box);
  subj.before(addrField("to", t("to"), true));
  if (c.showCc) subj.before(addrField("cc", t("cc")));
  if (c.showBcc) subj.before(addrField("bcc", t("bcc")));
  subj.addEventListener("input", () => { c.subject = subj.value; touched(); });
  subj.addEventListener("keydown", (e) => { if (e.key === "Enter" && !K.isIME(e)) { e.preventDefault(); ed.focus(); } });
  ed.innerHTML = cleanHTML(c.html || "");
  ed.addEventListener("input", () => { c.html = ed.innerHTML; touched(); fmtSync(); fitWide(); });
  ed.addEventListener("paste", onPaste);
  // a table wider than the column scrolls sideways inside the editor, its scrollbar shown, so the fields, the
  // subject and the format bar never move; the table's HTML stays as written (#153)
  let wideRaf = 0;
  const fitWide = () => {
    cancelAnimationFrame(wideRaf);
    wideRaf = requestAnimationFrame(() => ed.classList.toggle("wide-x", ed.scrollWidth > ed.clientWidth + 1));
  };
  new ResizeObserver(fitWide).observe(ed);
  // Return starts a paragraph (<p>, a small gap below the one before), Shift+Return a line inside it (<br>)
  ed.addEventListener("focus", () => document.execCommand("defaultParagraphSeparator", false, "p"));
  ed.addEventListener("keydown", (e) => {
    if (K.isIME(e)) return;
    if (e.key === "Enter" && !e.shiftKey && !e.altKey && !e.metaKey && !e.ctrlKey) {
      document.execCommand("defaultParagraphSeparator", false, "p");
      // a first line typed straight into the box has no paragraph of its own yet: give it one, so it
      // keeps the same gap below it (an editing command, so Undo still works)
      if (blockOf(getSelection().anchorNode, ed) === ed) document.execCommand("formatBlock", false, "p");
      return;
    }
    const mod = isMod(e), k = e.key.toLowerCase();
    if (!mod || e.altKey) return;
    if (k === "k") { e.preventDefault(); e.stopPropagation(); linkSheet(); }
    else if (k === "b" || k === "i" || k === "u") { e.preventDefault(); edCmd({ b: "bold", i: "italic", u: "underline" }[k]); }
    // with Shift held e.key is "&" or "*" on many layouts: the key's place says which it is
    else if (e.shiftKey && (e.code === "Digit7" || e.code === "Digit8")) { e.preventDefault(); edCmd(e.code === "Digit7" ? "insertOrderedList" : "insertUnorderedList"); }
  });
  // files sit right under the subject, as in a received mail, so they are in sight in a long draft (#166)
  atts.after(fmtBar());
  if (c.signature && c.use_signature) box.append(sigBox(c));
  const quoteSlot = el("div");
  const showQuote = () => {
    if (!c.quote) return;
    const qbox = el("div", { hidden: true });
    const tog = el("button", { class: "quote-toggle", "data-tip": t("show_quote"), "aria-label": t("show_quote") }, "•••");
    tog.addEventListener("click", () => {
      qbox.hidden = !qbox.hidden;
      if (!qbox.firstChild) qbox.append(mailFrame(c.quote, {}).node);
    });
    quoteSlot.replaceChildren(el("div", { style: "margin-top:12px" }, tog), qbox);
  };
  showQuote();
  // a draft whose original is on the server only opened without its quote: it fills in now (#152)
  if (c.quote_later) {
    c.quote_later = false;
    api("compose_quote", { replace: c.replace, orig: c.orig, orig_mid: c.orig_mid, mode: c.mode }).then((r) => {
      if (S.compose !== c || !r.quote) return;
      c.quote = r.quote;
      if (r.orig) c.orig = r.orig;
      showQuote();
    }, () => {});
  }
  box.append(quoteSlot);
  $("#pane").replaceChildren(box);
  $("#pane").scrollTop = 0;
  renderAtts();
  if (c.pending) { const f = c.pending; c.pending = null; uploadFiles(f); }
  requestAnimationFrame(() => {
    if (!c.to.length && c.mode !== "draft") $("#pane .chips input")?.focus();
    else if (c.mode === "forward" || c.mode === "new") (c.subject ? ed : subj).focus();
    else ed.focus();
  });
}

// the signature under the text: a click on it picks another one (when there are more), × leaves it out
const sigName = (x, k) => x.name || t("sig_n", k + 1);
function sigBox(c) {
  const many = (c.signatures || []).filter((x) => x.html.trim()).length > 1;
  const sig = el("div", { class: "sig" + (many ? " pick" : ""), "data-tip": many ? t("sig_change") : null });
  sig.append(mailFrame(c.signature, { sig: true }).node, iconBtn("x", t("remove_sig"), (e) => { e.stopPropagation(); c.use_signature = false; touched(c); sig.remove(); }, { cls: "tiny" }));
  if (many) sig.addEventListener("click", () => menu(sig, c.signatures.map((x, k) => ({ icon: "square-pen", label: sigName(x, k), on: x.id === c.sig_id,
    run: () => {
      if (x.id === c.sig_id) return;
      c.sig_id = x.id; c.signature = x.html; touched(c);
      sig.replaceWith(sigBox(c));
    } })).filter((it, k) => c.signatures[k].html.trim())));
  return sig;
}

// ---------------------------------------------------------------- formatting

// the paragraph-like box a node is in, or the editor itself when it sits straight in it
const BLOCKS = /^(P|DIV|LI|BLOCKQUOTE|H[1-6]|PRE|TD|TH|UL|OL|TABLE)$/;
function blockOf(node, ed) {
  for (let n = node; n && n !== ed; n = n.parentNode) if (n.nodeType === 1 && BLOCKS.test(n.tagName)) return n;
  return ed;
}

const fmtBarOn = () => PREFS.fmt_bar !== false;
function toggleFmtBar() {
  savePref({ fmt_bar: !fmtBarOn() });
  const bar = $(".fmt-bar");
  if (bar) bar.classList.toggle("shut", !fmtBarOn());
  renderToolbar();
}
// the editor loses its caret when a select or the link sheet takes focus: keep the last one
let edRange = null;
document.addEventListener("selectionchange", () => {
  const ed = $(".compose .editor"), sel = getSelection();
  if (ed && sel.rangeCount && ed.contains(sel.anchorNode)) { edRange = sel.getRangeAt(0).cloneRange(); fmtSync(); }
});
function edFocus() {
  const ed = $(".compose .editor");
  if (!ed) return null;
  const sel = getSelection();
  const inside = document.activeElement === ed && sel.rangeCount && ed.contains(sel.anchorNode);
  ed.focus();
  if (!inside && edRange && ed.contains(edRange.startContainer)) { sel.removeAllRanges(); sel.addRange(edRange); }
  return ed;
}
function edChanged() {
  const ed = $(".compose .editor");
  if (!ed || !S.compose) return;
  S.compose.html = ed.innerHTML; touched(); fmtSync();
}
function edCmd(cmd, val = null) {
  if (!edFocus()) return;
  document.execCommand("styleWithCSS", false, cmd === "fontName" || cmd === "foreColor");
  if (cmd === "blockquote") {
    const inQuote = getSelection().anchorNode?.parentElement?.closest(".editor blockquote");
    document.execCommand("formatBlock", false, inQuote ? "div" : "blockquote");
  } else if (cmd === "clear") {
    document.execCommand("removeFormat"); document.execCommand("unlink");
  } else document.execCommand(cmd, false, val);
  edChanged();
}
function fmtSize(px) {
  if (!edFocus()) return;
  // the browser's own sizes 1-7, left as they are so Undo works and a bare caret gets the size it shows;
  // style.css draws them at K.FONT_PX and outHTML sends those pixels
  document.execCommand("styleWithCSS", false, false);
  document.execCommand("fontSize", false, K.sizeKey(px));
  edChanged();
}
const FMT_SIZES = [["12", "size_small"], ["14", "size_normal"], ["18", "size_large"], ["24", "size_huge"]];
function fmtBar() {
  const b = (ic, tip, cmd, key) => {
    const n = iconBtn(ic, tip, () => (cmd === "link" ? linkSheet() : edCmd(cmd)), { key, cls: "tiny" });
    n.dataset.cmd = cmd;
    n.addEventListener("mousedown", (e) => e.preventDefault());
    return n;
  };
  const font = selectBox([["", t("font")], ...FONTS.map(([k]) => [k, fontLabel(k)])], "", (v) => { if (v) edCmd("fontName", fontStack(v)); font.firstChild.value = ""; });
  const size = selectBox([["", t("font_size")], ...FMT_SIZES.map(([px, k]) => [px, t(k)])], "", (v) => { if (v) fmtSize(+v); size.firstChild.value = ""; });
  font.classList.add("mini"); size.classList.add("mini");
  return el("div", { class: "fmt-bar" + (fmtBarOn() ? "" : " shut") }, el("div", { class: "fmt-in" },
    font, size, el("span", { class: "sep" }),
    b("bold", t("bold"), "bold", MOD + "B"), b("italic", t("italic"), "italic", MOD + "I"),
    b("underline", t("underline"), "underline", MOD + "U"), b("strikethrough", t("strike"), "strikeThrough"),
    el("span", { class: "sep" }),
    b("list", t("bullets"), "insertUnorderedList"), b("list-ordered", t("numbers"), "insertOrderedList"),
    b("text-quote", t("quote_block"), "blockquote"),
    el("span", { class: "sep" }),
    b("link", t("link"), "link", MOD + "K"), b("remove-formatting", t("clear_fmt"), "clear")));
}
function fmtSync() {
  for (const n of $$(".fmt-bar [data-cmd]")) {
    const c = n.dataset.cmd;
    let on = false;
    try {
      if (c === "blockquote") on = !!getSelection().anchorNode?.parentElement?.closest(".editor blockquote");
      else if (!["link", "clear"].includes(c)) on = document.queryCommandState(c);
    } catch { /* not supported */ }
    n.classList.toggle("on", on);
  }
}
function linkSheet() {
  const ed = $(".compose .editor");
  if (!ed || $("#layer > :not(.out) .sheet")) return;      // Ctrl+K under an open dialog does not push it out
  const range = edRange && ed.contains(edRange.startContainer) ? edRange.cloneRange() : null;
  const text = range ? range.toString() : "";
  const url = el("input", { type: "text", placeholder: "https://", spellcheck: "false", autocomplete: "off" });
  const label = el("input", { type: "text", value: text, placeholder: t("link"), spellcheck: "false" });
  const go = () => {
    let href = url.value.trim();
    if (!href) return closeLayer();
    if (!/^(https?:|mailto:)/i.test(href)) href = (/^[^\s/]+@[^\s/]+\.[^\s/]+$/.test(href) ? "mailto:" : "https://") + href;
    closeLayer();
    edRange = range;
    if (!edFocus()) return;
    const words = label.value.trim() || href.replace(/^mailto:/, "");
    if (range && !range.collapsed && words === text) document.execCommand("createLink", false, href);
    else document.execCommand("insertHTML", false, `<a href="${esc(href)}">${esc(words)}</a>`);
    edChanged();
  };
  for (const i of [url, label]) i.addEventListener("keydown", (e) => { if (e.key === "Enter" && !K.isIME(e)) { e.preventDefault(); go(); } });
  sheet(el("div", {}, el("h2", {}, t("link")), el("div", { class: "form" },
    el("label", {}, el("span", { class: "lab" }, t("link_url")), url),
    el("label", {}, el("span", { class: "lab" }, t("link")), label)),
    el("div", { class: "sheet-acts" }, el("button", { class: "btn", onclick: () => { closeLayer(); edFocus(); } }, t("cancel")),
      el("button", { class: "btn primary", onclick: go }, t("ok")))), { onclose: () => edFocus() });
  requestAnimationFrame(() => url.focus());
}

// a change to the compose: it counts edits, so a save knows whether more came in while it ran
function touched(c = S.compose) {
  if (!c) return;
  c.dirty = true;
  c.edits = (c.edits || 0) + 1;
  if (S.compose === c) setStatus("");
  clearTimeout(c.autosave);
  c.autosave = setTimeout(() => { if (S.compose === c && c.dirty && !c.busy) saveDraft(c, { auto: true }).catch(() => {}); }, 15000);
}
// while Send checks and saves the mail, the compose can't change under it
function lockCompose(c, on) {
  c.busy = on;
  const box = $(".compose");
  if (box && S.compose === c) box.inert = on;
  renderToolbar();
}
function setStatus(s) {
  if (S.compose) S.compose.status = s;
  const n = $("#compose-status");
  if (n) n.textContent = s;
}

function addrField(key, label, first = false) {
  const c = S.compose;
  const f = el("div", { class: "field" }, el("span", { class: "label" }, label));
  const chips = el("div", { class: "chips" });
  const input = el("input", { type: "text", autocomplete: "off", spellcheck: "false", "aria-label": label });
  let sug = null, sugItems = [], sugOn = 0, sugTimer = null;
  let at = -1;        // a recipient being edited: its place in the list, where the typing box stands and it goes back
  const draw = () => {
    chips.replaceChildren();
    c[key].forEach((p, k) => {
      if (k === at) chips.append(input);
      const chip = el("span", { class: "chip" + (ADDR_RE.test(p.addr) ? "" : " bad"), title: p.addr, onclick: () => edit(k) },
        el("span", {}, p.name || p.addr),
        el("button", { tabindex: "-1", html: icon("x"), "aria-label": t("remove"),
          onclick: (e) => { e.stopPropagation(); c[key].splice(k, 1); if (at > k) at--; draw(); touched(); input.focus(); } }));
      chips.append(chip);
    });
    if (at < 0 || at >= c[key].length) chips.append(input);
    if (sug) chips.append(sug);
  };
  // a click on a recipient turns it back into text in its own place, to change; Enter or Tab makes it a recipient again
  const edit = (k) => {
    commit(false);
    const p = c[key][k];
    if (!p) return;
    c[key].splice(k, 1);
    at = k;
    input.value = p.name && p.name !== p.addr ? `${p.name} <${p.addr}>` : p.addr;
    draw(); touched();
    input.focus(); input.select();
  };
  const closeSug = () => { sug?.remove(); sug = null; sugItems = []; };
  const add = (list, focus = true) => {
    const have = new Set([...c.to, ...c.cc, ...c.bcc].map((x) => x.addr));
    const fresh = list.filter((p) => p.addr && !have.has(p.addr) && have.add(p.addr));
    if (at >= 0 && at <= c[key].length) c[key].splice(at, 0, ...fresh); else c[key].push(...fresh);
    at = -1;
    input.value = ""; closeSug(); draw(); touched(); if (focus) input.focus();
  };
  const commit = (focus = true) => {
    const v = input.value.trim();
    if (v) add(parseAddrs(v), focus);
    else if (at >= 0) { at = -1; draw(); if (focus) input.focus(); }     // emptied while editing: that recipient is gone
  };
  // Send turns what is still typed into chips, shown (composeState)
  input.rdCommit = () => commit(false);
  input.dataset.k = key;
  const showSug = async () => {
    const q = input.value.trim();
    if (!q) return closeSug();
    let list = [];
    try { list = await api("contacts", { q }); } catch { return; }
    if (input.value.trim() !== q) return;
    const have = new Set([...c.to, ...c.cc, ...c.bcc].map((x) => x.addr));
    list = list.filter((p) => !have.has(p.addr));
    closeSug();
    if (!list.length) return;
    sugItems = list; sugOn = 0;
    sug = el("div", { class: "suggest" });
    list.forEach((p, k) => sug.append(el("button", { class: k === 0 ? "on" : "", onmousedown: (e) => { e.preventDefault(); add([p]); } },
      el("span", { class: "n" }, p.name || p.addr), p.name ? el("span", { class: "a" }, p.addr) : null)));
    chips.append(sug);
  };
  // typing counts as a change (Esc saves it); a separator after a whole address makes the chip
  input.addEventListener("input", (e) => {
    clearTimeout(sugTimer); sugTimer = setTimeout(showSug, 120); touched();
    if (!e.isComposing && K.commitReady(input.value)) commit();
  });
  input.addEventListener("compositionend", () => { if (K.commitReady(input.value)) commit(); });
  input.addEventListener("keydown", (e) => {
    if (K.isIME(e)) return;
    if (sug && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
      e.preventDefault();
      sugOn = (sugOn + (e.key === "ArrowDown" ? 1 : -1) + sugItems.length) % sugItems.length;
      [...sug.children].forEach((b, k) => b.classList.toggle("on", k === sugOn));
    } else if (e.key === "Enter" || (e.key === "Tab" && input.value.trim())) {
      if (sug && sugItems[sugOn]) { e.preventDefault(); add([sugItems[sugOn]]); }
      else if (input.value.trim()) { e.preventDefault(); commit(); }
    } else if (e.key === "Backspace" && !input.value && c[key].length && at !== 0) {
      if (at > 0) c[key].splice(--at, 1); else c[key].pop();       // the recipient just before the typing box
      draw(); touched(); input.focus();
    } else if (e.key === "Escape" && sug) { e.stopPropagation(); closeSug(); }
    else if (e.key === "Escape" && !first && !c[key].length && !input.value.trim()) {
      e.stopPropagation();
      collapseEmpty();
      $(".compose .field input")?.focus();
    }
  });
  const collapseEmpty = () => {
    if (first || S.compose !== c || c[key].length || input.value.trim()) return false;
    if (key === "cc") c.showCc = false;
    else if (key === "bcc") c.showBcc = false;
    else return false;
    rerenderFields();
    return true;
  };
  input.addEventListener("paste", (e) => {
    const txt = e.clipboardData.getData("text");
    if (/[,;，；\n]/.test(txt) || /@/.test(txt)) { e.preventDefault(); add(parseAddrs(input.value + txt)); }
  });
  input.addEventListener("blur", () => setTimeout(() => {
    if (document.activeElement !== input) {
      commit(); closeSug();
      // empty Cc/Bcc rows collapse back once focus leaves the row (#224)
      if (f.isConnected && !f.contains(document.activeElement)) collapseEmpty();
    }
  }, 150));
  chips.addEventListener("mousedown", (e) => { if (e.target === chips) { e.preventDefault(); input.focus(); } });
  draw();
  f.append(chips);
  if (first) {
    const acts = el("div", { class: "field-acts" });
    if (!c.showCc) acts.append(el("button", { class: "text-btn", onclick: () => { c.showCc = true; rerenderFields(); $$(".compose .field")[1]?.querySelector("input")?.focus(); } }, t("cc")));
    if (!c.showBcc) acts.append(el("button", { class: "text-btn", onclick: () => { c.showBcc = true; rerenderFields(); $$(".compose .field").at(-1)?.querySelector("input")?.focus(); } }, t("bcc")));
    f.append(acts);
  } else {
    const closeBtn = iconBtn("x", t("close"), () => { if (collapseEmpty()) $(".compose .field input")?.focus(); }, { cls: "tiny field-close" });
    const syncClose = () => { closeBtn.hidden = !!(c[key].length || input.value.trim()); };
    syncClose();
    input.addEventListener("input", syncClose);
    chips.addEventListener("click", () => queueMicrotask(syncClose));
    f.append(el("div", { class: "field-acts" }, closeBtn));
  }
  return f;
}
function rerenderFields() {
  const c = S.compose, box = $(".compose");
  $$(".compose .field").forEach((n) => n.remove());
  const nodes = [addrField("to", t("to"), true)];
  if (c.showCc) nodes.push(addrField("cc", t("cc")));
  if (c.showBcc) nodes.push(addrField("bcc", t("bcc")));
  box.prepend(...nodes);
}

function renderAtts() {
  const box = $("#compose-atts"), c = S.compose;
  if (!box || !c) return;
  const atts = el("div", { class: "atts" });
  for (const a of c.atts) {
    // a file of the draft opens as a received one does (#175): to check it before sending
    const open = async () => {
      if (a.uploading || !a.path) return;
      try {
        const r = await api("open_upload", { path: a.path });
        if (r.program) toast(t("att_program", r.name), { error: true, ms: 10000, action: { label: t("show_in_folder"), run: () => api("open_upload", { path: a.path, action: "show" }).catch(fail) } });
      } catch (e) { fail(e); }
    };
    atts.append(el("div", { class: "att" + (a.uploading ? " busy" : ""), title: a.name, role: "button", tabindex: "0",
      onclick: (e) => { if (!e.target.closest(".icon-btn, button")) open(); },
      onkeydown: (e) => { if (e.key === "Enter" && e.target === e.currentTarget && !K.isIME(e)) open(); } },
      el("div", a.uploading ? { class: "att-icon", html: icon("loader-circle", "spin") } : fileTile(a.name)),
      el("div", { class: "att-text" }, el("div", { class: "att-name" }, a.name), el("div", { class: "att-size" }, a.uploading ? t("uploading") : size(a.size))),
      a.uploading ? null : iconBtn("x", t("remove"), () => { c.atts = c.atts.filter((x) => x !== a); renderAtts(); touched(); }, { cls: "tiny" })));
  }
  box.replaceChildren(...(c.atts.length ? [atts] : []));
  const more = attsFold(atts, c.atts.length, () => !!c.attsOpen, (open) => { c.attsOpen = open; });
  if (more) box.append(el("div", { class: "atts-foot" }, more));
}

function pickFiles() {
  const inp = el("input", { type: "file", multiple: true, style: "display:none" });
  inp.addEventListener("change", () => { uploadFiles([...inp.files]); inp.remove(); });
  document.body.append(inp);
  inp.click();
}

async function uploadFiles(files) {
  const c = S.compose;
  if (!c) return;
  if (files.length) c.attsOpen = true;      // files just added stay in sight, even past the fold
  for (const f of files) {
    const a = { name: f.name, size: f.size, uploading: true };
    c.atts.push(a);
    renderAtts();
    try {
      const r = await fetch("/upload", { method: "POST", headers: { "X-Token": TOKEN, "X-Name": encodeURIComponent(f.name) }, body: f });
      const j = await r.json();
      if (!j.ok) throw new Error(tr(j.error) || t("error"));
      Object.assign(a, j.data, { uploading: false });
      if (S.compose === c) touched(c); else c.dirty = true;
    } catch (e) {
      c.atts = c.atts.filter((x) => x !== a);
      fail(e);
    }
    if (S.compose === c) renderAtts();
  }
}

const readURL = (f) => new Promise((ok) => { const rd = new FileReader(); rd.onload = () => ok(rd.result); rd.onerror = () => ok(null); rd.readAsDataURL(f); });
const LOCAL_SRC = /^\s*(file|blob|webkit-fake-url):/i;
async function onPaste(e) {
  const dt = e.clipboardData;
  // what the clipboard holds is read now: it is gone once this event ends
  const imgs = [...dt.files].filter((f) => f.type.startsWith("image/"));
  const html = dt.getData("text/html"), plain = dt.getData("text/plain");
  if (!html && !imgs.length) return;
  e.preventDefault();
  // Excel and Word put a picture of the table on the clipboard as well: the table itself is what is meant
  if (html) {
    const doc = new DOMParser().parseFromString(html, "text/html");
    // a picture the HTML points to on this computer can't go out with the mail: the clipboard's own
    // pictures take those places in turn; any left over are dropped
    const local = [...doc.querySelectorAll("img")].filter((i) => LOCAL_SRC.test(i.getAttribute("src") || ""));
    const data = await Promise.all(imgs.slice(0, local.length).map(readURL));
    local.forEach((img, k) => { if (data[k]) img.setAttribute("src", data[k]); });
    // white text from a dark page or app would not show on the white mail
    const body = K.sanitizeBody(doc.body, { paste: true });
    if (body.textContent.trim() || body.querySelector("img, table, hr")) {
      document.execCommand("insertHTML", false, body.innerHTML);
      return;
    }
    if (!imgs.length) { if (plain) document.execCommand("insertText", false, plain); return; }
  }
  for (const src of await Promise.all(imgs.map(readURL))) {
    if (src && K.safeURL(src, "src")) document.execCommand("insertHTML", false, `<img src="${esc(src)}" alt="">`);
  }
}

// HTML for the editor, which sits in the app's own window: an allow-list of plain content (compose-kit.js).
// DOMParser's document runs nothing and loads nothing while it is cleaned.
function cleanHTML(html, opts = {}) {
  if (!html) return "";
  const doc = new DOMParser().parseFromString(html, "text/html");
  return K.sanitizeBody(doc.body, opts).innerHTML;
}

function composeState(opts = {}) {
  const c = S.compose;
  const ed = $(".compose .editor");
  if (ed) c.html = ed.innerHTML;
  // an address still being typed counts. Send turns it into a chip; a save only reads it and leaves the
  // box as it is (an autosave in the middle of typing takes whole addresses only)
  const typed = { to: [], cc: [], bcc: [] };
  for (const inp of $$(".compose .chips input")) {
    const k = inp.dataset.k;
    if (!typed[k] || !inp.value.trim()) continue;
    if (opts.commit) inp.rdCommit?.();
    else typed[k] = parseAddrs(inp.value).filter((p) => !opts.auto || ADDR_RE.test(p.addr));
  }
  const have = new Set([...c.to, ...c.cc, ...c.bcc].map((x) => x.addr));
  const list = (k) => [...c[k], ...typed[k].filter((p) => !have.has(p.addr))];
  return {
    mode: c.mode, orig: c.orig, replace: c.replace, to: list("to"), cc: list("cc"), bcc: list("bcc"), subject: c.subject,
    html: wrapBody(c.html), atts: c.atts.filter((a) => !a.uploading).map(({ path, name, size }) => ({ path, name, size })),
    use_signature: c.use_signature, sig_id: c.sig_id, irt: c.irt, refs: c.refs, fwd: c.fwd,
  };
}

// Outlook shows unstyled mail in Times: always say which font the body is in
function wrapBody(html) {
  if (!html || !html.replace(/<br\s*\/?>|<\/?(div|p)>|&nbsp;|\s/gi, "")) return html || "";
  return `<div data-rd-body="1" style="font-family:${mailFont().replace(/"/g, "'")};font-size:${mailSize()}px">${outHTML(html)}</div>`;
}
// the editor's HTML as it goes out: the gap under each paragraph is written on it (the editor shows it
// with style.css), so Outlook, Gmail and phones show it too
function outHTML(html) {
  const box = document.createElement("template");
  box.innerHTML = html;
  const gap = `margin:0 0 ${K.paraGap(mailSize())}px`;
  for (const p of box.content.querySelectorAll("p")) {
    const st = p.getAttribute("style") || "";
    if (!/(^|;)\s*margin(-bottom)?\s*:/i.test(st)) p.setAttribute("style", st ? `${gap};${st}` : gap);
  }
  for (const f of box.content.querySelectorAll("font[size]")) {
    const px = K.FONT_PX[f.getAttribute("size").trim()];
    if (px) { f.style.fontSize = px + "px"; f.removeAttribute("size"); }
  }
  return box.innerHTML;
}

let saving = Promise.resolve();
function saveDraft(c = S.compose, opts = {}) {
  const job = saving.then(async () => {
    if (!c || c.busy) return;         // Send has it: a second copy would stay in Drafts
    const edits = c.edits;
    // closed meanwhile: what it showed when it closed, under the id the save before this one gave it
    const st = S.compose === c ? composeState(opts) : c.lastState && { ...c.lastState, replace: c.replace };
    if (!st) return;
    if (S.compose === c) setStatus(t("saving"));
    try {
      const r = await api("save_draft", st);
      // words typed while it saved are not in this copy: they still need saving, and a snapshot taken when the
      // compose closed meanwhile is newer than this one, so it keeps its words and only takes the new id
      noteDraftSaved(st.replace, r.id);
      c.replace = r.id;
      c.lastState = c.edits === edits || !c.lastState ? { ...st, replace: r.id } : { ...c.lastState, replace: r.id };
      if (c.edits === edits) c.dirty = false;
      if (S.compose === c) setStatus(t("saved"));
      refreshCounts();
    } catch (e) {
      if (S.compose === c) setStatus("");
      throw e;
    }
  });
  saving = job.catch(() => {});
  return job;
}

// close the compose, saving it when it was changed. The save runs on its own, so the next mail or draft opens at
// once instead of after the server has the old one (#210); if it fails, a pill offers to open it again.
// false when it can't close now (Send has it, or a file is still uploading).
const LEAVING = new Map();     // a draft's id -> its save still running after it was closed: { c, job }
async function leaveCompose() {
  const c = S.compose;
  if (!c) return true;
  clearTimeout(c.autosave);
  if (c.busy) return false;
  // a draft saved now would go without the file still uploading
  if (c.atts.some((a) => a.uploading)) { toast(t("att_wait"), { id: "att-wait" }); return false; }
  const dirty = c.dirty;
  if (dirty) c.lastState = composeState();
  S.compose = null;
  renderToolbar();
  if (dirty) {
    const was = c.replace, job = saveDraft(c);
    if (was) { LEAVING.set(was, { c, job }); job.finally(() => LEAVING.delete(was)).catch(() => {}); }
    job.then(() => {
      toast(t("draft_saved"));
      if (S.folder === "drafts" || S.folder === "scheduled") loadList({ quiet: true });
    }, (e) => toast(e?.message || String(e), { error: true, ms: 0, action: { label: t("open"), run: async () => {
      if (S.compose && !(await leaveCompose())) return;
      c.busy = false; c.dirty = true; S.compose = c; renderCompose();
    } } }));
  } else if (S.folder === "drafts" || S.folder === "scheduled") loadList({ quiet: true });
  return true;
}

async function closeCompose() {
  if (!(await leaveCompose())) return;
  // a draft gets a new id each time it is saved: never reopen the old one
  if (S.sel && S.folder !== "drafts" && S.folder !== "scheduled" && S.rows.some((x) => x.id === S.sel && x.folder !== "drafts")) openThread(S.sel);
  else { S.sel = null; syncSel(); showEmpty(); }
}

async function discardCompose() {
  const c = S.compose;
  if (!c || c.busy) return;           // Send is checking it: Discard waits for that to end
  clearTimeout(c.autosave);
  c.busy = true;
  await saving;
  S.compose = null;
  if (c.replace) {
    try { await api("delete_draft", { id: c.replace }); toast(t("draft_deleted")); } catch (e) { fail(e); }
    refreshCounts();
    if (S.folder === "drafts" || S.folder === "scheduled") { S.sel = null; loadList({ quiet: true }); }
  }
  if (S.sel && S.folder !== "drafts" && S.folder !== "scheduled") openThread(S.sel); else showEmpty();
}

async function sendCompose(force = false, at = null) {
  const c = S.compose;
  if (!c || c.busy) return;
  if (c.atts.some((a) => a.uploading)) return toast(t("att_wait"), { id: "att-wait" });
  clearTimeout(c.autosave);
  // busy before the first wait: a second Send, Discard or Cmd+S in the meantime does nothing
  lockCompose(c, true);
  await saving;
  const st = composeState({ commit: true });
  let r;
  try { r = await api("prepare_send", { ...st, force }); }
  catch (e) { lockCompose(c, false); return fail(e); }
  if (r.problems && r.problems.length) {
    lockCompose(c, false);
    return problemsSheet(r.problems, at);
  }
  c.busy = false;
  const was = c.replace;
  c.replace = r.id; c.dirty = false; c.lastState = { ...st, replace: r.id };
  // the draft leaves Drafts the moment it is sent, its row folding away, and comes back if the send is undone or
  // fails (#209)
  const back = leaveDrafts([was, r.id]);
  const reopen = async () => { back(); if (S.compose && !(await leaveCompose())) return; S.compose = c; renderCompose(); };
  // out of the way while it waits
  S.compose = null;
  if (S.sel && S.folder !== "drafts" && S.folder !== "scheduled") openThread(S.sel); else showEmpty();
  if (at) {
    try { await api("schedule", { id: r.id, at }); }
    catch (e) { fail(e); return reopen(); }
    toast(t("scheduled_for", laterTime(at)), { ms: 6000, action: { label: t("undo"), run: async () => {
      try { await api("unschedule", { id: r.id }); } catch (e) { return fail(e); }
      afterSchedule(); reopen();
    } } });
    back();               // scheduled: it is listed again, under Scheduled
    afterSchedule();
    return;
  }
  await sendWithUndo(r.id, reopen);
}

// a sent draft's row goes from the list at once (hidden, so a refresh in the send's pause does not bring it back);
// the function given back shows it again
function leaveDrafts(ids) {
  ids = [...new Set(ids.filter(Boolean))];
  ids.forEach((i) => hidden.add(i));
  if (S.multi.size) { ids.forEach((i) => S.multi.delete(i)); syncSel(); }
  if (ids.includes(S.sel)) { S.sel = null; syncSel(); }
  const gone = ids.map((i) => $(`.row[data-id="${CSS.escape(i)}"]`)).filter(Boolean);
  if (gone.length) {
    S.rows = S.rows.filter((x) => !ids.includes(x.id));
    shownIds = new Set(S.rows.map((x) => x.id));
    foldRows(gone).then(() => { gone.forEach((n) => n.remove()); if (!S.rows.length) renderRows(); });
  }
  let undone = false;
  return () => {
    if (undone) return;
    undone = true;
    ids.forEach((i) => hidden.delete(i));
    if (S.folder === "drafts") loadList({ quiet: true });
  };
}

// the pause after Send: Undo stops the mail before it leaves; after that it can't be called back
// The backend holds the mail through the pause as well (api send with a delay), so closing the window or
// the page does not drop it: the window asks first (glintmailClosing), a page that is gone still sends.
const HELD = new Map();         // id -> the mail in its pause: { undo, now, quiet, ok, done }
async function sendWithUndo(id, onUndo) {
  const wait = undoSeconds() * 1000;
  if (wait) {
    try { await api("send", { id, delay: wait / 1000 }); }
    catch (e) { fail(e); return onUndo?.(); }
  }
  let undone = false, rush = false, finish;
  const held = { undo: () => { undone = true; }, now: () => { rush = true; }, quiet: false, ok: false, done: new Promise((r) => { finish = r; }) };
  HELD.set(id, held);
  const tt = toast(t("sending"), wait ? { action: { label: t("undo"), run: held.undo }, ms: 0, bar: wait } : { ms: 0, icon: "loader-circle" });
  const end = Date.now() + wait;
  try {
    while (wait && Date.now() < end && !undone && !rush) await sleep(100);
    if (undone) {
      const r = await api("send_cancel", { id }).catch(() => ({ cancelled: false }));
      // too late: it had started to go out, so it is waited for below like any other send
      if (r.cancelled) { tt.close(); if (!held.quiet) onUndo?.(); return; }
    }
    tt.settle();
    await sendHeld(id, tt, onUndo, held, wait);
  } finally { HELD.delete(id); finish(); }
}
async function sendHeld(id, tt, onUndo, held, wait) {
  try {
    const res = await api(wait ? "send_wait" : "send", { id });
    if (res.cancelled) { tt.close(); return; }
    held.ok = true;
    const after = res.problems_after_sending || [];
    if (after.length) { tt.close(); toast(after.map(tr).join(" "), { error: true, ms: 12000 }); }
    else tt.done(t("sent_ok"));
    refreshCounts();
    if (["sent", "drafts", "scheduled"].includes(S.folder)) loadList({ quiet: true });
    if (S.thread && !S.compose) openThread(S.focus || S.sel);
  } catch (e) {
    tt.close();
    fail(e);
    onUndo?.();
  }
}
// the window is being closed while a mail waits out its pause (glintmail_app.py window_closing)
window.glintmailClosing = () => {
  if (!HELD.size) return api("quit_window").catch(() => {});
  api("close_asked", { open: true }).catch(() => {});
  let leaving = false;
  const away = () => { if (!leaving) api("close_asked", { open: false }).catch(() => {}); };
  const go = async (send) => {
    leaving = true;
    closeLayer();
    const all = [...HELD.values()];
    for (const h of all) { h.quiet = !send; if (send) h.now(); else h.undo(); }
    await Promise.all(all.map((h) => h.done));
    // a mail that could not go out stays open in the window, with its reason
    if (send && all.some((h) => !h.ok)) return api("close_asked", { open: false }).catch(() => {});
    api("quit_window").catch(() => {});
  };
  const box = sheet(el("div", {},
    el("h2", { html: icon("send") + esc(t("closing_sending")) }),
    el("div", { class: "sheet-acts" },
      el("button", { class: "btn", onclick: () => { closeLayer(); away(); } }, t("keep_window")),
      el("button", { class: "btn", onclick: () => go(false) }, t("cancel_sending")),
      el("button", { class: "btn primary", onclick: () => go(true) }, t("send_now")))), { onclose: away });
  box.querySelector(".btn.primary").focus();
};

function problemsSheet(problems, at = null) {
  const cap = (x) => x.charAt(0).toUpperCase() + x.slice(1);
  const box = sheet(el("div", {},
    el("h2", { html: icon("triangle-alert") + esc(t("problems")) }),
    el("ul", {}, problems.map((p) => el("li", {}, cap(tr(p))))),
    el("div", { class: "sheet-acts" },
      el("button", { class: "btn", onclick: () => { closeLayer(); $(".compose .editor")?.focus(); } }, t("keep_editing")),
      el("button", { class: "btn primary", onclick: () => { closeLayer(); sendCompose(true, at); } }, t(at ? "schedule" : "send_anyway")))));
  box.querySelector(".btn").focus();
}

// ---------------------------------------------------------------- send later

const addDays = (p, n) => { const d = new Date(Date.UTC(p.y, p.m - 1, p.d + n)); return { y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, d: d.getUTCDate() }; };
function laterMenu(anchor) {
  const now = zparts(Date.now());
  const at = (p, h) => zepoch(p.y, p.m, p.d, h, 0);
  const items = [];
  const pick = (ic, label, ts, hint) => items.push({ icon: ic, label, hint, run: () => sendCompose(false, ts) });
  if (now.h < 17) pick("sunset", t("this_evening"), at(now, 18), fmt(at(now, 18), HM));
  const tom = addDays(now, 1);
  pick("sunrise", t("tomorrow_morning"), at(tom, 8), fmt(at(tom, 8), HM));
  pick("sun", t("tomorrow_afternoon"), at(tom, 13), fmt(at(tom, 13), HM));
  const toMon = ((8 - now.wd) % 7) || 7;
  if (toMon > 1) { const mon = addDays(now, toMon); pick("calendar", t("monday_morning"), at(mon, 8), fmt(at(mon, 8), { month: "short", day: "numeric", ...HM })); }
  items.push("-", { icon: "calendar-clock", label: t("pick_time"), run: pickTimeSheet });
  menu(anchor, items);
}

function pickTimeSheet(title = "send_later", choose = (ts) => sendCompose(false, ts)) {
  const tom = addDays(zparts(Date.now()), 1);
  const pad = (n) => String(n).padStart(2, "0");
  const box = sheet(timePicker({ title, t, icon, epoch: zepoch, close: closeLayer, choose,
    zone: (TZ || SYS_TZ).replace(/_/g, " "), initial: [tom.y, pad(tom.m), pad(tom.d)].join("-") }));
  box.querySelector("input").focus();
}

function reminderMenu(anchor, id) {
  const items = ["snooze", "followup"].map((mode) => ({
    icon: "calendar-clock", label: t(mode),
    run: () => pickTimeSheet(mode, async (at) => {
      try {
        await api("snooze", { id, followup: mode === "followup", at });
        toast(t(mode), { sub: laterTime(at), action: { label: t("undo"), run: () => cancelReminder(id) } });
        await loadList({ quiet: true });
      } catch (e) { fail(e); }
    }),
  }));
  menu(anchor, [...items, "-", { icon: "calendar", label: t("reminders"), run: showReminders }]);
}
async function cancelReminder(id) {
  try {
    await api("snooze", { cancel: id });
    await loadList({ quiet: true });
    return true;
  } catch (e) { fail(e); return false; }
}
async function showReminders() {
  try {
    const { snoozed, due } = await api("snoozed");
    const open = async (id) => {
      if (S.compose && !(await leaveCompose())) return;
      closeLayer();
      if (due.some((r) => r.id === id)) await cancelReminder(id);
      await openMail(id);
    };
    sheet(remindersView({ rows: snoozed, t, time: longTime, open, cancel: cancelReminder, close: closeLayer }));
  } catch (e) { fail(e); }
}
let reminderKey = "";
function showDue(rows) {
  if (!inFront()) return;
  const key = JSON.stringify(rows.map((r) => [r.id, r.wake_at]));
  if (key === reminderKey) return;
  reminderKey = key;
  if (rows.length) toast(t("reminders") + " (" + rows.length + ")", {
    id: "reminders", sub: rows[0].subject || t("no_subject"), icon: "calendar-clock",
    action: { label: t("open"), run: showReminders },
  });
}

// drop files on the reader: attach (opens a new mail when none is open)
let dropZone = null, dragDepth = 0, dragOut = false;
const filesIn = (e) => [...(e.dataTransfer?.types || [])].includes("Files");
// an attachment being dragged out of the app (Mac) is never a drop here: no drop zone, no new mail (#151)
const hasFiles = (e) => !dragOut && filesIn(e);
const dropClear = () => { dragDepth = 0; dropZone?.remove(); dropZone = null; };
window.rdDragEnd = () => { dragOut = false; dropClear(); };
// the drag ended where the page could not hear it: the next move with no button held says so
addEventListener("mousemove", (e) => { if (dragOut && !e.buttons) window.rdDragEnd(); });
addEventListener("mousedown", () => { if (dragOut) window.rdDragEnd(); }, true);
$("#reader").addEventListener("dragenter", (e) => {
  if (!hasFiles(e)) return;
  e.preventDefault(); dragDepth++;
  if (!dropZone) { dropZone = el("div", { class: "drop-zone", html: icon("paperclip") + esc(t("drop_files")) }); $("#reader").style.position = "relative"; $("#reader").append(dropZone); }
});
$("#reader").addEventListener("dragover", (e) => { if (hasFiles(e)) e.preventDefault(); });
$("#reader").addEventListener("dragleave", () => { if (--dragDepth <= 0) { dragDepth = 0; dropZone?.remove(); dropZone = null; } });
$("#reader").addEventListener("drop", (e) => {
  if (!hasFiles(e)) return;
  e.preventDefault(); dragDepth = 0; dropZone?.remove(); dropZone = null;
  const files = [...e.dataTransfer.files];
  if (!files.length) return;
  if (S.compose) uploadFiles(files); else openCompose({ mode: "new", files });
});
// a file let go anywhere else never replaces the page with itself
window.addEventListener("dragover", (e) => { if (filesIn(e)) e.preventDefault(); });
window.addEventListener("drop", (e) => { if (filesIn(e)) e.preventDefault(); });

// ---------------------------------------------------------------- settings

// opts (all optional): tab, the page to open on; focus, the account field to put the cursor in
async function openSettings(opts) {
  opts = opts && !(opts instanceof Event) ? opts : {};
  let s;
  try { s = await api("settings"); } catch (e) { return fail(e); }
  const v = { ...s, password: "", theme: S.theme, signatures: (s.signatures || []).map((x) => ({ ...x })) };
  let tab = opts.tab || "account", sigOn = 0;
  const wrap = settingsView({ save: t("save"), cancel: t("cancel") });
  const nav = $(".settings-nav", wrap), body = $(".settings-body", wrap);
  const foot = $(".settings-foot", wrap), msg = $(".grow", foot);
  const verEl = el("span", { class: "settings-ver" }, t("version", S.boot.version));
  const updBtn = el("button", { class: "settings-upd", onclick: () => { closeLayer(); checkUpdates(); }, html: icon("download") + `<span>${esc(t("upd_check"))}</span>` });
  const saveBtn = $(".btn.primary", foot);
  const cancelBtn = $(".btn.quiet", foot);
  saveBtn.addEventListener("click", save);
  cancelBtn.addEventListener("click", closeLayer);
  // the version and the update check sit at the foot of the side list; the bar under the page holds only Cancel and Save
  const meta = el("div", { class: "settings-meta" }, updBtn, verEl);
  const tabs = [["account", "circle-user-round", "account"], ["signature", "square-pen", "signature"], ["sending", "type", "composing"],
    ["notify", "bell", "notifications"], ["appearance", "sun", "appearance"], ["privacy", "shield", "privacy"], ["region", "languages", "region"],
    ...(s.demo ? [] : [["cli", "terminal", "cli"]])];
  const drawNav = () => {
    nav.replaceChildren(el("h3", {}, t("settings")));
    for (const [k, ic, lab] of tabs) nav.append(el("button", { class: "nav-item" + (k === tab ? " on" : ""), onclick: () => { grab(); tab = k; drawNav(); draw(); }, html: icon(ic) + `<span class="label">${esc(t(lab))}</span>` }));
    nav.append(meta);
  };
  const setPref = (patch) => { Object.assign(PREFS, patch); api("prefs", patch).catch(fail); };
  // the whole window speaks the new language at once, this sheet too
  const relabelSheet = () => { saveBtn.textContent = t("save"); cancelBtn.textContent = t("cancel"); verEl.textContent = t("version", S.boot.version); updBtn.innerHTML = icon("download") + `<span>${esc(t("upd_check"))}</span>`; drawNav(); draw(); };
  let sigEd = null;
  const grab = () => {
    for (const inp of $$("input[data-k]", body)) v[inp.dataset.k] = inp.value;
    const cur = v.signatures[sigOn];
    if (sigEd && cur) { cur.html = sigEd.innerHTML; cur.name = $("input[data-sig-name]", body)?.value.trim() || ""; }
  };
  const draw = () => {
    body.replaceChildren();
    sigEd = null;
    if (tab === "account") {
      const f = el("div", { class: "form" });
      const inp = (k, type = "text", ph = "") => el("input", { type, "data-k": k, value: v[k] ?? "", placeholder: ph, spellcheck: "false", autocomplete: "off" });
      const lab = (text, ...kids) => el("label", {}, el("span", { class: "lab" }, text), ...kids);
      f.append(lab(t("name"), inp("name")), lab(t("email"), inp("user", "email")),
        lab(t("password"), inp("password", "password", s.has_password ? "••••••••" : "")));
      f.append(lab(t("incoming"), el("div", { class: "two" }, inp("imap_host"), inp("imap_port", "number"))),
        lab(t("outgoing"), el("div", { class: "two" }, inp("smtp_host"), inp("smtp_port", "number"))));
      const res = el("div");
      const testBtn = el("button", { class: "btn", onclick: async () => {
        grab(); testBtn.disabled = true; res.replaceChildren(el("span", { class: "note" }, t("testing")));
        try { const r = await api("test", v); v.folders = r.folders; res.replaceChildren(el("div", { class: "msg-ok", html: icon("circle-check") + esc(t("test_ok")) })); }
        catch (e) { res.replaceChildren(el("div", { class: "msg-err", html: icon("triangle-alert") + esc(e.message) })); }
        finally { testBtn.disabled = false; }
      } }, t("test"));
      f.append(el("div", { style: "display:flex;gap:12px;align-items:center;flex-wrap:wrap" }, testBtn, res));
      f.append(lab(t("keep_offline"), selectBox(KEEP_CHOICES.map((k) => [k, t("keep_" + k)]), v.keep_offline, (k) => { v.keep_offline = k; })), storageLine());
      body.append(el("h2", {}, t("account")), f);
    } else if (tab === "signature") {
      // a list of signatures, each with a name; one is the default for new mail, one for replies
      const sigs = v.signatures;
      sigOn = Math.min(sigOn, Math.max(0, sigs.length - 1));
      const list = el("div", { class: "seg sig-list" });
      sigs.forEach((x, k) => list.append(el("button", { class: k === sigOn ? "on" : "", onclick: () => { grab(); sigOn = k; draw(); } }, sigName(x, k))));
      const add = iconBtn("plus", t("sig_add"), () => {
        grab();
        sigs.push({ id: "s" + Date.now().toString(36), name: "", html: "" });
        sigOn = sigs.length - 1;
        if (sigs.length === 1) { v.sig_new = v.sig_new || sigs[0].id; v.sig_reply = v.sig_reply || sigs[0].id; }
        draw();
        $("input[data-sig-name]", body)?.focus();
      }, { cls: "tiny" });
      const head = el("div", { class: "sig-head" }, list, add);
      const pick = (k) => selectBox([["", t("sig_none")], ...sigs.map((x, n) => [x.id, sigName(x, n)])], v[k] || "", (val) => { grab(); v[k] = val; draw(); });
      const defaults = el("div", { class: "two-even" },
        el("label", {}, el("span", { class: "lab" }, t("sig_for_new")), pick("sig_new")),
        el("label", {}, el("span", { class: "lab" }, t("sig_for_reply")), pick("sig_reply")));
      if (!sigs.length) {
        body.append(el("h2", {}, t("signature")), el("div", { class: "form" }, head));
        return;
      }
      const cur = sigs[sigOn];
      const name = el("input", { type: "text", "data-sig-name": "", value: cur.name, placeholder: sigName({}, sigOn), maxlength: "60", spellcheck: "false", autocomplete: "off" });
      name.addEventListener("input", () => { const b = list.children[sigOn]; if (b) b.textContent = name.value.trim() || sigName({}, sigOn); });
      const del = el("button", { class: "btn", onclick: () => {
        sigs.splice(sigOn, 1);
        for (const k of ["sig_new", "sig_reply"]) if (v[k] === cur.id) v[k] = "";
        sigOn = Math.max(0, sigOn - 1);
        sigEd = null;
        draw();
      }, html: icon("trash-2", "small") + esc(t("sig_delete")) });
      sigEd = el("div", { class: "sig-edit", contenteditable: "true" });
      sigEd.innerHTML = cleanHTML(cur.html || "");
      sigEd.addEventListener("focus", () => document.execCommand("defaultParagraphSeparator", false, "div"));
      sigEd.addEventListener("paste", (e) => { const h = e.clipboardData.getData("text/html"); if (h) { e.preventDefault(); document.execCommand("insertHTML", false, cleanHTML(h, { paste: true })); } });
      body.append(el("h2", {}, t("signature")), el("div", { class: "form" }, head,
        el("label", {}, el("span", { class: "lab" }, t("sig_name")), name), sigEd,
        el("div", {}, del), defaults));
    } else if (tab === "sending") {
      const seg = segmented(UNDO_CHOICES.map((n) => [n, n ? t("seconds", n) : t("undo_off")]), undoSeconds(), (n) => setPref({ undo: n }));
      const font = selectBox(FONTS.map(([k]) => [k, fontLabel(k)]), PREFS.font || "system", (val) => { setPref({ font: val }); draw(); });
      const sample = el("div", { class: "font-sample", style: `font-family:${mailFont()};font-size:${mailSize()}px` }, t("font_sample"));
      const sizes = segmented(FONT_SIZES.map((n) => [n, String(n)]), mailSize(), (n) => { setPref({ font_size: n }); sample.style.fontSize = n + "px"; });
      body.append(el("h2", {}, t("composing")), el("div", { class: "form" },
        el("label", {}, el("span", { class: "lab" }, t("default_font")), font),
        el("div", { class: "stack" }, el("span", { class: "lab" }, t("default_size")), sizes), sample,
        el("div", { class: "stack" }, el("span", { class: "lab" }, t("undo_send")), seg)));
    } else if (tab === "notify") {
      const seg = segmented([[true, t("on")], [false, t("undo_off")]], PREFS.notify !== false, (on) => {
        setPref({ notify: on });
        sound.hidden = !on;
        if (!on) { $(".notice-off", form)?.remove(); return; }
        askNotice();
        if (window.pywebview) { noticeAsked = true; api("notice_on", { body: t("notifications") + ": " + t("on") }).catch(() => {}); }
        setTimeout(check, noticeAsked ? 1500 : 0);
        noticeAsked = false;
      });
      const form = el("div", { class: "form" }, el("div", { class: "stack" }, el("span", { class: "lab" }, t("new_mail")), seg));
      // the new-mail sound: a pick plays it, and a click on the picked one plays it again
      const hear = (k) => { if (k !== "off") api("sound", { sound: k }).catch(() => {}); };
      const sound = el("div", { class: "stack sound-pick" }, el("span", { class: "lab" }, t("sound")),
        segmented([...SOUNDS.map((k) => [k, t("snd_" + k)]), ["off", t("snd_off")]], mailSound(),
          (k) => { setPref({ sound: k }); hear(k); }, hear));
      sound.hidden = PREFS.notify === false;
      form.append(sound);
      body.append(el("h2", {}, t("notifications")), form);
      // macOS keeps its own switch for the app; when it is off, say so and lead to it
      const check = async () => {
        if (!window.pywebview || PREFS.notify === false) return;
        const r = await api("notice_state").catch(() => null);
        if (!form.isConnected) return;
        const old = $(".notice-off", form);
        if (r?.state !== "off") { old?.remove(); return; }
        if (old) return;
        form.append(el("div", { class: "msg-warn notice-off" }, el("span", {}, t("notice_off")),
          el("button", { class: "btn", onclick: () => api("notice_settings").catch(fail) }, t("notice_open"))));
        // back from System Settings: the line goes once the switch is on
        const back = () => { if (!form.isConnected) { window.removeEventListener("focus", back); return; } check(); };
        window.addEventListener("focus", back);
      };
      // a moment after the switch here: macOS may be asking its question right now
      setTimeout(check, noticeAsked ? 1500 : 0);
      noticeAsked = false;
    } else if (tab === "privacy") {
      const seg = segmented([[true, t("on")], [false, t("undo_off")]], PREFS.remote_images !== false, (on) => {
        setPref({ remote_images: on });
        rerenderBodies();
      });
      const form = el("div", { class: "form" }, el("div", { class: "stack" }, el("span", { class: "lab" }, t("remote_images")), seg));
      if (imgSenders().length) {
        const row = el("div", { class: "img-senders" }, el("span", {}, t("img_senders_n", imgSenders().length)),
          el("button", { class: "btn", onclick: () => { setPref({ img_senders: [] }); row.remove(); rerenderBodies(); } }, t("img_forget")));
        form.append(row);
      }
      body.append(el("h2", {}, t("privacy")), form);
    } else if (tab === "cli") {
      // the command, then what it may do: glintmail.check_access reads the same "cli" pref and refuses the rest
      const cmd = el("div", { class: "stack" }, el("span", { class: "lab" }, t("cli_command")));
      const acc = { read: true, write: true, send: "on", ...(PREFS.cli || {}) };
      if (acc.send === "ask") acc.send = "on";
      const keepAcc = () => setPref({ cli: { ...acc } });
      // the rows stay and change in place, so a switch slides instead of jumping
      const rows = {};
      const row = (k, pick) => {
        const sw = el("button", { class: "switch", role: "switch", "aria-labelledby": "perm-" + k,
          onclick: () => { pick(sw.getAttribute("aria-checked") !== "true"); keepAcc(); sync(); } });
        rows[k] = { box: el("div", { class: "perm" },
          el("div", { class: "perm-row" },
            el("div", { class: "perm-text" }, el("span", { class: "perm-name", id: "perm-" + k }, t("cli_" + k)),
              el("span", { class: "perm-sub" }, t("cli_" + k + "_sub"))), sw)), sw };
        return rows[k].box;
      };
      const list = el("div", { class: "perm-list" },
        row("read", (on) => { acc.read = on; }),
        row("write", (on) => { acc.write = on; }),
        row("send", (on) => { acc.send = on ? "on" : "off"; }));
      const sync = () => {
        const on = { read: acc.read, write: acc.read && acc.write !== false, send: acc.read && acc.send !== "off" };
        for (const k of ["read", "write", "send"]) {
          rows[k].sw.setAttribute("aria-checked", String(on[k]));
          rows[k].sw.disabled = k !== "read" && !acc.read;
          rows[k].box.classList.toggle("off", k !== "read" && !acc.read);
        }
      };
      sync();
      body.append(el("h2", {}, t("cli")), el("div", { class: "form cli-form" }, cmd,
        el("div", { class: "stack" }, el("span", { class: "lab" }, t("cli_access")), list)));
      const drawCli = async () => {
        const st = await api("cli_state").catch(fail);
        if (!st || !cmd.isConnected) return;
        const res = el("div", { class: "cli-res" });
        const btn = el("button", { class: "btn", onclick: async () => {
          btn.disabled = true;
          try {
            const r = await api("install_cli");
            const lines = [r.kept ? t("cli_kept", r.path) : t("cli_done", r.path)];
            if (r.path_added) lines.push(t("cli_new_terminal"));
            if (!r.kept) { st.installed = true; st.launcher = r.path; draw1(); }
            res.replaceChildren(el("div", { class: r.kept ? "msg-warn" : "msg-ok", html: (r.kept ? "" : icon("circle-check")) + esc(lines.join(" ")) }));
          } catch (e) { res.replaceChildren(el("div", { class: "msg-err", html: icon("triangle-alert") + esc(e.message) })); }
          finally { btn.disabled = false; }
        } });
        const card = el("div", { class: "cli-card" });
        const draw1 = () => {
          btn.textContent = st.installed ? t("cli_reinstall") : t("cli_install");
          card.replaceChildren(
            el("div", { class: "cli-top" }, el("span", { class: "cli-on" + (st.installed ? " yes" : "") }, t(st.installed ? "cli_installed" : "cli_not_installed")), btn),
            ...(st.installed ? [el("code", { class: "cli-path", title: st.launcher, dir: "ltr" }, st.launcher)] : []));
        };
        draw1();
        cmd.replaceChildren(cmd.firstChild, card, res);
      };
      drawCli();
    } else if (tab === "region") {
      const lang = selectBox([["system", t("system_x", LANG_NAMES.find(([k]) => k === systemLang())[1])], ...LANG_NAMES], PREFS.lang || "system", (val) => {
        setPref({ lang: val }); setLocale(PREFS); relabel(); relabelSheet();
      });
      const tz = selectBox([["system", t("system_x", SYS_TZ.replace(/_/g, " "))], ...zoneChoices()], PREFS.tz && PREFS.tz !== "system" ? PREFS.tz : "system", (val) => {
        setPref({ tz: val }); setLocale(PREFS); relabel(); draw();
      });
      body.append(el("h2", {}, t("region")), el("div", { class: "form" },
        el("label", {}, el("span", { class: "lab" }, t("language")), lang),
        el("label", {}, el("span", { class: "lab" }, t("time_zone")), tz)));
    } else {
      // the sheet stays as it is: the picked item slides over and the whole window fades to the new theme
      const seg = segmented([["system", t("system"), "monitor"], ["light", t("light"), "sun"], ["dark", t("dark"), "moon"]], v.theme,
        (k) => { v.theme = k; applyTheme(k); api("prefs", { theme: k }).catch(() => {}); });
      // ⌘+ and ⌘− step through every size (12 to 20); a size reached that way gets its own place here, so one is always lit
      const ts = segmented([...new Set([13, 14, 16, 18, textSize()])].sort((a, b) => a - b).map((n) => [n, String(n)]), textSize(), (n) => setTextSize(n));
      const icons = el("div", { class: "icon-pick", role: "radiogroup" });
      const drawIcons = () => icons.replaceChildren(...APP_ICONS.map(([k, src, lab]) => {
        const on = appIcon()[0] === k;
        return el("button", { class: "icon-opt" + (on ? " on" : ""), role: "radio", "aria-checked": on ? "true" : "false",
          onclick: () => { PREFS.icon = k; showAppIcon(); drawIcons(); api("prefs", { icon: k }).catch(fail); } },
        el("img", { src, alt: "" }), el("span", {}, t(lab)));
      }));
      drawIcons();
      const accents = el("div", { class: "accent-pick", role: "radiogroup", "aria-label": t("accent_color") });
      const drawAccents = () => accents.replaceChildren(...ACCENTS.map((k) => {
        const on = (PREFS.accent || "blue") === k;
        return el("button", { class: "accent-opt" + (on ? " on" : ""), "data-k": k, role: "radio", "aria-checked": on ? "true" : "false",
          title: t("accent_" + k), "aria-label": t("accent_" + k),
          onclick: () => {
            if ((PREFS.accent || "blue") === k) return;
            const root = document.documentElement;
            root.classList.add("theming");
            clearTimeout(applyTheme.timer);
            applyTheme.timer = setTimeout(() => root.classList.remove("theming"), 320);
            PREFS.accent = k; applyAccent(k); drawAccents(); api("prefs", { accent: k }).catch(fail);
          } });
      }));
      drawAccents();
      body.append(el("h2", {}, t("appearance")), el("div", { class: "form" }, seg,
        el("div", { class: "stack" }, el("span", { class: "lab" }, t("accent_color")), accents),
        el("div", { class: "stack" }, el("span", { class: "lab" }, t("text_size")), ts),
        el("div", { class: "stack" }, el("span", { class: "lab" }, t("app_icon")), icons)));
    }
  };
  async function save() {
    grab();
    const changed = ["name", "user", "password", "imap_host", "imap_port", "smtp_host", "smtp_port"].some((k) => String(v[k] ?? "") !== String(s[k] ?? ""));
    const sigKey = (o) => JSON.stringify([(o.signatures || []).map(({ id, name, html }) => [id, name, html]), o.sig_new || "", o.sig_reply || ""]);
    const sigChanged = sigKey(v) !== sigKey(s);
    const keepChanged = v.keep_offline !== s.keep_offline;
    if (!changed && !sigChanged && !keepChanged) return closeLayer();
    saveBtn.disabled = true;
    msg.replaceChildren();
    try {
      if (sigChanged) {
        Object.assign(s, await api("save_signatures", { signatures: v.signatures, sig_new: v.sig_new, sig_reply: v.sig_reply }));
      }
      if (keepChanged) Object.assign(s, await api("keep_offline", { keep: v.keep_offline }));
      if (!changed) { closeLayer(); toast(t("saved")); return; }
      const { signature, signatures, sig_new, sig_reply, keep_offline, ...acct } = v;
      const b = await api("save_settings", { ...acct, account: true, folders: v.folders });
      S.boot = { ...S.boot, ...b };
      closeLayer();
      renderNav();
      toast(t("saved"));
      loadList({ quiet: true });
    } catch (e) {
      msg.replaceChildren(el("span", { class: "form" }, el("span", { class: "msg-err", html: icon("triangle-alert") + esc(e.message) })));
    } finally { saveBtn.disabled = false; }
  }
  drawNav(); draw();
  sheet(wrap, { wide: true });
  if (opts.focus) $(`input[data-k="${opts.focus}"]`, body)?.focus();
}

// how far back mail stays readable offline (glintmail.KEEP_OFFLINE)
const KEEP_CHOICES = ["1w", "1m", "3m", "6m", "1y", "2y", "5y", "all"];
// how much downloaded mail this computer keeps, and a button that clears it (it is fetched again when opened)
function storageLine() {
  const gb = (n) => (n >= 1024 ** 3 ? (n / 1024 ** 3).toFixed(1) + " GB" : size(n));
  const val = el("span", { class: "storage-size" });
  const btn = el("button", { class: "btn", onclick: async () => {
    btn.disabled = true;
    try { val.textContent = gb((await api("clear_storage")).bytes); toast(t("storage_cleared")); } catch (e) { fail(e); } finally { btn.disabled = false; }
  } }, t("clear"));
  api("storage").then((r) => { val.textContent = gb(r.bytes); }).catch(() => {});
  return el("div", { class: "stack" }, el("span", { class: "lab" }, t("downloaded_mail")), el("div", { class: "storage-line" }, val, btn));
}

const UNDO_CHOICES = [0, 5, 10, 20, 30];
// Glintmail's own new-mail sounds (the app makes them, glintmail_app.SOUNDS), in Settings' order; the first is the default
const SOUNDS = ["kalimba", "glintmail", "bell", "drop"];
const mailSound = () => (PREFS.sound === "off" || SOUNDS.includes(PREFS.sound) ? PREFS.sound : SOUNDS[0]);

// the app icon the person picked (Settings, Appearance): the Dock or taskbar, the page's logos and its tab icon follow it
const APP_ICONS = [
  ["default", "logo.png", "icon_default"],
  ["classic", "logo-classic.png", "icon_classic"],
];
function appIcon() { return APP_ICONS.find(([k]) => k === PREFS.icon) || APP_ICONS[0]; }
function logoSrc() { return appIcon()[1]; }
function showAppIcon() {
  const src = logoSrc(), fav = document.querySelector('link[rel="icon"]');
  if (fav) fav.href = src;
  for (const img of document.querySelectorAll("img.logo, img.upd-logo")) img.src = src;
}

// Whole pixels. A box as wide as its text comes out a fraction wide (System = 74.516px), and every box after it
// then starts on a fraction too: WebKit draws those edges between screen pixels, soft or a pixel off, and the thumb
// of a segmented control no longer sits evenly in its track. Fixing one control at a time (#159, #161, #180, #201)
// only moved the fraction somewhere else. Instead, every box of these kinds is rounded up to whole pixels as soon as
// the browser has laid it out, for every one the app ever adds; tests/test_engines_layout.py fails if any box in
// Settings or the main window still lands on a fraction, in WebKit or Chromium, so a new kind gets added here.
const WHOLE_PX = ".seg > button, .btn, .quote-toggle, .settings-upd, .sheet:not(.wide), .wz-btn, .wz-btn > span, .wz-btn kbd, .wz-badge";
function keepWholePixels() {
  if (!window.ResizeObserver) return;
  // sizes are read when the browser reports them and written just after (a timer, which also runs in a window
  // that is not drawn, as in the tests), so one write never starts another round of reports in the same frame
  const ro = new ResizeObserver((list) => {
    const todo = [];
    for (const { target: b, borderBoxSize: s } of list) {
      const box = s?.[0] ? { w: s[0].inlineSize, h: s[0].blockSize } : b.getBoundingClientRect();
      if (!box.w) continue;                                            // not shown yet: measured when it is
      if (box.w !== Math.round(box.w)) todo.push([b, "minWidth", Math.ceil(box.w)]);
      // a dialog is centred in the window: an even height keeps its top on a whole pixel too
      if (b.classList.contains("sheet") && box.h % 2) todo.push([b, "minHeight", Math.ceil(box.h / 2) * 2]);
    }
    if (todo.length) setTimeout(() => { for (const [b, k, v] of todo) b.style[k] = v + "px"; });
  });
  const add = (n) => {
    if (n.nodeType !== 1) return;
    if (n.matches(WHOLE_PX)) ro.observe(n);
    for (const x of n.querySelectorAll(WHOLE_PX)) ro.observe(x);
  };
  const drop = (n) => {
    if (n.nodeType !== 1) return;
    if (n.matches(WHOLE_PX)) ro.unobserve(n);
    for (const x of n.querySelectorAll(WHOLE_PX)) ro.unobserve(x);
  };
  new MutationObserver((ms) => {
    for (const m of ms) {
      // new words in a box (the language changed): let it find its own width again, then round that
      // (the segmented thumb moving from button to button is not new words)
      const thumb = [...m.addedNodes, ...m.removedNodes].every((n) => n.classList?.contains("seg-thumb"));
      const own = (m.target.nodeType === 1 ? m.target : m.target.parentElement)?.closest(WHOLE_PX);
      if (own && !(m.type === "childList" && thumb) && !m.addedNodes[0]?.matches?.(WHOLE_PX)) { own.style.minWidth = ""; own.style.minHeight = ""; }
      m.addedNodes.forEach(add);
      m.removedNodes.forEach(drop);
    }
  }).observe(document.body, { childList: true, subtree: true, characterData: true });
  add(document.body);
}

// a segmented control: [value, label, icon?] items; the picked one sits on a thumb that slides to the next pick
// (the control is changed in place, never drawn again, so the slide can be seen).
// The thumb lives inside the picked button and fills it (inset: 0), so the browser lays it out on exactly the
// button's box: nothing is measured or rounded, and it lines up in WebKit at any scale, while the window is
// still zooming in too. Measured and rounded on its own (#159) it missed the button's fractional edges by up to 1px.
// Only a pick moves it: into the new button, then it slides over from where it was.
function segmented(items, value, pick, again) {
  const thumb = el("span", { class: "seg-thumb", "aria-hidden": "true" });
  const seg = el("div", { class: "seg", role: "radiogroup" });
  seg.classList.add("seg-thumbed");
  const moveTo = (b) => {
    const was = thumb.isConnected && thumb.getBoundingClientRect();   // where it is now, mid-slide too
    for (const a of thumb.getAnimations?.() || []) a.cancel();
    b.prepend(thumb);
    if (!was?.width || REDUCED.matches || !thumb.animate) return;
    const now = b.getBoundingClientRect();
    thumb.animate([{ left: was.left - now.left + "px", right: now.right - was.right + "px" }, { left: "0px", right: "0px" }],
      { duration: 240, easing: EASE });
  };
  for (const [v, label, ic] of items) {
    const b = el("button", { class: v === value ? "on" : "", role: "radio", "aria-checked": String(v === value),
      html: (ic ? icon(ic, "small") : "") + `<span>${esc(label)}</span>`, onclick: () => {
        if (b.classList.contains("on")) { again?.(v); return; }
        for (const x of $$("button", seg)) { x.classList.toggle("on", x === b); x.setAttribute("aria-checked", String(x === b)); }
        moveTo(b);
        pick(v);
      } });
    if (v === value) b.prepend(thumb);
    seg.append(b);
  }
  return seg;
}

// a native select in our own frame, with a chevron
function selectBox(options, value, onchange) {
  const sel = el("select", {});
  for (const [k, label] of options) sel.append(el("option", { value: k, selected: k === value }, label));
  sel.addEventListener("change", () => onchange(sel.value));
  return el("span", { class: "select" }, sel, el("span", { class: "select-ic", html: icon("chevron-down", "small") }));
}

// every IANA time zone, by UTC offset now, labelled "UTC+08:00  Asia / Shanghai"
let ZONES = null;
function zoneChoices() {
  if (ZONES) return ZONES;
  let names = [];
  try { names = Intl.supportedValuesOf("timeZone"); } catch { names = [SYS_TZ, "UTC"]; }
  if (!names.includes("UTC")) names.push("UTC");
  const now = new Date();
  ZONES = names.map((z) => {
    let off = "GMT";
    try { off = new Intl.DateTimeFormat("en-US", { timeZone: z, timeZoneName: "longOffset" }).formatToParts(now).find((x) => x.type === "timeZoneName")?.value || "GMT"; } catch { /* old engine */ }
    const m = off.match(/GMT([+-])(\d{2}):?(\d{2})?/);
    const mins = m ? (m[1] === "-" ? -1 : 1) * (+m[2] * 60 + +(m[3] || 0)) : 0;
    const label = "UTC" + (m ? m[1] + m[2] + ":" + (m[3] || "00") : "±00:00");
    return { z, mins, text: label + "  " + z.replace(/_/g, " ").replace(/\//g, " / ") };
  }).sort((a, b) => a.mins - b.mins || a.z.localeCompare(b.z)).map((x) => [x.z, x.text]);
  return ZONES;
}

// a new language or time zone: draw everything again in place
function relabel() {
  if (!S.boot) return;
  $("#compose-btn").dataset.tip = t("compose");
  placeCompose();
  $("#search").placeholder = t("search");
  $("#search-btn").dataset.tip = t("search");
  syncFilterUI();
  renderNav();
  renderRows();
  if (S.compose) { composeState({ commit: true }); renderCompose(); }
  else if (S.sched) openScheduled(S.sched);
  else if (S.thread) openThread(S.focus || S.sel);
  else renderToolbar();
  refreshCounts();
}

// ---------------------------------------------------------------- setup (no account yet)

// the first run: welcome, the account, connecting step by step, then what was set up (the design follows Incipit's
// first run: one measure with room around it, the words left and the form right, two counted steps, keys on the
// buttons, a closing summary). Every field and check of the old one stays: name, address, password, the servers
// (guessed from the address, or typed), the settings-file warning, test then save.
const PROVIDER_NAMES = [[/exmail\.qq\.com$/, "Tencent Exmail"], [/(^|\.)qq\.com$/, "QQ Mail"], [/gmail\.com$/, "Gmail"],
  [/(^|\.)163\.com$/, "NetEase 163"], [/(^|\.)126\.com$/, "NetEase 126"], [/yeah\.net$/, "NetEase Yeah"], [/mail\.me\.com$/, "iCloud Mail"],
  [/yahoo\.com$/, "Yahoo Mail"], [/fastmail\.com$/, "Fastmail"], [/zoho\.com$/, "Zoho Mail"], [/aliyun\.com$/, "Alibaba Mail"],
  [/qiye\.aliyun\.com$/, "Alibaba Mail"], [/office365\.com$|outlook\.com$/, "Microsoft 365"], [/gmx\./, "GMX"], [/yandex\./, "Yandex"], [/sina\.com$/, "Sina Mail"]];
const providerOf = (host) => (PROVIDER_NAMES.find(([re]) => re.test(host || "")) || [])[1] || "";
// where the provider wants an app password (or an authorization code) instead of the sign-in password
const APP_PASSWORD = { "Gmail": "https://myaccount.google.com/apppasswords", "iCloud Mail": "https://support.apple.com/102654",
  "Yahoo Mail": "https://help.yahoo.com/kb/SLN15241.html", "QQ Mail": "", "NetEase 163": "", "NetEase 126": "", "NetEase Yeah": "" };
const OUTLOOK_HOME = /@(outlook|hotmail|live|msn)\.[a-z.]+$/i;

function showSetup(boot = {}) {
  $("#app").hidden = true;
  const box = $("#setup");
  box.hidden = false;
  box.classList.add("wz");
  const v = { name: "", user: "", password: "", imap_host: "", imap_port: 993, smtp_host: "", smtp_port: 465 };
  let step = "welcome", dir = 1, open = false, guessed = "", looking = false, fieldErr = {}, problem = "", saved = null, folders = {};
  const checks = [["imap", t("wz_c_imap")], ["folders", t("wz_c_folders")], ["smtp", t("wz_c_smtp")], ["index", t("wz_c_index")]];
  let state = {};
  const ENTER = MAC ? "↩" : "Enter", ESC = MAC ? "esc" : "Esc";

  setupView(box, t("wz_back"), ESC);
  const stage = $(".wz-stage", box), foot = $(".wz-foot", box);
  const track = $(".wz-track", foot), count = $(".wz-count", foot);
  const back = $(".wz-btn.quiet", foot), next = $(".wz-btn.primary", foot);
  back.addEventListener("click", () => goBack());
  next.addEventListener("click", () => goNext());
  const lang = selectBox([["system", t("system_x", LANG_NAMES.find(([k]) => k === systemLang())[1])], ...LANG_NAMES], PREFS.lang || "system", (val) => {
    PREFS.lang = val; api("prefs", { lang: val }).catch(() => {}); setLocale(PREFS); showSetup(boot);
  });
  lang.classList.add("setup-lang");
  lang.prepend(el("span", { class: "select-lead", html: icon("languages", "small") }));
  stage.before(lang);

  // each part of a page comes in a little after the one before, from the side the page turned from
  const enter = (nodes) => nodes.forEach((n, k) => { n.classList.add("wz-in"); n.style.setProperty("--o", k); n.style.setProperty("--dx", 16 * dir + "px"); });
  const setFoot = () => {
    const counted = { account: 1, connecting: 2, finish: 2 }[step];
    foot.classList.toggle("away", !counted);
    if (!counted) return;
    count.textContent = t("wz_step", counted, 2);
    track.children[0].classList.toggle("on", counted >= 1);
    track.children[1].classList.toggle("on", counted >= 2);
    track.lastChild.style.transform = `translateX(${(counted - 1) * 16}px)`;
    back.hidden = step === "finish" || (step === "connecting" && !problem);
    const label = { account: t("sign_in"), connecting: problem ? t("wz_retry") : t("signing_in"), finish: t("wz_open") }[step];
    next.innerHTML = `<span id="wizard-action">${esc(label)}</span><kbd>${ENTER}</kbd>`;
    next.disabled = step === "connecting" && !problem;
  };
  const show = (name, d = 1) => {
    step = name; dir = d;
    stage.replaceChildren(PAGES[name]());
    setFoot();
    stage.scrollTop = 0;
  };

  const PAGES = {
    welcome() {
      const mark = el("div", { class: "wz-mark" }, el("img", { src: logoSrc(), alt: "" }));
      const promise = (ic, k) => el("li", {}, el("span", { class: "wz-tile", html: icon(ic) }),
        el("div", {}, el("b", {}, t("wz_p" + k + "_t")), el("span", {}, t("wz_p" + k + "_d" + (k === 4 ? (WIN ? "_win" : "_mac") : "")))));
      const list = el("ul", { class: "wz-promise" }, promise("search", 1), promise("globe", 2), promise("terminal", 3), promise("shield", 4));
      const go = el("button", { class: "wz-btn primary", onclick: () => show("account"), html: `<span>${esc(t("wz_start"))}</span><kbd>${ENTER}</kbd>` });
      const page = el("div", { class: "wz-page wz-cover" }, mark, el("h1", { class: "wz-wordmark" }, "Glintmail"),
        el("p", { class: "wz-tagline" }, t("wz_tagline")), list, go);
      enter([...page.children]);
      requestAnimationFrame(() => go.focus({ preventScroll: true }));
      return page;
    },
    account() {
      const inp = (k, type = "text", attrs = {}) => {
        const i = el("input", { type, value: v[k] ?? "", spellcheck: "false", autocomplete: "off", "data-k": k, ...attrs });
        i.addEventListener("input", () => { v[k] = i.value; if (fieldErr[k]) { delete fieldErr[k]; i.classList.remove("bad"); $(`[data-err="${k}"]`, page)?.classList.remove("on"); } });
        if (fieldErr[k]) i.classList.add("bad");
        return i;
      };
      const reveal = (on, kid, attrs = {}) => el("div", { class: "wz-reveal" + (on ? " on" : ""), ...attrs }, el("div", {}, kid || el("span")));
      const err = (k) => reveal(!!fieldErr[k], el("div", { class: "wz-err", html: icon("triangle-alert", "small") + `<span>${esc(fieldErr[k] || "")}</span>` }), { "data-err": k });
      const email = inp("user", "email", { placeholder: "name@company.com" });
      const pw = inp("password", "password");
      const host = (k) => inp(k, k.endsWith("port") ? "number" : "text", { class: k.endsWith("host") ? "host" : "" });
      const badge = el("div", { class: "wz-reveal" }, el("div", {}));
      const hint = el("div", { class: "wz-reveal" }, el("div", {}));
      const drawFound = () => {
        const p = providerOf(v.imap_host);
        const b = looking ? el("span", { class: "wz-badge look" }, el("i", { class: "d" }), t("wz_looking"))
          : p ? el("span", { class: "wz-badge" }, el("i", { class: "d" }), t("wz_detected", p))
          : v.imap_host ? el("span", { class: "wz-badge plain" }, el("i", { class: "d" }), t("wz_using", ""), el("span", { class: "h" }, v.imap_host)) : null;
        badge.firstChild.replaceChildren(...(b ? [b] : []));
        badge.classList.toggle("on", !!b);
        let h = null;
        if (OUTLOOK_HOME.test(v.user)) h = el("div", { class: "wz-callout warn", html: icon("triangle-alert", "small") + `<span>${esc(t("wz_outlook"))}</span>` });
        else if (p in APP_PASSWORD) {
          h = el("div", { class: "wz-callout", html: icon("key-round", "small") });
          const line = el("span", {}, t("wz_apppw", p) + " ");
          if (APP_PASSWORD[p]) line.append(el("button", { class: "link", onclick: () => api("open_url", { url: APP_PASSWORD[p] }).catch(fail), html: esc(t("wz_apppw_link")) + icon("external-link", "small") }));
          h.append(line);
        }
        hint.firstChild.replaceChildren(...(h ? [h] : []));
        hint.classList.toggle("on", !!h);
        for (const x of $$("input[data-k$='host'], input[data-k$='port']", page)) x.value = v[x.dataset.k] ?? "";
      };
      const guess = async () => {
        if (!v.user.includes("@") || guessed === v.user) return;
        guessed = v.user;
        const slow = setTimeout(() => { looking = true; drawFound(); }, 200);    // only a slow answer shows "Looking up"
        try { Object.assign(v, await api("guess_servers", { user: v.user })); } catch { /* typed by hand */ }
        clearTimeout(slow); looking = false; drawFound();
      };
      email.addEventListener("change", guess);
      email.addEventListener("blur", guess);
      const field = (label, input, ...after) => el("div", { class: "wz-field" }, el("label", { class: "lab" }, label), input, ...after);
      const dis = el("button", { class: "disclose" + (open ? " open" : ""), html: icon("chevron-right", "small") + esc(t("servers")) });
      const servers = el("div", { class: "wz-fold" + (open ? " open" : "") }, el("div", {}, el("div", { class: "wz-form" },
        field(t("incoming"), el("div", { class: "two" }, host("imap_host"), host("imap_port"))),
        field(t("outgoing"), el("div", { class: "two" }, host("smtp_host"), host("smtp_port"))), err("server"))));
      dis.addEventListener("click", () => { open = !open; dis.classList.toggle("open", open); servers.classList.toggle("open", open); });
      const form = el("div", { class: "wz-form" },
        field(t("email"), email, badge, err("user")),
        field(t("password"), pw, hint, err("password")),
        field(t("name"), inp("name")),
        el("div", {}, dis, servers));
      const bad = boot.config_error;     // the settings file has a typo: say so, and where it is (#49)
      if (bad) form.append(el("div", { class: "wz-cfg" }, el("span", { html: icon("triangle-alert", "small") }),
        el("span", {}, t("cfg_broken", bad.path), " ", el("button", { onclick: () => api("reveal", { path: bad.path }).catch(fail) }, t("cfg_show")))));
      // Enter goes to the next empty field, then signs in (an input method's Enter is its own)
      form.addEventListener("keydown", (e) => {
        if (e.key !== "Enter" || K.isIME(e) || e.target.tagName !== "INPUT") return;
        e.preventDefault(); e.stopPropagation();
        const empty = $$("input", form).filter((x) => x.offsetParent && !x.value.trim());
        const after = empty.find((x) => x.compareDocumentPosition(e.target) & Node.DOCUMENT_POSITION_PRECEDING);
        if (!e.target.value.trim() || !after || after.dataset.k === "name") goNext(); else after.focus();
      });
      const words = el("div", { class: "wz-words" }, el("h1", {}, t("setup_title")), el("p", {}, t("wz_acct_d")));
      const page = el("div", { class: "wz-page wz-spread" }, words, form);
      enter([words, ...form.children]);
      drawFound();
      requestAnimationFrame(() => ($$("input.bad", form)[0] || (v.user ? pw : email)).focus({ preventScroll: true }));
      return page;
    },
    connecting() {
      const row = ([k, label]) => {
        const s = state[k] || "wait";
        const mark = s === "run" ? `<svg class="wz-state" viewBox="0 0 20 20"><circle class="ring" cx="10" cy="10" r="8"/><circle class="arc" cx="10" cy="10" r="8"/></svg>`
          : s === "ok" ? `<svg class="wz-state" viewBox="0 0 20 20"><circle class="disc" cx="10" cy="10" r="9"/><path class="tick" d="M6.5 10.2l2.4 2.4 4.6-5"/></svg>`
          : s === "bad" ? `<svg class="wz-state" viewBox="0 0 20 20"><circle class="disc bad" cx="10" cy="10" r="9"/><path class="bang" d="M10 6v5M10 14h0"/></svg>`
          : `<svg class="wz-state" viewBox="0 0 20 20"><circle class="ring" cx="10" cy="10" r="8"/></svg>`;
        const sub = { imap: `${v.imap_host}:${v.imap_port}`, smtp: `${v.smtp_host}:${v.smtp_port}`,
          folders: Object.keys(folders).length ? Object.keys(folders).map((x) => t(x)).join(", ") : "", index: "" }[k];
        return el("div", { class: "wz-check " + s, "data-k": k }, el("span", { html: mark }),
          el("div", {}, el("div", { class: "t" }, label), el("div", { class: "s" + (k === "imap" || k === "smtp" ? " mono" : "") }, sub)));
      };
      const list = el("div", { class: "wz-checks" + (problem ? " stopped" : "") }, ...checks.map(row));
      const words = el("div", { class: "wz-words" }, el("h1", {}, t("wz_conn_t")), el("p", {}, v.user));
      const right = el("div", {}, list);
      if (problem) right.append(el("div", { class: "wz-problem", html: icon("triangle-alert", "small") + `<span>${esc(problem)}</span>` }));
      const page = el("div", { class: "wz-page wz-spread" }, words, right);
      if (!Object.keys(state).length || problem) enter([words, right]);
      return page;
    },
    finish() {
      const p = providerOf(v.imap_host);
      const who = v.name || v.user.split("@")[0];
      const line = (k, val, mono) => el("div", { class: "wz-row" }, el("span", { class: "k" }, k), el("span", { class: "v" + (mono ? " mono" : "") }, val));
      const card = el("div", { class: "wz-summary" },
        el("div", { class: "wz-who" }, el("span", { class: "wz-av" }, (Array.from(who)[0] || "?").toUpperCase()), el("div", {}, el("b", {}, who), el("span", {}, v.user))),
        ...(p ? [line(t("wz_provider"), p)] : []),
        line(t("wz_c_imap"), `${v.imap_host}:${v.imap_port}`, true), line(t("wz_c_smtp"), `${v.smtp_host}:${v.smtp_port}`, true),
        ...(Object.keys(folders).length ? [line(t("wz_c_folders"), Object.keys(folders).map((x) => t(x)).join(", "))] : []));
      const words = el("div", { class: "wz-words" }, el("h1", {}, t("wz_done_t")), el("p", {}, t("test_ok")));
      const page = el("div", { class: "wz-page wz-spread" }, words, card);
      enter([words, card]);
      requestAnimationFrame(() => next.focus({ preventScroll: true }));
      return page;
    },
  };

  const redraw = () => { const s = $(".wz-checks", stage); if (s) { const keep = dir; dir = 0; stage.replaceChildren(PAGES.connecting()); dir = keep; } setFoot(); };
  async function connect() {
    problem = ""; state = { imap: "run" }; folders = {};
    show("connecting");
    // where a failure belongs: a sign-in failure under the password, a server's under its settings
    const failed = (k, e) => {
      state[k] = "bad"; problem = e.message;
      if (/sign-in failed|登录失败|password|密码/i.test(e.message)) fieldErr.password = e.message;
      else if (/^(Incoming|Outgoing) server|server|服务器|port|端口/i.test(e.message)) { fieldErr.server = e.message; open = true; }
      redraw();
    };
    try {
      if (!v.imap_host && v.user.includes("@")) {
        try { Object.assign(v, await api("guess_servers", { user: v.user })); } catch { /* below */ }
      }
      const r = await api("test", { ...v, only: "imap" });
      folders = r.folders || {};
      state = { imap: "ok", folders: "ok", smtp: "run" }; redraw();
    } catch (e) { return failed("imap", e); }
    try {
      await api("test", { ...v, only: "smtp" });
      state.smtp = "ok"; state.index = "run"; redraw();
    } catch (e) { return failed("smtp", e); }
    try {
      saved = await api("save_settings", { ...v, account: true, folders });
      state.index = "ok"; redraw();
    } catch (e) { return failed("index", e); }
    setTimeout(() => show("finish"), 360);
  }
  function goNext() {
    if (step === "welcome") return show("account");
    if (step === "account") {
      fieldErr = {};
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v.user.trim())) fieldErr.user = t("wz_need_email");
      if (!v.password) fieldErr.password = t("wz_need_password");
      if (Object.keys(fieldErr).length) return show("account", 0);
      return connect();
    }
    if (step === "connecting" && problem) return connect();
    if (step === "finish" && saved) { box.hidden = true; box.classList.remove("wz"); document.removeEventListener("keydown", onKeySetup, true); start(saved); }
  }
  function goBack() {
    if (step === "account") return show("welcome", -1);
    if (step === "connecting" && problem) return show("account", -1);
  }
  const onKeySetup = (e) => {
    if (box.hidden || K.isIME(e)) return;
    if (e.key === "Escape") { e.preventDefault(); goBack(); }
    else if (e.key === "Enter" && e.target.tagName !== "INPUT" && e.target.tagName !== "SELECT" && !(e.target.tagName === "BUTTON" && e.target !== next)) {
      e.preventDefault(); goNext();
    }
  };
  if (showSetup.onKey) document.removeEventListener("keydown", showSetup.onKey, true);   // a language change draws it again
  showSetup.onKey = onKeySetup;
  document.addEventListener("keydown", onKeySetup, true);
  show("welcome");
}

// ---------------------------------------------------------------- keys

function setTextSize(n) {
  if (!TEXT_SIZES.includes(n) || n === textSize()) return;
  savePref({ text_size: n });
  refreshFrames();
}
function stepTextSize(d) {
  if (!d) return setTextSize(14);
  const k = TEXT_SIZES.indexOf(textSize());
  const n = TEXT_SIZES[Math.max(0, Math.min(TEXT_SIZES.length - 1, k + d))];
  if (n !== textSize()) { setTextSize(n); toast(t("text_size") + " " + n, { id: "zoom", ms: 1400 }); }
}

// Keep outgoing components mounted until the original CSS exit animation ends.
function onRemoval(node, parent, dispose) {
  const observer = new MutationObserver(() => {
    if (node.isConnected) return;
    observer.disconnect();
    dispose();
  });
  observer.observe(parent, { childList: true });
}
function shortcutsSheet() {
  const view = shortcuts(MOD, t);
  sheet(view.node).classList.add("keys-sheet");
  onRemoval(view.node, $("#layer"), view.dispose);
}

function typing(e) {
  const n = e.target;
  return n && (n.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(n.tagName));
}
function onKey(e) {
  if (K.isIME(e)) return;             // Esc, Enter and Backspace belong to the input method's candidate
  const mod = isMod(e);
  // Sync now; the web view would otherwise reload the whole page and drop what is open, a compose too
  if ((mod && !e.altKey && e.key.toLowerCase() === "r") || e.key === "F5") { e.preventDefault(); syncNow(); return; }
  if (mod && e.key.toLowerCase() === "k") { e.preventDefault(); openSearch(); return; }
  if (mod && e.key === ",") { e.preventDefault(); openSettings(); return; }
  if (mod && e.key === "/") { e.preventDefault(); shortcutsSheet(); return; }
  // the open mail alone, never the whole window
  if (mod && !e.altKey && e.key.toLowerCase() === "p") { e.preventDefault(); if (!layerOpen()) printMail(); return; }
  if (mod && !e.altKey && (e.key === "=" || e.key === "+" || e.key === "-" || e.key === "0")) {
    e.preventDefault(); stepTextSize(e.key === "0" ? 0 : e.key === "-" ? -1 : 1); return;
  }
  if (layerOpen()) { if (e.key === "Escape") closeLayer(); else menuKey(e); return; }
  if (e.key === "Escape" && $("#app").classList.contains("side-open")) { e.preventDefault(); sideOpen(false); return; }
  if (S.compose) {
    if (mod && e.key === "Enter") { e.preventDefault(); sendCompose(); return; }
    if (mod && e.key.toLowerCase() === "s") { e.preventDefault(); if (!S.compose.busy) saveDraft().catch(fail); return; }
    if (e.key === "Escape" && !e.defaultPrevented) { e.preventDefault(); closeCompose(); return; }
    // the mailbox's single keys (Backspace, R, J...) never act while a mail is being written, even when
    // focus fell to the page after a click on a button
    return;
  }
  // in a text box Cmd+Z stays the text's own undo; a compose never gets here
  if (mod && !e.shiftKey && !e.altKey && e.key.toLowerCase() === "z" && !typing(e)) { e.preventDefault(); undoMove(); return; }
  if (mod && e.key.toLowerCase() === "a" && !typing(e) && !S.compose) { e.preventDefault(); selectAll(); return; }
  if (typing(e) || mod || e.altKey) return;
  const id = S.focus || S.sel;
  const k = e.key;
  if (S.multi.size > 1) {
    const ids = [...S.multi];
    if (k === "Escape") { e.preventDefault(); clearMulti(); }
    else if (k === "e") { e.preventDefault(); moveMail(ids, "archive"); }
    else if (k === "#" || k === "Delete" || k === "Backspace") { e.preventDefault(); if (!ids.map(rowOf).every((r) => r?.folder === "trash")) moveMail(ids, "trash"); }
    else if (k === "v") { e.preventDefault(); moveKey(ids); }
    else if (k === "l") { e.preventDefault(); labelKey(ids); }
    else if (k === "u") { e.preventDefault(); toggleUnread(); }
    else if (k === "s") { e.preventDefault(); toggleFlag(); }
    else if (k === "j" || k === "ArrowDown" || k === "k" || k === "ArrowUp") { e.preventDefault(); S.multi.clear(); step(k === "j" || k === "ArrowDown" ? 1 : -1); }
    else if (k === "c") { e.preventDefault(); openCompose({ mode: "new" }); }
    else if (k === "/") { e.preventDefault(); openSearch(); }
    return;
  }
  if (k === "j" || k === "ArrowDown") { e.preventDefault(); step(1); }
  else if (k === "k" || k === "ArrowUp") { e.preventDefault(); step(-1); }
  else if (k === "c") { e.preventDefault(); openCompose({ mode: "new" }); }
  else if (k === "/") { e.preventDefault(); openSearch(); }
  else if (k === "Escape" && S.person) { e.preventDefault(); closePerson(); }
  else if (!S.thread) return;
  else if (k === "r") { e.preventDefault(); openCompose({ mode: "reply", id }); }
  else if (k === "a") { e.preventDefault(); openCompose({ mode: "replyall", id }); }
  else if (k === "f") { e.preventDefault(); openCompose({ mode: "forward", id }); }
  else if (k === "e") { e.preventDefault(); const mv = moveId(); if (S.thread.rows.find((x) => x.id === mv)?.folder !== "archive") moveMail([mv], "archive"); }
  else if (k === "#" || k === "Delete" || k === "Backspace") { e.preventDefault(); const mv = moveId(); if (S.thread.rows.find((x) => x.id === mv)?.folder !== "trash") moveMail([mv], "trash"); }
  else if (k === "v") { e.preventDefault(); moveKey([moveId()]); }
  else if (k === "l") { e.preventDefault(); labelKey([moveId()]); }
  else if (k === "u") { e.preventDefault(); toggleUnread(); }
  else if (k === "s") { e.preventDefault(); toggleFlag(); }
  else if (k === "Escape" && S.query) clearSearch();
}
document.addEventListener("keydown", onKey);

// ---------------------------------------------------------------- list width

// While a column edge is dragged, a text field with the caret in it is let go and given back on release.
// In the Mac app (WebKit) a focused field has its caret placed again, and the input method asked where it
// is, on every frame the layout changes: dragging with the search open was very slow (21st Nov 2026).
const dragFocus = {
  held: null, start: 0, end: 0,
  take() {
    const a = document.activeElement;
    if (!a || !a.matches?.("input, textarea")) return;
    this.held = a; this.start = a.selectionStart; this.end = a.selectionEnd;
    a.blur();
  },
  give() {
    const a = this.held;
    this.held = null;
    if (!a || !a.isConnected) return;
    a.focus({ preventScroll: true });
    try { a.setSelectionRange(this.start, this.end); } catch { /* not a text field */ }
  },
};

(() => {
  const sp = $("#splitter"), app = $("#app");
  // one width per screen frame; the open mail keeps its width while the line moves (laying a long mail out
  // again on every mouse move is what made this slow) and fits the new width once, on release
  sp.addEventListener("mousedown", (e) => {
    e.preventDefault();
    const x0 = e.clientX, w0 = $("#list-col").offsetWidth;
    let x = x0, q = 0;
    const kids = [...$("#pane").children];
    for (const k of kids) k.style.width = k.offsetWidth + "px";
    dragFocus.take();
    app.classList.add("resizing");
    const apply = () => { q = 0; app.style.setProperty("--list-w", Math.max(280, Math.min(600, w0 + x - x0)) + "px"); };
    const move = (ev) => { x = ev.clientX; if (!q) q = requestAnimationFrame(apply); };
    const up = () => {
      removeEventListener("mousemove", move); removeEventListener("mouseup", up);
      if (q) { cancelAnimationFrame(q); apply(); }
      app.classList.remove("resizing");
      for (const k of kids) k.style.width = "";
      dragFocus.give();
      api("prefs", { list_width: $("#list-col").offsetWidth }).catch(() => {});
    };
    addEventListener("mousemove", move); addEventListener("mouseup", up);
  });
})();

// the sidebar's width: drag its right edge (180 to 360 pixels); a double-click goes back to the default width
(() => {
  const grip = $("#side-grip"), app = $("#app");
  const SIDE_MIN = 180, SIDE_MAX = 360;
  grip.addEventListener("mousedown", (e) => {
    if (e.button) return;
    e.preventDefault();
    const x0 = e.clientX, w0 = $(".side").offsetWidth;
    let x = x0, q = 0;
    const kids = [...$("#pane").children];
    for (const k of kids) k.style.width = k.offsetWidth + "px";
    dragFocus.take();
    app.classList.add("side-sizing");
    const apply = () => { q = 0; app.style.setProperty("--side-pick", Math.round(Math.max(SIDE_MIN, Math.min(SIDE_MAX, w0 + x - x0))) + "px"); };
    const move = (ev) => { x = ev.clientX; if (!q) q = requestAnimationFrame(apply); };
    const up = () => {
      removeEventListener("mousemove", move); removeEventListener("mouseup", up);
      if (q) { cancelAnimationFrame(q); apply(); }
      app.classList.remove("side-sizing");
      for (const k of kids) k.style.width = "";
      dragFocus.give();
      if (x === x0) return;
      PREFS.side_width = $(".side").offsetWidth;
      api("prefs", { side_width: PREFS.side_width }).catch(() => {});
    };
    addEventListener("mousemove", move); addEventListener("mouseup", up);
  });
  grip.addEventListener("dblclick", () => {
    app.style.removeProperty("--side-pick");
    PREFS.side_width = 0;
    api("prefs", { side_width: 0 }).catch(() => {});
  });
})();

// ---------------------------------------------------------------- status

// new mail while the window is not in front: the browser's own notice, and a click on it opens the mail
let noticeAsked = false; // Settings just switched notices on
const canNotice = () => "Notification" in window && Notification.permission === "granted" && PREFS.notify !== false;
function askNotice() {
  if (!("Notification" in window) || Notification.permission !== "default" || PREFS.notify === false) return;
  try { Notification.requestPermission()?.catch?.(() => {}); } catch { /* not in this window */ }
}
const inFront = () => document.hasFocus() && !document.hidden;
async function openNews(one) {
  await openFolder("inbox");
  if (one && rowOf(one.id)) selectRow(one.id);
}
function notice(live, one) {
  try {
    const names = [...new Set(live.map((x) => who(x.from)))];
    const n = new Notification(one ? who(one.from) : t("n_new_mail", live.length),
      { body: one ? one.subject || t("no_subject") : names.slice(0, 3).join(", "), tag: "glintmail-news" });
    n.onclick = () => { window.focus(); n.close(); openNews(one); };
  } catch { /* the line at the bottom still shows */ }
}
async function refreshCounts() {
  try {
    const st = await api("status", { focus: inFront(), web_notice: canNotice(), rev: S.rev, inbox_stamp: watchedInbox() });
    applyStatus(st);
    showDue(st.reminders || []);
  } catch { /* next poll */ }
}
// new mail: the list shows it (the row, its dot, the Inbox count), so the page adds no pill of its own; with the
// window behind another one the system's notice says it
function showNews(feed) {
  const fresh = (feed || []).filter((x) => x.n > S.newsN);
  if (!fresh.length) return;
  S.newsN = Math.max(...fresh.map((x) => x.n));
  const now = Date.now() / 1000, live = fresh.filter((x) => now - x.at < 90);
  if (PREFS.notify === false || !live.length) return;
  if (!inFront() && canNotice()) notice(live, live.length === 1 ? live[0] : null);
}
// a hand-off from glintmail in a terminal or an assistant: show this mail, or a draft is ready
async function openMail(id) {
  const key = id.slice(0, id.lastIndexOf(":"));
  await openFolder(key);
  if (rowOf(id)) selectRow(id); else openThread(id);
}
// "Draft ready: %s" as a pill: the words before the subject lead, the subject follows in a softer grey (opts.sub)
function headOf(key) {
  return t(key, "\u0000").split("\u0000")[0].replace(/[\s:：]+$/u, "");
}
async function showAsks(asks) {
  const now = Date.now() / 1000;
  const fresh = (asks || []).filter((x) => x.n > S.asksN);
  if (!fresh.length) return;
  S.asksN = Math.max(...fresh.map((x) => x.n));
  for (const x of fresh.filter((x) => now - x.at < 600)) {
    if (x.kind === "open") await openMail(x.id);
    else draftAsk(x);
  }
}
// a draft from the command line. With --replace it takes the place of one (#215): Drafts shows the new one; the
// same draft open here loads again, or, with changes not yet saved, a pill asks before it is replaced
async function draftAsk(x) {
  const sub = x.subject || t("no_subject"), c = S.compose;
  const swap = x.replaces && c && c.replace === x.replaces;
  if (x.replaces) noteDraftSaved(x.replaces, x.id);
  if (S.folder === "drafts") loadList({ quiet: true });
  const load = async () => {
    if (S.compose !== c) return;
    clearTimeout(c.autosave); S.compose = null;
    await openCompose({ mode: "draft", id: x.id });
  };
  if (!swap) return toast(headOf("draft_ready"), { sub, bar: 6000, id: "ask", ms: 6000, seen: "screen", action: { label: t("open"), run: () => openMail(x.id) } });
  if (!c.dirty && !c.busy) { await load(); return toast(headOf("draft_updated"), { sub, icon: "check", id: "ask" }); }
  // kept as it is, a save here takes the place of the new one
  c.replace = x.id;
  toast(headOf("draft_changed"), { sub, id: "ask", ms: 0, action: { label: t("load_new"), run: load } });
}
window.glintmailPoll = () => refreshCounts();
function applyStatus(st) {
  S.boot.folders = st.folders;
  // labels the command line made, renamed or deleted while the app was open
  const labelsMoved = st.labels && JSON.stringify(st.labels) !== JSON.stringify(S.boot.labels || []);
  if (labelsMoved) S.boot.labels = st.labels;
  S.update = st.update;
  updateNote(st.update_note);
  const wasSyncing = S.syncing;
  S.syncing = st.syncing;
  renderNav();
  offerUpdateOnce();
  S.status = st;
  drawProblem();
  // a sync that ends asks again whether a folder not yet opened has been now, even with no new mail (#187)
  if (st.rev !== S.rev || (wasSyncing && !S.syncing && S.unfetched)) {
    S.rev = st.rev;
    if (!st.same_inbox || st.same_inbox !== watchedInbox()) loadList({ quiet: true });
  }
  else if (wasSyncing !== S.syncing && !S.rows.length) renderRows();
  if (labelsMoved && st.rev === S.rev) { renderRows(); drawDocLabels(); }
  showNews(st.news);
  showAsks(st.asks);
}

// ---- a problem with the mailbox: a small card floating at the foot of the list (it never pushes the list),
// shaped by what the person can do about it:
//   offline / server not answering (fixes itself): a quiet line, when mail last came in, the next try, "Try now"
//   sign-in, no password, no account (needs the person): what is wrong and one button straight to the field
//   anything else the server said: a neutral card, "Retry" and "Copy details" (the server's own words)
// The backend's status says which (error_kind), when mail last came in (last_sync) and the next try (retry_at).
const PROBLEM_KIND = [[/^(Sign-in failed)/, "auth"], [/^(No password saved|No account yet)/, "config"],
  [/^(Can't find the mail server|The mail server did not answer|Can't reach the mail server)/, "offline"]];
const problemKind = (st) => st.error_kind || PROBLEM_KIND.find(([re]) => re.test(st.error))?.[1] || "server";
const prob = { key: null, dismissed: null, tryAt: 0, timer: 0 };
function syncedAt(ts) { return dayKey(ts * 1000) === dayKey(Date.now()) ? fmt(ts, HM) : shortTime(ts); }
function retryNow() {
  prob.tryAt = Date.now();
  drawProblem();
  api("sync").catch(() => {});
  setTimeout(refreshCounts, 1500);
  setTimeout(refreshCounts, 4000);
}
function drawProblem() {
  const st = S.status || {}, b = $("#banner");
  const kind = st.error ? problemKind(st) : null;
  const key = st.error ? kind + "|" + st.error : null;
  account.update((old) => ({ ...old, alert: !!key }));
  $("#here-btn")?.classList.toggle("alert", !!key);       // the sidebar is a drawer: its button carries the dot
  clearTimeout(prob.timer);
  if (!key || prob.dismissed === key) {
    if (!b.hidden && !b.classList.contains("out")) {
      b.classList.add("out");
      setTimeout(() => { if (b.classList.contains("out")) { b.hidden = true; b.classList.remove("out"); } }, REDUCED.matches ? 0 : 180);
    }
    prob.key = prob.sig = null;
    return;
  }
  // the next try, counted down; a spinner while it runs
  const busy = st.syncing || Date.now() - prob.tryAt < 2500;
  const left = st.retry_at ? Math.ceil(st.retry_at - Date.now() / 1000) : null;
  const next = busy ? t("st_retrying") : left > 0 ? t("st_retry_in", left) : left != null ? t("st_retrying") : "";
  const meta = [st.last_sync ? t("st_last", syncedAt(st.last_sync)) : "", kind === "offline" || kind === "server" ? next : ""].filter(Boolean).join(" · ");
  let ic, tone = "", title, sub = "", acts = [];
  const settingsAt = (focus) => () => openSettings({ tab: "account", focus });
  if (kind === "offline") {
    const net = !navigator.onLine || /^Can't find the mail server/.test(st.error);
    ic = net ? "wifi-off" : "cloud-off"; tone = "quiet";
    title = t(net ? "st_offline" : "st_noreply"); sub = t("st_still");
    acts = [el("button", { class: "link-btn", onclick: retryNow, disabled: busy }, t("st_try_now"))];
  } else if (kind === "auth" || kind === "config") {
    const k = /^No account yet/.test(st.error) ? "b_acct" : /^No password saved/.test(st.error) ? "b_pw" : "b_signin";
    ic = k === "b_acct" ? "circle-user-round" : "key-round"; tone = "warn";
    title = t(k + "_title"); sub = STR[k + "_sub"] || "";
    acts = [el("button", { class: "btn primary", onclick: settingsAt(k === "b_acct" ? "user" : "password") }, k === "b_acct" ? t("b_acct_btn") : t("st_enter_pw"))];
  } else {
    ic = "triangle-alert";
    title = t("st_server"); sub = tr(st.error);
    acts = [el("button", { class: "btn", onclick: retryNow, disabled: busy }, t("st_retry")),
      iconBtn("copy", t("st_details"), () => copyText(st.error_detail || st.error), { cls: "tiny" })];
  }
  if (st.retry_at || busy) prob.timer = setTimeout(drawProblem, 1000);
  // drawn again only when more than the countdown changed (a hovered button stays as it is)
  const sig = JSON.stringify([key, title, sub, !!meta, busy, LANG]);
  if (sig === prob.sig && !b.hidden && !b.classList.contains("out")) {
    const m = $(".banner-meta", b);
    if (m) m.textContent = meta;
    return;
  }
  prob.sig = sig;
  b.className = "banner" + (tone ? " " + tone : "");
  b.replaceChildren(
    el("span", { class: "banner-ic", html: icon(busy && kind !== "auth" && kind !== "config" ? "loader-circle" : ic, busy && kind !== "auth" && kind !== "config" ? "spin" : "") }),
    el("div", { class: "banner-text", title: kind === "server" ? tr(st.error) : null },
      el("div", { class: "banner-title" }, el("b", {}, title)),
      sub ? el("span", { class: "banner-sub" }, sub) : null),
    el("div", { class: "banner-acts" }, el("span", { class: "banner-meta" }, meta), ...acts),
    iconBtn("x", t("st_dismiss"), () => { prob.dismissed = key; drawProblem(); }, { cls: "tiny banner-x" }));
  if (b.hidden) { b.hidden = false; if (!REDUCED.matches) b.classList.add("in"); setTimeout(() => b.classList.remove("in"), 260); }
  prob.key = key;
}
// what's new in a version (app/whatsnew.json; the release carries the same), in the app's language
// (a command in `backticks` shows in the code font)
const noteText = (x) => (x && (x[LANG] || x.en)) || "";
const noteLine = (s) => s.split("`").map((p, i) => (i % 2 ? el("code", {}, p) : p));
function notesBox(n) {
  const box = el("div", { class: "upd-notes" });
  for (const s of n?.sections || []) {
    if (s.title) box.append(el("h3", {}, noteText(s.title)));
    box.append(el("ul", {}, s.items.map((i) => el("li", { html: icon("check", "small") }, el("span", {}, noteLine(noteText(i)))))));
  }
  return box;
}
// the top of both windows: the app's icon and one line
const updHead = (title) => el("div", { class: "upd-head" }, el("img", { class: "upd-logo", src: logoSrc(), alt: "" }), el("h2", {}, title));
const allChanges = (url) => el("button", { class: "link-btn upd-all", onclick: () => api("open_url", { url }).catch(fail) }, t("upd_all"));
// The update window: the new version, what it brings, and one button. Homebrew, winget and a clone update from a
// terminal (Copy); the app updates itself (Update downloads and checks the release's setup or .dmg, Restart puts it
// in and opens the new version); a Mac copy that can't replace itself (on the disk image, in a folder it may not
// write) from the download page (#76)
let updSheet = null;
function updateSheet() {
  const u = S.update;
  if (!u) return;
  const status = el("div", { class: "upd-status" }), go = el("button", { class: "btn primary", onclick: updateGo });
  const box = sheet(el("div", { class: "upd" }, updHead(t("upd_avail", "v" + u.version)), u.notes ? notesBox(u.notes) : null,
    u.command ? el("p", { class: "sheet-sub upd-cmd" }, t("run_cmd", u.command)) : null, status,
    el("div", { class: "sheet-acts" }, u.notes ? allChanges(u.url) : null, el("span", { class: "grow" }),
      el("button", { class: "btn", onclick: closeLayer }, t("upd_later")), go)), { onclose: () => { updSheet = null; } });
  updSheet = { box, status, go };
  drawUpdSheet();
  go.focus();
}
function drawUpdSheet() {
  if (!updSheet) return;
  const { box, status, go } = updSheet, u = S.update;
  if (!box.isConnected || !u) { updSheet = null; return; }
  const pct = u.step === "ready" ? 100 : u.total ? Math.min(99, Math.floor((100 * (u.done || 0)) / u.total)) : 0;
  const line = u.step === "downloading" ? t("upd_downloading", pct + "%") : u.step === "ready" ? t("upd_ready", "v" + u.version)
    : u.step === "restarting" ? t("upd_restarting") : "";
  status.hidden = !line;
  if (line) status.replaceChildren(el("div", {}, line), el("div", { class: "upd-bar" }, el("i", { style: `width:${pct}%` })));
  const busy = u.step === "downloading" || u.step === "restarting";
  const label = u.command ? t("copy") : !u.install ? t("upd_get") : u.step === "ready" ? t("upd_restart_btn") : t("upd_install");
  go.disabled = busy;
  const html = (busy ? icon("loader-circle", "small spin") : "") + esc(label);
  if (go.innerHTML !== html) go.innerHTML = html;
}
function updateGo() {
  const u = S.update;
  if (!u) return;
  if (u.command) copyText(u.command);
  else if (u.install) installUpdate();
  else { api("open_url", { url: u.url }).catch(fail); closeLayer(); }
}
// once for each new version: the window opens by itself when nothing else is open and nothing is being typed
function offerUpdateOnce() {
  const u = S.update;
  if (!u || S.boot.demo || PREFS.update_shown === u.version || u.step || layerOpen()) return;
  if (document.activeElement?.matches?.("input, textarea, [contenteditable], [contenteditable] *")) return;
  savePref({ update_shown: u.version });
  updateSheet();
}
async function installUpdate() {
  const u = S.update;
  if (!u || u.step === "downloading" || u.step === "restarting") return;
  if (u.step === "ready") return restartUpdate();
  u.step = "downloading";
  drawUpdate();
  const timer = setInterval(refreshCounts, 700);
  try {
    const r = await api("install_update");
    S.update = r.update;
    if (!updSheet?.box.isConnected) toast(t("upd_ready", "v" + u.version), { id: "upd", ms: 0, action: { label: t("upd_restart_btn"), run: restartUpdate } });
  } catch (e) {
    if (S.update) delete S.update.step;
    fail(e);
  } finally {
    clearInterval(timer);
    drawUpdate();
  }
}
async function restartUpdate() {
  try {
    const r = await api("restart_update");
    S.update = r.update;
    drawUpdate();
  } catch (e) { fail(e); }
}
// after a restart for an update made in the app: say once how it went (its window showed what's new before, #143)
function updateNote(n) {
  if (!n || S.updNote) return;
  S.updNote = true;
  api("update_note_seen").catch(() => {});
  if (n.ok && !S.boot.whatsnew) toast(t("upd_done", "v" + n.to), { id: "upd", ms: 6000 });
  else if (!n.ok) toast(t("upd_failed", "v" + n.to, "v" + n.from), { id: "upd", error: true, ms: 15000 });
}
const RELEASE_TAG = "https://github.com/erict16/glintmail/releases/tag/v";
// the first start after an update, whichever way it came: what this version brings, once
function whatsNewSheet(n) {
  api("whatsnew_seen").catch(() => {});
  const ok = el("button", { class: "btn primary", onclick: closeLayer }, t("upd_ok"));
  sheet(el("div", { class: "upd" }, updHead(t("upd_after", "v" + n.version)), notesBox(n),
    el("div", { class: "sheet-acts" }, allChanges(RELEASE_TAG + n.version), el("span", { class: "grow" }), ok)));
  ok.focus();
}
$("#update").addEventListener("click", () => { if (S.update) updateSheet(); });
async function checkUpdates() {
  toast(t("upd_checking"), { id: "upd" });
  let r;
  try { r = await api("check_update"); } catch (e) { for (const n of $$('.toast[data-id="upd"]', $("#toasts"))) n.replaceWith(); return fail(e); }
  S.update = r.update;
  renderNav();
  for (const n of $$('.toast[data-id="upd"]', $("#toasts"))) n.replaceWith();
  if (r.update) updateSheet();
  else toast(t("upd_latest"), { sub: "v" + r.version, id: "upd" });
}

// ---------------------------------------------------------------- start

document.documentElement.classList.add(MAC ? "mac" : WIN ? "win" : "other");
function fullScreenCheck() {
  document.documentElement.classList.toggle("fullscreen", innerHeight >= screen.height - 1 && innerWidth >= screen.width - 1);
}
addEventListener("resize", fullScreenCheck);
function nativeWindow() {
  document.documentElement.classList.add("native");
  syncWindowTheme();
  if (WIN) winFrame();
}
// Windows: the app draws its own title bar (win_frameless in glintmail_app.py). The window buttons sit in the
// toolbar's row and are drawn like its icons (thin lines, round hover), so they belong to the app rather than to a
// strip on top of it; the bars move the window through Windows, so it still snaps to the sides
// the window buttons' marks, on a 16-pixel grid with half-pixel lines so they stay sharp
const WIN_GLYPH = Object.fromEntries(Object.entries({
  min: '<path d="M3.5 8.5h9"/>',
  max: '<rect x="3.5" y="3.5" width="9" height="9" rx="2"/>',
  restore: '<rect x="3.5" y="5.5" width="7" height="7" rx="1.5"/><path d="M6 3.5h4.5a2 2 0 0 1 2 2V10"/>',
  close: '<path d="m4 4 8 8M12 4l-8 8"/>',
}).map(([k, d]) => [k, `<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`]));
async function winFrame() {
  // the page can be ready before the window has dropped Windows' title bar, so ask again for a few seconds
  let st;
  for (let i = 0; i < 20; i++) {
    try { st = await api("win", { do: "state" }); } catch { return; }
    if (st.frameless) break;
    await new Promise((r) => setTimeout(r, 250));
  }
  if (!st.frameless) return;
  const root = document.documentElement, box = $("#win-ctl");
  root.classList.add("frameless");
  const press = (what) => api("win", { do: what }).then((r) => setMax(r.max)).catch(() => {});
  const btn = (cls, what) => el("button", { class: "win-btn " + cls, tabindex: "-1", onclick: () => press(what) });
  const minB = btn("min", "min"), maxB = btn("max", "max"), closeB = btn("close", "close");
  function setMax(m) {
    root.classList.toggle("win-max", !!m);
    maxB.innerHTML = WIN_GLYPH[m ? "restore" : "max"];
    minB.innerHTML = WIN_GLYPH.min; closeB.innerHTML = WIN_GLYPH.close;
    minB.dataset.tip = t("win_min"); maxB.dataset.tip = t(m ? "win_restore" : "win_max"); closeB.dataset.tip = t("win_close");
    for (const b of [minB, maxB, closeB]) b.setAttribute("aria-label", b.dataset.tip);
  }
  box.replaceChildren(minB, maxB, closeB);
  box.classList.add("pywebview-drag-region");      // the room around the buttons moves the window too
  box.hidden = false;
  setMax(st.max);
  let rt;
  addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => api("win", { do: "state" }).then((r) => setMax(r.max)).catch(() => {}), 120); });
  // a press on a bar moves the window; a double press maximizes it, as on a real title bar
  document.addEventListener("mousedown", (e) => {
    if (e.button !== 0 || !e.target.closest(".pywebview-drag-region") || e.target.closest(".win-btn")) return;
    e.preventDefault();
    press(e.detail === 2 ? "max" : "drag");
  });
}
if (window.pywebview) nativeWindow();
else window.addEventListener("pywebviewready", nativeWindow);

function start(boot) {
  S.boot = boot;
  S.newsN = Math.max(0, ...(boot.news || []).map((x) => x.n));
  S.asksN = 0;        // a mail asked for before the app was open is still shown
  applyTheme(boot.theme);
  $("#app").hidden = false;
  $("#setup").hidden = true;
  document.title = "Glintmail";
  $("#compose-btn").innerHTML = icon("square-pen");
  $("#compose-btn").dataset.tip = t("compose");
  $("#compose-btn").dataset.key = "C";
  $("#compose-btn").onclick = () => { sideOpen(false); openCompose({ mode: "new" }); };
  $("#here-btn").onclick = () => sideOpen(true);
  $("#side-scrim").onclick = () => sideOpen(false);
  placeCompose();
  $("#account").onclick = () => accountMenu($("#account"));

  const footSet = $("#foot-settings"), footKey = $("#foot-shortcuts");
  if (footSet) footSet.onclick = () => { sideOpen(false); openSettings(); };
  if (footKey) footKey.onclick = () => { sideOpen(false); shortcutsSheet(); };
  $("#search").placeholder = t("search");
  Object.assign($("#search-btn").dataset, { tip: t("search"), key: MAC ? "⌘K" : "Ctrl K" });
  $("#search-btn").setAttribute("aria-label", t("search"));
  document.querySelectorAll("[data-i]").forEach((n) => { n.innerHTML = svg(n.dataset.i); });
  renderNav();
  showEmpty();
  loadList();
  refreshCounts();
  // a hidden page still asks now and then, so its notice can show
  let ticks = 0;
  if (!start.timer) start.timer = setInterval(() => { if (!document.hidden || (canNotice() && ++ticks % 4 === 0)) refreshCounts(); }, 5000);
  addEventListener("pointerdown", askNotice, { once: true });
  warmTyping();
  if (boot.whatsnew) setTimeout(() => { if (!layerOpen()) whatsNewSheet(boot.whatsnew); }, 500);
}
// the first search after the app opened stuttered: the first time a text box takes focus, Windows sets up typing
// (input method, text services), and that landed in the middle of the search box's opening. Done once here,
// unseen, while the app sits idle after it opens: a box off screen takes focus and gives it straight back.
function warmTyping() {
  const go = () => {
    const back = document.activeElement;
    if (back?.matches?.("input, textarea, [contenteditable], [contenteditable] *")) return;    // already typing
    const box = document.createElement("input");
    box.type = "text"; box.tabIndex = -1; box.setAttribute("aria-hidden", "true");
    box.style.cssText = "position:fixed;left:-500px;top:0;width:20px;opacity:0;pointer-events:none";
    document.body.append(box);
    box.focus({ preventScroll: true });
    box.remove();
    if (back && back !== document.body) back.focus({ preventScroll: true });
  };
  if (window.requestIdleCallback) requestIdleCallback(go, { timeout: 4000 }); else setTimeout(go, 1500);
}

(async function boot() {
  keepWholePixels();
  let b;
  for (let k = 0; ; k++) {
    try { b = await api("boot"); break; }
    catch (e) { if (k > 20) { document.body.textContent = e.message; return; } await sleep(300); }
  }
  applyTheme(b.theme);
  PREFS = b.prefs || {};
  if (!b.prefs) try { PREFS = await api("prefs", {}); } catch { /* defaults */ }
  applyAccent(PREFS.accent);
  showAppIcon();
  setLocale(PREFS);
  if (PREFS.list_width) $("#app").style.setProperty("--list-w", PREFS.list_width + "px");
  if (PREFS.side_width) $("#app").style.setProperty("--side-pick", PREFS.side_width + "px");
  if (!b.configured) showSetup(b); else start(b);
})();
