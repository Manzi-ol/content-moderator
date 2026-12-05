"""Rule-based content moderation with explainable categories.

Project #59 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

DISCLAIMER = "Automated first-pass moderation. Review flagged items before acting."

PROFANITY = ["damn", "hell", "shit", "fuck", "bitch", "bastard", "asshole", "crap", "piss"]
HARASSMENT = [
    "you are stupid",
    "you are an idiot",
    "you're an idiot",
    "you are worthless",
    "you are a loser",
    "shut up",
    "nobody likes you",
    "go away forever",
]
THREATS = [
    "i will kill you",
    "i will hurt you",
    "i'll hurt you",
    "i will beat you",
    "beat you up",
    "shoot you",
    "burn your house",
    "i know where you live",
    "watch your back",
    "you will regret this",
    "death threat",
]
SPAM_PHRASES = [
    "buy now",
    "free money",
    "click here to win",
    "limited time offer",
    "100% free",
    "work from home",
    "crypto giveaway",
    "double your money",
    "earn $",
    "act fast",
]
SHORTENERS = ["bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "rb.gy"]

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")


def _find_phrases(text, phrases):
    lowered = text.lower()
    return [phrase for phrase in phrases if phrase in lowered]


def _find_words(text, words):
    lowered = text.lower()
    hits = []
    for word in words:
        if re.search(r"\b" + re.escape(word) + r"\b", lowered):
            hits.append(word)
    return hits


def moderate(text):
    """Return an action, severity and per-category explanations."""
    text = (text or "").strip()
    if not text:
        raise ValueError("Text is required.")
    if len(text) > 20000:
        raise ValueError("Text is too long (max 20,000 characters).")

    categories = []
    reasons = []

    threat_hits = _find_phrases(text, THREATS)
    if threat_hits:
        categories.append(
            {
                "name": "threat",
                "severity": 95,
                "matches": threat_hits,
                "reason": "Direct threat language detected.",
            }
        )
        reasons.append("threat: direct threat language")

    spam_hits = _find_phrases(text, SPAM_PHRASES)
    links = URL_RE.findall(text)
    short_links = [link for link in SHORTENERS if link in text.lower()]
    if spam_hits or short_links or len(links) >= 3:
        severity = 50 + 10 * len(links) + 15 * len(spam_hits) + 10 * len(short_links)
        severity = min(90, severity)
        matches = spam_hits + short_links + links[:3]
        categories.append(
            {
                "name": "spam",
                "severity": severity,
                "matches": matches,
                "reason": "Promotional language, shortened links or link flooding.",
            }
        )
        reasons.append("spam: promotional or link-heavy content")

    harassment_hits = _find_phrases(text, HARASSMENT)
    if harassment_hits:
        categories.append(
            {
                "name": "harassment",
                "severity": 60,
                "matches": harassment_hits,
                "reason": "Insults or exclusionary language aimed at a person.",
            }
        )
        reasons.append("harassment: insult directed at a person")

    profanity_hits = _find_words(text, PROFANITY)
    if profanity_hits:
        severity = min(60, 35 + 10 * (len(profanity_hits) - 1))
        categories.append(
            {
                "name": "profanity",
                "severity": severity,
                "matches": profanity_hits,
                "reason": "Swear words detected.",
            }
        )
        reasons.append("profanity: " + str(len(profanity_hits)) + " swear word(s)")

    letters = [char for char in text if char.isalpha()]
    upper = [char for char in letters if char.isupper()]
    caps_ratio = len(upper) / len(letters) if letters else 0.0
    if len(letters) >= 20 and caps_ratio >= 0.7:
        categories.append(
            {
                "name": "shouting",
                "severity": 45,
                "matches": ["capital-letter ratio " + str(round(caps_ratio * 100)) + "%"],
                "reason": "Most of the text is in capitals.",
            }
        )
        reasons.append("shouting: most letters are uppercase")
    elif len(letters) >= 20 and caps_ratio >= 0.5:
        categories.append(
            {
                "name": "shouting",
                "severity": 25,
                "matches": ["capital-letter ratio " + str(round(caps_ratio * 100)) + "%"],
                "reason": "Heavy use of capitals.",
            }
        )
        reasons.append("shouting: heavy use of capitals")

    personal = []
    if EMAIL_RE.search(text):
        personal.append("email address")
    if PHONE_RE.search(text):
        personal.append("phone number")
    if personal:
        categories.append(
            {
                "name": "personal_info",
                "severity": 45,
                "matches": personal,
                "reason": "Possible personal contact details.",
            }
        )
        reasons.append("personal_info: contact details detected")

    severity = max((category["severity"] for category in categories), default=0)
    if severity >= 85:
        action = "block"
    elif severity >= 35:
        action = "review"
    else:
        action = "allow"

    return {
        "flagged": action != "allow",
        "action": action,
        "severity": severity,
        "categories": categories,
        "reasons": reasons,
        "disclaimer": DISCLAIMER,
        "characters": len(text),
    }


def llm_review(text):
    """Optional second opinion from an OpenAI-compatible model."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    prompt = (
        "Classify this user content as allow, review or block. Name the main risk in one "
        "sentence and suggest the safest next step. Content:\n\n" + text[:4000]
    )
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0}
    ).encode("utf-8")
    request = urllib.request.Request(
        base + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key},
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload["choices"][0]["message"]["content"].strip()
    except Exception:
        return None