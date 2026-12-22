# Data for PanicShield

## Original project files
Keep the two reference files unchanged. Use the CSV or the SQLite messages table, never both together as training records. Read docs/PanicShield_Sources.pdf and the SQLite sources and guide tables for attributions, licenses and cleaning. The source text is untrusted. Do not open links in messages. Treat any remaining personal details as private. Keep copies local. Check reuse terms before sharing the data.

## Example fixtures
All banks, times, summaries and messages under examples/ are fictional. Use them only to test application logic in a separate Demo mode. These cases have no true scam labels. They cannot measure real detection rates. They are visible during development. Do not train or select a threshold with them.

For each case give the predictor only bank, service, received_at and text. event_id groups examples for evaluation. Only the test harness may read expected_claim or expected_cue. Check current service state at the message time. A notice applies when published_at <= received_at and valid_from <= received_at < valid_until, with the correct bank and service. The start is inclusive and the end exclusive. Compare actual timestamps after timezone conversion. Supported means the service claim agrees with the notice. Contradicted means the notice explicitly states the opposite. Unclear covers missing evidence, ambiguous wording and conflicting notices. Keep requests to share secrets separate from ordinary safety warnings.

## Team collection templates
The header-only files in collection/ are for a future, separately reviewed study. Make private working copies outside Git. Leave fields unknown when evidence is lacking. Never invent dates, labels or a bank. Exclude incomplete rows from evaluation and flag them for review.

* notices.csv holds one row per dated bank notice. Save the institution, specific service, source URL, summary, publication time and explicit validity period. Use paused or operational. Store offset-aware ISO 8601 timestamps, for example 2026-01-10T09:00:00+06:00. Use bank_official for a first-party statement reviewed by the team and set reviewed to 1 only after checking it. Use news or unverified for other leads. Do not treat date-only reports, news or open-ended intervals as confirmation.
* cases.csv is for consented, redacted cases with known times only. Use a case ID, an event group, a reviewer code, consent_confirmed=1 and a label of smishing, non_smishing or unknown. Record an independent basis such as a confirmed institutional report or authenticated archived message. A notice match alone cannot establish a label. Keep unknowns out of classification metrics. Never store a working link from a suspicious SMS, an OTP, an account or a person's name, phone or email. Keep raw screenshots out of the repo.
* evidence.csv links each reviewed service claim to its evidence. Record the notice ID if available, supported/contradicted/unclear, the reason and a reviewer code. Use a second reviewer to resolve disagreements before scoring. When review is inconclusive, retain unclear. Do not feed these answers to the model.
* Group related cases and templates by incident. Reserve unseen incidents for later evaluation. The existing 7,407 messages cannot be linked to the three reference notices from their available metadata.
