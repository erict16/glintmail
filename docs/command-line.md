# The command line, and AI assistants

`glintmail` is the same mailbox from the terminal: search, read, write drafts, check them, send. It is one Python file that needs nothing but Python. An AI assistant such as Claude Code or Codex can use it too, so the assistant and you work on the same mailbox.

Looking for the app? Go back to the [main page](../README.md).

- [Agents draft. You send.](#agents-draft-you-send)
- [Setup](#setup)
- [Commands](#commands)
- [Hand a draft to the app](#hand-a-draft-to-the-app)
- [How search works](#how-search-works)
- [Compared with other ways in](#compared-with-other-ways-in)

## Agents draft. You send.

```console
you    › Reply to Lucas, attach the certificate of origin, cc Bao.

agent  $ glintmail search Lucas "certificate of origin" --since 2026-11-01 --json
agent  $ glintmail thread inbox:312 --full --new --json
agent  $ glintmail draft --reply inbox:312 --cc bao.tran@saigon-grid.example \
              --body reply.html --attach CO-4471.pdf
agent  $ glintmail check drafts:14 --reply
         To:      Lucas Martin <lucas.martin@blueharbor.example>
         Cc:      bao.tran@saigon-grid.example
         Subject: Re: Order 4471 - shipping documents
         Attach:  CO-4471.pdf (212 KB)
         CHECK OK

agent  › The draft is in your Drafts folder. Shall I send it?
you    › Yes.
agent  $ glintmail send drafts:14 --yes
```

Every step is a plain command with `--json` output, so any agent can learn it from `glintmail --help`. Nothing leaves your computer until a person says so:

- **Drafts go where you can see them.** `draft` saves to your server's real Drafts folder, with your signature, the quoted history and its inline images. Open it in glintmail, your phone or any mail app before anything is sent.
- **A check before every send.** `check` fails on an empty To or subject, a missing signature, lost images, garbled characters (�), the sender as a recipient, a missing required Cc (only when you set `require_cc` in the config), placeholders such as `[Name]`, `XXX` or `TBD` left in the text, and text that says "attached" when nothing is.
- **No double sends.** Every sent Message-ID is logged. Sending the same draft twice is refused. If tidying up fails after a mail has gone, glintmail says so instead of inviting a second send.
- **Nothing is destroyed by accident.** `send`, `trash` and `delete-draft` need `--yes`. Trash moves mail to the Trash folder, where you can get it back.
- **No API quota, no OAuth app, no vendor.** glintmail talks plain IMAP and SMTP to your own mail server. The password stays in the system keychain and is never printed.

### Teach your agent in one paragraph

Put this in your `CLAUDE.md`, `AGENTS.md` or system prompt:

```markdown
Mail: use the `glintmail` command (`glintmail --help` lists everything; add --json).
Find with `search`, read a whole conversation with `thread <id> --full --new --json`
(one mail: `read <id> --new`), write with `draft --reply <id>`,
then run `check <draft id> --reply` and fix every problem. Never run `send` until I
have said yes to that draft.
```

## Setup

**With the app:** sign in to Glintmail, open **Settings → Command line** and press **Install**. That is all: the command uses the app's own mailbox, password and index. Open a new terminal window and try `glintmail status`.

**With Homebrew** (Mac, no app needed):

```sh
brew tap erict16/tap
brew trust erict16/tap
brew install glintmail
```

This installs only the command, on Homebrew's Python. It needs no Apple signature, so macOS shows no warning. Update with `brew upgrade glintmail`. Then do steps 2, 3 and 5 below.

**From the code** (no app needed):

1. Python 3.10+ (SQLite 3.34+ for the trigram index; the python.org builds have it).
2. Copy `config.example.json` to `~/.config/glintmail/config.json` and fill it in. Dates use the computer's time zone; add `"utc_offset_hours": 8` (for example) to use a fixed one. Glintmail checks the mail server's security certificate. If your company's server uses a certificate it made itself, add `"tls_verify": false`.
3. Put the IMAP app password in the environment variable named by `password_env` (or sign in once in the desktop app, which saves it in the system keychain). Windows (stays set for new programs):
   ```powershell
   [Environment]::SetEnvironmentVariable('GLINTMAIL_PASSWORD', '<password>', 'User')
   ```
   macOS: `export GLINTMAIL_PASSWORD=...` in your shell profile. glintmail never prints it.
4. Make the `glintmail` command. macOS / Linux (with `~/.local/bin` on your PATH):
   ```sh
   printf '#!/bin/sh\nexec python3 -I "%s/glintmail.py" "$@"\n' "$PWD" > ~/.local/bin/glintmail && chmod +x ~/.local/bin/glintmail
   ```
   Windows: a `glintmail.cmd` with `@python -I "%USERPROFILE%\Github\glintmail\glintmail.py" %*` in a folder on your PATH. `python glintmail.py ...` always works too.
5. First index: `glintmail sync --bodies` (headers first, then bodies on 4 connections). Later commands only fetch what is new.

## Commands

```
glintmail status
glintmail search PO-1234 quotation --since 2026-11-01 --att
glintmail search --from jane --unread            # filters alone, no word needed
glintmail list --starred --limit 50
glintmail people hoa --json                       # name, address, how many mails, the last one
glintmail files from:hoa type:drawing --json      # one row per file; type: pdf image doc sheet slides drawing archive
glintmail files quotation since:2026-11 --save ./files
glintmail thread inbox:9255
glintmail thread inbox:9255 --full --new --json   # every mail of it, whole text, in one call
glintmail read inbox:9255 --new
glintmail read inbox:9255 --markdown              # links, tables and headings kept
glintmail attach inbox:9255 --out ./files
glintmail draft --reply inbox:9255 --all --cc a@b.com --body body.html --attach file.pdf
glintmail check drafts:12 --reply
glintmail send drafts:12 --yes
glintmail mark inbox:9255 inbox:9256 --read --star
glintmail archive inbox:9255
glintmail move inbox:9256 --to "Projects/Acme"
glintmail folders
glintmail open drafts:12                          # show it in the app
glintmail schedule drafts:12 --at "09:00" --yes   # send later; also +2h or 2026-11-22 09:00
glintmail schedule --list
```

`glintmail --help` lists every option. Ids are `<folder>:<uid>`. Add `--json` for machine output.

`search` and `list` take the same filters: `--from`, `--to`, `--since`, `--until`, `--folder`, `--unread`, `--starred`, `--att`. When `--limit` cuts the list, the last line says how many there are in all: `(showing the newest 20 of 137; --limit 137 shows all)`. Junk mail is left out unless you ask for `--folder junk`.

`thread` lists the mails of a conversation with the start of each. `thread <id> --full` gives every mail of it, oldest first, with its whole text and its files (name and size), so an agent reads the conversation in one call instead of one `read` for each mail. Add `--new` for only the new text above each quoted history, `--markdown` for Markdown, and `--max-chars N` to cut each mail's text to N characters (the JSON then says `"truncated": true` and the whole length in `chars`; the text output ends that mail with `[… cut at N of M characters]`). The mails come from the local copies the app and earlier commands keep; the ones not kept are fetched on one connection. When the server cannot be reached, those show the text the index has, with a `note` that says so.

`read --markdown` (and `thread --full --markdown`) gives the text as Markdown: headings, **bold**, *italic*, `[label](url)` links, lists and tables as `| a | b |` with a header line. A table used only for layout comes out as plain lines. A plain-text mail stays its text.

`mark` (`--read` / `--unread`, `--star` / `--unstar`), `archive` and `move` change the server and the index together. `move --to` takes a short name (`inbox`, `archive`, `junk`) or a folder name from `glintmail folders`. Nothing is deleted; move the mail back to undo. The trash stays behind `glintmail trash <ids> --yes`.

A reply or forward quotes the original under a header block. It is in English, Outlook style (`From:` / `Sent:` / `To:` / `Cc:` / `Subject:`), or in Chinese, Foxmail style. `draft --lang en` or `--lang zh` picks it for one draft; `"lang": "en"` or `"zh"` in the config picks it for all. With neither, it follows the computer's language. The app uses the language set in its Settings.

`schedule` puts a draft on the app's send-later list. The app sends it at that time while it is open; if it is closed then, the mail goes out the next time it starts. `schedule <id> --cancel` keeps it as a draft.

## Hand a draft to the app

When the draft is ready, the agent runs `glintmail open drafts:12`. Glintmail comes to the front with that draft open (it starts if it was closed). You read it, change what you like and press Send yourself. Or, once you say yes to that draft in the chat, the agent sends it with `glintmail send drafts:12 --yes`. When the app is open and an agent writes a draft, a short note with an Open button shows at the bottom of the window.

<details>
<summary><b>How drafts work, in detail</b></summary>

`draft` writes only the new text you give it, then adds the signature file, a quote header and the original mail (with its inline images), and saves the result in the server's Drafts folder, so it shows up in the normal mail apps. To change a draft, build it again with `--replace drafts:<old>`.

`check` fails on a missing signature or quote, a lost image, an empty To or subject, the sender as a recipient, a missing required Cc (only when you set `require_cc` in the config), garbled characters (�) in names, subject, text or file names, placeholders left in the text (`[Name]`, `XXX`, `TBD` and the same in Chinese; `--blanks-ok` to allow), text that mentions an attachment when none is attached (`--attach-ok` to allow), and email tables that will render badly.

`send` sends a draft over SMTP with the current date, makes sure one copy is in Sent (Exmail files its own and rewrites the Message-ID as `<XXXX+id>`), deletes the draft and marks the original answered. Every sent Message-ID goes to `sent.log` in the data dir; sending the same draft again is refused, and if tidying up fails after the mail went out, the output says so instead of inviting a second send. `--replace`, `send` and `delete-draft` only touch the Drafts folder.

An attached mail (message/rfc822) is kept as one .eml attachment.

</details>

<details>
<summary><b>Updates</b></summary>

glintmail updates itself the careful way (the model is S2Arm's updater):

- **It looks, it does not touch.** At most every 6 hours a command starts a quiet background check (`git fetch` of `main`, never asks for a password, never slows the command). When a newer version is waiting, commands print one line on stderr: `glintmail 0.4.1 is out (2 change(s); this is 0.4.0). Run: glintmail update`. No network, no line. `status` shows `version` and `update_available`.
- **It replaces only when asked:** `glintmail update` (`--check` only says what is new). It refuses while another glintmail command runs (a sync, a send), when the clone has changed files, is not on `main`, or has commits that are not on GitHub.
- **It tests before it keeps.** After the fast-forward it runs `glintmail.py --version` and the offline tests of the new version. If they fail, it puts the old version back by itself and says why.
- **It says what changed** (the commit titles) and logs every step to `<data dir>/logs/update.log`.
- **One step back:** `glintmail update --rollback` returns to the version before the last update and stops offering the one you left.

Off: `"update_check": false` in the config, or `GLINTMAIL_NO_UPDATE_CHECK=1`. `GLINTMAIL_UPDATE_REMOTE` points the check at another remote (for testing). Updating needs a git clone; a copied `glintmail.py` only says so.

</details>

## How search works

- **One index, every part of a mail.** Subject, sender, recipients, attachment file names and the full body text, in a SQLite FTS5 trigram index.
- **Chinese, Japanese and Korean too.** Trigrams need no word splitting, so a Chinese or Japanese word is found inside running text. Two-letter words such as `PO` still work.
- **All words must match,** with filters: `--from`, `--to`, `--since`, `--until`, `--folder`, `--unread`, `--att`. In the app: `from:jane in:sent is:unread has:attachment since:2026-11-01 before:2026-12 -newsletter`.
- **Mail kept on this device.** `"keep_offline"` in the settings file (or Settings › Account in the app) is `1w`, `1m`, `3m`, `6m`, `1y`, `2y`, `5y` or `all` (the default). Mail older than that keeps its headers here, so sender, subject and file names are still searched; its text is fetched from the server when you read it. Nothing on the server changes.
- **Offline.** On a plane, on a bad hotel network, or when the server is down, search still answers from the index.
- **The list never waits for the network.** Opening a folder takes about a millisecond; new mail comes in behind it.
- **Your agent gets the same search.** `glintmail search ... --json` gives an agent exact hits instead of a whole mailbox to read, so it spends fewer tokens and makes fewer mistakes.

## Compared with other ways in

|  | **glintmail** | Gmail API / MCP connector | Your own IMAP script |
|---|:---:|:---:|:---:|
| Works with Exmail, QQ, 163, iCloud, Fastmail, any IMAP | ✅ | Gmail only | ✅ |
| No API quota or OAuth app to register | ✅ | — | ✅ |
| Fast local search in Chinese and English | ✅ | server search | write it yourself |
| Replies keep signature, quote and inline images | ✅ | partly | write it yourself |
| Pre-send check and double-send guard | ✅ | — | write it yourself |
| A human app on the same mailbox | ✅ | Gmail web | — |

## Tests

```
python -m unittest discover -s tests
```

The tests are offline; they build and check messages without a server.
