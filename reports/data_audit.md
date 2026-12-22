# PanicShield data audit

Aggregate structural checks only. No test message text or test model metrics are shown.

Split origin: provided by CSV. The all-row split totals include 433 rows excluded from the binary task.

## Source

```json
{
  "format": "CSV (UTF-8 with optional BOM)",
  "canonical": "data\\reference\\PanicShield.csv",
  "sha256": "f2709337c9316c7a070a4888f133608071053fba81fb0419bbe1c207af36479b",
  "sqlite_cross_check": {
    "status": "match",
    "csv_only_rows": 0,
    "sqlite_only_rows": 0
  }
}
```

## Labels

```json
{
  "normal": 5424,
  "promo": 428,
  "smishing": 1122,
  "spam": 433
}
```

## Splits (all rows)

```json
{
  "test": 1114,
  "train": 5155,
  "validation": 1138
}
```

## Binary task

```json
{
  "positive": "smishing",
  "negative": [
    "normal",
    "ham",
    "promo"
  ],
  "excluded": [
    "spam",
    "general spam"
  ],
  "row_count": 6974,
  "split_counts": {
    "test": 1048,
    "train": 4854,
    "validation": 1072
  }
}
```

## Sources

```json
{
  "MS22": 5721,
  "SI": 1686
}
```

## Missing fields

```json
{
  "message_id": 0,
  "text": 0,
  "label": 0,
  "split": 0,
  "source_id": 0,
  "source_row": 0
}
```

## Duplicate IDs

```json
{
  "extra_rows": 0,
  "id_groups": 0
}
```

## Cross-split overlap

```json
{
  "exact_text_pairs": 0,
  "normalized_template_pairs": 0,
  "near_duplicate_distinct_template_pairs": 128,
  "near_duplicate_message_pairs": 144,
  "method": "Canonical text uses shared normalization and punctuation folding. Near pairs are heuristic SimHash candidates (Hamming <= 7, length ratio >= .75) confirmed by SequenceMatcher >= .90; identical canonical templates are counted separately."
}
```

## Columns

`message_id`, `text`, `label`, `split`, `source_id`, `source_row`

## Warnings

- None for the expected reference counts and mapping.

## Cautions

- Likely near-duplicate text crosses the supplied splits. Existing split was preserved; review leakage risk before model selection.

## Limits

Near-duplicate detection is a heuristic and may miss some paraphrases. Overlap counts describe data structure, not model performance.
