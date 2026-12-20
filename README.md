<p align="center"><img src="app/logo.png" width="108" alt="Glintmail icon"></p>

<h1 align="center">Glintmail</h1>

<p align="center"><b>The mail app your AI agent can actually use.</b><br>A fast, local-first email app and CLI for Mac and Windows. Claude Code, Codex, or any agent can search, read, and draft replies — nothing goes out until you say yes.</p>

<p align="center">
  <a href="https://github.com/erict16/glintmail/releases/latest"><img src="https://img.shields.io/github/v/release/erict16/glintmail" alt="Latest release"></a>
  <a href="https://github.com/erict16/glintmail/actions/workflows/build.yml"><img src="https://img.shields.io/github/actions/workflow/status/erict16/glintmail/build.yml?label=tests" alt="Tests"></a>
  <a href="https://pypi.org/project/glintmail/"><img src="https://img.shields.io/pypi/v/glintmail?label=pypi" alt="PyPI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/erict16/glintmail" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://github.com/erict16/glintmail/releases/latest/download/glintmail-mac.dmg"><b>Download for Mac</b></a> ·
  <a href="https://github.com/erict16/glintmail/releases/latest/download/glintmail-windows-x64-setup.exe"><b>Download for Windows</b></a> ·
  <a href="#cli-only-no-app"><b>CLI only</b></a> ·
  <a href="#privacy">Privacy</a> ·
  <a href="https://erict16.github.io/glintmail/">Website</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center"><img src="docs/demo.gif" width="860" alt="You ask an AI agent in its chat window; it searches mail and drafts a reply with glintmail, you review the draft in the app, confirm send, and search results appear as you type"></p>

## Why Glintmail

<table>
<tr>
<td width="33%" valign="top">
<h3>Agent-native by design</h3>
Give Claude Code, Codex, or any CLI agent structured access to your inbox via <code>glintmail</code>. Drafts are saved and verified first; nothing leaves your outbox without your approval.
</td>
<td width="33%" valign="top">
<h3>Instant local search</h3>
Every message is indexed locally in SQLite. Search people, order numbers, attachments, or CJK text in milliseconds — even offline, and even when your mail server's search is broken.
</td>
<td width="33%" valign="top">
<h3>Zero middlemen</h3>
Glintmail talks directly to your IMAP/SMTP server. No cloud proxy, no telemetry, no Glintmail account. Credentials stay in your OS keychain.
</td>
</tr>
<tr>
<td valign="top">
<h3>Guardrails before Send</h3>
Automatic pre-flight checks catch missing attachments, blank subjects, garbled text, and unfilled <code>[Name]</code> placeholders. Plus up to 30 seconds to undo send, and scheduled sending.
</td>
<td valign="top">
<h3>Works with your mailbox</h3>
Connect any standard IMAP mailbox: Gmail, iCloud, Fastmail, Tencent Exmail, QQ Mail, 163, Google Workspace, Alibaba Mail, and more.
</td>
<td valign="top">
<h3>Fast, keyboard-first, MIT</h3>
Clean desktop app for Mac and Windows with shortcuts for everything, light &amp; dark themes, 8 languages, and 100% open-source code under MIT.
</td>
</tr>
</table>

## Built for AI agents

The `glintmail` CLI gives your agent the exact same capabilities as the desktop app — with hard safety rails built in:

```console
you    › Reply to Jane and attach the signed quote.
agent  $ glintmail search Jane quote --json
agent  $ glintmail thread inbox:312 --full --json
agent  $ glintmail draft --reply inbox:312 --body reply.html --attach Quote.pdf
agent  › Draft saved and checked in Drafts. Ready to send?
you    › Send it.
agent  $ glintmail send drafts:14 --yes
```

Every outbound message lands in **Drafts** first and passes `glintmail check`. `send` refuses to fire without `--yes`, and built-in idempotency ensures the same draft is never sent twice. Prefer to review visually? Open the draft in the desktop app and hit Send yourself.

See the full **[CLI reference](docs/command-line.md)**.

## Install

| Target | How to install |
|---|---|
| **macOS** (Apple silicon) | [glintmail-mac.dmg](https://github.com/erict16/glintmail/releases/latest/download/glintmail-mac.dmg), or `brew install --cask erict16/tap/glintmail` |
| **Windows 10 / 11** | [glintmail-windows-x64-setup.exe](https://github.com/erict16/glintmail/releases/latest/download/glintmail-windows-x64-setup.exe) (no admin required) |
| **CLI only** (Mac / Linux / Windows) | One-line installer below ([CLI only](#cli-only-no-app)) |

The desktop app bundles the `glintmail` CLI — enable it anytime under **Settings → Command line → Install**.

### First launch

1. **Open Glintmail.** The app is not yet code-signed with Apple/Microsoft certificates, so your OS will ask once:
   - **Mac:** **System Settings → Privacy & Security** → scroll down → **Open Anyway**.
   - **Windows:** **More info** → **Run anyway**.
2. **Sign in** with your email address and password. Server settings are auto-detected for major providers and business mail (Tencent Exmail, Google Workspace, Alibaba Mail, NetEase).
3. **Initial sync.** Glintmail indexes your mailbox locally in the background — you can read, search, and compose right away.

> **Which password?** Most providers require an app-specific password instead of your web login: *App Password* (Gmail, iCloud, Fastmail), *Client Password* (Tencent Exmail), or *Authorization Code* (QQ Mail, 163).

### CLI only (no app)

Run `glintmail` headless on macOS, Linux, or Windows servers (requires Python 3.10+):

**macOS / Linux:**
```sh
curl -fsSL https://erict16.github.io/glintmail/install.sh | sh
```

**Windows (PowerShell):**
```powershell
irm https://erict16.github.io/glintmail/install.ps1 | iex
```

Sign in and build your local index:
```sh
glintmail setup
glintmail sync
```

`setup` auto-detects your mail servers, verifies the connection, and stores your password in macOS Keychain, Windows Credential Manager, or Linux Secret Service. Re-run the install script anytime to update.

Also available via `pipx install glintmail` ([PyPI](https://pypi.org/project/glintmail/)) or `brew install erict16/tap/glintmail`.

### Coming from Ragdoll Mail?

Glintmail is Ragdoll Mail with a new name. Nothing to move:

- **The app updates itself** from Ragdoll Mail 0.15.0 like any other update. On a Mac, the app in Applications takes the name Glintmail the first time you quit it.
- **Your settings, mail index and saved password stay** where they are (`~/.config/ragdoll-mail`, `~/.local/share/ragdoll-mail`, the `ragdoll-mail` keychain entry), and `RAGDOLL_*` variables still work.
- **The command is now `glintmail`.** An older `ragdoll` command keeps working beside it on the same data. The PyPI package is now [`glintmail`](https://pypi.org/project/glintmail/) (was `ragdoll-mail`); with Homebrew, `brew upgrade` moves you over.

## Everyday mail, done right

- **Read cleanly.** Full threads on one page, newest on top, quoted history folded away. Inline image zoom, one-click Save All attachments, calendar invite cards, and one-click Unsubscribe.
- **Find anything.** Press `⌘K` / `Ctrl+K` for instant search across subjects, senders, bodies, and attachment names. Filter with `from:jane`, `in:sent`, `is:unread`, `has:attachment`, `since:2026-11-01`, or exclude with `-newsletter`. Full CJK support.
- **Sort with labels.** Press `L` to put colour labels on any mail, drag mail onto a label, and find it with `label:Quotes`. Labels live in your local index, so they work on every server (Outlook, 163 and Exmail included) and the CLI sees them too: `glintmail label ID --add Quotes`.
- **Write with confidence.** Rich formatting, automatic signatures, intact reply quotes and inline images, pre-send checks, 30-second undo send, and scheduled send.
- **Stay fast.** Full folder management, drag-and-drop, bulk actions, light & dark modes, 8 interface languages, and keyboard shortcuts for every action (press `?`).

<table>
<tr>
<td><img src="docs/hero-light.png" alt="Glintmail inbox and conversation view"></td>
<td><img src="docs/search-light.png" alt="Instant local search results"></td>
</tr>
<tr>
<td><img src="docs/compose-light.png" alt="Compose window with rich text and signature"></td>
<td><img src="docs/hero-dark.png" alt="Glintmail dark mode"></td>
</tr>
</table>

## How it compares

|  | **Glintmail** | Apple Mail | Outlook (new) | Thunderbird | Foxmail | Spark |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| Price | Free | Free | Ads or paid | Free | Free | Freemium (Pro paid) |
| Mac & Windows | Both | Mac only | Both | Both | Both | Both |
| Direct to your mail server (no proxy) | ✅ | ✅ | Cached in Microsoft cloud | ✅ | ✅ | Routed via Spark servers |
| Open source | ✅ | No | No | ✅ | No | No |
| Native CLI for your own AI agents | ✅ | No | No | No | No | Paid AI only |
| Mobile app | No | ✅ | ✅ | Android | No | ✅ |
| Multiple accounts in one window | Not yet | ✅ | ✅ | ✅ | ✅ | ✅ |

Glintmail focuses on what matters most for power users and AI workflows: instant local search, strict privacy, pre-send safety, and rock-solid CJK/Exmail support. It stays purely synced via standard IMAP, so you can run it alongside any other mail app without touching your mailbox structure.

<sub>Compared from public product pages (Nov 2026). Spot something outdated? <a href="https://github.com/erict16/glintmail/issues">Open an issue</a>.</sub>

## Privacy

- **No Glintmail server.** The app and the CLI talk straight to your IMAP and SMTP servers over TLS, with certificates checked. No account, no telemetry, no analytics.
- **Your password stays in the system vault:** macOS Keychain, Windows Credential Manager or the Linux keyring. Never in a settings file or a log.
- **Your mail stays on your computer,** in one folder only you can open (`~/.local/share/glintmail`; set to owner-only on Mac and Linux, inside your own user profile on Windows): the search index, cached mail and drafts. Turn on FileVault or BitLocker to encrypt it at rest; the folder is a copy of your server, so deleting it loses nothing that isn't there.
- **Locked-down email.** HTML mail opens with scripts off, behind a strict content security policy, and images from the web wait until you load them, so tracking pixels don't report that you read it.
- **Agents can draft, only you send.** The CLI saves drafts and checks them; a send needs your confirmation in the app or an explicit `--yes` you type.

## FAQ

**Does it work offline?**
Reading and searching indexed mail works completely offline. Syncing and sending require an internet connection.

**Does search actually work on Tencent Exmail?**
Yes. Exmail's server-side IMAP search returns nearly the entire folder for any query (in testing on a 6,442-message mailbox, it returned 4,988 results for every keyword). Glintmail searches its local SQLite index instead and returns exact matches in under 100ms. See the [Exmail setup guide](https://erict16.github.io/glintmail/exmail/).

**Can I try it without connecting my real account?**
Yes. Clone the repo and run `python glintmail.py app --demo` to explore a local sandbox mailbox. Nothing is sent.

## Contributing & License

Found a bug or want to add a feature or translation? [Open an issue](https://github.com/erict16/glintmail/issues) or read [CONTRIBUTING.md](CONTRIBUTING.md).

MIT License. UI icons from [Lucide](https://lucide.dev) (ISC); file-type icons from [Material Design Icons](https://pictogrammers.com/library/mdi/) (Apache-2.0).
