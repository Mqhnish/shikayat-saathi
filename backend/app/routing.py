"""Grievance routing: knowledge base access, the Bedrock prompt, output validation, and a deterministic
keyword fallback so the app still gives a correct authority when the model is unavailable."""
from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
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


def _keyword_hit(keyword: str, text: str) -> bool:
    # Latin substrings such as 'fir' in 'first' and 'pan' in 'company' are not intent.
    pattern = re.escape(keyword.lower())
    if keyword.isascii():
        pattern = r"(?<![a-z0-9])" + pattern + r"s?(?![a-z0-9])"
    if keyword.isascii():
        return bool(re.search(pattern, text))
    # Native-script stems may take suffixes, but must not start inside another word
    # (e.g. लोन inside कॉलोनी). Combining marks are part of the preceding word too.
    return any(m.start() == 0 or unicodedata.category(text[m.start() - 1])[0] not in "LMN"
               for m in re.finditer(pattern, text))


# Intent cues supplement the KB keywords; these are routing hints, never channels.
ROUTE_CUES = {
    "electricity": ("power supply", "no power", "live wire", "exposed wire", "करंट", "वीज", "மின்சாரம்"),
    "municipal_garbage": ("कूड़ा", "कचऱ", "குப்பை"),
    "municipal_water": ("पाणी", "தண்ணீர்", "குடிநீர்"),
    "municipal_streetlight": ("தெருவிளக்கு", "रस्त्यावरील दिवे"),
    "roads_potholes": ("खड्ड", "சாலை", "குழி"),
    "consumer": ("वापस", "खराब सामान", "वारंटी", "सर्विस सेंटर", "பொருள்", "பணத்தை திருப்பி", "ரீஃபண்ட்"),
    "police": ("चुरा", "धमकी", "திருட", "மிரட்ட", "threatening", "threatened"),
    "scholarship": ("शिष्यवृत्ती", "கல்வி உதவித்தொகை", "ஸ்காலர்ஷிப்"),  # bare உதவித்தொகை is any grant/stipend
    "college_campus": ("रैगिंग", "रॅगिंग", "விடுதி", "महाविद्यालय", "विद्यापीठ", "परीक्षा", "निकाल"),
    "railways": ("ரயில்", "रेल्वे"),
    "ration_pds": ("रेशन", "ரேஷன்"),
    "pension_welfare": ("पेन्शन", "ஓய்வூதியம்", "முதியோர்", "முதியோர் உதவித்தொகை"),  # TN name for old-age pension
    "banking": ("बँक", "வங்கி", "यूपीआई", "यूपीआय", "लोन", "रिकव्हरी", "रिकवरी"),
    "rti": ("आरटीआई", "आरटीआय", "माहिती अधिकार", "माहितीच्या अधिकार", "जानकारी चाहिए", "தகவல் அறியும்"),
    "traffic_challan": ("அபராதம்", "ஓவர் ஸ்பீட்", "ஃபைன்"),
    "insurance": ("विमा", "காப்பீடு"),
    "telecom": ("spam", "dnd", "telemarketing", "call drop", "no signal", "स्पैम", "नेटवर्क", "நெட்வொர்க்"),
}

# Naming the RTI Act is unambiguous; other information requests only add evidence.
RTI_EXPLICIT = ("rti", "right to information", "आरटीआई", "आरटीआय", "सूचना का अधिकार", "माहिती अधिकार",
                "माहितीच्या अधिकार", "தகவல் அறியும்")
FRAUD_WORDS = ("scam", "fraud", "phishing", "hacked", "fake call", "fake profile", "फसवणूक", "ठगी", "धोखाधड़ी",
               "फर्जी", "हॅक", "மோசடி")
# Someone posing as an official or company: "pretending to be from", "claiming to be", "बैंक से बोलकर".
IMPERSONATION = re.compile(r"(?:pretend\w*|posing|claim(?:ing|ed)?\s+to\s+be|said\s+(?:he|she|they)\s+(?:was|were|is|are))"
                           r"\s+(?:to\s+be\s+)?(?:from|an?|the|as)\b|से\s+बोल(?:कर|रहा|रही)|இருந்து\s+பேசு")
FAKE_CONTACT = re.compile(r"\bfake\s+(?:\w+\s+){0,2}(?:call|caller|message|sms|support|customer care|officer|agent|"
                          r"website|app|profile|link|job)\b")
LINK_OR_OTP = ("link", "otp", "लिंक", "ओटीपी", "லிங்க்", "ஓடிபி")
MONEY_LOST = re.compile(r"debited|deducted|\blost\b|went (?:from|out)|taken from|कट (?:गए|गया|गई)|निकल (?:गए|गया)|"
                        r"कापले|गेले|போயி|போச்சு|எடுத்துட்ட")
PAYMENT_WORDS = ("upi", "यूपीआई", "यूपीआय", "transaction", "neft", "imps", "money transfer", "bank transfer",
                 "transferred", "debited", "deducted")
PAYMENT_FAILED = re.compile(r"fail|pending|not (?:received|credited|reversed)|no cash|cash (?:not|nahi)|"
                            r"नहीं (?:आया|मिला)|पहुँचे नहीं|नाही")


def keyword_route(text: str) -> dict[str, Any]:
    """Conservative intent routing when Bedrock is unavailable; not a substitute for live evaluation.

    Every signal adds to a category's score instead of short-circuiting, so one ambiguous word ("claim", "fraud",
    "recharge", "transfer") cannot override clear evidence for another category. Only naming the RTI Act decides
    the route on its own."""
    t = text.casefold()
    if any(_keyword_hit(k, t) for k in RTI_EXPLICIT):
        return category_by_id("rti")
    records_request = (any(_keyword_hit(k, t) for k in ("copy of", "copies of"))
                       and bool(re.search(r"inspector|government|municipal|district|panchayat|public (?:office|records)|tender|sanction", t)))
    cheated = bool(re.search(r"blocked|switched off|fake|stole|scam|fraud|not reachable", t))
    suspicious_payment = bool(
        re.search(r"(?:pay|paid)[^.!?]{0,60}(?:link|tasks)|(?:link|tasks)[^.!?]{0,60}(?:paid|pay)", t)) and cheated
    link_loss = any(_keyword_hit(k, t) for k in LINK_OR_OTP) and bool(MONEY_LOST.search(t))
    fake_contact = bool(FAKE_CONTACT.search(t))
    strong_fraud = bool(IMPERSONATION.search(t)) or suspicious_payment or link_loss or fake_contact
    # A payment method or a debit is not evidence of fraud by itself.
    payment = any(_keyword_hit(k, t) for k in PAYMENT_WORDS)
    payment = payment or (_keyword_hit("atm", t) and bool(re.search(r"cash|withdraw|पैस", t)))
    failed_payment = payment and bool(PAYMENT_FAILED.search(t)) and not strong_fraud

    best, best_score = None, 0
    for c in knowledge()["categories"]:
        score = sum(2 if " " in k else 1 for k in c["keywords"] if _keyword_hit(k, t)
                    and not (c["id"] == "rti" and k in {"copy of", "copies of"} and not records_request))
        score += sum(3 for k in ROUTE_CUES.get(c["id"], ()) if _keyword_hit(k, t))
        if c["id"] == "cybercrime":
            score += 6 if strong_fraud else 0
            score += 1 if any(_keyword_hit(k, t) for k in FRAUD_WORDS) else 0
            score -= 1 if payment and not strong_fraud else 0
        elif c["id"] == "banking" and failed_payment:
            score += 5
        elif c["id"] == "rti" and records_request:
            score += 4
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
3. Write the complaint content as `letter`, in ENGLISH, first person, polite and specific. The app adds the To block, date, salutation and sign-off, so do NOT write those. Fields:
   - subject: one line, <=12 words, specific (what + where), e.g. "Garbage not collected for three days, Sector 12, Noida".
   - paragraphs: 2-3 short paragraphs (2-4 sentences each): what happened, where, since when, who is affected. Only facts the person gave; translate their words, do not paste the original language.
   - requests: 2-3 concrete actions you ask of the authority (e.g. "Clear the garbage and restore daily collection").
   - details: one [label, value] pair per REQUIRED detail of the chosen category, short labels in English; value is null if the person did not say it. Skip items that are documents or photos.
   - enclosures: documents/photos the person should attach (short phrases); empty if none apply.
4. `summary_user_lang` is 2-3 short sentences in the person's own language telling them: who will handle this, what to do first, and what to keep ready. Plain words, no jargon.
5. If the category is URGENT (cyber fraud, crime), put the emergency step FIRST in next_steps and set urgent=true.
6. Tone for everything in the person's language (summary_user_lang, missing_questions, next_steps): everyday spoken style, the way a helpful neighbour talks, short sentences, "aap". For Hindi use common Hindustani, not formal/Sanskritised words: "दफ़्तर" not "विभाग", "परेशानी" not "समस्या", "जमा करें" not "दर्ज करें", "लिस्ट" not "सूची"; English words people actually say are fine (app, portal, complaint number, OTP). Same idea for other languages.
7. Output ONLY a JSON object with keys: category_id, language (ISO code of the person's language, one of hi,en,mr,ta,te,bn,gu,kn,ml,pa), title (<=8 words, English), facts (object of extracted facts, strings), missing_questions (array of strings in the person's language), letter (object as in rule 3), summary_user_lang (string), next_steps (array of 3-5 short strings in the person's language), urgent (boolean), confidence (0-1).
"""


def build_messages(transcript: str, lang_hint: str | None, prior_answers: dict[str, str] | None) -> tuple[str, list[dict[str, Any]]]:
    extra = ""
    if prior_answers:
        extra = "\n\nThe person has since answered these follow-up questions:\n" + "\n".join(f"- {q}: {a}" for q, a in prior_answers.items())
    hint = f"\n\nLanguage hint from speech recognition: {lang_hint}." if lang_hint else ""
    user = f"KNOWLEDGE BASE:\n{kb_for_prompt()}\n\nWHAT THE PERSON SAID:\n\"\"\"{transcript.strip()}\"\"\"{hint}{extra}\n\nReturn the JSON object now."
    return SYSTEM_PROMPT, [{"role": "user", "content": [{"text": user}]}]


REQUIRED_KEYS = {"category_id", "language", "title", "facts", "missing_questions", "summary_user_lang", "next_steps", "urgent", "confidence"}


def parse_model_json(text: str) -> dict[str, Any]:
    """Tolerant JSON extraction: models sometimes wrap in ```json fences or add prose."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in model output")
    obj = json.loads(m.group(0))
    if not isinstance(obj, dict):
        raise ValueError("model output must be an object")
    missing = REQUIRED_KEYS - set(obj)
    if not isinstance(obj.get("letter"), dict) and not obj.get("complaint_en"):
        missing.add("letter")
    if missing:
        raise ValueError(f"model output missing keys: {sorted(missing)}")
    if isinstance(obj.get("letter"), dict):
        obj["letter"] = clean_letter(obj["letter"])
    if not category_by_id(str(obj["category_id"])):
        hint = obj.get("complaint_en") or " ".join([obj.get("letter", {}).get("subject", "")] + obj.get("letter", {}).get("paragraphs", []))
        obj["category_id"] = keyword_route(hint)["id"]
    if obj.get("language") not in SUPPORTED_LANGS:
        obj["language"] = "hi" if re.search(r"[ऀ-ॿ]", obj.get("summary_user_lang", "")) else "en"
    if not isinstance(obj.get("facts"), dict) or any(not isinstance(obj.get(k), list) for k in ("missing_questions", "next_steps")):
        raise ValueError("invalid model field types")
    obj["facts"] = {str(k): str(v) for k, v in (obj.get("facts") or {}).items()}
    obj["missing_questions"] = [str(q) for q in (obj.get("missing_questions") or [])][:6]
    obj["next_steps"] = [str(s) for s in (obj.get("next_steps") or [])][:6]
    obj["urgent"] = bool(obj.get("urgent"))
    try:
        obj["confidence"] = max(0.0, min(1.0, float(obj.get("confidence", 0.5))))
    except (TypeError, ValueError):
        obj["confidence"] = 0.5
    return obj


DOC_WORDS = ("photo", "proof", "screenshot", "receipt", "documents", "report", "slip", "e-pos")
NOT_DETAILS = ("no reasons needed",)


def _is_document(detail: str) -> bool:
    return any(w in detail.lower() for w in DOC_WORDS)


def _tidy_doc(d: str) -> str:
    d = re.sub(r"\s*\b(if possible|if any|if given)\b", "", d).strip(" ,")
    d = re.sub(r"^(proof|documents):\s*", "", d, flags=re.I)
    return d[0].upper() + d[1:]


def _short_name(c: dict[str, Any]) -> str:
    return c.get("topic") or re.split(r" / |: ", c["name"])[0].strip()


def fallback_result(transcript: str, lang_hint: str | None, answers: dict[str, str] | None = None,
                    transcript_en: str | None = None) -> dict[str, Any]:
    """Used when Bedrock is unavailable: keyword routing + a template letter. Clearly marked so the UI can say so.
    `answers` maps a follow-up question (as we asked it) to the person's answer; `transcript_en` is a machine
    translation of the transcript when one is available."""
    c = keyword_route(transcript + " " + (transcript_en or ""))
    lang = lang_hint if lang_hint in SUPPORTED_LANGS else ("hi" if re.search(r"[ऀ-ॿ]", transcript) else "en")
    answers = answers or {}
    details_needed = [d for d in c["required_details"] if d not in NOT_DETAILS and not _is_document(d)]
    docs = [d for d in c["required_details"] if _is_document(d)]
    said = (transcript_en or "").strip() or (transcript.strip() if lang == "en" else "")
    if said:
        para1 = f"I am writing to report the following problem: {said.rstrip('.')}."
    else:
        lang_name = knowledge()["languages"].get(lang, lang)
        para1 = (f"I am writing about the following matter: {_short_name(c)}. "
                 f"In my own words ({lang_name}): \u201c{transcript.strip()}\u201d")
    letter = {
        "subject": f"{_short_name(c)}: request for action",
        "paragraphs": [para1],
        "requests": ["Look into the matter and resolve it at the earliest", "Acknowledge this complaint with a reference number so I can follow up"],
        "details": [[d[0].upper() + d[1:], answers.get(f"{d}?")] for d in details_needed],
        "enclosures": [_tidy_doc(d) for d in docs],
    }
    summary = {
        "hi": f"ये शिकायत {c['authority']} के पास जाएगी। नीचे दिया पहला तरीका आज़माइए, और बताई गई जानकारी पास रखिए।",
        "en": f"This complaint goes to: {c['authority']}. Use the first channel below and keep the listed details ready.",
    }.get(lang, f"This complaint goes to: {c['authority']}. Use the first channel below and keep the listed details ready.")
    return {
        "category_id": c["id"], "language": lang, "title": c["name"][:60],
        "facts": {d: v for d, v in answers.items() if v},
        "missing_questions": [f"{d}?" for d in details_needed if not answers.get(f"{d}?")],
        "letter": letter, "summary_user_lang": summary,
        "next_steps": [ch["label"] for ch in c["channels"]][:4],
        "urgent": bool(c.get("urgent")), "confidence": 0.4, "fallback": True,
    }


def clean_letter(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalise a model-written letter: strings only, sane lengths, no greetings/sign-offs smuggled in."""
    def strs(xs, n):
        if xs is not None and not isinstance(xs, list):
            raise ValueError("letter fields must be arrays")
        return [str(x).strip() for x in (xs or []) if str(x).strip()][:n]
    paras = [p for p in strs(raw.get("paragraphs"), 4)
             if not re.match(r"^(respected|dear|to\b|subject:|yours|thank|sincerely)", p, re.I)]
    details = []
    for d in raw.get("details") or []:
        if isinstance(d, (list, tuple)) and d:
            label, value = str(d[0]).strip(), (d[1] if len(d) > 1 else None)
        elif isinstance(d, dict):
            label, value = str(d.get("label", "")).strip(), d.get("value")
        else:
            continue
        value = str(value).strip() if value not in (None, "", "null") else None
        if label:
            details.append([label[0].upper() + label[1:], value])
    return {
        "subject": re.sub(r"^subject:\s*", "", str(raw.get("subject") or "").strip(), flags=re.I)[:140],
        "paragraphs": paras, "requests": strs(raw.get("requests"), 4),
        "details": details[:8], "enclosures": strs(raw.get("enclosures"), 6),
    }


IST = timezone(timedelta(hours=5, minutes=30))


def compose_letter(c: dict[str, Any], letter: dict[str, Any], today: datetime | None = None) -> str:
    """Lay the letter out the way Indian offices expect: To block, date, subject, salutation, body, numbered
    requests, details, enclosures, sign-off. Unknowns stay as [brackets] for the person to fill in."""
    today = today or datetime.now(IST)
    to = c.get("addressee") or ["The Grievance Officer", "[Department / office name]"]
    out = ["To", *to, "", f"Date: {today.day} {today:%B %Y}", "",
           f"Subject: {letter.get('subject') or _short_name(c)}", "", "Respected Sir/Madam,", ""]
    for p in letter.get("paragraphs") or []:
        out += [p, ""]
    reqs = letter.get("requests") or []
    if reqs:
        out.append("I request you to:")
        out += [f"{i}. {r.rstrip('.')}." for i, r in enumerate(reqs, 1)]
        out.append("")
    details = letter.get("details") or []
    if details:
        out.append("Details:")
        out += [f"{label}: {value if value else '[' + label.lower() + ']'}" for label, value in details]
        out.append("")
    enc = letter.get("enclosures") or []
    if enc:
        out.append("Enclosures:")
        out += [f"{i}. {e}" for i, e in enumerate(enc, 1)]
        out.append("")
    out += ["Yours faithfully,", "", "[Your name]", "[Mobile number]", "[Address]"]
    return "\n".join(out)


def validate_letter_channels(obj: dict[str, Any], source_text: str = "") -> None:
    """Reject contact instructions in model letters; URLs/emails may only reproduce supplied evidence.

    This is a defensive check, not a guarantee of factual correctness of generated prose.
    The summary, next steps, urgency and address are separately generated from trusted KB data.
    """
    if obj.get("fallback"):
        return
    letter = obj.get("letter")
    text = json.dumps(letter, ensure_ascii=False) if isinstance(letter, dict) else str(obj.get("complaint_en", ""))
    if re.search(r"\b(?:call|dial|visit|contact)\s+(?:\+?\d|https?://|www\.|(?:the\s+)?(?:helpline|portal|website))|(?:^|[.!?\n]|\"|please\s+)\s*(?:call|dial|visit|contact)\b", text, re.I):
        raise ValueError("model letter contains contact instructions")
    refs = re.findall(r"(?:https?://|www\.)[^\s\"<>]+|[\w.+-]+@[\w.-]+\.[a-z]{2,}|\b[\w-]+(?:\.[\w-]+)*\.(?:com|org|net|gov\.in|nic\.in|in|io)\b", text, re.I)
    if any(ref not in source_text for ref in refs):
        raise ValueError("model letter introduced a URL or email")


def enrich(obj: dict[str, Any]) -> dict[str, Any]:
    """Use KB-owned routing instructions, irrespective of model-provided guidance or urgency."""
    c = category_by_id(obj["category_id"]) or category_by_id("general_cpgrams")
    obj["category"] = {
        "id": c["id"], "name": c["name"], "authority": c["authority"], "channels": c["channels"],
        "required_details": c["required_details"], "timeline": c["timeline"], "tier": c["tier"], "urgent": bool(c.get("urgent")),
    }
    obj["urgent"] = bool(c.get("urgent"))
    obj["next_steps"] = [ch["label"] for ch in c["channels"]]
    obj["summary_user_lang"] = (
        f"ये शिकायत {c['authority']} के पास जाएगी। नीचे दिए आधिकारिक तरीके से संपर्क करें।"
        if obj.get("language") == "hi" else
        f"Responsible authority: {c['authority']}. Use the official channels below."
    )
    if isinstance(obj.get("letter"), dict):
        obj["complaint_en"] = compose_letter(c, obj["letter"])
    return obj


def model_id() -> str:
    return os.environ.get("BEDROCK_MODEL_ID", "us.amazon.nova-lite-v1:0")
