# Submission checklist — Round 1 due 30 Nov 2026, 23:59 IST (Team Leader submits)

Competition ID `AWS-FA84D74264CD` · Team `TM-92C24CF34FD` · Contact siddhi@techfest.org (queries only via the portal's Doubt section)

## Before 27 Nov (recommended)
- [ ] Every member: AWS Builder Center profile + SheerID student verification (unlocks Skill Builder, $30 credits, cert voucher). Note each **Builder Center alias** — the submission form asks for it.
- [ ] One AWS account for the team (Free Tier). Check Bedrock access for Amazon Nova Lite (us-east-1); see the deployment guide. Set a budget alert ($5).

## Build / deploy
- [x] Local reliability checks: 55 offline tests; browser follow-ups retain earlier answers; case access requires tokens.
- [x] Updated fallback development run: 58/60, all eight urgent cases flagged (tuned on the same set; not independent accuracy).
- [x] Held-out routing check: 17/24 on new synthetic sentences (keyword routing only).
- [x] Deployment handoff written in `docs/DEPLOY-STEPS.md`; requires the team account and approval.
- [ ] `./scripts/deploy.sh` → note `SiteUrl` (must stay live through Demo Day 17 Dec — do not delete the stack).
- [ ] Test on a real phone over mobile data: mic permission, Hindi voice, Marathi/Tamil voice, typed English, copy, print, share, Listen.
- [ ] Run the 60-case accuracy set against Bedrock (`scripts/run_eval.py --mode bedrock`, see `docs/EVAL.md`) and put the numbers in the idea brief and video. Offline fallback baseline is already measured.

## Google Drive folder (single folder, "anyone with the link can view")
- [x] `IdeaBrief.pdf` exported and visually checked locally; live URL/results still pending.
- [x] `BuildSummary.pdf` exported and visually checked locally; live results still pending.
- [ ] `PrototypeURL.txt` — the live CloudFront URL (+ API URL)
- [ ] `Repository.txt` — GitHub link (make the repo public before submitting)
- [ ] `Demo.mp4` (< 3 min) — or an unlisted YouTube link in a .txt
- [ ] Paste the folder link into the **Submission Link** field on techfest.org; also paste Builder Center alias, idea and live URL where the form asks.

## Repo hygiene
- [ ] No AWS keys anywhere (`git grep -i "AKIA"`), `samconfig.toml` ignored.
- [ ] README setup works from a clean clone.
