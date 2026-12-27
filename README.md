# GiornaleTech

Agente personale che ogni giorno alle **8:00** manda per email un digest delle principali
news tech: nuovi modelli AI, nuovi software/repository GitHub, nuove tecnologie e ricerca.

## Come funziona

1. **Raccolta** (`giornaletech/sources.py`): Hacker News (API Algolia), GitHub Trending (daily),
   arXiv (cs.AI/cs.LG/cs.CL), RSS di The Verge, Ars Technica, TechCrunch, MIT Technology Review,
   OpenAI News, Google DeepMind. Anthropic e Meta AI non hanno RSS ufficiali: usano Google News
   con filtro `site:`. Ogni fonte fallisce in modo indipendente (log su file, niente crash).
2. **Deduplica** (`giornaletech/dedupe.py`): `data/seen.json` ricorda gli URL già visti,
   retention 30 giorni.
3. **Curation LLM** (`giornaletech/curation.py`): il modello locale **Qwen4 via LM Studio**
   filtra i doppioni, seleziona ~20 notizie, le raggruppa in 3 sezioni e scrive riassunti
   nella lingua configurata (`LANGUAGE` nel `.env`, default inglese). Lo script si
   autodifende: se il server LM Studio è spento o il modello non è caricato, li avvia
   via CLI `lms`. Se la chiamata LLM fallisce, usa un fallback senza LLM.
4. **Email** (`giornaletech/mailer.py`): HTML minimale con sezioni 🤖 📦 🔧, inviata via SMTP
   (Gmail con app password). Credenziali in `.env` (mai nel codice).

## Setup

```powershell
cd C:\Users\Giovanni\Desktop\Agenti\GiornaleTech
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
Copy-Item .env.example .env   # poi compila .env con le tue credenziali SMTP
```

Per Gmail genera una **app password** (16 caratteri) su
<https://myaccount.google.com/apppasswords> e mettila in `.env` come `SMTP_PASSWORD`.

## Esecuzione manuale (test)

```powershell
.\scripts\run_daily.ps1
```

Anche con `.env` placeholder l'agente gira: salva il digest in `data/last_email.html`
e logga su `data/giornaletech.log`. Così puoi verificare fonti e curation LLM prima
di configurare la email.

## Attivazione automatica alle 8:00

```powershell
.\scripts\register_task.ps1          # registra l'attivita' pianificata alle 08:00
.\scripts\unregister_task.ps1        # per rimuoverla
```

L'attivita' gira quando l'utente è loggato; se il PC è spento alle 8:00,
`-StartWhenAvailable` la esegue al primo avvio successivo.

## Note

- LM Studio deve avere il modello `qwen/qwen4-35b-a3b` disponibile (modifiable in `.env`).
- Il CLI `lms` deve essere nel PATH (si trova in `%USERPROFILE%\.lmstudio\bin`).
- **Lingua del digest**: la variabile `LANGUAGE` nel `.env` (codice BCP-47: `it`, `en`,
  `fr`, `de`, `es`, `pt`, `nl`, `ru`, `pl`, `tr`, `ja`, `ko`, `zh`, `ar`, `hi`) decide la
  lingua di titoli, riassunti, nomi sezione, footer e oggetto email. Le fonti delle notizie
  restano sempre le stesse; i link puntano alle fonti originali. Un valore `LANGUAGE`
  mancante o non supportato fa falling back sull'inglese e aggiunge un avviso nell'email.
- **Con credenziali email placeholder l'agente termina con exit code 1 ad ogni
  esecuzione** (perché non può inviare): è il modo in cui il Task Scheduler segnala
  che la configurazione non è completa. Il digest viene comunque salvato in
  `data/last_email.html` e il log in `data/giornaletech.log`.
- SMTP: porta 587 (STARTTLS, default) o 465 (TLS implicito, `SMTP_PORT=465`).
- Le notizie arXiv nel digest sono limitate a ~10/giorno per scelta di design:
  il tetto è imposto nel prompt di curation (`_ARXIV_DAILY_CAP` in `curation.py`).
