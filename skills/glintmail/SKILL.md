---
name: glintmail
description: Search, read, draft, check, snooze, and safely manage email with Glintmail (CLI or MCP). Always drafts first and runs pre-send checks; never sends without explicit human confirmation.
---

# Glintmail Agent Workflow

Use Glintmail (`glintmail` CLI with `--json`, or the `glintmail` MCP server) to work on the user's local-first IMAP mailbox.

## Core Safety Rules

1. **Always draft first**: Use `create_draft` / `glintmail draft --reply <id>` so every outbound email lands in the real Drafts folder with signature, thread headers, and quoted history intact.
2. **Always run pre-send checks**: Run `check_draft` / `glintmail check <draft_id> --reply` and fix every warning (missing attachments, unfilled placeholders, garbled text, empty To/Subject) before showing the draft to the user.
3. **Never send without explicit human approval**: By default the MCP server runs with `--access draft` (cannot send). Never run `send` / `send_draft` until the user explicitly approves that specific draft.

## Common Commands

- Search: `glintmail search "<query>" --json`
- Full thread: `glintmail thread <id> --full --new --json`
- Reply draft: `glintmail draft --reply <id> --body reply.html --attach file.pdf --json`
- Template draft: `glintmail draft --template quote --var customer=Acme --json`
- Check draft: `glintmail check <draft_id> --reply --json`
- Snooze / follow-up: `glintmail snooze <id> "tomorrow 9am" --json`
