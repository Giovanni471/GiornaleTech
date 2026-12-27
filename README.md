# GiornaleTech

A personal agent that emails you a digest of the main tech news every day at **8:00**:
new AI models, new software/GitHub repositories, new technologies and research.

## How it works

1. **Collection** (`giornaletech/sources.py`): Hacker News (Algolia API), GitHub Trending (daily),
   arXiv (cs.AI/cs.LG/cs.CL), RSS feeds of The Verge, Ars Technica, TechCrunch, MIT Technology Review,
   OpenAI News, Google DeepMind. Anthropic and Meta AI have no official RSS: they use Google News
   with a `site:` filter. Each source fails independently (logged to file, no crash).
2. **Deduplication** (`giornaletech/dedupe.py`): `data/seen.json` remembers already-seen URLs,
   30-day retention.
3. **LLM curation** (`giornaletech/curation.py`): the local **Qwen4 model via LM Studio**
   filters duplicates, picks ~20 news items, groups them into 3 sections and writes summaries
   in the configured language (`LANGUAGE` in `.env`, English by default). The script self-defends:
   if the LM Studio server is off or the model is not loaded, it starts them via the `lms`
   CLI. If the LLM call fails, it uses a no-LLM fallback.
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

## Manual run (test)

```powershell
.\scripts\run_daily.ps1
```

The agent runs even with placeholder `.env` values: it saves the digest to `data/last_email.html`
and logs to `data/giornaletech.log`. This way you can verify sources and LLM curation before
configuring email.

## Automatic scheduling at 8:00

```powershell
.\scripts\register_task.ps1          # registers the scheduled task at 08:00
.\scripts\unregister_task.ps1        # to remove it
```

The task runs when the user is logged in; if the PC is off at 8:00,
`-StartWhenAvailable` runs it at the next startup.

## Notes

- LM Studio must have the `qwen/qwen4-35b-a3b` model available (configurable in `.env`).
- The `lms` CLI must be on the PATH (it lives in `%USERPROFILE%\.lmstudio\bin`).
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
- arXiv news in the digest are limited to ~10/day by design:
  the cap is enforced in the curation prompt (`_ARXIV_DAILY_CAP` in `curation.py`).