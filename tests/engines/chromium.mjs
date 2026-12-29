// Opens a page in headless Chromium (Chrome, Edge or Chromium; $CHROME picks one), runs a script, prints
// window.__out and saves a picture: the same as webkit.swift, so one check runs in both engines.
// usage: node chromium.mjs (Node 22+) <browser> <url> <out.png> <script> [width height]
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [bin, url, png, script, w = "1280", h = "820"] = process.argv.slice(2);
const still = "document.head.append(Object.assign(document.createElement('style'),{textContent:'*,*::before,*::after{animation:none!important;transition:none!important}'}));";
const profile = mkdtempSync(join(tmpdir(), "glintmail-chromium-"));   // a fresh profile, never the person's own
const port = 20000 + Math.floor(Math.random() * 20000);
const proc = spawn(bin, ["--headless", `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, "--no-first-run",
  "--hide-scrollbars", ...(process.platform === "linux" ? ["--no-sandbox"] : []), "--force-device-scale-factor=2", `--window-size=${w},${h}`, "about:blank"], { stdio: "ignore" });
let closing = false;
const quit = (code) => {
  if (closing) return;
  closing = true;
  try { proc.kill("SIGKILL"); } catch {}
  // Windows may hold profile files briefly after the browser exits.
  setTimeout(() => {
    rmSync(profile, { recursive: true, force: true, maxRetries: 12, retryDelay: 100 });
    process.exit(code);
  }, 300);
};
setTimeout(() => { console.log("timeout"); quit(1); }, 90000);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let page;
for (let i = 0; i < 200 && !page; i++) {
  await sleep(150);
  try { page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((p) => p.type === "page"); } catch {}
}
if (!page) { console.log("no browser"); quit(1); }
else await measure(page);

async function measure(page) {
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  let id = 0;
  const waiting = new Map(), events = [];
  ws.addEventListener("message", (m) => {
    const j = JSON.parse(m.data);
    if (j.id && waiting.has(j.id)) { waiting.get(j.id)(j); waiting.delete(j.id); } else events.push(j);
  });
  const cdp = (method, params = {}) => new Promise((r) => { const n = ++id; waiting.set(n, r); ws.send(JSON.stringify({ id: n, method, params })); });
  const run = async (expr) => (await cdp("Runtime.evaluate", { expression: expr, returnByValue: true })).result?.result?.value;

  await cdp("Page.enable");
  await cdp("Page.navigate", { url });
  for (let i = 0; i < 100 && !events.some((e) => e.method === "Page.loadEventFired"); i++) await sleep(100);
  await run(still + script + ";1");
  let out = "";
  for (let i = 0; i < 240 && !out; i++) { await sleep(250); out = (await run("window.__out || ''")) || ""; }
  console.log(out);
  const shot = await cdp("Page.captureScreenshot", { format: "png" });
  if (shot.result?.data) writeFileSync(png, Buffer.from(shot.result.data, "base64"));
  // Edge may relaunch itself from a short-lived launcher. Close the browser
  // that owns this temporary profile, even if the initial child has exited.
  const closed = new Promise(resolve => ws.addEventListener("close", resolve, { once: true }));
  ws.send(JSON.stringify({ id: ++id, method: "Browser.close" }));
  await Promise.race([closed, sleep(3000)]);
  quit(0);
}
