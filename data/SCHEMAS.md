# Local evidence records

Keep real evidence CSVs under `data/curated/`, where they are excluded from Git. The app reads CSV files offline and does not fetch URLs. The collected official-source candidates are documented in [the evidence register](../docs/EVIDENCE_REGISTER.md). No row is human-approved yet, so Standard mode reports insufficient evidence.

## Bank notices

File: `data/curated/notices.csv`

Columns: `notice_id,event_id,bank,service,published_at,valid_from,valid_until,status,summary,source_type,source_url,reviewed`

- Use `paused` or `operational` for `status`.
- Use `bank_official` for `source_type` and `1` for `reviewed` only after a human has checked the original first-party notice.
- Provide a source URL and complete ISO 8601 timestamps with offsets, such as `2026-01-10T09:00:00+06:00`.
- Preserve the source's precision for incomplete candidates (date-only or offset missing), keep `reviewed=0`, and leave genuinely unknown fields empty. Such rows are ineligible. Never invent a time or treat the retrieval time as publication.
- The notice applies only if `published_at <= received_at` and `valid_from <= received_at < valid_until`, with an exact bank and service match.
- Conflicting eligible statuses yield `Unclear`. A matching outage does not authenticate the message sender.

The original SQLite notice summaries are background references. They are not used as proof because they lack complete first-party timing and review.

## Reported security events

File: `data/curated/security_events.csv`

Columns: `event_id,bank,service,published_at,valid_from,valid_until,summary,source_type,source_url,reviewed`

- Standard mode accepts only reviewed `bank_official` or `security_authority` records with a source URL and complete timing.
- An event record gives context only. It does not establish that an SMS is fraudulent or genuine.
- Missing records mean `Insufficient evidence`, not that no event occurred.

Demo mode reads only `data/examples/demo_notices.csv` and `data/examples/demo_security_events.csv`. Both contain fictional records marked `synthetic`; their dates and bank names do not describe real events.
