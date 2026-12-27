# GiornaleTech

A personal agent that curates a digest of the main tech news: new AI models, new
software/GitHub repositories, new technologies and research. Run it manually whenever
you want, or schedule it (the helper script defaults to 8:00 daily, but the time is a
parameter). When SMTP credentials are configured in `.env`, each run emails the digest;
without them the agent still builds and saves it locally.

## How it works

1. **Collection** (`giornaletech/sources.py`): Hacker News (Algolia API), GitHub Trending (daily),
   arXiv (cs.AI/cs.LG/cs.CL), RSS feeds of The Verge, Ars Technica, TechCrunch, MIT Technology Review,
   OpenAI News, Google DeepMind. Anthropic and Meta AI have no official RSS: they use Google News
   with a `site:` filter. Each source fails independently (logged to file, no crash).
2. **Deduplication** (`giornaletech/dedupe.py`): `data/seen.json` remembers already-seen URLs,
   30-day retention.
3. **LLM curation** (`giornaletech/curation.py`): an OpenAI-standard chat model
   (**Qwen4 via LM Studio by default**) filters duplicates, picks ~20 news items, groups them
   into 3 sections and writes summaries in the configured language (`LANGUAGE` in `.env`,
   English by default). With the default `lmstudio` provider the script self-defends: if the
   server is off or the model is not loaded, it starts them via the `lms` CLI. If the LLM call
   fails, it uses a no-LLM fallback.
4. **Email** (`giornaletech/mailer.py`): minimal HTML with sections 🤖 📦 🔧, sent via SMTP
   (Gmail with app password). Credentials live in `.env` (never in code).

## Setup

```powershell
cd C:\Users\Giovanni\Desktop\Agenti\GiornaleTech
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
Copy-Item .env.example .env   # then fill .env with your SMTP credentials
```

For Gmail, generate an **app password** (16 characters) at
<https://myaccount.google.com/apppasswords> and put it in `.env` as `SMTP_PASSWORD`.

## Configuring the LLM provider

The curation model is any OpenAI-standard chat API (`/chat/completions`), selected with
`LLM_PROVIDER` in `.env`:

- **`lmstudio` (default)** — the local LM Studio server (`http://localhost:1234/v1`,
  model `qwen/qwen4-35b-a3b`). The `lms` CLI must be on the PATH (it lives in
  `%USERPROFILE%\.lmstudio\bin`); the agent auto-starts the server and loads the model.
  Override with `LLM_API_URL` / `LLM_MODEL`.
- **`openai`** — any OpenAI-compatible endpoint (OpenAI itself, a corporate proxy,
  OpenRouter, ...). Set the three variables and you are done:

  ```ini
  LLM_PROVIDER=openai
  LLM_API_URL=https://api.openai.com/v1
  LLM_API_KEY=sk-...
  LLM_MODEL=gpt-4o-mini
  ```

  `LLM_API_KEY` is sent as a `Bearer` token only when set; the local provider does not
  need it. With remote providers the `lms` auto-start logic is skipped entirely.

  An unknown `LLM_PROVIDER` value is **fatal at startup** (`ValueError`, fail-fast): a typo
  in `.env` stops the run immediately instead of degrading silently. The old
  `LMSTUDIO_URL` / `LMSTUDIO_MODEL` variables are no longer read: if present they trigger a
  warning and are ignored (use `LLM_API_URL` / `LLM_MODEL` instead).

## Manual run (test)

```powershell
.\scripts\run_daily.ps1
```

The agent runs even with placeholder `.env` values: it saves the digest to `data/last_email.html`
and logs to `data/giornaletech.log`. This way you can verify sources and LLM curation before
configuring email.

## Automatic scheduling (optional)

The program does not schedule anything by itself: to run it automatically you register a
Windows scheduled task (no administration needed, run once from your user PowerShell):

```powershell
.\scripts\register_task.ps1                   # daily at 08:00 (default)
.\scripts\register_task.ps1 -At 09:30         # daily at 09:30
.\scripts\unregister_task.ps1                 # to remove it
```

The task runs when the user is logged in; if the PC is off at the scheduled time,
`-StartWhenAvailable` runs it at the next startup.

## Notes

- With the default `lmstudio` provider, LM Studio must have the configured model available
  (default `qwen/qwen4-35b-a3b`; override with `LLM_MODEL`) and the `lms` CLI must be on
  the PATH (it lives in `%USERPROFILE%\.lmstudio\bin`). With `LLM_PROVIDER=openai` neither
  is needed — see [Configuring the LLM provider](#configuring-the-llm-provider).
- **Digest language**: the `LANGUAGE` variable in `.env` (BCP-47 code: `it`, `en`,
  `fr`, `de`, `es`, `pt`, `nl`, `ru`, `pl`, `tr`, `ja`, `ko`, `zh`, `ar`, `hi`) decides the
  language of titles, summaries, section names, footer and email subject. The news sources
  always stay the same; links point to the original sources. A missing or unsupported
  `LANGUAGE` value falls back to English and adds a notice in the email.
- **With placeholder email credentials the agent exits with code 1 on every
  run** (because it cannot send): this is how Task Scheduler signals that the
  configuration is incomplete. The digest is still saved to
  `data/last_email.html` and the log to `data/giornaletech.log`.
- SMTP: port 587 (STARTTLS, default) or 465 (implicit TLS, `SMTP_PORT=465`).
- No email is sent when there are no new items: `data/seen.json` deduplicates against
  the last 30 days of URLs, so running the agent twice in a day sends nothing the
  second time.
- arXiv news in the digest are limited to ~10/day by design:
  the cap is enforced in the curation prompt (`_ARXIV_DAILY_CAP` in `curation.py`).