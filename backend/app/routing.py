"""Grievance routing: knowledge base access, the Bedrock prompt, output validation, and a deterministic
keyword fallback so the app still gives a correct authority when the model is unavailable."""
from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

KB_PATH = Path(__file__).parent / "knowledge" / "authorities.json"

SUPPORTED_LANGS = {"hi", "en", "mr", "ta", "te", "bn", "gu", "kn", "ml", "pa"}


@lru_cache(maxsize=1)
def knowledge() -> dict[str, Any]:
    return json.loads(KB_PATH.read_text(encoding="utf-8"))


def category_by_id(cid: str) -> dict[str, Any] | None:
    return next((c for c in knowledge()["categories"] if c["id"] == cid), None)


def keyword_route(text: str) -> dict[str, Any]:
    """Deterministic fallback: score categories by keyword hits (case-insensitive, substring)."""
    t = text.lower()
    best, best_score = None, 0
    for c in knowledge()["categories"]:
        score = sum(2 if " " in k else 1 for k in c["keywords"] if k.lower() in t)
        if score > best_score:
            best, best_score = c, score
    return best or category_by_id("general_cpgrams")


def kb_for_prompt() -> str:
    """Compact rendering of the KB for the model: id, name, authority, channels, required details, timeline."""
    lines = []
    for c in knowledge()["categories"]:
        ch = "; ".join(f"{x['label']}{' ' + x['url'] if x.get('url') else ''}" for x in c["channels"])
        lines.append(
            f"- id={c['id']} | {c['name']} | authority: {c['authority']} | channels: {ch} | "
            f"required: {', '.join(c['required_details'])} | timeline: {c['timeline']}"
            + (" | URGENT" if c.get("urgent") else "")
        )
    return "\n".join(lines)


SYSTEM_PROMPT = """You are Shikayat Saathi, an assistant that helps people in India file a complaint with the RIGHT authority, completely, the first time.
You receive what a person said (possibly in Hindi, Hinglish, Marathi or another Indian language, possibly rambling) and a knowledge base of authorities.

Rules:
1. Pick exactly one category id from the knowledge base. If nothing fits, use general_cpgrams. Never invent an authority, portal, helpline or law not present in the knowledge base.
2. Extract every concrete fact the person gave (place, dates, amounts, IDs, names). Do not invent facts. Where a REQUIRED detail is missing, ask for it in `missing_questions` (short, one per item, in the person's language).
3. Draft a formal complaint in ENGLISH, 120-200 words, first person, polite, specific, ready to paste into a portal: subject line, what happened (with facts), what you request, and a line saying which details are attached. Use [brackets] for details still missing so the person can fill them.
4. `summary_user_lang` is 2-3 short sentences in the person's own language telling them: who will handle this, what to do first, and what to keep ready. Plain words, no jargon.
5. If the category is URGENT (cyber fraud, crime), put the emergency step FIRST in next_steps and set urgent=true.
6. Output ONLY a JSON object with keys: category_id, language (ISO code of the person's language, one of hi,en,mr,ta,te,bn,gu,kn,ml,pa), title (<=8 words, English), facts (object of extracted facts, strings), missing_questions (array of strings in the person's language), complaint_en (string), summary_user_lang (string), next_steps (array of 3-5 short strings in the person's language), urgent (boolean), confidence (0-1).
"""


def build_messages(transcript: str, lang_hint: str | None, prior_answers: dict[str, str] | None) -> tuple[str, list[dict[str, Any]]]:
    extra = ""
    if prior_answers:
        extra = "\n\nThe person has since answered these follow-up questions:\n" + "\n".join(f"- {q}: {a}" for q, a in prior_answers.items())
    hint = f"\n\nLanguage hint from speech recognition: {lang_hint}." if lang_hint else ""
    user = f"KNOWLEDGE BASE:\n{kb_for_prompt()}\n\nWHAT THE PERSON SAID:\n\"\"\"{transcript.strip()}\"\"\"{hint}{extra}\n\nReturn the JSON object now."
    return SYSTEM_PROMPT, [{"role": "user", "content": [{"text": user}]}]


REQUIRED_KEYS = {"category_id", "language", "title", "facts", "missing_questions", "complaint_en", "summary_user_lang", "next_steps", "urgent", "confidence"}


def parse_model_json(text: str) -> dict[str, Any]:
    """Tolerant JSON extraction: models sometimes wrap in ```json fences or add prose."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in model output")
    obj = json.loads(m.group(0))
    missing = REQUIRED_KEYS - set(obj)
    if missing:
        raise ValueError(f"model output missing keys: {sorted(missing)}")
    if not category_by_id(str(obj["category_id"])):
        obj["category_id"] = keyword_route(obj.get("complaint_en", ""))["id"]
    if obj.get("language") not in SUPPORTED_LANGS:
        obj["language"] = "hi" if re.search(r"[ऀ-ॿ]", obj.get("summary_user_lang", "")) else "en"
    obj["facts"] = {str(k): str(v) for k, v in (obj.get("facts") or {}).items()}
    obj["missing_questions"] = [str(q) for q in (obj.get("missing_questions") or [])][:6]
    obj["next_steps"] = [str(s) for s in (obj.get("next_steps") or [])][:6]
    obj["urgent"] = bool(obj.get("urgent"))
    try:
        obj["confidence"] = max(0.0, min(1.0, float(obj.get("confidence", 0.5))))
    except (TypeError, ValueError):
        obj["confidence"] = 0.5
    return obj


def fallback_result(transcript: str, lang_hint: str | None) -> dict[str, Any]:
    """Used when Bedrock is unavailable: keyword routing + template complaint. Clearly marked so the UI can say so."""
    c = keyword_route(transcript)
    lang = lang_hint if lang_hint in SUPPORTED_LANGS else ("hi" if re.search(r"[ऀ-ॿ]", transcript) else "en")
    complaint = (
        f"Subject: Complaint regarding {c['name'].lower()}\n\n"
        f"Respected Sir/Madam,\n\nI wish to report the following issue: {transcript.strip()}\n\n"
        f"Details: [{'], ['.join(c['required_details'])}]\n\n"
        f"I request you to look into this matter and take necessary action at the earliest. "
        f"I am available at [phone/email] for any further information.\n\nThank you.\n[Name]\n[Address]"
    )
    summary = {
        "hi": f"यह शिकायत {c['authority']} के पास जाएगी। पहले नीचे दिए गए चैनल का उपयोग करें और बताई गई जानकारी तैयार रखें।",
        "en": f"This complaint goes to: {c['authority']}. Use the first channel below and keep the listed details ready.",
    }.get(lang, f"This complaint goes to: {c['authority']}. Use the first channel below and keep the listed details ready.")
    return {
        "category_id": c["id"], "language": lang, "title": c["name"][:60], "facts": {},
        "missing_questions": [f"{d}?" for d in c["required_details"]],
        "complaint_en": complaint, "summary_user_lang": summary,
        "next_steps": [ch["label"] for ch in c["channels"]][:4],
        "urgent": bool(c.get("urgent")), "confidence": 0.4, "fallback": True,
    }


def enrich(obj: dict[str, Any]) -> dict[str, Any]:
    """Attach the authoritative channel/authority data from the KB so the UI never shows model-invented links."""
    c = category_by_id(obj["category_id"]) or category_by_id("general_cpgrams")
    obj["category"] = {
        "id": c["id"], "name": c["name"], "authority": c["authority"], "channels": c["channels"],
        "required_details": c["required_details"], "timeline": c["timeline"], "tier": c["tier"], "urgent": bool(c.get("urgent")),
    }
    return obj


def model_id() -> str:
    return os.environ.get("BEDROCK_MODEL_ID", "us.amazon.nova-lite-v1:0")
