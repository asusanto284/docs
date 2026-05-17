# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository overview

This repo contains two distinct components:

1. **Mintlify documentation site** — MDX content files + `docs.json` configuration for a Mintlify-hosted docs site (the root of the repo).
2. **`slack-gr4vy-bot/`** — A Python Slack bot that watches for Gr4vy/Wpay payment-platform questions in Slack and generates AI-drafted answers for human approval before posting.

---

## Mintlify docs site

### Local development

```bash
npm i -g mint       # install CLI once
mint dev            # preview at http://localhost:3000
mint dev --port 3333  # alternate port
```

Update the CLI if the local preview diverges from production:

```bash
npm mint update
```

Validate links:

```bash
mint broken-links
```

### How the site is structured

- **`docs.json`** is the single source of truth for site config: theme colours, navigation tabs/groups/pages, logo, navbar, and footer. Every page that should appear in the nav must be listed here by path (without `.mdx`).
- **Content files** are `.mdx` files at the paths referenced in `docs.json`. New pages must be added to `docs.json` navigation to appear in the sidebar.
- **`snippets/`** holds reusable MDX fragments that can be imported into other pages.
- **`api-reference/openapi.json`** drives the auto-generated API reference tab.
- **`images/`** and **`logo/`** hold static assets referenced in MDX and `docs.json`.

### Deployment

Pushing to the default branch auto-deploys via the Mintlify GitHub app. No manual deployment step is required.

---

## slack-gr4vy-bot (Python)

### Setup

```bash
cd slack-gr4vy-bot
pip install -r requirements.txt
cp .env.example .env   # then fill in credentials
python main.py
```

Requires Python 3.11+ (uses `X | Y` union type hints). All config is read from environment variables via `config.py`; see `.env.example` for the full list of required and optional vars.

### Architecture

The bot uses **Slack Bolt in Socket Mode** (no public HTTP endpoint needed). The end-to-end flow for a message:

```
Slack message event
  → message_handler._process()
      → Classifier.classify()        # Claude Haiku — is this a Gr4vy question?
      → Scraper.search()             # fetch relevant docs from integration.wpay.com.au
      → AnswerGenerator.generate()   # Claude Sonnet — draft an answer
      → StateStore.create()          # persist PendingApproval to JSON file
      → messenger.send_dm_blocks()   # DM the approver with Block Kit UI
Approver clicks Send / Edit / Dismiss
  → action_handler (send_reply / edit_answer / dismiss)
      → messenger.post_thread_reply() # post final answer to original Slack thread
      → StateStore.delete()           # remove from pending state
```

**Key design decisions:**

- The message handler uses a lazy listener pattern so the 3-second Slack ack window is never violated — `_process` runs in a background thread.
- `StateStore` is a thread-safe, file-backed dict (`state/pending.json`) that auto-prunes entries older than 7 days on load.
- `Scraper` tries three strategies in order: (1) site search API, (2) sitemap crawl + keyword scoring, (3) root crawl with link scoring. `is_best_effort=True` is set when no pages are found, and this flag propagates through to both the Block Kit UI and the answer-generation prompt.
- Two separate Claude models are used: a fast/cheap classifier model (default: `claude-haiku-4-5-20251001`) and a more capable answer model (default: `claude-sonnet-4-6`). Both are configurable via env vars.
- Block Kit answer text is chunked at 2900 chars to stay within Slack's 3000-char section limit.

### Module map

| Path | Responsibility |
|---|---|
| `main.py` | Entry point — wires config, state, and handlers |
| `config.py` | Loads and validates all env vars into a `Config` dataclass |
| `handlers/message_handler.py` | Listens for `message` events, runs the classify→scrape→generate→DM pipeline |
| `handlers/action_handler.py` | Handles `send_reply`, `edit_answer`, and `dismiss` button actions |
| `services/classifier.py` | Calls Claude to determine if a message is a Gr4vy question and extracts a search query |
| `services/scraper.py` | Scrapes `integration.wpay.com.au` docs using a 3-tier strategy |
| `services/answer_generator.py` | Calls Claude to generate a Slack-formatted answer from scraped doc content |
| `slack/messenger.py` | Thin wrappers around Slack client calls (DM open, send, update, thread reply) |
| `slack/blocks.py` | Block Kit builders for the approval DM and edit modal |
| `state/store.py` | Thread-safe JSON file store for pending approvals |
