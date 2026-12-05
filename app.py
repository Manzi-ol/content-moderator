"""Flask moderation API.

Project #59 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import os

from flask import Flask, jsonify, render_template, request

from moderator import (
    DISCLAIMER,
    HARASSMENT,
    PROFANITY,
    SHORTENERS,
    SPAM_PHRASES,
    THREATS,
    llm_review,
    moderate,
)

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html", disclaimer=DISCLAIMER)


@app.get("/api/rules")
def rules():
    return jsonify(
        {
            "profanity": PROFANITY,
            "harassment": HARASSMENT,
            "threats": THREATS,
            "spam_phrases": SPAM_PHRASES,
            "shorteners": SHORTENERS,
            "disclaimer": DISCLAIMER,
        }
    )


@app.post("/api/moderate")
def api_moderate():
    data = request.get_json(silent=True) or {}
    try:
        result = moderate(data.get("text", ""))
    except ValueError as error:
        return jsonify({"error": str(error), "disclaimer": DISCLAIMER}), 400
    if data.get("use_ai"):
        result["ai_review"] = llm_review(data.get("text", ""))
        result["ai_available"] = bool(os.environ.get("OPENAI_API_KEY"))
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", "5000")))