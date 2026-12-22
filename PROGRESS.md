# Progress

## Stage 1: structure and interface

- Created the `src/panicshield/` package with a single `analyze()` entry point and future module placeholders.
- Built a local one-page Streamlit interface with Standard and Demo modes, three fictional examples, optional context, Analyze and Clear, and four explicit placeholder result cards.
- Added a small interface smoke test and local app configuration with telemetry disabled.
- Created a Python 3.12 virtual environment and installed the pinned direct dependencies.
- On this Windows machine, `py -3.12` did not discover the new installation, so the environment was created with the installed Python 3.12 executable directly.
- Smoke test passed (`1 passed`); the local Streamlit server started and returned HTTP 200 at `http://127.0.0.1:8501/`.
- No dataset was loaded, no model was trained, and no data evaluation was run.
- Refreshed the interface with a clearer message-first layout, privacy guidance, a persistent Demo banner, optional details, and more legible result cards. The analysis statuses remain explicit placeholders.

## Next stage

Implement the ML training and evaluation pipeline after a separate request.

## Data preparation update

- Audited the canonical CSV and read-only SQLite message table: 7,407 rows; CSV and SQLite match; expected label and binary split counts match; no missing fields or duplicate IDs.
- Kept the provided split. Found 144 heuristic near-duplicate message pairs across splits (128 distinct normalized-template pairs); this is a structural caution for later model work, not a performance score.
- Added one shared `normalize()` function for the app path and future training, plus fictional-input tests.
- Added a conditional, seed-42 grouped split generator for a future CSV without a split column. It did not run on the current reference CSV.
- Training and final test evaluation remain pending.

## Offline analysis update

- Added explicit secret-request cues, service-status claim extraction, time-aware bank notice matching, and reported security-event context.
- Standard mode requires complete, locally reviewed official evidence. With no curated records, it returns insufficient evidence. Demo mode uses fictional notices and a fictional event under `data/examples/`.
- Connected the checks to `analyze()` and the four result cards. The phishing card remains unavailable until model training.
- Added evidence schemas and a demo script. Real notice/event review, model training, and behavioral checks for this new backend remain for later stages.
