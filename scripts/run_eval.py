#!/usr/bin/env python3
"""Run the labelled eval set (backend/tests/eval_cases.json) through the real /draft handler and report
right-authority accuracy, completeness and latency.

  .venv/bin/python scripts/run_eval.py                  # fallback by default: no AWS calls
  .venv/bin/python scripts/run_eval.py --mode fallback  # no AWS: keyword routing + template letter (the app's degraded path)
  .venv/bin/python scripts/run_eval.py --mode bedrock   # real Bedrock + Translate (needs credentials and Nova Lite access)

Each case is two turns, the way the app works:
  turn 1  POST /draft with the transcript (and the language a speech recogniser would report)
  turn 2  POST /draft again with answers to the follow-up questions. The simulated person answers every question that
          maps to a KB required detail (the fallback asks in exactly that wording) and always supplies the required
          details they had not said. Answers are dummy values ("eval-answer-N"); only whether they land matters.

Metrics
  right authority   category_id == expected_category (strict), or in also_ok (lenient)
  urgent            the urgent flag matches the KB for the expected category
  completeness      every non-document detail in the letter's Details block has a value (turn 1, and after turn 2)
  detail fill rate  share of Details lines with a value, averaged over cases
  latency           wall time of each handlers.draft call on this machine

Writes eval-results/<mode>-<timestamp>.json (git-ignored) with every case's output.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app import handlers, routing  # noqa: E402

CASES = ROOT / "backend" / "tests" / "eval_cases.json"


def have_aws_credentials() -> bool:
    try:
        import boto3
        return boto3.Session().get_credentials() is not None
    except Exception:  # pragma: no cover
        return False


def use_fallback_mode() -> None:
    """Make /draft behave exactly as it does when Bedrock and Translate are unreachable, without network timeouts."""
    handlers._route_with_bedrock = lambda *a, **k: None
    handlers._translate = lambda text, lang: "" if lang != "en" else text
    handlers._translate_to_en = lambda text, lang: None


def draft(body: dict) -> tuple[dict, float]:
    t0 = time.perf_counter()
    r = handlers.draft({"body": json.dumps(body, ensure_ascii=False)})
    ms = (time.perf_counter() - t0) * 1000
    if r["statusCode"] != 200:
        raise RuntimeError(f"/draft returned {r['statusCode']}: {r['body']}")
    return json.loads(r["body"]), ms


def details_of(res: dict) -> list:
    letter = res.get("letter") if isinstance(res.get("letter"), dict) else {}
    return letter.get("details") or []


def complete(res: dict) -> bool:
    d = details_of(res)
    return bool(d) and all(v not in (None, "") for _, v in d)


def fill_rate(res: dict) -> float:
    d = details_of(res)
    return sum(v not in (None, "") for _, v in d) / len(d) if d else 0.0


def answers_for(case: dict, res1: dict) -> dict[str, str]:
    cat = routing.category_by_id(case["expected_category"])
    needed = [d for d in cat["required_details"] if d not in routing.NOT_DETAILS and not routing._is_document(d)]
    asked = set(res1.get("missing_questions") or [])
    out, n = {}, 0
    for d in needed:
        q = f"{d}?"
        if q in asked or d not in case["said"]:
            n += 1
            out[q] = f"eval-answer-{n}"
    return out


def pct(a: int, b: int) -> str:
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "n/a"


def ms_summary(xs: list[float]) -> str:
    if not xs:
        return "n/a"
    xs = sorted(xs)
    p95 = xs[min(len(xs) - 1, int(round(0.95 * (len(xs) - 1))))]
    return f"median {statistics.median(xs):.1f} ms, p95 {p95:.1f} ms, max {xs[-1]:.1f} ms"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["auto", "fallback", "bedrock"], default="fallback")
    ap.add_argument("--only", help="comma-separated case ids")
    args = ap.parse_args()

    mode = args.mode
    if mode == "auto":
        mode = "bedrock" if have_aws_credentials() else "fallback"
    if mode == "bedrock" and not have_aws_credentials():
        print("bedrock mode needs AWS credentials (aws configure); none found", file=sys.stderr)
        return 2
    if mode == "fallback":
        use_fallback_mode()
    # Exercise authenticated refinement without ever writing evaluation data to AWS.
    saved_cases = {}
    def save_case(cid, res):
        saved_cases[cid] = dict(res)
        return True
    def owned_case(cid, token):
        res = saved_cases.get(cid)
        return res if res and res["case_token"] == token else None
    handlers._save_case = save_case
    handlers._owned_case = owned_case

    cases = json.loads(CASES.read_text(encoding="utf-8"))["cases"]
    if args.only:
        keep = set(args.only.split(","))
        cases = [c for c in cases if c["id"] in keep]

    rows, lat1, lat2 = [], [], []
    for c in cases:
        res1, ms1 = draft({"transcript": c["transcript"], "language": c["language"]})
        ans = answers_for(c, res1)
        res2, ms2 = draft({"transcript": c["transcript"], "language": c["language"], "answers": ans,
                          "case_id": res1["case_id"], "case_token": res1["case_token"]})
        lat1.append(ms1)
        lat2.append(ms2)
        got = res1["category_id"]
        rows.append({
            "id": c["id"], "language": c["language"], "expected": c["expected_category"], "also_ok": c.get("also_ok", []),
            "got": got, "strict": got == c["expected_category"],
            "lenient": got == c["expected_category"] or got in c.get("also_ok", []),
            "urgent_ok": bool(res1.get("urgent")) == c["urgent"], "urgent_expected": c["urgent"],
            "complete_turn1": complete(res1), "complete_turn2": complete(res2),
            "fill_turn1": fill_rate(res1), "fill_turn2": fill_rate(res2),
            "model_fallback": bool(res1.get("fallback")) or bool(res2.get("fallback")),
            "ms_turn1": round(ms1, 1), "ms_turn2": round(ms2, 1),
            "missing_questions": res1.get("missing_questions"), "answers": ans,
            "letter_turn2": res2.get("letter"), "complaint_en_turn2": res2.get("complaint_en"),
        })

    n = len(rows)
    if not n:
        print("no cases")
        return 1
    strict = sum(r["strict"] for r in rows)
    lenient = sum(r["lenient"] for r in rows)
    urgent_rows = [r for r in rows if r["urgent_expected"]]
    print(f"Shikayat Saathi eval · mode={mode} · {n} cases · {datetime.now():%Y-%m-%d %H:%M}")
    if mode == "bedrock":
        print(f"  model id {routing.model_id()} in {handlers.BEDROCK_REGION}; cases where the app fell back: {sum(r['model_fallback'] for r in rows)}")
    print()
    print(f"Right authority (strict)   {pct(strict, n)}")
    print(f"Right authority (lenient)  {pct(lenient, n)}")
    print(f"Urgent flag correct        {pct(sum(r['urgent_ok'] for r in rows), n)}  (urgent cases flagged: {pct(sum(r['urgent_ok'] for r in urgent_rows), len(urgent_rows))})")
    print(f"Complete after turn 1      {pct(sum(r['complete_turn1'] for r in rows), n)}  · detail fill {100 * statistics.mean(r['fill_turn1'] for r in rows):.0f}%")
    print(f"Complete after follow-ups  {pct(sum(r['complete_turn2'] for r in rows), n)}  · detail fill {100 * statistics.mean(r['fill_turn2'] for r in rows):.0f}%")
    print(f"Latency turn 1             {ms_summary(lat1)}")
    print(f"Latency turn 2             {ms_summary(lat2)}")
    print()
    by_lang = defaultdict(list)
    for r in rows:
        by_lang[r["language"]].append(r)
    print("By language (strict / lenient / complete after follow-ups)")
    for lang in sorted(by_lang):
        rs = by_lang[lang]
        print(f"  {lang}  {pct(sum(r['strict'] for r in rs), len(rs)):>12}  {pct(sum(r['lenient'] for r in rs), len(rs)):>12}  {pct(sum(r['complete_turn2'] for r in rs), len(rs)):>12}")
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["expected"]].append(r)
    print()
    print("By category (strict)")
    for cat in sorted(by_cat):
        rs = by_cat[cat]
        print(f"  {cat:<22} {pct(sum(r['strict'] for r in rs), len(rs))}")
    misses = [r for r in rows if not r["lenient"]]
    if misses:
        print()
        print("Wrong authority")
        for r in misses:
            print(f"  {r['id']:<20} expected {r['expected']:<20} got {r['got']}")

    out_dir = ROOT / "eval-results"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"{mode}-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps({"mode": mode, "model_id": routing.model_id() if mode == "bedrock" else None,
                               "when": datetime.now().isoformat(timespec="seconds"), "python": sys.version.split()[0],
                               "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print(f"Per-case output: {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
