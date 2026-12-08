// Record one take of the demo: node record.mjs <en|zh> <outdir> [dpr]
// The demo server must hold the mailbox in the same language (glintmail_app.py --demo --demo-lang <en|zh>).
// Saves screencast frames, frames.json (times), mouse log, clicks, beat marks and element boxes.
import { launch, lit, sleep, SLOW } from "./drv.mjs";
import { writeFileSync } from "node:fs";

const [lang = "en", out = "take-" + lang, dprArg] = process.argv.slice(2);
const DPR = +(dprArg || 2.5);
const D = await launch({ width: 1280, height: 800, dpr: DPR, lang: lang === "zh" ? "zh-CN" : "en-US" });
const boxes = {};
// runs in the page: the traffic lights, and a light chat window (an AI agent's desktop app) driven by window.__chat
function overlay(L, k = 1) {   // k: the slow-motion factor (SLOW in drv.mjs), for the page's own timers
  document.documentElement.classList.add("native", "mac");
  const s = document.createElement("style");
  s.textContent = `
    .tl{position:fixed;left:20px;top:0;height:var(--head-h,52px);display:flex;align-items:center;gap:8px;z-index:99;pointer-events:none}
    .tl i{width:12px;height:12px;border-radius:50%;box-shadow:inset 0 0 0 .5px rgba(0,0,0,.12)}
    .cw{position:fixed;left:250px;top:70px;width:720px;height:470px;display:flex;flex-direction:column;background:#fff;border-radius:14px;z-index:98;overflow:hidden;
      box-shadow:0 30px 80px rgba(20,24,40,.24),0 6px 18px rgba(20,24,40,.10),0 0 0 .5px rgba(0,0,0,.18);
      font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;color:#1d1d1f;-webkit-font-smoothing:antialiased;
      opacity:0;transform:translateY(24px) scale(.97);transition:opacity .35s ease,transform .45s cubic-bezier(.2,.8,.2,1);pointer-events:none}
    .cw.on{opacity:1;transform:none}
    .cw-bar{flex:none;height:44px;display:flex;align-items:center;justify-content:center;position:relative;border-bottom:1px solid #efeff1;font-size:13px;font-weight:600;color:#3a3a3e}
    .cw-bar .d{position:absolute;left:16px;top:16px;display:flex;gap:8px}.cw-bar .d i{width:12px;height:12px;border-radius:50%;box-shadow:inset 0 0 0 .5px rgba(0,0,0,.12)}
    .cw-log{flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;gap:12px;padding:16px 28px 10px}
    .cw-log>*{flex:none;animation:cwin .32s cubic-bezier(.2,.8,.2,1)}
    @keyframes cwin{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
    .m-you{align-self:flex-end;max-width:80%;background:#f0f0f3;border-radius:18px;padding:9px 15px}
    .m-ai{align-self:flex-start;max-width:90%;padding:0 2px}
    .tool{border:1px solid #e8e8ec;border-radius:11px;background:#fafafb;padding:8px 12px;font:13px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,"PingFang SC",monospace;color:#2b2b30}
    .tool .r{display:flex;align-items:center;gap:10px}.tool code{flex:1;font:inherit;white-space:pre-wrap;word-break:break-all}
    .tool .ic{flex:none;width:18px;height:18px;border-radius:5px;background:#ececf0;color:#6b6b73;font-size:11px;display:grid;place-items:center;font-weight:700}
    .tool .st{flex:none;width:16px;height:16px}
    .tool .st.run{border:2px solid #dcdce2;border-top-color:#2256f5;border-radius:50%;animation:cwspin .7s linear infinite}
    .tool .st.ok{background:no-repeat center/16px url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='8' cy='8' r='8' fill='%2322a06b'/%3E%3Cpath d='M4.6 8.3l2.2 2.2 4.6-4.8' fill='none' stroke='%23fff' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E")}
    @keyframes cwspin{to{transform:rotate(360deg)}}
    .tool .o{margin:4px 0 0 28px;color:#8a8a93}
    .cw-in{flex:none;padding:8px 20px 18px}
    .cw-f{display:flex;align-items:flex-end;gap:10px;min-height:48px;padding:6px 7px 6px 16px;border:1px solid #e3e3e8;border-radius:16px;box-shadow:0 2px 8px rgba(20,24,40,.05)}
    .cw-f .t{flex:1;min-width:0;padding:5px 0}
    .cw-f .ph{color:#a0a0a8}.cw-f .k{display:inline-block;width:1.5px;height:18px;background:#2256f5;vertical-align:-3px;margin-left:1px;animation:cwblink 1s steps(1) infinite}
    @keyframes cwblink{50%{opacity:0}}
    .cw-f button{flex:none;width:32px;height:32px;border-radius:50%;border:0;background:#d9d9de;display:grid;place-items:center;transition:background .15s,transform .12s}
    .cw-f button.go{background:#1d1d1f}.cw-f button.press{transform:scale(.88)}`;
  document.head.append(s);
  const tl = document.createElement("div"); tl.className = "tl";
  tl.innerHTML = '<i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i>';
  document.body.append(tl);
  const cw = document.createElement("div"); cw.className = "cw";
  cw.innerHTML = '<div class="cw-bar"><span class="d"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></span></div><div class="cw-log"></div>'
    + '<div class="cw-in"><div class="cw-f"><span class="t"></span><button><svg width="16" height="16" viewBox="0 0 16 16"><path d="M8 13V3.5M3.8 7.6 8 3.4l4.2 4.2" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg></button></div></div>';
  cw.querySelector(".cw-bar").append(L.title);
  document.body.append(cw);
  const log = cw.querySelector(".cw-log"), field = cw.querySelector(".cw-f .t"), btn = cw.querySelector(".cw-f button");
  const add = (cls, html) => { const n = document.createElement("div"); n.className = cls; n.innerHTML = html || ""; log.append(n); return n; };
  const esc = (x) => x.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);
  const typeInto = (node, text, ms, caret) => new Promise((done) => {
    let n = 0;
    const step = () => { node.innerHTML = esc(text.slice(0, n)) + (caret ? '<span class="k"></span>' : ""); if (n++ < text.length) setTimeout(step, ms * k); else done(); };
    step();
  });
  const empty = () => { field.innerHTML = '<span class="k"></span><span class="ph">' + esc(L.ph) + "</span>"; btn.classList.remove("go"); };
  empty();
  let last = null;
  window.__chat = {
    show: (on) => cw.classList.toggle("on", on),
    // you: typed into the box (it grows a line at a time), then sent
    you: async (text, ms) => {
      btn.classList.add("go");
      await typeInto(field, text, ms, true);
      await new Promise((r) => setTimeout(r, 260 * k));
      btn.classList.add("press"); setTimeout(() => btn.classList.remove("press"), 140 * k);
      empty();
      add("m-you", esc(text));
    },
    ai: (text, ms) => typeInto(add("m-ai"), text, ms, false),
    // a command the agent runs: typed in, a spinner, then a tick and what it printed
    tool: async (cmd, ms) => {
      last = add("tool", '<div class="r"><span class="ic">&gt;_</span><code></code><span class="st run"></span></div>');
      await typeInto(last.querySelector("code"), cmd, ms, false);
    },
    done: (out) => {
      if (!last) return;
      last.querySelector(".st").className = "st ok";
      if (out) { const o = document.createElement("div"); o.className = "o"; o.textContent = out; last.append(o); }
    },
  };
}
const remember = async (name, sel) => { boxes[name] = await D.box(sel); return boxes[name]; };
const byText = async (sel, text) => D.js(`(() => { const x = [...document.querySelectorAll(${lit(sel)})].find(b => b.innerText.trim().includes(${lit(text)})); if (!x) return null; const r = x.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; })()`);
const clickBox = (b, ms) => D.click(b.x + b.w / 2, b.y + b.h / 2, ms);
const T = lang === "zh"
  ? { inbox: "收件箱", drafts: "草稿箱", sent: "已发送", q1: "密封条", hitWho: "刘洋", who: "张伟",
      ask: "回复张伟：第一批 4 号发货，8 号那周安装没问题。先存草稿。",
      search: "glintmail search 张伟 PO-1234 --json",
      saved: "草稿存好了，在草稿箱里。",
      yes: "看过了，发吧。",
      done: "发出去了，在“已发送”里。",
      chat: { title: "AI 助手", ph: "发消息" },
      body: "<div>张经理你好，</div><div><br></div><div>第一批 4 号发货，你们现场把安装排在 8 号那一周没有问题。</div>" }
  : { inbox: "Inbox", drafts: "Drafts", sent: "Sent", q1: "door seal", hitWho: "Daniel", who: "Jane Doe",
      ask: "Reply to Jane: the first batch ships on the 4th, so the 8th works. Save it as a draft.",
      search: "glintmail search jane PO-1234 --json",
      saved: "The reply is saved in your Drafts.",
      yes: "Looks good. Send it.",
      done: "Sent. It's in your Sent folder.",
      chat: { title: "AI agent", ph: "Message" },
      body: "<div>Hi Jane,</div><div><br></div><div>The first batch ships on the 4th, so your team can plan the installation for the week of the 8th.</div>" };
try {
  await D.goto(`http://127.0.0.1:${process.env.PORT || 8795}/#t=devtok`, 3000);
  // the Mac app's window: traffic lights over the sidebar, as in the native shell; and an AI agent's chat window to bring in later
  await D.js(`(${overlay.toString()})(${lit(T.chat)}, ${SLOW})`);
  await sleep(300);
  // open the mail with the quote: the opening frame is a full, real mailbox
  const jane = await byText("#rows .row", T.who);
  await clickBox(jane, 50);
  await sleep(1200);
  D.mouse = { x: 980, y: 640 };
  await D.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: D.mouse.x, y: D.mouse.y });
  await sleep(600);
  const mailId = await D.js(`(async () => {
    const call = async (n, a) => (await (await fetch("/api/" + n, { method: "POST", headers: { "X-Token": "devtok", "Content-Type": "application/json" }, body: JSON.stringify(a || {}) })).json());
    const l = await call("list", { folder: "inbox" });
    const r = (l.data || l).rows.find((x) => JSON.stringify(x).includes(${lit(T.who)}));
    return r ? r.id : "inbox:1";
  })()`);
  await D.record(out + "/frames");
  await sleep(200);
  D.mlog.push([D.now(), D.mouse.x, D.mouse.y]);
  D.mark("start");
  await sleep(700);

  const say = (who, text, ms = 30) => D.js(who === "you" ? `__chat.you(${lit(text)}, ${ms})` : `__chat.ai(${lit(text)}, ${ms})`);
  const run = (cmd) => D.js(`__chat.tool(${lit(cmd)}, 14)`);
  const show = (text) => D.js(`__chat.done(${lit(text)})`);
  const nav = async (label, ms = 800) => { const b = await byText("#nav .nav-item", label); await clickBox(b, ms); };
  // the folder's list is in when the row is there; the mail is open when the reading pane is no longer empty
  const rowFor = async (who) => { for (let i = 0; i < 30; i++) { const b = await byText("#rows .row", who); if (b) return b; await sleep(100); } throw new Error("no row for " + who); };
  const opened = async () => { for (let i = 0; i < 40; i++) { if (await D.js(`!document.querySelector("#pane .pane-empty") && document.querySelector("#pane").children.length > 0`)) return; await sleep(50); } };

  // (a) you ask an AI agent in its chat window; it writes the reply with the glintmail command and saves it as a draft
  D.mark("term");
  await D.js(`__chat.show(true)`);
  await sleep(550);
  await say("you", T.ask, 32);
  await sleep(500);
  await run(T.search);
  await sleep(350);
  await show("");
  await sleep(200);
  await run("glintmail draft --reply " + mailId + " --body reply.html");
  // the draft lands in the mailbox, as `glintmail draft` makes it do
  const draftId = await D.js(`(async () => {
    const r = await fetch("/api/demo_ask", { method: "POST", headers: { "X-Token": "devtok", "Content-Type": "application/json" }, body: JSON.stringify({ id: ${lit(mailId)}, html: ${lit(T.body)}, open: false }) });
    const j = await r.json(); window.glintmailPoll(); return (j.data || j).id;
  })()`);
  console.log("draft", draftId);
  const shortId = "drafts:" + String(draftId).split(":").pop();
  await show(`{"id": "${shortId}"}`);
  await sleep(250);
  await run("glintmail check " + shortId + " --reply");
  await show("CHECK OK");
  await sleep(300);
  await say("agent", T.saved, 22);
  D.mark("termdone");
  await sleep(1300);
  D.mark("reveal");
  await D.js(`__chat.show(false)`);
  await sleep(700);

  // (b) you find it in Drafts and read it
  D.mark("drafts");
  await nav(T.drafts, 800);
  const dr = await rowFor(T.who);
  await clickBox(dr, 550);
  await opened();
  D.mark("draftopen");
  await sleep(2400);

  // (c) you say yes; the agent sends it
  D.mark("term2");
  await D.js(`__chat.show(true)`);
  await sleep(500);
  await say("you", T.yes, 40);
  await sleep(450);
  await run("glintmail send " + shortId + " --yes");
  await D.js(`(async () => {
    await fetch("/api/send", { method: "POST", headers: { "X-Token": "devtok", "Content-Type": "application/json" }, body: JSON.stringify({ id: ${lit(draftId)} }) });
    window.glintmailPoll();
  })()`);
  await show('{"sent": true}');
  await sleep(250);
  await say("agent", T.done, 30);
  D.mark("termdone2");
  await sleep(1100);
  D.mark("reveal2");
  await D.js(`__chat.show(false)`);
  await sleep(600);

  // (d) it is in Sent
  D.mark("sent");
  await nav(T.sent, 800);
  const sr = await rowFor(T.who);
  await clickBox(sr, 550);
  await opened();
  D.mark("sentopen");
  await sleep(2000);

  // (e) back to the inbox, then search while typing
  D.mark("inbox");
  await nav(T.inbox, 800);
  await sleep(600);
  await remember("searchBtn", "#search-btn");
  await D.clickSel("#search-btn", 650);
  D.mark("type1");
  D.move(700, 112, 450);
  await sleep(250);
  await D.type(T.q1.slice(0, 2), 110); await sleep(450); await D.type(T.q1.slice(2), 95);
  D.mark("typed1");
  await sleep(1000);
  let hit = null;   // the mail with the words, once the list has narrowed to it (before that, the same sender's row is still in the full inbox)
  for (let i = 0; i < 30 && !hit; i++) {
    if (await D.js(`document.querySelectorAll("#rows .row").length <= 2`)) hit = await byText("#rows .row", T.hitWho);
    if (!hit) await sleep(150);
  }
  if (hit) { await clickBox(hit, 600); await opened(); }
  D.mark("hit");
  await sleep(1800);
  D.mark("end");
  await D.stop();
  await sleep(200);
  writeFileSync(out + "/take.json", JSON.stringify({ dpr: DPR, w: 1280, h: 800, frames: D.frames.map(([t, f]) => [t, f.split("/").pop()]), mouse: D.mlog, clicks: D.clicks, marks: Object.fromEntries(D.marks), boxes }, null, 1));
  console.log("frames", D.frames.length, "duration", D.now().toFixed(2), JSON.stringify(Object.fromEntries(D.marks.map(([k, v]) => [k, +v.toFixed(2)]))));
} catch (e) { console.log("ERR", e.stack); } finally { D.kill(); process.exit(0); }
