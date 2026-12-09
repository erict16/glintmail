// Glintmail site: the right download first, the agent scene in the hero (ask, search, draft, check, yes, the paper
// plane to Sent), the check that stops a bad draft, a live search over 5,044 sample mails, and the film.
(() => {
  const $ = (s, n = document) => n.querySelector(s);
  const $$ = (s, n = document) => [...n.querySelectorAll(s)];
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const watch = (el, fn, threshold = 0.35) => {
    if (el) new IntersectionObserver((es) => es.forEach((e) => fn(e.isIntersecting)), { threshold }).observe(el);
  };
  const zh = document.documentElement.lang.startsWith("zh");

  // ---- the download for this computer goes first
  if (/Windows/i.test(navigator.userAgent)) {
    $$(".cta").forEach((cta) => {
      const [mac, w] = [$("[data-os=mac]", cta), $("[data-os=win]", cta)];
      if (mac && w) cta.prepend(w);
    });
  }

  // ---- GitHub stars beside the GitHub link (kept for an hour so the API is asked rarely)
  (async () => {
    const spots = $$("[data-stars]");
    if (!spots.length) return;
    const KEY = "rd-stars";
    const fmt = (n) => (n >= 1000 ? (n / 1000).toFixed(n >= 10000 ? 0 : 1).replace(/\.0$/, "") + "k" : String(n));
    const show = (n) => spots.forEach((s) => {
      $("b", s).textContent = fmt(n);
      s.hidden = false;
      s.parentElement.setAttribute("aria-label", `GitHub, ${n} stars`);
    });
    let kept = null;
    try { kept = JSON.parse(localStorage.getItem(KEY)); } catch {}
    if (kept && Number.isFinite(kept.n)) show(kept.n);
    if (kept && Date.now() - kept.t < 36e5) return;
    try {
      const r = await fetch("https://api.github.com/repos/erict16/glintmail");
      if (!r.ok) return;
      const n = (await r.json()).stargazers_count;
      if (!Number.isFinite(n)) return;
      show(n);
      try { localStorage.setItem(KEY, JSON.stringify({ n, t: Date.now() })); } catch {}
    } catch {}
  })();

  // ---- the language menu closes on a click outside it, or Escape
  const langs = $$(".top .lang");
  addEventListener("click", (ev) => langs.forEach((d) => { if (!d.contains(ev.target)) d.open = false; }));
  addEventListener("keydown", (ev) => { if (ev.key === "Escape") langs.forEach((d) => { d.open = false; }); });

  // ---- the bar gets its glass once the page moves; sections rise in
  const bar = $(".top");
  const onScroll = () => bar && bar.classList.toggle("scrolled", scrollY > 8);
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { rootMargin: "0px 0px -8% 0px" });
  $$(".reveal").forEach((n) => io.observe(n));

  // ---- the hero scene: a chat with the agent beside a Glintmail window
  const sc = $("[data-scene]");
  if (sc) {
    const log = $("[data-log]", sc), d = log.dataset, tools = d.tools.split("|");
    const [icSearch, icDraft, icCheck, icSend, icOk] = [...$("template[data-icons]", sc).content.children];
    const q = $("[data-q]", sc), typing = $("[data-typing]", sc);
    const inbox = $('[data-box="inbox"]', sc), drafts = $('[data-box="drafts"]', sc), sent = $('[data-box="sent"]', sc);
    const send = $("[data-send]", sc), trail = $(".trail", sc), tpath = $(".trail path", sc), flyer = $(".flyer", sc);
    const yes = $("[data-yes]", sc), no = $("[data-no]", sc), again = $("[data-again]", sc);
    const WAIT = 3600;
    sc.style.setProperty("--wait", WAIT + "ms");
    let run = 0, vis = false, playing = false;
    class Stop extends Error {}
    const step = async (my, ms) => { await sleep(ms); if (my !== run) throw new Stop(); };
    const count = (box, n) => { const b = $("b", box); b.textContent = n; box.classList.remove("bump"); void box.offsetWidth; box.classList.add("bump"); };
    const add = (kind, text = "") => {
      const m = document.createElement("div");
      m.className = "msg " + kind;
      m.textContent = text;
      log.append(m);
      return m;
    };
    const typeIn = async (my, el, text, gap) => {
      for (let i = 1; i <= text.length; i++) { el.textContent = text.slice(0, i); await step(my, gap); }
    };
    // one step of the agent's work: what it did in words, the command under it, a spinner until it is done
    const tool = (ic, label, cmd) => {
      const m = add("tool run");
      const i = document.createElement("span"); i.className = "t-ic"; i.append(ic.cloneNode(true));
      const t = document.createElement("span"); t.className = "t-txt";
      const b = document.createElement("b"); b.textContent = label;
      const c = document.createElement("code"); c.textContent = cmd;
      t.append(b, c);
      m.append(i, t);
      return m;
    };
    const done = (m, text, ok) => {
      m.classList.remove("run");
      const o = document.createElement("span");
      o.className = "t-out" + (ok ? " ok" : "");
      if (ok) o.append(icOk.cloneNode(true));
      o.append(text);
      m.append(o);
    };
    const reset = () => {
      sc.className = "scene";
      log.textContent = "";
      q.textContent = "";
      typing.textContent = "";
      inbox.classList.add("on");
      drafts.classList.remove("on");
      sent.classList.remove("land");
      $("b", drafts).textContent = "1";
      tpath.setAttribute("d", "");
      tpath.style.opacity = "0";
      flyer.style.opacity = "0";
    };
    const choice = (my) => new Promise((res) => {
      const fin = (v) => { clearTimeout(t); yes.onclick = no.onclick = null; res(v); };
      const t = setTimeout(() => fin(my === run), WAIT);
      yes.onclick = () => fin(true);
      no.onclick = () => fin(false);
    });
    // the paper plane leaves the Send button on a curve and flies off the top right, drawing its dotted trail
    const fly = (my) => new Promise((res) => {
      const box = sc.getBoundingClientRect(), b = send.getBoundingClientRect();
      const W = box.width, H = box.height;
      trail.setAttribute("viewBox", `0 0 ${W} ${H}`);
      const p0 = [b.left - box.left + b.width / 2, b.top - box.top + b.height / 2];
      const t = sent.getBoundingClientRect(), home = t.width > 0;
      const p3 = home ? [t.left - box.left + 30, t.top - box.top + t.height / 2] : [W + 60, -90];
      const p1 = home ? [p0[0] - 40, p0[1] - 150] : [p0[0] + 40, p0[1] + 120];
      const p2 = home ? [p3[0] + 160, p3[1] - 200] : [p3[0] - 260, p3[1] + 380];
      const at = (t) => [0, 1].map((k) => (1 - t) ** 3 * p0[k] + 3 * (1 - t) ** 2 * t * p1[k] + 3 * (1 - t) * t ** 2 * p2[k] + t ** 3 * p3[k]);
      const NOSE = -36.7;     // the plane's nose points up and to the right in its drawing
      const t0 = performance.now(), dur = 1250;
      tpath.style.opacity = "1";
      flyer.style.opacity = "1";
      const frame = (now) => {
        if (my !== run) return res();
        const raw = Math.min(1, (now - t0) / dur), t = raw * raw * (1.6 - 0.6 * raw);
        const [x, y] = at(t), [x2, y2] = at(Math.min(1, t + 0.01));
        const ang = Math.atan2(y2 - y, x2 - x) * 180 / Math.PI - NOSE;
        const s = (1 + Math.sin(raw * Math.PI) * 0.35) * (home ? 1 - raw * 0.55 : 1);
        flyer.style.transform = `translate(${x - 23}px, ${y - 23}px) rotate(${ang}deg) scale(${s})`;
        let dpath = `M${p0[0]} ${p0[1]}`;
        for (let i = 1; i <= 40; i++) { const [px, py] = at((t * i) / 40); dpath += ` L${px.toFixed(1)} ${py.toFixed(1)}`; }
        tpath.setAttribute("d", dpath);
        if (raw < 1) requestAnimationFrame(frame);
        else { flyer.style.opacity = "0"; tpath.style.transition = "opacity 1.2s"; tpath.style.opacity = "0"; setTimeout(() => { tpath.style.transition = ""; }, 1300); res(); }
      };
      requestAnimationFrame(frame);
    });
    const CMDS = [`glintmail search "${d.query}" --json`, "glintmail draft --reply inbox:312 --attach Quote.pdf",
      "glintmail check drafts:14 --reply", "glintmail send drafts:14 --yes"];
    const play = async () => {
      const my = ++run;
      playing = true;
      reset();
      if (still) {     // no motion: the finished conversation, and the mail in Sent
        add("you", d.ask);
        done(tool(icSearch, tools[0], CMDS[0]), d.found);
        done(tool(icDraft, tools[1], CMDS[1]), "drafts:14");
        done(tool(icCheck, tools[2], CMDS[2]), d.ok, true);
        add("bot", d.ready);
        done(tool(icSend, tools[3], CMDS[3]), "Jane Doe", true);
        add("bot", d.done);
        sc.classList.add("in-drafts", "drafting", "sent", "ended");
        inbox.classList.remove("on");
        drafts.classList.add("on");
        playing = false;
        return;
      }
      try {
        await step(my, 600);
        sc.classList.add("typing");
        await typeIn(my, typing, d.ask, 32);
        await step(my, 250);
        sc.classList.add("go");
        await step(my, 140);
        sc.classList.remove("typing", "go");
        typing.textContent = "";
        add("you", d.ask);
        await step(my, 500);
        const t1 = tool(icSearch, tools[0], CMDS[0]);
        sc.classList.add("searching", "typing-q");
        await typeIn(my, q, d.query, 55);
        sc.classList.remove("typing-q");
        await step(my, 200);
        done(t1, d.found);
        sc.classList.add("found");
        await step(my, 900);
        // the draft lands in Drafts; the app says so, with Open (the real "Draft ready" notice)
        const t2 = tool(icDraft, tools[1], CMDS[1]);
        await step(my, 800);
        done(t2, "drafts:14");
        count(drafts, "2");
        sc.classList.add("toast");
        await step(my, 1300);
        sc.classList.add("opening");
        await step(my, 260);
        sc.classList.remove("toast", "opening", "searching", "found");
        inbox.classList.remove("on");
        drafts.classList.add("on");
        sc.classList.add("in-drafts", "drafting");
        await step(my, 1200);
        const t3 = tool(icCheck, tools[2], CMDS[2]);
        await step(my, 800);
        done(t3, d.ok, true);
        await step(my, 450);
        add("bot", d.ready);
        await step(my, 500);
        sc.classList.add("asking");
        const go = await choice(my);
        sc.classList.remove("asking");
        if (my !== run) return;
        if (!go) {
          await step(my, 250);
          add("bot", d.kept);
        } else {
          await step(my, 250);
          const t4 = tool(icSend, tools[3], CMDS[3]);
          sc.classList.add("pressed");
          await step(my, 180);
          sc.classList.remove("pressed");
          await fly(my);
          sent.classList.add("land");
          sc.classList.add("sent");
          count(drafts, "1");
          done(t4, "Jane Doe", true);
          await step(my, 400);
          add("bot", d.done);
          await step(my, 1200);
        }
        sc.classList.add("ended");
        playing = false;
        await step(my, 7000);
        if (vis) play();
      } catch (err) {
        if (!(err instanceof Stop)) throw err;
      } finally {
        if (my === run) playing = false;
      }
    };
    again.addEventListener("click", play);
    watch(sc, (v) => { vis = v; if (v && !playing && !sc.classList.contains("ended")) play(); }, 0.25);
  }

  // ---- the check: three problems stop the draft, the agent fixes it, then it passes
  const checker = $("[data-checker]");
  if (checker) {
    const bad = $$(".bad-run .ln", checker), good = $$(".good-run .ln", checker);
    let done = false;
    watch(checker, async (v) => {
      if (!v || done) return;
      done = true;
      if (still) { [...bad, ...good].forEach((l) => l.classList.add("in")); return; }
      await sleep(400);
      for (const l of bad) { l.classList.add("in"); await sleep(260); }
      await sleep(900);
      for (const l of good) { l.classList.add("in"); await sleep(420); }
    }, 0.4);
  }

  // ---- the big number counts up the first time it is seen
  const mega = $(".mega b[data-n]");
  if (mega && !still) {
    const n = +mega.dataset.n, suf = mega.textContent.replace(/^[\d.,]+/, "");
    mega.textContent = "1" + suf;
    let done = false;
    watch(mega, (v) => {
      if (!v || done) return;
      done = true;
      const t0 = performance.now();
      const tick = (now) => {
        const p = Math.min(1, (now - t0) / 1400);
        mega.textContent = Math.max(1, Math.round(n * (1 - (1 - p) ** 3))) + suf;
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    }, 0.6);
  }

  // ---- the live search: 5,044 sample mails, 989 of them about an invoice (the real run's numbers)
  const finder = $("[data-finder]");
  if (finder) {
    let seed = 20261121;
    const rnd = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const pick = (a) => a[Math.floor(rnd() * a.length)];
    const int = (a, b) => a + Math.floor(rnd() * (b - a + 1));
    const people = ["Jane Doe", "Li Ming", "Tom Becker", "Priya Natarajan", "Carlos Ruiz", "Anna Schmidt", "Kenji Sato",
      "Fatima Khan", "Sarah Kim", "Wang Fang", "Lucas Martin", "Olivia Brown", "Accounts Payable", "GitHub", "Freight desk", "IT Helpdesk"]
      .concat(zh ? ["李明", "王芳", "张伟", "陈静", "刘洋", "赵磊"] : []);
    const P = zh ? ["北京大厦", "港口大桥", "4 号线", "二号厂房", "北区仓库"] : ["Beijing tower", "Harbor bridge", "Line 4", "Plant 2", "North depot"];
    const T = zh ? ["四季度计划", "预算", "安全检查", "招聘"] : ["Q4 planning", "budget", "safety review", "hiring"];
    const D = zh ? ["周一", "周二", "周三", "周四", "周五"] : ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];
    const M = zh ? ["一月", "三月", "五月", "九月", "十二月"] : ["January", "March", "May", "September", "December"];
    const inv = zh
      ? [(n, po) => `发票 ${n}（PO-${po}）invoice`, (n) => `Re: 发票 ${n} 付款日期 / invoice`, (n) => `逾期发票 ${n}（invoice）`,
         (n, po) => `Fwd: invoice 发票和装箱单 PO-${po}`, (n) => `关于发票 ${n} 的问题 invoice`, (n) => `更正后的发票 ${n} invoice`]
      : [(n, po) => `Invoice ${n} for PO-${po}`, (n) => `Re: Invoice ${n}, payment date`, (n) => `Overdue invoice ${n}`,
         (n, po) => `Fwd: Invoice and packing list, PO-${po}`, (n) => `Question about invoice ${n}`, (n) => `Corrected invoice ${n}`];
    const invSnip = zh ? ["发票见附件，30 天内付款。", "请确认发票金额。", "上一张发票有误，已更正。"]
      : ["Please find the invoice attached.", "Payment is due in 30 days.", "The last invoice had a typo, corrected here."];
    const other = zh
      ? [(po) => `PO-${po} 报价单`, () => `${pick(P)} 图纸 第 ${int(1, 9)} 版`, () => `会议纪要：${pick(T)}`, () => `第 ${int(1, 52)} 周发货计划`,
         (po) => `Re: PO-${po} 收货地址`, () => `${int(2024, 2026)} 年合同续签`, (po) => `订单 PO-${po} 已发货`, () => `${pick(D)}一起吃午饭？`,
         () => `${pick(P)} 测试报告`, () => `${pick(M)}值班表`, () => `Release v0.${int(1, 16)}.${int(0, 9)} published`, () => `${int(2024, 2026)} 年价格表`,
         () => `Re: ${pick(P)} 样品`, () => `下${pick(D)}培训`, () => `${pick(D)}现场考察`, () => `${pick(P)} 图纸更新`, () => `Shipping schedule, week ${int(1, 52)}`]
      : [(po) => `Quote for PO-${po}`, () => `Drawings for ${pick(P)}, rev ${int(1, 9)}`, () => `Meeting notes: ${pick(T)}`, () => `Shipping schedule, week ${int(1, 52)}`,
         (po) => `Re: Delivery address for PO-${po}`, () => `Contract renewal ${int(2024, 2026)}`, (po) => `Your order PO-${po} has shipped`, () => `Lunch on ${pick(D)}?`,
         () => `Test report, ${pick(P)}`, () => `Holiday rota for ${pick(M)}`, () => `Release v0.${int(1, 16)}.${int(0, 9)} published`, () => `Price list ${int(2024, 2026)}`,
         () => `Re: Samples for ${pick(P)}`, () => `Training next ${pick(D)}`, () => `Site visit on ${pick(D)}`, () => `Updated drawings, ${pick(P)}`];
    const snip = zh ? ["附件请查收。", "能改到周四吗？", "我们这边没问题，谢谢。", "麻烦今天回复一下。", "详见下文。"]
      : ["See the attached file.", "Can we move it to Thursday?", "Thanks, all good on our side.", "Could you reply today?", "Details below."];
    const NOW = Date.UTC(2026, 11, 8);
    const mails = [];
    for (let i = 0; i < 5044; i++) {
      const po = int(1000, 1999), n = int(20000, 29999);
      const isInv = i < 989;
      const subj = isInv ? pick(inv)(n, po) : pick(other)(po);
      mails.push({ who: pick(people), subj, snip: isInv ? pick(invSnip) : pick(snip), ts: NOW - int(0, 1100) * 864e5 - int(0, 86399) * 1e3 });
    }
    mails.sort((a, b) => b.ts - a.ts);
    mails.forEach((m) => { m.hay = (m.who + " " + m.subj + " " + m.snip).toLowerCase(); });
    const fmtDate = (ts) => {
      const x = new Date(ts);
      return zh ? `${x.getUTCFullYear()}-${String(x.getUTCMonth() + 1).padStart(2, "0")}-${String(x.getUTCDate()).padStart(2, "0")}`
        : x.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
    };
    const input = $("input", finder), res = $("[data-res]", finder), cnt = $("[data-count]", finder), ms = $("[data-ms]", finder);
    const marked = (text, terms) => {
      const frag = document.createDocumentFragment(), low = text.toLowerCase();
      let i = 0;
      while (i < text.length) {
        let best = -1, len = 0;
        for (const t of terms) { const k = low.indexOf(t, i); if (k >= 0 && (best < 0 || k < best)) { best = k; len = t.length; } }
        if (best < 0) { frag.append(text.slice(i)); break; }
        if (best > i) frag.append(text.slice(i, best));
        const m = document.createElement("mark"); m.textContent = text.slice(best, best + len); frag.append(m);
        i = best + len;
      }
      return frag;
    };
    const search = () => {
      const terms = input.value.toLowerCase().split(/\s+/).filter(Boolean);
      const t0 = performance.now();
      const hits = terms.length ? mails.filter((m) => terms.every((t) => m.hay.includes(t))) : mails;
      const took = performance.now() - t0;
      cnt.textContent = hits.length.toLocaleString("en-US");
      ms.textContent = took < 0.1 ? "<0.1" : took.toFixed(took < 10 ? 2 : 1);
      res.textContent = "";
      if (!hits.length) {
        const li = document.createElement("li"); li.className = "none"; li.textContent = res.dataset.none; res.append(li);
        return;
      }
      for (const m of hits.slice(0, 6)) {
        const li = document.createElement("li");
        const who = document.createElement("span"); who.className = "who"; who.append(marked(m.who, terms));
        const what = document.createElement("span"); what.className = "what"; what.append(marked(m.subj, terms), " · ", marked(m.snip, terms));
        const when = document.createElement("span"); when.className = "when"; when.textContent = fmtDate(m.ts);
        li.append(who, what, when);
        res.append(li);
      }
    };
    // both searches side by side: ours is done before the server has signed in
    const segO = $(".ours .seg", finder), [s1, s2] = $$(".srv .seg", finder), tO = $("[data-ours-t]", finder), tS = $("[data-srv-t]", finder);
    const srv = +finder.dataset.srv, split = +finder.dataset.split;
    let raceId = 0;
    const race = () => {
      const my = ++raceId;
      if (still) return;
      [segO, s1, s2].forEach((s) => { s.style.transform = "scaleX(0)"; });
      const t0 = performance.now();
      const frame = (now) => {
        if (my !== raceId) return;
        const el = (now - t0) / 1000;
        segO.style.transform = `scaleX(${Math.min(1, el / 0.12)})`;
        s1.style.transform = `scaleX(${Math.min(1, el / split)})`;
        s2.style.transform = `scaleX(${Math.min(1, Math.max(0, (el - split) / (srv - split)))})`;
        tS.textContent = el < srv ? el.toFixed(2) + (zh ? " 秒" : " s") : tS.dataset.done;
        if (el < srv) requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);
    };
    let deb = 0;
    input.addEventListener("input", () => { search(); clearTimeout(deb); deb = setTimeout(race, 350); });
    $$("[data-try]", finder).forEach((b) => b.addEventListener("click", () => { input.value = b.dataset.try; search(); race(); input.focus(); }));
    search();
    let seen = false;
    watch(finder, (v) => { if (v && !seen) { seen = true; race(); } }, 0.4);
  }

  // ---- the film: loads only when asked, with sound
  const film = $(".film");
  if (film) {
    const v = $("video", film), btn = $(".play", film);
    btn.addEventListener("click", () => {
      if (!v.src) v.src = v.dataset.src;
      v.controls = true;
      film.classList.add("on");
      v.play().catch(() => {});
    });
  }

  // ---- install commands copy with one click
  $$("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
    const label = $("span", b), was = label.textContent;
    try { await navigator.clipboard.writeText(b.dataset.copy); } catch {
      // no clipboard here: the command is selected, ready to copy by hand
      const code = b.parentElement.querySelector("code"), r = document.createRange();
      r.selectNodeContents(code);
      getSelection().removeAllRanges();
      getSelection().addRange(r);
      return;
    }
    label.textContent = b.dataset.done;
    setTimeout(() => { label.textContent = was; }, 1600);
  }));
})();
