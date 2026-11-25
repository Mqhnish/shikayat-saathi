# Knowledge base verification

`backend/app/knowledge/authorities.json` is the only place the app gets authorities, links, helplines and timelines from.
This file records how they were checked. Each category in the JSON carries its own `sources` (official pages each fact
was checked against) and `check` (what is still open). Neither field is shown to users.

## 25 Nov 2026: three categories added

Added because testers are likely to hit them and CLAUDE.md listed them as gaps. Each fact was read on the official
page below on 25 Nov 2026, from a network in India.

| Category | Fact | Source |
|---|---|---|
| traffic_challan | e-Challan portal `echallan.parivahan.gov.in` | Linked from MoRTH's parivahan.gov.in menu |
| traffic_challan | e-Challan technical helpdesk: helpdesk-echallan@gov.in | parivahan.gov.in/en/content/contact-us |
| traffic_challan | Virtual Courts lists state traffic departments; "Request to Contest" sends the case to a physical court with a date | vcourts.gov.in/virtualcourt/ and its help page (FAQ 2, 3, 7) |
| insurance | Bima Bharosa: register with the insurer, escalate to IRDAI; "attended to within 14 days" | bimabharosa.irdai.gov.in |
| insurance | IRDAI Grievance Call Centre: toll-free 155255 or 1800 4254 732, complaints@irdai.gov.in | bimabharosa.irdai.gov.in/Home/CallCenter |
| insurance | Ombudsman: complain to the insurer first; go to the Ombudsman if no reply in one month or you disagree, within one year | cioins.co.in (Council for Insurance Ombudsmen) |
| telecom | Two tiers: operator complaint centre, then its Appellate Authority; TRAI does not handle individual complaints | trai.gov.in FAQ "Complaint" Q1, Q6 |
| telecom | Docket number by SMS; faults 3 days, other complaints 7 days, billing 4 weeks | trai.gov.in FAQ "Redressal of Consumer Grievances" Q2, Q7; TCCR Regulations 2012 |
| telecom | Appeal within 30 days, no fee, also via toll-free 198; decided within 39 days | same FAQ, Q4–Q6 |
| telecom | Spam: 1909 or TRAI DND app, within 3 days of the message | trai.gov.in FAQ "UCC" Q2 |
| telecom | Sanchar Saathi (DoT): Chakshu for fraud calls/messages, block lost or stolen handsets | PIB release 2319087, 5 Oct 2026 |

Left out on purpose: the Ombudsman's money limit (cioins.co.in shows both ₹30 lakh and ₹50 lakh), and a telecom
complaint short code (TRAI's FAQ confirms 198 only for appeals).

### Still open for these three

- [ ] https://echallan.parivahan.gov.in/ refused the connection from this network; open it once on mobile data
- [ ] https://www.sancharsaathi.gov.in/ returned 403 to both curl and Chrome from this network; open it on mobile data
- [ ] TRAI notified the TCCR Fourth Amendment on 2 Nov 2026 (in force 30–90 days after publication). Re-check the
      telecom timelines once it is in force

## 17 Nov 2026: full pass

How: every authority, URL, helpline and timeline was checked against official government sources (ChatGPT deep research,
sources required to be .gov.in / .nic.in / regulator sites), then reviewed and applied by hand. The JSON was also fetched
from a machine outside India; most `.gov.in` hosts time out from there, so a timeout alone was not treated as a dead link.

### Corrected

| Category | Was | Now | Source |
|---|---|---|---|
| municipal_water | Jal Jeevan Mission helpline 1800-11-6666 | Removed. That number is the TB / hepatitis helpline | nvhcp.mohfw.gov.in |
| ration_pds | PDS helpline 1800-11-0001 | Removed. That number is PM Jan Dhan Yojana | PIB release 110242 |
| pension_welfare | PM-KISAN 155261 | Removed. DoT remapped 155261 to Bharat Vistaar on 13 Feb 2026 | DoT order, Feb 2026 |
| general_cpgrams | PAN 1800-180-1961 | Removed. That is the Income Tax Aaykar Sampark Kendra | incometaxindia.gov.in |
| general_cpgrams | CPGRAMS 30-day norm | 21 days; appeal within 30 days | pgportal.gov.in FAQ, DARPG 2025 |
| consumer | e-Daakhil (edaakhil.nic.in) | e-Jagriti (e-jagriti.gov.in); NCH reply window 30 days, not 15 | consumeraffairs.gov.in |
| municipal_garbage | Swachhata SLA 12–24 h; link sbmurban.org/swachhata-app (404) | 12 h for a missed pickup; link to sbmurban.org | Swachh City app book; SBM-U |
| scholarship, pension_welfare | pfms.nic.in | pfms.gov.in | pfms.gov.in |
| rti | RTI Online "central and many states" | Central government offices only; state fees differ | rtionline.gov.in, DoPT FAQ |
| police | FIR "immediately"; lost item = NCR | Up to 14-day preliminary inquiry for some offences (BNSS 173(3)); lost-item report is not an FIR | BNSS text (NCRB) |
| cybercrime | 1930 "freezes the money trail" | Faster reports improve the chance of holding funds; not guaranteed | MHA / PIB |
| banking | Ombudsman "after 30 days"; T+1 to T+5 | 30 days, file within 90 days of last reply; UPI T+1, ATM T+5, ₹100/day after | RBI TAT circular, RBI 2026 FAQ |
| college_campus | Institute 15 days; UGC/AICTE 30–60 days | SGRC about 15 days; UGC Ombudsperson aims for 30; regulator range removed (unsourced) | UGC regulations, AICTE handbook |
| electricity | DISCOM 15–30 days (unsourced) | CGRF 30 days, max 45 (Rights of Consumers Rules 2020) | powermin.gov.in |
| ration_pds | Card issuance 30 days | Within one month (TPDS Control Order 4(14)) | dfpd.gov.in |
| railways | Rail Madad "all grievances"; DRM addressee | Journey complaints; TDR via IRCTC; Addl. DRM (Public Grievances) | indianrailways.gov.in |
| several | 3–7 days, 24–48 h, 24–72 h, 1–3 months, 2–6 weeks, 90 days | Replaced with "no national deadline; the citizen charter sets it" | none found |

Addressees were adjusted where a source named a different officer (roads, railways, ration, pensions, college, electricity).

### Still open: needs someone on an Indian network

Open each link and confirm it loads and has a complaint / status function:

- [ ] https://e-jagriti.gov.in/
- [ ] https://grievance.aicte-india.org/ (did not load from anywhere; if dead, link the AICTE page with the grievance form)
- [ ] https://cybercrime.gov.in/
- [ ] https://cms.rbi.org.in/
- [ ] https://pfms.gov.in/
- [ ] https://pmkisan.gov.in/
- [ ] https://nfsa.gov.in/portal/State_UT_Portals
- [ ] https://cvc.gov.in/
- [ ] https://scholarships.gov.in/
- [ ] https://consumerhelpline.gov.in/
- [ ] Call 139 once and note whether it is charged (label no longer says free)

Loaded fine from outside India on 17 Nov: pgportal.gov.in, samadhaan.ugc.ac.in, antiragging.in, uidai.gov.in, sbmurban.org,
railmadad (via ChatGPT), rtionline.gov.in (via ChatGPT).

Re-run this whole pass before Demo Day (17 Dec 2026).
