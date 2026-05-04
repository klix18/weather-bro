# Weather Bro

Personal clothing-recommendation agent. Every morning at 8 AM it looks up the weather, checks your calendar, picks an outfit from your wardrobe, and emails it. You can reply to the email to ask follow-ups; replies use a stronger model.

## Architecture

- **Single LangGraph agent** (`create_react_agent`) with 4 tools:
  - `get_today` — date + day of week
  - `get_weather` — Open-Meteo forecast for your coords
  - `get_calendar_events` — Google Calendar for a given date
  - `send_email` — outbound restricted to one recipient
- **Knowledge** — `config/closet.yaml` + `config/schedule.yaml` injected into the system prompt (vectorless, small enough)
- **Models** — `gpt-5-mini` for the daily run, `gpt-5` for replies
- **Email** — Gmail API (OAuth, supports threading)
- **Scheduling** — APScheduler in-process (daily cron + email poll every 5 min)
- **Tracing** — Traceloop SDK auto-instruments LangChain/LangGraph/OpenAI → OTLP → Jaeger

```
8am cron ──► daily agent ──► Gmail (new thread) ──► you
                              │
                              ▼
            you reply ──► poller (every 5min) ──► reply agent ──► Gmail (same thread) ──► you
```

## Setup

### 1. Install deps

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Google Cloud project

Create a project, then enable the **Gmail API** and **Google Calendar API**.

Create an OAuth 2.0 Client ID:
- Application type: **Desktop app**
- Download the JSON, save it as `credentials/credentials.json`

Add `klixdevelops@gmail.com` as a test user under OAuth consent screen.

### 3. Environment

```bash
cp .env.example .env
# fill in OPENAI_API_KEY
```

Adjust `LATITUDE`/`LONGITUDE`/`TIMEZONE` if you're not in NYC.

### 4. First-time auth

```bash
python -m src.main auth
```

Browser will open. Log in as `klixdevelops@gmail.com`, grant Gmail send/modify and Calendar read scopes. Token cached to `credentials/token.json`.

### 5. Jaeger (observability)

```bash
docker compose up -d
# Jaeger UI: http://localhost:16686
```

### 6. Edit your wardrobe + schedule

- `config/closet.yaml` — fill in real items
- `config/schedule.yaml` — fill in your default weekly routine

### 7. Run it

```bash
python -m src.main daily-now    # one-off test of the morning routine
python -m src.main poll-now     # one-off email poll
python -m src.main run          # start scheduler (daily + poller)
```

## Operational notes

- **Sender allowlist.** The reply poller only processes mail from `RECIPIENT_EMAIL`. Replies from any other sender are ignored. Outbound is hard-restricted to that same address inside the `send_email` tool — the agent cannot redirect mail.
- **No state file required.** The Gmail thread itself preserves conversation history; each reply run reads the full thread to seed context.
- **Trace privacy.** Traceloop captures prompts and tool I/O by default. Your wardrobe and schedule will land in Jaeger spans. Keep Jaeger local-only or configure attribute scrubbing before exporting.
- **Failure handling.** If a reply fails, the message stays unread and the next poll retries it. The daily job has no retry — if 8 AM fails, you'll see it in logs.

## File map

```
src/
  main.py            # CLI + APScheduler
  config.py          # env loader
  observability.py   # Traceloop init
  knowledge.py       # YAML → prompt block
  google_auth.py     # shared OAuth
  gmail_client.py    # send / poll / thread reads
  calendar_client.py # events for a date
  tools.py           # 4 agent tools
  agent.py           # LangGraph create_react_agent
  jobs.py            # daily_job + reply_poll

config/
  closet.yaml        # your wardrobe
  schedule.yaml      # default weekly routine
```
