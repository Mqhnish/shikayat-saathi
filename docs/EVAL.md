# Evaluation: does it pick the right desk, and is the complaint complete?

The idea brief promises three numbers: right-authority accuracy, completeness after follow-up questions, and time to
a finished complaint. This file says how we measure them, and what we have measured so far.

## The test set

`backend/tests/eval_cases.json` holds 60 labelled transcripts:

| Language | Cases |
|---|---|
| Hindi (Devanagari, with the English words people mix in) | 19 |
| Indian English | 19 |
| Tamil | 12 |
| Marathi | 10 |

All 19 knowledge-base categories are covered, at least three cases each (five for cyber fraud, four for electricity).
Eight cases are urgent (cyber fraud and police). Six are there to trip the router on purpose:

- a fake "your electricity will be cut tonight" call where money was lost: this is cyber fraud, not a DISCOM complaint
- a failed UPI transfer to a shopkeeper: the bank and RBI Ombudsman, not the cyber-crime portal
- an RTI request that mentions a road, and another that mentions a ration card
- a live wire on the road, and loan-recovery threats. For both, a second category is also accepted (`also_ok`)

Each case is labelled with the category that owns the problem, any other category a reasonable official would also
accept, and `said`: the required details (from the KB) the person already mentioned.

The transcripts were written for this eval to sound like people talking: unpunctuated, code-mixed,
sometimes vague. They are not real speech-recognition output, and a single annotator labelled them. The Marathi and Tamil lines
still need a native speaker to check them. Once the app is live, we'll add real transcripts from the phone tests.

## How a case is run

`scripts/run_eval.py` sends each case through the real `/draft` handler (`backend/app/handlers.py`) twice, the way the
app does:

1. Turn 1: the transcript, plus the language a speech recogniser would report.
2. Turn 2: the same transcript plus answers to the follow-up questions. A simulated person answers every
   question that matches a required detail, and also gives any required detail they hadn't said. The answers are dummy
   values. All we check is whether they end up in the letter.

What it reports:

- Right authority: the routed category equals the label (strict), or is in `also_ok` (lenient).
- Urgent flag: the result's `urgent` flag matches the KB entry for the right category.
- Complete: every line in the letter's Details block has a value, after turn 1 and after turn 2.
- Latency: wall time of each `/draft` call on the machine running the script.

```bash
.venv/bin/python scripts/run_eval.py --mode fallback   # no AWS needed
.venv/bin/python scripts/run_eval.py --mode bedrock    # Bedrock Nova Lite + Translate; needs AWS credentials
```

Each run writes every case's output, including the letter, to `eval-results/` (git-ignored).

## Results

### Original offline baseline: measured 25 Nov 2026

Mode `fallback`: the app's degraded path with both Bedrock and Translate unavailable, so keyword routing sees the raw
transcript. Run on a MacBook, Python 3.14.7, with no AWS credentials. Two runs gave identical results.

| Metric | Result |
|---|---|
| Right authority, strict | 33/60 (55%) |
| Right authority, lenient | 34/60 (57%) |
| Urgent flag matches the KB | 55/60 (92%); urgent cases flagged 4/8 |
| Complete after turn 1 | 0/60 (0%) |
| Complete after follow-ups | 33/60 (55%) |
| Latency per `/draft` call | under 1 ms (local compute only; no network calls in this mode) |

| Language | Strict | Lenient |
|---|---|---|
| English | 17/19 (89%) | 18/19 (95%) |
| Hindi | 12/19 (63%) | 12/19 (63%) |
| Marathi | 2/10 (20%) | 2/10 (20%) |
| Tamil | 2/12 (17%) | 2/12 (17%) |

What the numbers say:

The keyword fallback works in English and falls apart in Marathi and Tamil. The KB keywords are English and Hindi
only, so with no translation a Tamil or Marathi transcript matches almost nothing and drops to CPGRAMS. Of the 26
misses, 22 went to CPGRAMS, and 18 of those were Marathi or Tamil. The Hindi misses come from everyday words the
keyword list lacks: कूड़ा rather than कचरा, चुरा rather than चोरी, रैगिंग written in Devanagari.

Half the urgent cases lose the "call 1930 / 112 first" step offline. The Marathi and Tamil fraud cases, the fake
electricity-bill call and the Hindi phone theft were not flagged. That is the main reason to keep Bedrock and
Translate healthy, and to add native-script cyber-fraud keywords before any others.

The trap cases caught the fallback, as we expected. The fake electricity-bill call went to electricity, the failed
UPI transfer to cyber crime, and the RTI request about a road to roads.

Turn-1 completeness is 0% because the fallback never pulls facts out of the transcript; it asks for every required
detail instead. After follow-ups, a complaint was complete in exactly the 33 cases that were routed right. A wrong
route asks about a different category's details, so the person's answers never fill the right ones.

The latency figure only shows that the fallback itself costs nothing. The number that matters needs Bedrock and
Translate.

This is the worst case: both AI services down at once. When only Bedrock fails on the live stack, the handler
first translates the transcript to English with Amazon Translate, so keyword routing sees English. We expect that
to sit much closer to the English row, but we haven't measured it yet.

The original run preceded keyword tuning. The following development run uses the same cases and must not be treated as independent accuracy evidence.

### Updated offline development run: 25 Nov 2026

Multilingual intent cues and word boundaries were tuned using this set; the rules that combine them were rewritten
afterwards (see the generalisation check below), with the same result on this set. This is a development result, not a held-out evaluation or live AWS result.

| Metric | Result |
|---|---|
| Right authority, strict / lenient | 58/60 (96.7%) / 58/60 (96.7%) |
| Urgent flag matches the KB | 60/60; all 8 urgent cases flagged |
| Complete after turn 1 / after follow-ups | 0/60 / 58/60 |
| English / Hindi / Marathi / Tamil, strict | 19/19 / 19/19 / 10/10 / 10/12 |
| Local handler median / p95 | turn 1 and turn 2: 0.6 ms / 0.7 ms; no network calls |

Re-run on 25 Nov 2026 after the scoring change: `eval-results/fallback-20261125-201959.json` (ignored local artifact).

Remaining misses: `streetlight-ta-1` and `roads-ta-1` route to CPGRAMS. Completeness checks only whether Details
lines have values; it does not establish factual accuracy or letter quality. The fallback still asks for facts
already present in the transcript. Native-speaker review and new unseen cases remain necessary.

The 55 offline tests pass, including three-turn answer retention, case-token authorization and expiry,
model-channel rejection, KB-controlled urgency and guidance, translation byte limits, and storage-failure handling.
The browser mock also retained a location after a later duration answer, with the same case ID. Neither test proves
real Bedrock, speech recognition, Polly or cloud deployment works. Eval cases use an in-memory store in both modes,
so the evaluator never persists dummy complaints to DynamoDB. The regression floor is now 58/60 on this development set.

### Generalisation check: 25 Nov 2026

Because the router was tuned on the 60 cases above, 58/60 says little about new complaints. Two small synthetic sets,
written after that tuning, check how it behaves on sentences it has not seen. Mode: keyword routing only
(`routing.keyword_route`), no Bedrock, no Translate.

| Router | 12 fresh sentences that tempt a wrong route | 24-case held-out set (`holdout_cases.json`) | 60-case development set |
|---|---|---|---|
| Original, before tuning (`7b9a021`) | 9/12 | 10/24 | 33/60 |
| Tuned with early-return rules (`4dff03f`) | 3/12 | 16/24 | 58/60 |
| Current, every signal scored (`67d745e`) | 11/12 | 17/24 | 58/60 |

The tuned router decided some routes on one word: any fraud word, "claim" near "bank", "recharge", a bare
"transfer", or the Tamil word for elderly people. One rule matched three words from a single eval transcript. That
sent "I raised a claim with my bank for the failed ATM withdrawal" to cyber crime and "transfer certificate" to
banking. The current router adds every signal to a score instead, and only naming the RTI Act decides the route on
its own. Eleven of the twelve sentences are now tests (`backend/tests/test_routing_generalisation.py`). The twelfth
(asking why a ration shop withholds wheat, phrased as a request for information) is ambiguous between RTI and ration,
so it is not a test.

The held-out set has six sentences per language and was written before the scoring change. Its misses were not tuned
on: an English LPG overcharge (went to electricity), Hindi drain cover and LIC maturity, a Marathi defective phone,
and Tamil water, electricity and ragging (all went to CPGRAMS). Without Translate, the keyword fallback still misses
everyday Tamil words. 24 sentences is a small sample: read 17/24 as "most routes right, several categories still
weak offline", not as a precise accuracy.

### Bedrock Nova Lite: not yet measured

This needs the deployed account (Bedrock access to Amazon Nova Lite in us-east-1). Fill in from
`run_eval.py --mode bedrock`:

| Metric | Target (idea brief) | Result |
|---|---|---|
| Right authority, strict | ≥ 90% | [to measure after deploy] |
| Right authority, lenient | | [to measure after deploy] |
| Urgent cases flagged | 8/8 | [to measure after deploy] |
| Complete after follow-ups | ≥ 85% | [to measure after deploy] |
| Latency per `/draft` call, median / p95 | | [to measure after deploy] |
| Mic to finished complaint, median (on a phone) | < 60 s | [to measure on the live URL] |
| Cases where the app fell back | 0 | [to measure after deploy] |

Run it from a laptop with the team's credentials; that gives model latency plus the network round trip. The
mic-to-complaint time also includes Transcribe, so measure it on the live URL with a phone. The app shows its own timing.

## Next

- Add real phone transcripts (Hindi, Marathi, Tamil, English) from the live app, and ask a native speaker to review
  the Marathi and Tamil cases.
- Write a new held-out set before any further keyword change; if a held-out sentence motivates a change, move it to the
  regression tests and replace it.
