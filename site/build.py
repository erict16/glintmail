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
    "volume-x": '<path d="M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z"/><line x1="22" x2="16" y1="9" y2="15"/><line x1="16" x2="22" y1="9" y2="15"/>',
    "archive": '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
    "file": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/>',
    "play": '<polygon points="6 3 20 12 6 21 6 3"/>',
    "copy": '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
    "monitor": '<rect width="20" height="14" x="2" y="3" rx="2"/><line x1="8" x2="16" y1="21" y2="21"/><line x1="12" x2="12" y1="17" y2="21"/>',
    "server": '<rect width="20" height="8" x="2" y="2" rx="2" ry="2"/><rect width="20" height="8" x="2" y="14" rx="2" ry="2"/><line x1="6" x2="6.01" y1="6" y2="6"/><line x1="6" x2="6.01" y1="18" y2="18"/>',
    "cloud-off": '<path d="m2 2 20 20"/><path d="M5.782 5.782A7 7 0 0 0 9 19h8.5a4.5 4.5 0 0 0 1.307-.193"/><path d="M21.532 16.5A4.5 4.5 0 0 0 17.5 10h-1.79A7.008 7.008 0 0 0 10 5.07"/>',
    "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "arrow-up": '<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>',
    "trash-2": '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><line x1="10" x2="10" y1="11" y2="17"/><line x1="14" x2="14" y1="11" y2="17"/>',
    "folder-input": '<path d="M2 9V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H20a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-1"/><path d="M2 13h10"/><path d="m9 16 3-3-3-3"/>',
    "printer": '<path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><path d="M6 9V3a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v6"/><rect x="6" y="14" width="12" height="8" rx="1"/>',
    "baseline": '<path d="M4 20h16"/><path d="m6 16 6-12 6 12"/><path d="M8 12h8"/>',
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "list-filter": '<path d="M3 6h18"/><path d="M7 12h10"/><path d="M10 18h4"/>',
    "square-pen": '<path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.375 2.625a1 1 0 0 1 3 3l-9.013 9.014a2 2 0 0 1-.853.505l-2.873.84a.5.5 0 0 1-.62-.62l.84-2.873a2 2 0 0 1 .506-.852z"/>',
    "mail-open": '<path d="M21.2 8.4c.5.38.8.97.8 1.6v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V10a2 2 0 0 1 .8-1.6l8-6a2 2 0 0 1 2.4 0l8 6Z"/><path d="m22 10-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 10"/>',
    "check-plain": '<path d="M20 6 9 17l-5-5"/>',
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


def icon(name):
    return '<svg class="i" viewBox="0 0 24 24" aria-hidden="true">%s</svg>' % ICONS[name]


EN = {
    "lang": "en", "path": "", "other": "zh/", "other_name": "简体中文", "hreflang": "zh-Hans",
    "title": "Glintmail: the free mail app your AI agent can use, for Mac and Windows",
    "desc": "A free, open-source mail app for Mac and Windows with a command line built in. Claude Code, Codex and "
            "other agents can search your mail, draft replies and send them once you say yes. Local SQLite search, "
            "any IMAP mailbox.",
    "nav": [("#agent", "How it works"), ("#speed", "Search"), ("#compare", "Compare"), ("#questions", "Questions")],
    "pill": ["Free", "Open source", "Mac and Windows"],
    "h1": "The mail app your AI agent <em>can actually use</em>.",
    "lead": "A desktop mail app with a command line built in. Claude Code, Codex or any agent can search your mail "
            "and write the reply, then send it once you say yes. Or you press Send.",
    "mac": ["Download for Mac", "Apple silicon"], "win": ["Download for Windows", "10 and 11"],
    "watch": "Watch the 40-second film",
    "demo": "en", "demo_name": "Glintmail in 40 seconds", "demo_len": "PT41S",
    "shot_alt": "Glintmail in use: you ask an AI agent in its chat window, it saves a reply to Drafts with the glintmail command, you "
                "read it in the app, the agent sends it when you say yes, it shows in Sent, and search finds mail as you type",
    "scene_alt": "An agent is asked to reply to Jane. It finds her mail with glintmail search, saves a reply with the signed "
                 "quote attached in Drafts, checks it, and asks before it sends. You say yes and the mail goes to Sent.",
    "scene": {
        "nav": ["Inbox", "Starred", "Drafts", "Sent", "Archive"], "list": "Inbox", "search": "Search",
        "query": "jane quote",
        "rows": [("Jane Doe", "Quote for PO-1234", "Hi Alex, thanks for the quick turnaround. Could you send the signed quote?", "08:35"),
                 ("Li Ming", "Drawings to confirm", "Attached are the latest drawings for the Beijing project.", "07:57"),
                 ("GitHub", "Release v0.16.1 published", "glintmail 0.16.1 is out.", "06:39"),
                 ("Tom Becker", "Packing list, November shipment", "Please find the packing list attached.", "Mon"),
                 ("Priya Natarajan", "Meeting notes: Q4 planning", "Notes from today: Q4 targets confirmed.", "Sun")],
        "mail": ["Hi Alex,", "Thanks for the quick turnaround. Could you send the signed quote for PO-1234? "
                 "We would like to close it this week.", "Jane"],
        "to_me": "To me", "addr": "jane@acme-industrial.com", "date": "Today, 08:35",
        "agent": "Claude Code", "ask": "Reply to Jane and attach the signed quote.", "found": "1 mail · 3 ms",
        "ok": "All good", "ready": "The reply is in Drafts with Quote.pdf attached, and the check passed.",
        "ask_h": "Send the reply to Jane Doe?", "yes": "Send", "no": "Not yet",
        "kept": "OK, it stays in Drafts until you say so.", "done": "Sent. It's in your Sent folder now.",
        "placeholder": "Ask Claude Code",
        "tools": ["Searched your mail", "Saved a reply in Drafts", "Checked the draft", "Sent the reply"],
        "to": "To", "to_x": "To: Jane Doe", "subj": "Re: Quote for PO-1234",
        "body": "Hi Jane, the signed quote for PO-1234 is attached. Please confirm the delivery address by Friday.",
        "sig": "Alex", "file": "Quote.pdf", "size": "312 KB",
        "drafts": "Drafts", "ready_toast": "Draft ready: Re: Quote for PO-1234", "open": "Open", "cc": ["Cc", "Bcc"],
        "font": ["Font", "Size"], "no_open": "No mail selected", "scopes": ["All", "Mail", "People", "Files"],
        "other_draft": ("To: Li Ming", "Re: Drawings to confirm", "Thanks, the drawings look right. We will confirm the wiring tomorrow.", "Yesterday"),
        "draft_when": "08:41",
        "again": "Play again",
    },
    "works": "Works with any agent that runs commands",
    "agents": ["Claude Code", "Codex", "Cursor", "Gemini CLI", "your own scripts"],
    "boxes_h": "and any IMAP mailbox",
    "boxes": ["Gmail", "iCloud", "Fastmail", "Tencent Exmail", "QQ Mail", "163 Mail", "Alibaba Mail", "Zoho"],

    "a_kick": "How it works",
    "a_h2": ["Your agent writes.", "You say yes."],
    "a_sub": "One click installs the <code>glintmail</code> command (Settings → Command line). Every command speaks "
             "<code>--json</code>, so an agent learns it from <code>glintmail --help</code>.",
    "a_guide": "Read the command-line guide",
    "check_bad": ["the subject is empty", "placeholder(s) left in the text: [Name]",
                  "the text mentions an attachment but nothing is attached"],
    "check_fail": "3 problems. Nothing was sent.",
    "check_fix": "the agent fixes the draft",
    "a_pts": [
        ("file-text", "Real drafts", "Saved in your Drafts folder, with your signature and the thread quoted."),
        ("shield-check", "Checked first", "An empty subject, a missing attachment or a [Name] left in stops it."),
        ("send", "Your yes, every time", "glintmail send will not run without --yes. Or you press Send yourself."),
        ("key", "No API key", "Plain IMAP and SMTP to your own server. No OAuth app, no quota."),
    ],

    "s_kick": "Search",
    "s_h2": ["Search never leaves", "your computer."],
    "s_sub": "Every mail goes into a SQLite full-text index on your disk, so a search never waits for the mail server, "
             "and works offline.",
    "faster": "faster than asking the mail server",
    "finder": {"label": "Search 5,044 sample mails", "q": "invoice", "of": "of 5,044 mails",
               "ms": "ms", "none": "Nothing found", "ours": "Glintmail, on your disk", "srv": "The mail server (IMAP)",
               "sign": "Signing in", "look": "Searching", "srv_done": "1.03 s · sent back all 5,044",
               "try": ["jane", "PO-1234", "shipping", "drawings"], "try_h": "Try"},
    "bars_note": "This box searches 5,044 sample mails in your browser, the way Glintmail searches the index on your "
                 "disk. The server line is one real search for “invoice” in a Tencent Exmail inbox of 5,044 mails, "
                 "21 November 2026: 0.9 s to sign in, 0.13 s to search, and it sent back the whole folder. That was a "
                 "good run: on a big mailbox a server search often takes many seconds.",
    "bars": [0.0063, 1.03],

    "p_kick": "Private",
    "p_h2": ["Your computer and your mail server.", "Nothing in between."],
    "p_nodes": [("monitor", "Your computer", "Glintmail and its index"),
                ("server", "Your mail server", "IMAP and SMTP, as always"),
                ("cloud-off", "Our servers", "None. We don't run one.")],
    "facts": [
        ("mail", "Any IMAP mailbox", "Gmail, iCloud, Fastmail, Tencent Exmail, QQ Mail, 163 Mail and the rest."),
        ("lock", "Your mail stays with you", "It talks only to your own mail server. No cloud in between, no account "
         "with us."),
        ("check", "Free and open source", "No ads, no subscription. MIT license, so anyone can check what it does."),
    ],

    "f_kick": "The real app",
    "f_h2": "Watch it work",
    "f_sub": "40 seconds, not a mock-up: the agent writes the reply, you say yes, and search finds mail as you type.",
    "play": "Play the film",

    "quote": "Mail apps with a command line were either hard to use or charged $20+ a month for it. I wanted one "
             "that's fast, easy and open source. So I built Glintmail.",
    "sign": "Eric Tan, who reads his own mail in it every day",

    "q_h2": "Questions",
    "q_sub": "Something else? Ask on GitHub.",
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
    "install": [("Mac", "brew install --cask erict16/tap/glintmail"),
                ("Command line only", "curl -fsSL https://erict16.github.io/glintmail/install.sh | sh"),
                ("Windows, command line", "irm https://erict16.github.io/glintmail/install.ps1 | iex")],
    "copy": ["Copy", "Copied"],
    "foot": ["Source code", "Command line", "Report a problem", "Tencent Exmail setup", "Compare mail apps"],
}

ZH = dict(EN, **{
    "lang": "zh-Hans", "path": "zh/", "og": "og-zh.png", "other": "../", "other_name": "English", "hreflang": "en",
    "title": "Glintmail：AI 助手也能用的免费邮件软件（Mac / Windows）",
    "desc": "免费开源的 Mac 和 Windows 邮件软件，自带命令行。Claude Code、Codex 这类 AI 助手可以帮你搜邮件、写回复，"
            "你点头后它还能直接帮你发。本地 SQLite 搜索，支持任何 IMAP 邮箱。",
    "nav": [("#agent", "怎么用"), ("#speed", "搜索"), ("#compare", "对比"), ("#questions", "常见问题")],
    "pill": ["免费", "开源", "Mac 和 Windows"],
    "h1": "让 AI 助手<em>真正用得上</em>的邮件软件。",
    "lead": "一个自带命令行的桌面邮件软件。Claude Code、Codex 或任何 AI 助手，都能帮你搜邮件、写回复，你点头后还能直接帮你发。",
    "mac": ["下载 Mac 版", "M 系列芯片"], "win": ["下载 Windows 版", "Windows 10 / 11"],
    "watch": "看 40 秒演示",
    "demo": "zh", "demo_name": "40 秒看懂 Glintmail", "demo_len": "PT38S",
    "shot_alt": "Glintmail 使用演示：你在聊天窗口里让 AI 助手回邮件，它用 glintmail 命令把回复存进草稿箱，你在软件里看过，说可以，AI 就发出去，"
                "在“已发送”里能看到；最后边打字边搜到邮件",
    "scene_alt": "让 AI 助手回复 Jane。它用 glintmail search 找到她的邮件，把附上报价单的回复存进草稿箱，检查一遍，"
                 "发之前先问你。你说可以，邮件就进了“已发送”。",
    "scene": {
        "nav": ["收件箱", "星标", "草稿箱", "已发送", "归档"], "list": "收件箱", "search": "搜索",
        "query": "jane 报价",
        "rows": [("Jane Doe", "PO-1234 报价单", "Alex 你好，谢谢这么快回复。能把签好的报价单发我吗？", "08:35"),
                 ("李明", "图纸请确认", "附件是北京项目最新的图纸。", "07:57"),
                 ("GitHub", "Release v0.16.1 published", "glintmail 0.16.1 is out.", "06:39"),
                 ("Tom Becker", "11 月发货的装箱单", "装箱单见附件。", "周一"),
                 ("Priya Natarajan", "会议纪要：四季度计划", "今天的纪要：四季度目标已确认。", "周日")],
        "mail": ["Alex 你好，", "谢谢这么快回复。能把 PO-1234 签好的报价单发我吗？我们想这周就定下来。", "Jane"],
        "to_me": "发给我", "addr": "jane@acme-industrial.com", "date": "今天 08:35",
        "agent": "Claude Code", "ask": "回复 Jane，附上签好的报价单。", "found": "1 封 · 3 毫秒",
        "ok": "没问题", "ready": "回复已经存进草稿箱，附上了 Quote.pdf，检查也通过了。",
        "ask_h": "把回复发给 Jane Doe？", "yes": "发送", "no": "先别发",
        "kept": "好的，等你说发再发，草稿先留在草稿箱。", "done": "已发出，在“已发送”里能看到。",
        "placeholder": "让 Claude Code 帮你做点什么",
        "tools": ["搜了你的邮件", "把回复存进草稿箱", "检查了草稿", "发出了回复"],
        "to": "收件人", "to_x": "致：Jane Doe", "subj": "Re: PO-1234 报价单",
        "body": "Jane 你好，PO-1234 签好的报价单见附件。麻烦周五前确认一下收货地址。",
        "sig": "Alex", "file": "Quote.pdf", "size": "312 KB",
        "drafts": "草稿箱", "ready_toast": "草稿写好了：Re: PO-1234 报价单", "open": "打开", "cc": ["抄送", "密送"],
        "font": ["字体", "字号"], "no_open": "没有选中的邮件", "scopes": ["全部", "邮件", "联系人", "文件"],
        "other_draft": ("致：李明", "回复：图纸请确认", "图纸已收到，尺寸没有问题。接线方式我们明天确认后回复。", "昨天"),
        "draft_when": "08:41",
        "again": "再看一遍",
    },
    "works": "能执行命令的 AI 助手都能用",
    "agents": ["Claude Code", "Codex", "Cursor", "Gemini CLI", "你自己的脚本"],
    "boxes_h": "任何 IMAP 邮箱都行",
    "boxes": ["腾讯企业邮箱", "QQ 邮箱", "163 邮箱", "阿里企业邮箱", "Gmail", "iCloud", "Fastmail", "Zoho"],

    "a_kick": "怎么用",
    "a_h2": ["AI 来写，", "你来点头。"],
    "a_sub": "<code>glintmail</code> 命令在软件里一键安装（设置 → 命令行）。每条命令都能输出 <code>--json</code>，"
             "AI 看一遍 <code>glintmail --help</code> 就会用。",
    "a_guide": "看命令行说明（英文）",
    "check_fail": "3 个问题，什么都没发出去。",
    "check_fix": "AI 改好草稿",
    "a_pts": [
        ("file-text", "真正的草稿", "存进你邮箱的草稿箱，签名和之前的往来邮件都带上。"),
        ("shield-check", "发之前先检查", "标题空着、说了附件却没加、留着 [姓名] 占位符，都会被拦下。"),
        ("send", "每次都要你点头", "glintmail send 不带 --yes 就不会执行。你也可以自己在软件里点发送。"),
        ("key", "不用 API Key", "直接用 IMAP 和 SMTP 连你自己的服务器。不用 OAuth，没有额度。"),
    ],

    "s_kick": "搜索",
    "s_h2": ["搜索全在", "你自己的电脑上。"],
    "s_sub": "每封邮件都存进你电脑上的 SQLite 全文索引，搜索不用等邮件服务器，断网也能搜。",
    "faster": "比让邮件服务器去搜快这么多",
    "finder": {"label": "在 5,044 封示例邮件里搜", "q": "invoice", "of": "共 5,044 封", "ms": "毫秒",
               "none": "没有找到", "ours": "Glintmail，你的硬盘上", "srv": "邮件服务器（IMAP）",
               "sign": "登录中", "look": "搜索中", "srv_done": "1.03 秒 · 返回了全部 5,044 封",
               "try": ["发票", "jane", "PO-1234", "图纸"], "try_h": "试试"},
    "bars_note": "这个搜索框在你的浏览器里搜 5,044 封示例邮件，和 Glintmail 搜你硬盘上的索引是一个道理。"
                 "服务器那一行是 2026 年 11 月 21 日的一次实测：在一个有 5,044 封邮件的腾讯企业邮箱收件箱里搜“invoice”，"
                 "登录 0.9 秒，搜索 0.13 秒，返回的是整个文件夹。这还是顺利的一次：邮箱一大，服务器搜索常常要好几秒。",

    "p_kick": "隐私",
    "p_h2": ["只有你的电脑和你的邮件服务器，", "中间没有别人。"],
    "p_nodes": [("monitor", "你的电脑", "Glintmail 和它的索引"),
                ("server", "你的邮件服务器", "照常走 IMAP 和 SMTP"),
                ("cloud-off", "我们的服务器", "没有。我们不运行任何服务器。")],
    "facts": [
        ("mail", "任何 IMAP 邮箱", "腾讯企业邮箱、QQ 邮箱、163 邮箱、Gmail、iCloud、Fastmail 都行。"),
        ("lock", "邮件只在你手里", "软件只和你自己的邮件服务器打交道，中间没有别家的云，也不用注册账号。"),
        ("check", "免费，开源", "没有广告，不用订阅。代码按 MIT 许可开源，谁都可以查它做了什么。"),
    ],

    "f_kick": "真实的软件",
    "f_h2": "看它干活",
    "f_sub": "40 秒，不是效果图：AI 写好回复，你点头，再边打字边搜到邮件。",
    "play": "播放演示",

    "quote": "能用命令行的邮件软件，要么难用，要么每月收 20 多美元。我想要一个又快又好用、代码开源的，所以自己做了 Glintmail。",
    "sign": "Eric Tan，每天都用它收发自己的邮件",

    "q_h2": "常见问题",
    "q_sub": "还有别的问题？在 GitHub 上问。",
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
    "install": [("Mac", "brew install --cask erict16/tap/glintmail"),
                ("只装命令行", "curl -fsSL https://erict16.github.io/glintmail/install.sh | sh"),
                ("Windows 命令行", "irm https://erict16.github.io/glintmail/install.ps1 | iex")],
    "copy": ["复制", "已复制"],
    "foot": ["源代码", "命令行", "反馈问题", "腾讯企业邮箱设置", "邮件软件对比"],
})


def cmp_cell(c):
    e = html.escape
    if c in ("Yes", "是", "有", "可以"):
        return '<td class="y">%s<span class="vh">%s</span></td>' % (icon("check-plain"), e(c))
    if c in ("No", "否", "没有"):
        return '<td class="n"><span aria-hidden="true">–</span><span class="vh">%s</span></td>' % e(c)
    return "<td>%s</td>" % e(c)


# the paper plane of the app's plane icon, cut out of its tile (the same shape as the app's empty reading pane)
PLANE_PATHS = ('<path d="M128 497L882 232L712 800L490 684L386 770L320 582Z" stroke="currentColor" stroke-width="28" '
               'stroke-linejoin="round" opacity=".72"/><path d="M320 582L872 238L430 625L386 770Z"/>'
               '<path d="M430 625L490 684L386 770Z" opacity=".8"/>')


def plane(cls="plane"):
    return '<svg class="%s" viewBox="105 113 800 800" fill="currentColor" aria-hidden="true">%s</svg>' % (cls, PLANE_PATHS)


def glint(cls="glint"):
    """The icon's gold four-point glint."""
    return ('<svg class="%s" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 0c.7 6.6 '
            '3.4 9.3 10 10-6.6.7-9.3 3.4-10 10-.7-6.6-3.4-9.3-10-10 6.6-.7 9.3-3.4 10-10z"/></svg>' % cls)


def scene(L, up):
    """The hero: an agent's chat beside a Glintmail window drawn as the app draws it. main.js plays it: the ask,
    the search, the "Draft ready" notice and Open, the check, the question, and the paper plane to Sent."""
    e, s = html.escape, L["scene"]
    nav_icons = ["inbox", "star", "file", "send", "archive"]
    counts = ["3", "", "1", "", ""]
    side = "".join('<span class="w-nav%s" data-box="%s">%s<span>%s</span><b>%s</b></span>' % (
        " on" if i == 0 else "", ["inbox", "starred", "drafts", "sent", "archive"][i], icon(n), e(t), counts[i])
        for i, (n, t) in enumerate(zip(nav_icons, s["nav"])))
    row = lambda cls, f, sj, sn, w, dot="": ('<div class="w-row%s"><span class="w-from">%s%s</span><span class="w-when">%s</span>'  # noqa: E731
                                            '<span class="w-subj">%s</span><span class="w-snip">%s</span></div>' % (cls, dot, e(f), e(w), e(sj), e(sn)))
    rows = "".join(row(" jane on" if i == 0 else "", f, sj, sn, w, '<i class="dot"></i>' if i == 1 else "")
                   for i, (f, sj, sn, w) in enumerate(s["rows"]))
    od = s["other_draft"]
    drafts = row(" mine", s["to_x"], s["subj"], s["body"], s["draft_when"]) + row(" theirs", *od)
    jane = s["rows"][0]
    mail = "".join("<p>%s</p>" % e(x) for x in s["mail"])
    scopes = "".join('<span%s>%s</span>' % (' class="on"' if i == 0 else "", e(x)) for i, x in enumerate(s["scopes"]))
    tools = lambda *xs: "".join('<i class="sep"></i>' if x == "|" else '<span class="w-ic%s">%s</span>' % (  # noqa: E731
        " on" if x == "baseline" else "", icon(x)) for x in xs)
    return f"""<div class="scene" data-scene>
    <p class="vh">{e(L['scene_alt'])}</p>
    <div class="win" aria-hidden="true">
      <div class="w-side"><div class="w-lights"><i></i><i></i><i></i><span class="w-ic">{icon('square-pen')}</span></div>{side}</div>
      <div class="w-list">
        <div class="w-head"><b class="t-inbox">{e(s['list'])}</b><b class="t-drafts">{e(s['drafts'])}</b>
          <span class="w-search">{icon('search')}<span data-q></span><i class="caret"></i><span class="w-x">{icon('x')}</span></span>
          <span class="w-ic w-find">{icon('search')}</span><span class="w-ic">{icon('list-filter')}</span></div>
        <div class="w-scopes">{scopes}</div>
        <div class="w-rows w-inbox">{rows}</div>
        <div class="w-rows w-drafts">{drafts}</div>
      </div>
      <div class="w-read">
        <div class="w-mail">
          <div class="w-tools">{tools('archive', 'trash-2', 'folder-input', 'mail', 'printer', 'star')}</div>
          <h4>{e(jane[1])}</h4>
          <div class="w-meta"><span class="av">J</span><span><b>{e(jane[0])} <small>&lt;{e(s['addr'])}&gt;</small></b><small>{e(s['to_me'])}</small></span><small class="w-date">{e(s['date'])}</small></div>
          <div class="w-body">{mail}</div>
        </div>
        <div class="w-draft">
          <div class="w-tools"><span class="w-ic w-send" data-send>{icon('send')}</span>{tools('calendar-clock', '|', 'paperclip', 'baseline', '|', 'trash-2')}</div>
          <div class="d-line"><span>{e(s['to'])}</span><b class="chip">Jane Doe{icon('x')}</b><em>{e(s['cc'][0])}</em><em>{e(s['cc'][1])}</em></div>
          <div class="d-subj">{e(s['subj'])}</div>
          <div class="d-fmt"><span>{e(s['font'][0])}{icon('chevron')}</span><span>{e(s['font'][1])}{icon('chevron')}</span><i class="sep"></i><b>B</b><i>I</i><u>U</u><s>S</s></div>
          <div class="d-body"><p>{e(s['body'])}</p><p>{e(s['sig'])}</p></div>
          <div class="d-att">{icon('paperclip')}<b>{e(s['file'])}</b><small>{e(s['size'])}</small></div>
        </div>
        <div class="w-empty">{icon('mail-open')}<span>{e(s['no_open'])}</span></div>
      </div>
      <div class="w-toast"><span>{e(s['ready_toast'])}</span><b>{e(s['open'])}</b></div>
    </div>
    <div class="agent">
      <div class="a-bar"><i></i><i></i><i></i><span>{e(s['agent'])}</span><button type="button" class="a-again" data-again>{icon('refresh-cw')}{e(s['again'])}</button></div>
      <div class="a-log" data-log
        data-ask="{e(s['ask'])}" data-found="{e(s['found'])}" data-ok="{e(s['ok'])}" data-ready="{e(s['ready'])}"
        data-kept="{e(s['kept'])}" data-done="{e(s['done'])}" data-query="{e(s['query'])}" data-tools="{e('|'.join(s['tools']))}"></div>
      <div class="a-foot">
        <div class="a-ask" data-choice><b>{icon('send')}{e(s['ask_h'])}</b><span><button type="button" class="a-no" data-no>{e(s['no'])}</button><button type="button" class="a-yes" data-yes>{e(s['yes'])}<i></i></button></span></div>
        <div class="a-input"><span data-typing></span><i class="caret"></i><em>{e(s['placeholder'])}</em><span class="a-go" data-go>{icon('arrow-up')}</span></div>
      </div>
      <template data-icons>{icon('search')}{icon('file-text')}{icon('shield-check')}{icon('send')}{icon('check-plain')}</template>
    </div>
    <svg class="trail" aria-hidden="true"><path d=""/></svg>
    {plane('flyer')}
  </div>"""


def page(L):
    e = html.escape
    C = COMPARE_EN if L["lang"] == "en" else COMPARE_ZH
    cmp_head = "".join('<th%s>%s</th>' % (' class="us"' if i == 1 else "", e(c)) for i, c in enumerate(C["cmp_cols"]))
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
    dl = lambda os_, cls: ('<a class="btn %s" data-os="%s" href="%s">%s%s <small>%s</small></a>' % (  # noqa: E731
        cls, os_, DL + ("glintmail-mac.dmg" if os_ == "mac" else "glintmail-windows-x64-setup.exe"),
        icon("download"), e(L[os_][0]), e(L[os_][1])))
    nav = "".join('<a href="%s">%s</a>' % (h, e(t)) for h, t in L["nav"])
    strip = lambda xs: "".join("<span>%s</span>" % e(x) for x in xs)  # noqa: E731
    pts = "".join('<li class="reveal"><span class="ic">%s</span><b>%s</b><span>%s</span></li>' % (icon(i), e(h), e(t))
                  for i, h, t in L["a_pts"])
    bad = "".join('<span class="ln bad">  <i>✗</i> %s</span>' % e(x) for x in L["check_bad"])
    f = L["finder"]
    ours, srv = L["bars"]
    times = int(round(srv / ours, -1))
    tries = "".join('<button type="button" data-try="%s">%s</button>' % (e(x), e(x)) for x in f["try"])
    nodes = L["p_nodes"]
    node = lambda n, cls: ('<div class="node %s reveal"><span class="ic">%s</span><b>%s</b><small>%s</small></div>'  # noqa: E731
                           % (cls, icon(n[0]), e(n[1]), e(n[2])))
    facts = "".join('<div class="fact reveal"><span class="ic">%s</span><h3>%s</h3><p>%s</p></div>' % (icon(i), e(h), e(t))
                    for i, h, t in L["facts"])
    install = "".join('<div class="inst"><span class="inst-k">%s</span><code>%s</code><button type="button" data-copy="%s" '
                      'data-done="%s">%s<span>%s</span></button></div>' % (e(k), e(c), e(c), e(L["copy"][1]), icon("copy"),
                                                                           e(L["copy"][0])) for k, c in L["install"])
    faq = "".join(f'<details><summary>{e(q)}{icon("chevron")}</summary><p>{e(a)}</p></details>' for q, a in L["q"])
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
<link rel="icon" href="{up}img/icon-256.png">
<link rel="apple-touch-icon" href="{up}img/icon-256.png">
<meta name="theme-color" content="#f6f5f1" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b0d12" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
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
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body class="home">
<header class="top"><div class="wrap">
  <a class="brand" href="{up or './'}"><img src="{up}img/icon.webp" alt="" width="28" height="28">Glintmail</a>
  <nav class="links">{nav}</nav>
  <nav class="right">
    {top_right(L['lang'], L['other'], L['hreflang'])}
  </nav>
</div></header>

<main>
<section class="hero">
  <div class="hero-bg" aria-hidden="true"><i class="orb a"></i><i class="orb b"></i></div>
  <div class="wrap hero-copy">
    <div class="pill">{glint('g')}{'<b></b>'.join(e(x) for x in L['pill'])}</div>
    <h1>{L['h1'][:-1]}<span class="stop">{L['h1'][-1]}</span></h1>
    <p class="lead">{e(L['lead'])}</p>
    <div class="cta">{dl('mac', 'primary')}{dl('win', 'primary')}</div>
    <a class="watch" href="#film">{icon('play')}{e(L['watch'])}</a>
  </div>
  <div class="wrap wide">{scene(L, up)}</div>
</section>

<section class="works" aria-label="{e(L['works'])}"><div class="wrap">
  <p><span class="k">{e(L['works'])}</span>{strip(L['agents'])}</p>
  <p><span class="k">{e(L['boxes_h'])}</span>{strip(L['boxes'])}</p>
</div></section>

<section id="agent" class="band"><div class="wrap split">
  <div class="copy">
    <p class="kick reveal">{e(L['a_kick'])}</p>
    <h2 class="reveal">{e(L['a_h2'][0])}<br><em>{e(L['a_h2'][1])}</em></h2>
    <p class="sub reveal">{L['a_sub']}</p>
    <a class="more reveal" href="{REPO}/blob/main/docs/command-line.md">{e(L['a_guide'])} {icon('arrow-right')}</a>
    <ul class="pts">{pts}</ul>
  </div>
  <div class="checker reveal" data-checker>
    <div class="term-bar"><i></i><i></i><i></i><span>glintmail check</span></div>
    <div class="term">
      <span class="ln"><span class="p">$</span> glintmail check drafts:14 --reply</span>
      <div class="run bad-run">{bad}<span class="ln verdict bad">  {e(L['check_fail'])}</span></div>
      <div class="run good-run"><span class="ln fix"># {e(L['check_fix'])}</span><span class="ln"><span class="p">$</span> glintmail check drafts:14 --reply</span><span class="ln verdict good">  <i>✓</i> CHECK OK</span><span class="ln"><span class="p">$</span> glintmail send drafts:14 <b>--yes</b></span></div>
    </div>
  </div>
</div></section>

<section id="speed" class="band"><div class="wrap">
  <div class="speed-head">
    <div>
      <p class="kick reveal">{e(L['s_kick'])}</p>
      <h2 class="reveal">{e(L['s_h2'][0])}<br><em>{e(L['s_h2'][1])}</em></h2>
      <p class="sub reveal">{e(L['s_sub'])}</p>
    </div>
    <div class="mega reveal"><b data-n="{times}">{times}×</b><span>{e(L['faster'])}</span></div>
  </div>
  <div class="finder reveal" data-finder data-lang="{L['lang']}" data-ours="{ours}" data-srv="{srv}" data-split="0.9">
    <label class="f-bar">{icon('search')}<input type="search" value="{e(f['q'])}" aria-label="{e(f['label'])}" placeholder="{e(f['label'])}" spellcheck="false" autocomplete="off">
      <span class="f-stat"><b data-count>989</b> <span>{e(f['of'])}</span> · <b data-ms>0.5</b> {e(f['ms'])}</span></label>
    <div class="f-try"><span>{e(f['try_h'])}</span>{tries}</div>
    <ol class="f-res" data-res data-none="{e(f['none'])}"></ol>
    <div class="race">
      <div class="r-row ours"><span class="r-name">{e(f['ours'])}</span><span class="r-track"><i class="seg"></i></span><b data-ours-t>0.006 s</b></div>
      <div class="r-row srv"><span class="r-name">{e(f['srv'])}</span><span class="r-track"><i class="seg one"><em>{e(f['sign'])}</em></i><i class="seg two"><em>{e(f['look'])}</em></i></span><b data-srv-t data-done="{e(f['srv_done'])}">{e(f['srv_done'])}</b></div>
    </div>
    <p class="note">{e(L['bars_note'])}</p>
  </div>
</div></section>

<section id="private" class="band"><div class="wrap">
  <p class="kick center reveal">{e(L['p_kick'])}</p>
  <h2 class="center reveal">{e(L['p_h2'][0])}<br><em>{e(L['p_h2'][1])}</em></h2>
  <div class="flow">
    {node(nodes[0], 'me')}
    <div class="wire reveal" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
    {node(nodes[1], 'srv')}
    {node(nodes[2], 'none')}
  </div>
  <div class="facts">{facts}</div>
</div></section>

<section id="film" class="band"><div class="wrap">
  <p class="kick center reveal">{e(L['f_kick'])}</p>
  <h2 class="center reveal">{e(L['f_h2'])}</h2>
  <p class="sub center reveal">{e(L['f_sub'])}</p>
  <div class="film reveal">
    <video data-src="{up}media/demo-{L['demo']}.mp4" poster="{up}media/demo-{L['demo']}.webp" width="1920" height="1200"
      playsinline preload="none" aria-label="{e(L['shot_alt'])}"></video>
    <button type="button" class="play" aria-label="{e(L['play'])}">{icon('play')}</button>
  </div>
</div></section>

<section id="compare" class="band"><div class="wrap">
  <h2 class="center reveal">{e(C['cmp_h'])}</h2>
  <p class="sub center reveal">{e(C['lead'])}</p>
  <div class="table cmp reveal"><table><thead><tr>{cmp_head}</tr></thead><tbody>{cmp_rows}</tbody></table></div>
  <p class="note center">{e(C['cmp_note'])}</p>
  <p class="sub center gaps reveal">{e(C['gaps'])}</p>
</div></section>

<section class="quote band"><div class="wrap reveal">
  <img src="{up}img/icon.webp" alt="" width="52" height="52" loading="lazy">
  <blockquote>{e(L['quote'])}</blockquote>
  <p class="sign">{e(L['sign'])}</p>
</div></section>

<section id="questions" class="band"><div class="wrap qa">
  <div><h2 class="reveal">{e(L['q_h2'])}</h2><p class="sub"><a href="{REPO}/issues">{e(L['q_sub'])}</a></p></div>
  <div class="faq">{faq}</div>
</div></section>

<section class="finale"><div class="wrap">
  <div class="sky reveal">
    <svg class="sky-trail" viewBox="0 0 1200 400" preserveAspectRatio="none" aria-hidden="true"><path d="M-20 110 C 240 30, 520 120, 800 70 S 1060 30, 1120 60"/></svg>
    {plane('sky-plane')}
    {glint('g g1')}{glint('g g2')}{glint('g g3')}
    <h2>{L['e_h2'][:-1]}<span class="stop">{L['e_h2'][-1]}</span></h2>
    <p class="sub">{e(L['e_sub'])}</p>
    <div class="cta">{dl('mac', 'primary')}{dl('win', 'primary')}</div>
    <div class="insts">{install}</div>
  </div>
</div></section>
</main>

<footer><div class="wrap">
  <span class="grow"><img src="{up}img/icon.webp" alt="" width="20" height="20" loading="lazy">Glintmail · MIT</span>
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
<link rel="icon" href="{up}img/icon-256.png">
<link rel="apple-touch-icon" href="{up}img/icon-256.png">
<meta name="theme-color" content="#f6f5f1" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b0d12" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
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
  <a class="brand" href="{G['home']}"><img src="{up}img/icon.webp" alt="" width="28" height="28">Glintmail</a>
  <nav class="right">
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
