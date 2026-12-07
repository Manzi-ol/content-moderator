# Content Moderator

> Project #59 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

A rule-based moderation API you can read and audit. Send text, get an action
(`allow`, `review` or `block`), an overall severity, and every category that
fired with the exact matches.

It is deliberately simple: word lists, patterns and ratios. That makes it fast,
free and predictable, but it will miss sarcasm and context. Use it as a first
pass, not a judge.

## Categories

| Category | Examples | Typical severity |
|----------|----------|------------------|
| `threat` | "I will hurt you", "watch your back" | 95 |
| `spam` | shortened links, "buy now", "double your money" | 50-90 |
| `harassment` | "you are an idiot", "shut up" | 60 |
| `profanity` | common swear words | 35-60 |
| `shouting` | long runs of capital letters | 25-45 |
| `personal_info` | email addresses and phone numbers | 45 |

## Install and run

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # macOS / Linux
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

## API

`POST /api/moderate`

```json
{"text": "Buy now at bit.ly/abc and double your money!!!"}
```

Response:

```json
{
  "flagged": true,
  "action": "block",
  "severity": 90,
  "categories": [
    {"name": "spam", "severity": 90, "matches": ["bit.ly", "buy now"], "reason": "..."}
  ],
  "reasons": ["spam: shortened link and promotional language"],
  "disclaimer": "Automated first-pass moderation. Review flagged items before acting."
}
```

`GET /api/rules` returns the active word and pattern lists.

Set `OPENAI_API_KEY` and send `"use_ai": true` for an optional second opinion;
the rule result is always returned.

## Test

```bash
python -m unittest -v
```

## Layout

| File | Purpose |
|------|---------|
| `moderator.py` | Rules and scoring |
| `app.py` | Flask routes |
| `templates/index.html` | Demo UI |
| `test_moderator.py` | Tests |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 3: AI-Powered.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/content-moderator)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t content-moderator .
docker run -p 8000:8000 -e PORT=8000 content-moderator
```
