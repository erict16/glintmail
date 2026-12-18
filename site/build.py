#!/usr/bin/env python3
"""Make the site's pages: python3 site/build.py  (the home page and the Exmail guide, English and
Chinese, and sitemap.xml).
Both languages share the layout; only the words differ, so the pages cannot drift apart."""
import html, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://erict16.github.io/glintmail/"
REPO = "https://github.com/erict16/glintmail"
DL = REPO + "/releases/latest/download/"

ICONS = {
    "star": '<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "lock": '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "undo": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5a5.5 5.5 0 0 1-5.5 5.5H11"/>',
    "pen": '<path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.375 2.625a1 1 0 0 1 3 3l-9.013 9.014a2 2 0 0 1-.853.505l-2.873.84a.5.5 0 0 1-.62-.62l.84-2.873a2 2 0 0 1 .506-.852z"/>',
    "languages": '<path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/>',
    "keyboard": '<path d="M10 8h.01"/><path d="M12 12h.01"/><path d="M14 8h.01"/><path d="M16 12h.01"/><path d="M18 8h.01"/><path d="M6 8h.01"/><path d="M7 16h10"/><path d="M8 12h.01"/><rect width="20" height="16" x="2" y="4" rx="2"/>',
    "check": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "terminal": '<polyline points="4 17 10 11 4 5"/><line x1="12" x2="20" y1="19" y2="19"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
    "chevron": '<path d="m6 9 6 6 6-6"/>',
    "file-text": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    "shield-check": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "send": '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
    "key": '<path d="m15.5 7.5 2.3 2.3a1 1 0 0 0 1.4 0l2.1-2.1a1 1 0 0 0 0-1.4L19 4"/><path d="m21 2-9.6 9.6"/><circle cx="7.5" cy="15.5" r="5.5"/>',
    "paperclip": '<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
    "mail": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "inbox": '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    "calendar-clock": '<path d="M21 7.5V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h3.5"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h5"/><path d="M17.5 17.5 16 16.3V14"/><circle cx="16" cy="16" r="6"/>',
    "refresh-cw": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "volume-2": '<path d="M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z"/><path d="M16 9a5 5 0 0 1 0 6"/><path d="M19.364 18.364a9 9 0 0 0 0-12.728"/>',
    "plane": '<path d="M22 2 11 13"/><path d="M22 2 15 22l-4-9-9-4z"/>',
    "zap": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "arrow": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "volume-x": '<path d="M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z"/><line x1="22" x2="16" y1="9" y2="15"/><line x1="16" x2="22" y1="9" y2="15"/>',
}


GITHUB_MARK = ('<svg class="i gh-mark" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0c4.42 0 8 3.58 8 8a8.013 '
               '8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 '
               '3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36'
               '.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 '
               '3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 '
               '1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"/>'
               '</svg>')
LANG_NAME = {"en": "English", "zh-Hans": "简体中文"}


def top_right(lang, other, hreflang):
    """The header's right side: a language menu and GitHub's Star button with the count."""
    e = html.escape
    here, there = LANG_NAME[lang], LANG_NAME[hreflang]
    return (f'<details class="lang"><summary>{icon("languages")}<span>{e(here)}</span>{icon("chevron")}</summary>'
            f'<div class="lang-menu"><span aria-current="true">{e(here)}</span>'
            f'<a href="{other}" hreflang="{hreflang}" lang="{hreflang}">{e(there)}</a></div></details>'
            f'<a class="gh" href="{REPO}">{GITHUB_MARK}<span>Star</span>'
            f'<span class="stars" data-stars hidden>{icon("star")}<b></b></span></a>')


# the glints in the night sky: (left %, top %, size px, colour, delay s, period s); "far" ones hide on phones
HERO_GLINTS = [(8, 16, 14, "gold", 0.2, 4.6), (17, 46, 9, "", 1.4, 3.8), (26, 9, 7, "blue", 2.6, 5.2),
               (78, 13, 12, "", 0.8, 4.2), (88, 38, 16, "gold", 2.0, 5.0), (70, 52, 8, "blue far", 3.1, 4.4),
               (93, 8, 7, "far", 1.1, 3.6), (4, 62, 10, "blue far", 2.4, 4.8), (58, 6, 8, "gold far", 3.6, 5.4)]
END_GLINTS = [(12, 30, 12, "gold", 0.5, 4.4), (24, 70, 8, "blue", 1.8, 3.9), (84, 26, 10, "", 1.0, 4.8),
              (76, 64, 14, "gold far", 2.6, 5.2), (50, 12, 7, "blue far", 3.2, 4.1)]


def sky(glints):
    return '<div class="sky" aria-hidden="true">%s</div>' % "".join(
        '<i class="glint %s" style="--x:%s%%;--y:%s%%;--s:%spx;--d:%ss;--t:%ss"></i>' % (c, x, y, sz, d, t)
        for x, y, sz, c, d, t in glints)


def icon(name):
    return '<svg class="i" viewBox="0 0 24 24" aria-hidden="true">%s</svg>' % ICONS[name]


EN = {
    "lang": "en", "path": "", "other": "zh/", "other_name": "简体中文", "hreflang": "zh-Hans",
    "title": "Glintmail: the free mail app your AI agent can use, for Mac and Windows",
    "desc": "A free, open-source mail app for Mac and Windows with a command line built in. Claude Code, Codex and "
            "other agents can search your mail, draft replies and send them once you say yes. Local SQLite search, "
            "any IMAP mailbox.",
    "pill": ["Free", "Open source", "Mac and Windows", "Any IMAP mailbox"],
    "news": ["New", "0.18: a paper plane, and smoother everywhere"],
    "nav": [("#agent", "Agent"), ("#speed", "Search"), ("#features", "Features"), ("#compare", "Compare"), ("#questions", "FAQ")],
    "get": "Download",
    "works": "Works with any agent that runs commands",
    "agents": ["Claude Code", "Codex", "Cursor", "Gemini CLI", "Your own scripts"],
    "f_h2": ["Everything a mail app needs.", "Nothing it doesn’t."],
    "bento": [
        ("lock", "Your mail stays with you", "It talks only to your own mail server. No cloud in between, no account with us, nothing sent to us.", "wide"),
        ("mail", "Any IMAP mailbox", "Gmail, iCloud, Fastmail, Tencent Exmail, QQ Mail, 163 Mail and the rest.", ""),
        ("undo", "Undo Send", "A few seconds to take it back, also after you close the window.", ""),
        ("calendar-clock", "Send later", "Pick a time; it goes out even while the app is closed.", ""),
        ("keyboard", "Keyboard first", "J and K to move, E to archive, R to reply. ⌘/ shows them all.", ""),
        ("check", "Free and open source", "No ads, no subscription. MIT license, so anyone can check what it does.", "wide"),
    ],
    "h1": "The mail app your AI agent <em>can actually use</em>.",
    "lead": "A desktop mail app with a command line built in. Claude Code, Codex or any agent can search your mail "
            "and write the reply, then send it once you say yes. Or you press Send.",
    "mac": ["Download for Mac", "Apple silicon"], "win": ["Download for Windows", "10 and 11"],
    "demo": "en", "demo_name": "Glintmail in 40 seconds", "demo_len": "PT40S",
    "shot_alt": "Glintmail in use: you ask an AI agent in its chat window, it saves a reply to Drafts with the glintmail command, you "
                "read it in the app, the agent sends it when you say yes, it shows in Sent, and search finds mail as you type",
    "sound": ["Sound on", "Sound off"],

    "a_h2": ["Your agent writes.", "You say yes."],
    "a_sub": "One click installs the <code>glintmail</code> command (Settings → Command line). Every command speaks "
             "<code>--json</code>, so an agent learns it from <code>glintmail --help</code>.",
    "a_guide": "Read the command-line guide",
    "term": [("you", "Reply to Jane and attach the signed quote."),
             ("$", "glintmail search jane quote --json"),
             ("$", "glintmail draft --reply inbox:312 --body reply.html --attach Quote.pdf"),
             ("$", "glintmail check drafts:14 --reply"),
             ("ok", "CHECK OK"),
             ("$", "glintmail open drafts:14"),
             ("agent", "The draft is open in Glintmail. Shall I send it?"),
             ("you", "Yes, send it."),
             ("$", "glintmail send drafts:14 --yes")],
    "draft": {"box": "Drafts", "to": "To", "name": "Jane Doe", "subj": "Re: Quote for PO-1234",
              "body": "Hi Jane, the signed quote for PO-1234 is attached. Please confirm the delivery address by Friday.",
              "file": "Quote.pdf", "send": "Send"},
    "a_pts": [
        ("file-text", "Real drafts", "Saved in your Drafts folder, with your signature and the thread quoted."),
        ("shield-check", "Checked first", "An empty subject, a missing attachment or a [Name] left in stops it."),
        ("key", "No API key", "Plain IMAP and SMTP to your own server. No OAuth app, no quota."),
    ],

    "s_h2": ["Search never leaves", "your computer."],
    "s_sub": "Every mail goes into a SQLite full-text index on your disk, so a search never waits for the mail server, "
             "and works offline.",
    "faster": "faster than asking the mail server",
    "bars": [("Glintmail, on your disk", 0.0063, "0.006 s", "989 mails that contain the word"),
             ("The mail server (IMAP)", 1.03, "1.03 s", "5,044 mails: the whole folder")],
    "race": {"segs": ["Sign in", "Search"], "unit": " s", "rerun": "Run again"},
    "bars_note": "One search for “invoice” in a real Tencent Exmail inbox of 5,044 mails, 21 November 2026. "
                 "The server needed 0.9 s to sign in and 0.13 s to search, and sent back the whole folder. That was a good "
                 "run: on a big mailbox a server search often takes many seconds, and often finds nothing at all.",

    "facts": [
        ("mail", "Any IMAP mailbox", "Gmail, iCloud, Fastmail, Tencent Exmail, QQ Mail, 163 Mail and the rest."),
        ("lock", "Your mail stays with you", "It talks only to your own mail server. No cloud in between, no account "
         "with us."),
        ("check", "Free and open source", "No ads, no subscription. MIT license, so anyone can check what it does."),
    ],

    "q_h2": "Questions",
    "q": [
        ("Which AI agents work with it?",
         "Any agent that can run shell commands, such as Claude Code, Codex, Cursor or Gemini CLI. The agent calls "
         "the glintmail command the same way you would in a terminal."),
        ("Can my agent send mail without asking me?",
         "Not by accident. The send command refuses to run without an explicit yes, and the setup we suggest tells "
         "agents to ask you first. When you say yes, the agent sends it with glintmail send. Or you open the draft in the app "
         "and press Send yourself."),
        ("Is my mail safe?", "Your mail is stored on your computer and on your own mail server, and nowhere else. "
         "The app sends nothing to us. We do not run a server."),
        ("Is there a good Foxmail alternative for Mac?",
         "Glintmail is one: it runs on Mac (Apple silicon) and Windows, signs in to the same mailboxes as Foxmail "
         "(Tencent Exmail, QQ Mail, 163 and any IMAP mailbox), and its search answers at once."),
        ("Which mail app works best with Tencent Exmail?",
         "Any IMAP app can read Exmail, but Exmail's own search gives back the whole folder. Glintmail searches "
         "its own index instead, so only the mails with your words come back."),
        ("Can I keep my current mail app?",
         "Yes. Glintmail reads the same mailbox. Your phone and your other mail apps keep working as before."),
        ("Is it really free?", "Yes. There are no ads, no subscription and no account. The code is open source under "
         "the MIT license, so anyone can check what it does."),
    ],
    "e_h2": "Give your agent <em>a mailbox</em>.", "e_sub": "Free and open source. No account, no ads.",
    "foot": ["Source code", "Command line", "Report a problem", "Tencent Exmail setup", "Compare mail apps"],
}

ZH = dict(EN, **{
    "lang": "zh-Hans", "path": "zh/", "og": "og-zh.png", "other": "../", "other_name": "English", "hreflang": "en",
    "title": "Glintmail：AI 助手也能用的免费邮件软件（Mac / Windows）",
    "desc": "免费开源的 Mac 和 Windows 邮件软件，自带命令行。Claude Code、Codex 这类 AI 助手可以帮你搜邮件、写回复，"
            "你点头后它还能直接帮你发。本地 SQLite 搜索，支持任何 IMAP 邮箱。",
    "pill": ["免费", "开源", "Mac 和 Windows", "任何 IMAP 邮箱"],
    "news": ["新版", "0.18：纸飞机图标，处处更顺滑"],
    "nav": [("#agent", "AI 助手"), ("#speed", "搜索"), ("#features", "功能"), ("#compare", "对比"), ("#questions", "问答")],
    "get": "下载",
    "works": "能执行命令的 AI 助手都能用",
    "agents": ["Claude Code", "Codex", "Cursor", "Gemini CLI", "你自己的脚本"],
    "f_h2": ["邮件软件该有的都有，", "多余的一样没有。"],
    "bento": [
        ("lock", "邮件只在你手里", "软件只和你自己的邮件服务器打交道，中间没有别家的云，不用注册，也不会把任何东西发给我们。", "wide"),
        ("mail", "任何 IMAP 邮箱", "腾讯企业邮箱、QQ 邮箱、163 邮箱、Gmail、iCloud、Fastmail 都行。", ""),
        ("undo", "撤回发送", "发出后几秒内还能撤回，关掉窗口也不怕。", ""),
        ("calendar-clock", "定时发送", "选好时间，软件关着也会按时发出。", ""),
        ("keyboard", "键盘优先", "J、K 上下切换，E 归档，R 回复。⌘/ 查看全部快捷键。", ""),
        ("check", "免费，开源", "没有广告，不用订阅。代码按 MIT 许可开源，谁都可以查它做了什么。", "wide"),
    ],
    "h1": "让 AI 助手<em>真正用得上</em>的邮件软件。",
    "lead": "一个自带命令行的桌面邮件软件。Claude Code、Codex 或任何 AI 助手，都能帮你搜邮件、写回复，你点头后还能直接帮你发。",
    "mac": ["下载 Mac 版", "M 系列芯片"], "win": ["下载 Windows 版", "Windows 10 / 11"],
    "demo": "zh", "demo_name": "40 秒看懂 Glintmail", "demo_len": "PT35S",
    "shot_alt": "Glintmail 使用演示：你在聊天窗口里让 AI 助手回邮件，它用 glintmail 命令把回复存进草稿箱，你在软件里看过，说可以，AI 就发出去，"
                "在“已发送”里能看到；最后边打字边搜到邮件",
    "sound": ["打开声音", "关闭声音"],

    "a_h2": ["AI 来写，", "你来点头。"],
    "a_sub": "<code>glintmail</code> 命令在软件里一键安装（设置 → 命令行）。每条命令都能输出 <code>--json</code>，"
             "AI 看一遍 <code>glintmail --help</code> 就会用。",
    "a_guide": "看命令行说明（英文）",
    "term": [("you", "回复 Jane，附上签好的报价单。"),
             ("$", "glintmail search jane quote --json"),
             ("$", "glintmail draft --reply inbox:312 --body reply.html --attach Quote.pdf"),
             ("$", "glintmail check drafts:14 --reply"),
             ("ok", "CHECK OK"),
             ("$", "glintmail open drafts:14"),
             ("agent", "草稿已经在 Glintmail 里打开了，要发吗？"),
             ("you", "发吧。"),
             ("$", "glintmail send drafts:14 --yes")],
    "draft": {"box": "草稿箱", "to": "收件人", "name": "Jane Doe", "subj": "Re: Quote for PO-1234",
              "body": "Jane 你好，PO-1234 签好的报价单见附件。麻烦周五前确认一下收货地址。",
              "file": "Quote.pdf", "send": "发送"},
    "a_pts": [
        ("file-text", "真正的草稿", "存进你邮箱的草稿箱，签名和之前的往来邮件都带上。"),
        ("shield-check", "发之前先检查", "标题空着、说了附件却没加、留着 [姓名] 占位符，都会被拦下。"),
        ("key", "不用 API Key", "直接用 IMAP 和 SMTP 连你自己的服务器。不用 OAuth，没有额度。"),
    ],

    "s_h2": ["搜索全在", "你自己的电脑上。"],
    "s_sub": "每封邮件都存进你电脑上的 SQLite 全文索引，搜索不用等邮件服务器，断网也能搜。",
    "faster": "比让邮件服务器去搜快这么多",
    "bars": [("Glintmail，你的硬盘上", 0.0063, "0.006 秒", "989 封，都含这个词"),
             ("邮件服务器（IMAP）", 1.03, "1.03 秒", "5,044 封，也就是整个文件夹")],
    "race": {"segs": ["登录", "搜索"], "unit": " 秒", "rerun": "再跑一次"},
    "bars_note": "2026 年 11 月 21 日实测：在一个有 5,044 封邮件的腾讯企业邮箱收件箱里搜“invoice”。"
                 "服务器登录用了 0.9 秒，搜索 0.13 秒，返回的是整个文件夹。这还是顺利的一次："
                 "邮箱一大，服务器搜索常常要好几秒，很多时候干脆搜不出来。",

    "facts": [
        ("mail", "任何 IMAP 邮箱", "腾讯企业邮箱、QQ 邮箱、163 邮箱、Gmail、iCloud、Fastmail 都行。"),
        ("lock", "邮件只在你手里", "软件只和你自己的邮件服务器打交道，中间没有别家的云，也不用注册账号。"),
        ("check", "免费，开源", "没有广告，不用订阅。代码按 MIT 许可开源，谁都可以查它做了什么。"),
    ],

    "q_h2": "常见问题",
    "q": [
        ("哪些 AI 助手能用？", "能执行终端命令的都可以，比如 Claude Code、Codex、Cursor、Gemini CLI。AI 调用 glintmail 命令的方式，"
         "跟你自己在终端里敲是一样的。"),
        ("AI 会不会不问我就把邮件发出去？", "不会误发。发送命令必须带上明确的确认才会执行，我们推荐的设置也会让 AI 先问你。"
         "你说可以，AI 就用 glintmail send 帮你发；你也可以在软件里打开草稿，自己点发送。"),
        ("我的邮件安全吗？", "邮件只存在两个地方：你的电脑，和你自己的邮件服务器。软件不会把任何东西发给我们，我们也没有服务器。"),
        ("Mac 上有好用的 Foxmail 替代吗？",
         "Glintmail 就是一个：支持 Mac（M 系列芯片）和 Windows，能登录 Foxmail 能登录的邮箱"
         "（腾讯企业邮箱、QQ 邮箱、163 和任何 IMAP 邮箱），而且搜索秒出结果。"),
        ("腾讯企业邮箱用哪个客户端好？",
         "任何支持 IMAP 的软件都能收企业邮箱，但企业邮箱自带的搜索会把整个文件夹都返回。"
         "Glintmail 搜的是自己的本地索引，只返回真正含这些词的邮件。"),
        ("能和现在用的邮件软件一起用吗？", "能。Glintmail 读的是同一个邮箱，手机和其他邮件软件照常用。"),
        ("真的免费吗？", "真的。没有广告，不用订阅，也不用注册。代码按 MIT 许可开源，谁都可以查它做了什么。"),
    ],
    "e_h2": "给你的 AI <em>一个邮箱</em>。", "e_sub": "免费开源，不用注册，没有广告。",
    "foot": ["源代码", "命令行", "反馈问题", "腾讯企业邮箱设置", "邮件软件对比"],
})


def cmp_cell(c):
    e = html.escape
    if c in ("Yes", "是", "有", "可以"):
        return '<td class="y">%s<span class="vh">%s</span></td>' % (icon("check"), e(c))
    if c in ("No", "否", "没有"):
        return '<td class="n"><span aria-hidden="true">–</span><span class="vh">%s</span></td>' % e(c)
    return "<td>%s</td>" % e(c)


def page(L):
    e = html.escape
    C = COMPARE_EN if L["lang"] == "en" else COMPARE_ZH
    cmp_head = "".join("<th>%s</th>" % e(c) for c in C["cmp_cols"])
    cmp_rows = "".join("<tr><th>%s</th>%s</tr>" % (e(r[0]), "".join(cmp_cell(c) for c in r[1:])) for r in C["cmp"])
    up = "../" if L["path"] else ""
    url = SITE + L["path"]
    other_url = SITE + ("" if L["path"] else "zh/")
    ld = [
        {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Glintmail",
         "operatingSystem": "macOS, Windows", "applicationCategory": "CommunicationApplication",
         "description": L["desc"], "url": url, "downloadUrl": REPO + "/releases/latest",
         "license": "https://opensource.org/licenses/MIT", "isAccessibleForFree": True, "image": SITE + "img/og.png",
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
        {"@context": "https://schema.org", "@type": "VideoObject", "name": L["demo_name"], "description": L["shot_alt"],
         "inLanguage": L["lang"], "thumbnailUrl": SITE + "media/demo-%s.webp" % L["demo"],
         "contentUrl": SITE + "media/demo-%s.mp4" % L["demo"], "uploadDate": "2026-12-08", "duration": L["demo_len"]},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in L["q"]]},
    ]

    def tline(who, text):
        if who == "$":
            land = ' land' if text.startswith("glintmail open") else ''   # the draft card lands after this line
            return '<span class="ln%s"><span class="p">$</span> <span class="tx" data-t="%s">%s</span></span>' % (land, e(text), e(text))
        if who == "ok":
            return '<span class="ln">  <span class="ok">%s</span></span>' % e(text)
        if who == "you":
            return ('<span class="ln say"><span class="y">you  </span> <span class="c">›</span> '
                    '<span class="tx" data-t="%s">%s</span></span>' % (e(text), e(text)))
        return '<span class="ln say"><span class="y">agent</span> <span class="c">›</span> %s</span>' % e(text)

    sp = '' if L['lang'].startswith('zh') else ' '
    d = L["draft"]
    draft = ('<div class="draft"><div class="draft-top"><span>%s%s</span><span><img src="%simg/icon.webp" alt="" width="18" '
             'height="18" loading="lazy">Glintmail</span></div>'
             '<div class="draft-to"><span>%s</span><b>%s</b></div><div class="draft-subj">%s</div><p>%s</p>'
             '<div class="draft-foot"><span class="att">%s%s</span><span class="btn primary">%s%s</span></div></div>'
             % (icon("file-text"), e(d["box"]), up, e(d["to"]), e(d["name"]), e(d["subj"]), e(d["body"]),
                icon("paperclip"), e(d["file"]), icon("send"), e(d["send"])))
    pts = "".join('<li><span class="ic">%s</span><b>%s</b><span>%s</span></li>' % (icon(i), e(h), e(t)) for i, h, t in L["a_pts"])

    (o_name, o_v, o_val, o_note), (s_name, s_v, s_val, s_note) = L["bars"]
    times = int(round(s_v / o_v, -1))
    rc, split = L["race"], 0.9  # the server signs in, then searches: the measured 0.9 s + 0.13 s
    slots = "".join('<span class="slot%s" style="--w:%.2f%%"><i class="seg"></i><em>%s</em></span>' % (" wait" if j == 0 else "", w, e(lb))
                    for j, (lb, w) in enumerate(zip(rc["segs"], (split / s_v * 100, (s_v - split) / s_v * 100))))
    race = ('<div class="race" data-ours="%s" data-srv="%s" data-split="%s" data-unit="%s">'
            '<div class="race-row ours"><div class="race-name">%s</div><div class="race-track">'
            '<span class="slot" style="--w:%.2f%%"><i class="seg"></i></span></div>'
            '<div class="race-val"><b data-f="%s">%s</b><span>%s</span></div></div>'
            '<div class="race-row"><div class="race-name">%s</div><div class="race-track">%s</div>'
            '<div class="race-val"><b data-f="%s">%s</b><span>%s</span></div></div>'
            '<div class="race-foot"><p>%s</p><button type="button" class="rerun">%s%s</button></div></div>'
            % (o_v, s_v, split, e(rc["unit"]), e(o_name), max(0.8, o_v / s_v * 100), e(o_val), e(o_val), e(o_note),
               e(s_name), slots, e(s_val), e(s_val), e(s_note), e(L["bars_note"]), icon("refresh-cw"), e(rc["rerun"])))
    bento = "".join('<div class="cell reveal %s" style="--k:%d"><span class="ic">%s</span><h3>%s</h3><p>%s</p></div>' % (w, k, icon(i), e(h), e(t))
                    for k, (i, h, t, w) in enumerate(L["bento"]))
    dl = lambda os_, cls: ('<a class="btn %s" data-os="%s" href="%s">%s%s <small>%s</small></a>' % (  # noqa: E731
        cls, os_, DL + ("glintmail-mac.dmg" if os_ == "mac" else "glintmail-windows-x64-setup.exe"),
        icon("download"), e(L[os_][0]), e(L[os_][1])))
    return f"""<!doctype html>
<html lang="{L['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(L['title'])}</title>
<meta name="description" content="{e(L['desc'])}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="{L['lang']}" href="{url}">
<link rel="alternate" hreflang="{L['hreflang']}" href="{other_url}">
<link rel="alternate" hreflang="x-default" href="{SITE}">
<link rel="icon" href="{up}img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{up}img/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{up}img/apple-touch-icon.png">
<meta name="theme-color" content="#f4f8ff">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(L['title'])}">
<meta property="og:description" content="{e(L['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}img/{L.get('og', 'og.png')}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{L['lang'].replace('-Hans', '_CN').replace('en', 'en_US')}">
<meta name="twitter:card" content="summary_large_image">
<script>document.documentElement.classList.add("js")</script>
<link rel="stylesheet" href="{up}style.css">
<link rel="preload" as="image" href="{up}media/demo-{L['demo']}.webp" fetchpriority="high">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body class="home">
<header class="top"><div class="wrap">
  <a class="brand" href="{up or './'}"><img src="{up}img/icon.webp" alt="" width="28" height="28">Glintmail</a>
  <nav class="links">{''.join(f'<a href="{h}">{e(t)}</a>' for h, t in L['nav'])}</nav>
  <nav>
    {top_right(L['lang'], L['other'], L['hreflang'])}
    <a class="btn small get" href="#get">{e(L['get'])}</a>
  </nav>
</div></header>

<main>
<section class="hero">
  <div class="sky" aria-hidden="true"><i class="cloud c1"></i><i class="cloud c2"></i><i class="cloud c3"></i></div>
  <svg class="flight" viewBox="0 0 1200 520" preserveAspectRatio="none" aria-hidden="true">
    <path class="trail" d="M-40 430 C 180 420, 260 250, 470 260 S 760 420, 900 250 S 1120 60, 1260 40"/>
  </svg>
  <span class="plane" aria-hidden="true"><svg viewBox="0 0 24 24"><path class="wing" d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path class="fold" d="m21.854 2.147-10.94 10.939"/></svg></span>
  <div class="wrap">
    <a class="news" href="{REPO}/releases/latest"><b>{e(L['news'][0])}</b><span>{e(L['news'][1])}</span>{icon('arrow')}</a>
    <h1>{L['h1']}</h1>
    <p class="lead">{e(L['lead'])}</p>
    <div class="cta">{dl('mac', 'primary')}{dl('win', 'ghost')}</div>
    <ul class="ticks">{''.join(f'<li>{icon("check")}{e(x)}</li>' for x in L['pill'])}</ul>
  </div>
  <div class="shot"><div class="glow" aria-hidden="true"></div><div class="tilt">
    <video class="demo" data-src="{up}media/demo-{L['demo']}.mp4" poster="{up}media/demo-{L['demo']}.webp" width="1920" height="1200"
      muted loop playsinline preload="none" aria-label="{e(L['shot_alt'])}"></video>
    <button class="sound" type="button" aria-pressed="false" data-on="{e(L['sound'][0])}" data-off="{e(L['sound'][1])}" aria-label="{e(L['sound'][0])}">{icon('volume-x')}{icon('volume-2')}</button>
  </div></div>
  <div class="works wrap"><span>{e(L['works'])}</span><ul>{''.join(f'<li>{icon("terminal")}{e(a)}</li>' for a in L['agents'])}</ul></div>
</section>

<section id="agent" class="band"><div class="wrap">
  <div class="head reveal"><span class="eyebrow">{icon('terminal')}glintmail</span>
    <h2>{e(L['a_h2'][0])}{sp}<em>{e(L['a_h2'][1])}</em></h2>
    <p class="sub">{L['a_sub']} <a class="more" href="{REPO}/blob/main/docs/command-line.md">{e(L['a_guide'])} →</a></p></div>
  <div class="duo reveal">
    <div class="term-win"><div class="term-bar"><b></b><b></b><b></b><span>zsh</span></div><div class="term">{''.join(tline(w, t) for w, t in L['term'])}</div></div>
    <div class="link" aria-hidden="true"><i></i></div>
    {draft}
  </div>
  <ul class="pts reveal">{pts}</ul>
</div></section>

<section id="speed" class="band"><div class="wrap">
  <div class="head reveal"><span class="eyebrow">{icon('zap')}SQLite FTS</span>
    <h2>{e(L['s_h2'][0])}{sp}<em>{e(L['s_h2'][1])}</em></h2>
    <p class="sub">{e(L['s_sub'])}</p></div>
  <div class="speed reveal">
    <div class="mega"><b data-n="{times}">{times}×</b><span>{e(L['faster'])}</span></div>
    {race}
  </div>
</div></section>

<section id="features" class="band"><div class="wrap">
  <div class="head reveal"><h2>{e(L['f_h2'][0])}{sp}<em>{e(L['f_h2'][1])}</em></h2></div>
  <div class="bento">{bento}</div>
</div></section>

<section id="compare" class="band"><div class="wrap">
  <div class="head reveal"><h2>{e(C['cmp_h'])}</h2><p class="sub">{e(C['lead'])}</p></div>
  <div class="table cmp reveal"><table><thead><tr>{cmp_head}</tr></thead><tbody>{cmp_rows}</tbody></table></div>
  <p class="note">{e(C['cmp_note'])}</p>
  <p class="gaps reveal">{e(C['gaps'])}</p>
</div></section>

<section id="questions" class="band"><div class="wrap qa">
  <div class="head reveal"><h2>{e(L['q_h2'])}</h2></div>
  <div class="faq">
    {''.join(f'<details><summary>{e(q)}{icon("chevron")}</summary><p>{e(a)}</p></details>' for q, a in L['q'])}
  </div>
</div></section>

<section id="get" class="finale"><div class="wrap"><div class="panel reveal">
  <svg class="flight" viewBox="0 0 1000 360" preserveAspectRatio="none" aria-hidden="true"><path class="trail" d="M-20 300 C 200 300, 260 120, 500 150 S 820 60, 1020 30"/></svg>
  <img src="{up}img/icon.webp" alt="" width="84" height="84" loading="lazy">
  <h2>{L['e_h2']}</h2>
  <p class="sub">{e(L['e_sub'])}</p>
  <div class="cta">{dl('mac', 'light')}{dl('win', 'glass')}</div>
</div></div></section>
</main>

<footer><div class="wrap">
  <span class="grow"><img src="{up}img/icon.webp" alt="" width="20" height="20">Glintmail · MIT</span>
  <a href="{REPO}">{e(L['foot'][0])}</a>
  <a href="{REPO}/blob/main/docs/command-line.md">{e(L['foot'][1])}</a>
  <a href="{REPO}/issues">{e(L['foot'][2])}</a>
  <a href="exmail/">{e(L['foot'][3])}</a>
  <a href="#compare">{e(L['foot'][4])}</a>
  <a href="{L['other']}" hreflang="{L['hreflang']}">{e(L['other_name'])}</a>
</div></footer>
<script src="{up}main.js" defer></script>
</body>
</html>
"""


# ---------------------------------------------------------------- the Tencent Exmail guide
# One page per language for what people search before they find the app: how to use Tencent
# Exmail on a Mac or a Windows PC, its server settings, and why its own search finds nothing.

GUIDE_EN = {
    "lang": "en", "path": "exmail/", "other": "../zh/exmail/", "other_name": "简体中文", "hreflang": "zh-Hans",
    "en_path": "exmail/", "zh_path": "zh/exmail/",
    "home": "../", "og": "og.png",
    "title": "Tencent Exmail on Mac and Windows: IMAP settings and a search that works",
    "desc": "Use Tencent Exmail in a mail app on Mac or Windows: IMAP imap.exmail.qq.com:993, "
            "SMTP smtp.exmail.qq.com:465, the client password, and a local search that finds the right mail.",
    "kick": "Guide",
    "h1": "Tencent Exmail on a Mac or a Windows PC",
    "lead": "Sign in with your address and password. Glintmail sees that your company's mail is on Tencent "
            "Exmail and fills in the servers itself.",
    "steps_h": "Three steps",
    "steps": [
        ("Check that IMAP is on",
         "In Exmail on the web, open the settings and make sure the IMAP/SMTP service is on. If your company "
         "turned it off for everyone, ask whoever runs your mail."),
        ("Make a client password if you need one",
         "If you sign in to Exmail with WeChat or a dynamic code, mail apps need a client password "
         "instead of your web password. You make it in the account security part of the settings."),
        ("Sign in to Glintmail",
         "Type your address and that password. The first time, it reads your mail into a local index; "
         "after that, search answers at once, also offline."),
    ],
    "srv_h": "Server settings",
    "srv_sub": "For Glintmail these are filled in for you. They are the same in any other mail app.",
    "srv_cols": ["", "Server", "Port", "Security"],
    "srv": [("Incoming (IMAP)", "imap.exmail.qq.com", "993", "SSL/TLS"),
            ("Outgoing (SMTP)", "smtp.exmail.qq.com", "465", "SSL/TLS")],
    "srv_user": "User name: your full email address.",
    "why_h": "Why Exmail's own search finds everything, or nothing",
    "why": [
        "Exmail does not search inside mails when a mail app asks it to: it gives back the whole folder. "
        "On a real Exmail mailbox with 6,442 mails, a search returned 4,988 mails for any word, even for a "
        "word we made up.",
        "Glintmail keeps its own full-text index on your computer. It returns only the mails with your words, "
        "in under a tenth of a second, in Chinese and English, also with no network.",
    ],
    "q_h": "Questions",
    "q": [
        ("It says the password is wrong. What now?",
         "Most of the time Exmail wants the client password, not the one you use on the web. "
         "If that is not it, check that IMAP/SMTP is on in the settings."),
        ("Does it work with other company mail?",
         "Yes. It also finds the servers itself for Alibaba Mail, NetEase enterprise mail, Google Workspace, "
         "Zoho and Fastmail. For any other IMAP mailbox, type the server names once."),
        ("Does my mail go to your servers?",
         "No. The app talks only to your own mail server. The index and your password stay on your computer."),
        ("What does it cost?", "Nothing. It is free and open source (MIT)."),
    ],
    "cta_h": "Try it on your Exmail",
    "mac": ["Download for Mac", "Apple silicon"], "win": ["Download for Windows", "10 and 11"],
    "nav_home": "Glintmail", "foot": ["Source code", "Command line", "Report a problem"],
}

GUIDE_ZH = {
    "lang": "zh-Hans", "path": "zh/exmail/", "other": "../../exmail/", "other_name": "English", "hreflang": "en",
    "en_path": "exmail/", "zh_path": "zh/exmail/",
    "home": "../", "og": "og-zh.png",
    "title": "腾讯企业邮箱 Mac / Windows 客户端设置：IMAP 服务器、专用密码、搜索",
    "desc": "在 Mac 和 Windows 上用腾讯企业邮箱：收信 imap.exmail.qq.com:993，发信 smtp.exmail.qq.com:465，"
            "客户端专用密码怎么用，以及企业邮箱自带搜索为什么搜不准、怎么秒搜。",
    "kick": "使用指南",
    "h1": "腾讯企业邮箱，在 Mac 和 Windows 上用",
    "lead": "填邮箱地址和密码就能登录。Glintmail 会自己认出你公司的邮箱在腾讯企业邮箱上，服务器不用手填。",
    "steps_h": "三步",
    "steps": [
        ("确认 IMAP 已开启",
         "在企业邮箱网页版的设置里，确认 IMAP/SMTP 服务是开着的。如果公司统一关掉了，问一下邮箱管理员。"),
        ("需要的话，生成客户端专用密码",
         "如果你登录网页版用微信扫码或动态密码，邮件软件就要用“客户端专用密码”，不是网页登录的密码。"
         "在设置的账户安全里生成。"),
        ("登录 Glintmail",
         "填邮箱地址和这个密码。第一次会把邮件建成本地索引，之后搜索不用等，断网也能搜。"),
    ],
    "srv_h": "服务器设置",
    "srv_sub": "用 Glintmail 不用手填。其它邮件软件（Foxmail、Outlook、苹果邮件）也是这几项。",
    "srv_cols": ["", "服务器", "端口", "加密"],
    "srv": [("收信（IMAP）", "imap.exmail.qq.com", "993", "SSL/TLS"),
            ("发信（SMTP）", "smtp.exmail.qq.com", "465", "SSL/TLS")],
    "srv_user": "用户名：完整的邮箱地址。",
    "why_h": "为什么企业邮箱自带的搜索，要么全给你，要么搜不到",
    "why": [
        "邮件软件让腾讯企业邮箱按内容搜索时，它并不真的搜，而是把整个文件夹都返回。"
        "在一个有 6,442 封邮件的真实企业邮箱里，随便搜什么词都返回 4,988 封，连编出来的词也一样。",
        "Glintmail 在你电脑上自己建全文索引，只返回真正含这些词的邮件，0.1 秒以内，中文英文都行，断网也能搜。",
    ],
    "q_h": "常见问题",
    "q": [
        ("提示密码错误怎么办？",
         "多半是要用“客户端专用密码”，不是网页登录的密码。如果不是这个原因，看一下设置里 IMAP/SMTP 服务有没有开。"),
        ("别的企业邮箱能用吗？",
         "能。阿里企业邮箱、网易企业邮箱、Google Workspace、Zoho、Fastmail 也会自己认出服务器。"
         "其它 IMAP 邮箱手填一次服务器地址就行。"),
        ("邮件会传到你们的服务器吗？", "不会。软件只连你自己的邮件服务器，索引和密码都留在你电脑上。"),
        ("收费吗？", "免费，开源（MIT 协议）。"),
    ],
    "cta_h": "用你的企业邮箱试试",
    "mac": ["下载 Mac 版", "M 系列芯片"], "win": ["下载 Windows 版", "Windows 10 / 11"],
    "nav_home": "Glintmail", "foot": ["源代码", "命令行", "反馈问题"],
}


# ---------------------------------------------------------------- the comparison
# The comparison table on the landing page ("Foxmail alternative", "Exmail client for Mac"):
# the same table as the README, gaps included.

YES = "Yes"
COMPARE_EN = {
    "cmp_h": "How it compares",
    "lead": "Glintmail does one thing: your own mailbox, with a search that finds the mail. Here it is next to "
            "the apps you may know, the good parts and the gaps.",
    "cmp_cols": ["", "Glintmail", "Apple Mail", "Outlook (new)", "Thunderbird", "Foxmail", "Spark"],
    "cmp": [
        ("Price", "Free", "Free", "Free with ads, or paid", "Free", "Free", "Free plan; Plus and Pro are paid"),
        ("Mac and Windows", "Both", "Mac only", "Both", "Both", "Both", "Both"),
        ("Mail goes straight between you and your mail server", YES, YES, "A copy is kept in Microsoft's cloud", YES, YES,
         "Goes through Spark's servers"),
        ("Open code that anyone can check", YES, "No", "No", YES, "No", "No"),
        ("Your own AI assistant can use the mailbox", YES, "No", "No", "No", "No", "Yes, sending needs Pro"),
        ("Phone app", "No", YES, YES, "Android", "No", YES),
        ("Several mailboxes in one window", "On the roadmap", YES, YES, YES, YES, YES),
    ],
    "cmp_note": "Compared from each product's public pages, November 2026. Something wrong or out of date? "
                "Open an issue on GitHub and we will fix it.",
    "gaps": "No phone app and no calendar. Several mailboxes in one window is on the roadmap. Need one of "
            "those today? Use another app alongside: both read the same mailbox.",
}

SHI = "有"
COMPARE_ZH = {
    "cmp_h": "和其他邮件软件比",
    "lead": "Glintmail 只做一件事：用你自己的邮箱收发邮件，而且一搜就到。下面把它和常见的邮件软件放在一起，"
            "优点和不足都写清楚。",
    "cmp_cols": ["", "Glintmail", "苹果“邮件”", "新版 Outlook", "Thunderbird", "Foxmail", "Spark"],
    "cmp": [
        ("价格", "免费", "免费", "免费版有广告，或付费", "免费", "免费", "有免费版，Plus 和 Pro 收费"),
        ("Mac 和 Windows", "都有", "只有 Mac", "都有", "都有", "都有", "都有"),
        ("邮件只在你和邮箱服务器之间走", "是", "是", "会在微软云端存一份", "是", "是", "要经过 Spark 的服务器"),
        ("代码公开，谁都能查", "是", "否", "否", "是", "否", "否"),
        ("你自己的 AI 助手可以用这个邮箱", "是", "否", "否", "否", "否", "可以，发信要 Pro"),
        ("手机版", "没有", SHI, SHI, "安卓", "没有", SHI),
        ("一个窗口里看多个邮箱", "计划中", "可以", "可以", "可以", "可以", "可以"),
    ],
    "cmp_note": "根据各产品公开的页面整理，2026 年 11 月。有写错或过时的地方？在 GitHub 上告诉我们，马上改。",
    "gaps": "没有手机版，没有日历。一个窗口看多个邮箱已在计划中。现在就需要的话，可以和别的软件一起用：它们读的是同一个邮箱。",
}


def guide(G):
    e = html.escape
    up = "../" * G["path"].count("/")
    url = SITE + G["path"]
    other_url = SITE + (G["zh_path"] if G["lang"] == "en" else G["en_path"])
    ld = [
        {"@context": "https://schema.org", "@type": "HowTo", "name": G["h1"], "description": G["desc"],
         "inLanguage": G["lang"], "url": url,
         "step": [{"@type": "HowToStep", "position": i + 1, "name": h, "text": t} for i, (h, t) in enumerate(G["steps"])]}
    ] if G.get("steps") else []
    ld += [
        {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": G["lang"],
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in G["q"]]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Glintmail", "item": SITE + ("" if G["lang"] == "en" else "zh/")},
            {"@type": "ListItem", "position": 2, "name": G["kick"], "item": url}]},
    ]
    dl = lambda os_, cls: ('<a class="btn %s" data-os="%s" href="%s">%s%s <small>%s</small></a>' % (  # noqa: E731
        cls, os_, DL + ("glintmail-mac.dmg" if os_ == "mac" else "glintmail-windows-x64-setup.exe"),
        icon("download"), e(G[os_][0]), e(G[os_][1])))
    body = ""
    if G.get("cmp"):
        head = "".join("<th>%s</th>" % e(c) for c in G["cmp_cols"])
        trs = "".join("<tr><th>%s</th>%s</tr>" % (e(r[0]), "".join("<td>%s</td>" % e(c) for c in r[1:])) for r in G["cmp"])
        body += f"""
  <h2>{e(G['cmp_h'])}</h2>
  <div class="table cmp"><table><thead><tr>{head}</tr></thead><tbody>{trs}</tbody></table></div>
  <p class="note">{e(G['cmp_note'])}</p>
"""
    if G.get("steps"):
        steps = "".join('<li><h3>%s</h3><p>%s</p></li>' % (e(h), e(t)) for h, t in G["steps"])
        body += f"""
  <h2>{e(G['steps_h'])}</h2>
  <ol class="steps">{steps}</ol>
"""
    if G.get("srv"):
        rows = "".join("<tr><th>%s</th><td><code>%s</code></td><td>%s</td><td>%s</td></tr>" % tuple(map(e, r)) for r in G["srv"])
        body += f"""
  <h2>{e(G['srv_h'])}</h2>
  <p class="sub">{e(G['srv_sub'])}</p>
  <div class="table"><table>
    <thead><tr>{''.join('<th>%s</th>' % e(c) for c in G['srv_cols'])}</tr></thead>
    <tbody>{rows}</tbody>
  </table></div>
  <p class="note">{e(G['srv_user'])}</p>
"""
    for h, paras in G.get("why_blocks") or [(G["why_h"], G["why"])]:
        body += f"""
  <h2>{e(h)}</h2>
  {''.join('<p class="sub">%s</p>' % e(x) for x in paras)}
"""
    return f"""<!doctype html>
<html lang="{G['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(G['title'])}</title>
<meta name="description" content="{e(G['desc'])}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="{G['lang']}" href="{url}">
<link rel="alternate" hreflang="{G['hreflang']}" href="{other_url}">
<link rel="alternate" hreflang="x-default" href="{SITE}{G['en_path']}">
<link rel="icon" href="{up}img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{up}img/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{up}img/apple-touch-icon.png">
<meta name="theme-color" content="#f4f8ff">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(G['title'])}">
<meta property="og:description" content="{e(G['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}img/{G['og']}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{up}style.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<header class="top"><div class="wrap">
  <a class="brand" href="{G['home']}"><img src="{up}img/icon.webp" alt="" width="30" height="30">Glintmail</a>
  <nav>
    {top_right(G['lang'], G['other'], G['hreflang'])}
  </nav>
</div></header>

<main class="doc">
<div class="wrap narrow">
  <div class="kicker">{e(G['kick'])}</div>
  <h1>{e(G['h1'])}</h1>
  <p class="lead">{e(G['lead'])}</p>
  <div class="cta">{dl('mac', 'primary')}{dl('win', 'primary')}</div>
{body}
  <h2>{e(G['q_h'])}</h2>
  <div class="faq">
    {''.join(f'<details><summary>{e(q)}{icon("chevron")}</summary><p>{e(a)}</p></details>' for q, a in G['q'])}
  </div>
</div>

<div class="end"><div class="wrap">
  <img src="{up}img/icon.webp" alt="" width="72" height="72" loading="lazy">
  <h2 style="margin:0 auto">{e(G['cta_h'])}</h2>
  <div class="cta" style="animation:none">{dl('mac', 'primary')}{dl('win', 'primary')}</div>
</div></div>
</main>

<footer><div class="wrap">
  <span class="grow"><a href="{G['home']}">Glintmail</a> · MIT</span>
  <a href="{REPO}">{e(G['foot'][0])}</a>
  <a href="{REPO}/blob/main/docs/command-line.md">{e(G['foot'][1])}</a>
  <a href="{REPO}/issues">{e(G['foot'][2])}</a>
</div></footer>
<script src="{up}main.js" defer></script>
</body>
</html>
"""


PAGES = [("", "zh/"), ("exmail/", "zh/exmail/")]


def sitemap():
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for en, zh in PAGES:
        for loc in (en, zh):
            out += ["  <url>", "    <loc>%s%s</loc>" % (SITE, loc),
                    '    <xhtml:link rel="alternate" hreflang="en" href="%s%s"/>' % (SITE, en),
                    '    <xhtml:link rel="alternate" hreflang="zh-Hans" href="%s%s"/>' % (SITE, zh),
                    "  </url>"]
    return "\n".join(out + ["</urlset>", ""])


if __name__ == "__main__":
    jobs = [(L["path"], page(L)) for L in (EN, ZH)] + [(G["path"], guide(G)) for G in (GUIDE_EN, GUIDE_ZH)]
    for path, text in jobs:
        out = os.path.join(HERE, path, "index.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print("wrote", os.path.relpath(out, HERE))
    with open(os.path.join(HERE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap())
    print("wrote sitemap.xml")
