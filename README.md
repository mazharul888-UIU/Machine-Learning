# PanicShield AI

PanicShield is a local Streamlit interface for a university project about suspicious banking SMS. Data auditing, text cleaning, secret-request rules, service-claim extraction, and offline evidence comparison are implemented. The phishing model has not been trained, so its card says **Not ready yet** and makes no prediction.

## Run on Windows PowerShell

Install Python 3.12, then from this folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If `py -3.12` does not recognize a newly installed Python on Windows, create the environment with `& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv` instead. This was needed on the development machine.

Open the localhost address printed by Streamlit. The configuration binds to `127.0.0.1` and disables Streamlit usage telemetry. After installation, the app itself requires no network access.

## Run on macOS or Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

To run the small interface smoke test: `python -m pytest tests/test_app.py -q` inside the virtual environment.

## Data audit and cleaning

Run `python -m scripts.audit_data` inside the virtual environment. It reads `data/reference/PanicShield.csv` as the canonical dataset, checks the SQLite message table read-only, and writes aggregate reports to `reports/data_audit.md` and `reports/data_audit.json`. It does not train a model, print test messages, or score the test partition.

The expected 7,407 rows contain 5,424 normal, 428 promo, 433 general spam, and 1,122 smishing. The binary task uses smishing as 1, normal/promo as 0, and excludes general spam. The supplied binary split is 4,854 train, 1,072 validation, and 1,048 test; the original split is preserved. If a future CSV has no split column, the audit command removes exact duplicate text, groups similar templates, assigns a seeded 70/15/15 grouped split, and saves a new CSV under `data/processed/` without changing the source.

`src/panicshield/normalize.py` is the shared cleaning function for future training and the app path. It preserves existing `[URL]`, `[EMAIL]`, and `[NUMBER]` markers, masks contact details and secret values, and keeps negation. Run the fictional-fixture checks with `python -m pytest -p no:cacheprovider tests -q`.

## Rule and evidence checks

`src/panicshield/rules.py` identifies an explicit request to share an OTP, PIN or password separately from a warning never to share one. `claims.py` extracts one clear claim about a supported service and its availability; ambiguous or conflicting wording yields `Unclear`. `context.py` compares that claim with a dated notice only when bank, service, publication time and validity interval match. A supported outage can still appear in a fraudulent message and never verifies the sender.

Standard mode reads only reviewed local first-party records from `data/curated/`; that folder is empty by default, so the app reports insufficient evidence. Demo mode uses only fictional files under `data/examples/` and displays a persistent banner. See [data/SCHEMAS.md](data/SCHEMAS.md) before collecting real notice or event records. The three original SQLite notice summaries are background references, not proof of live service status. There is no live feed, website scraping, external AI service or risk score.

The interface keeps user text in its active session. It does not log, save or transmit messages or activate links from them. The phishing card will remain unavailable until a separately requested training and evaluation phase.

## Project layout

- `app.py`: single page interface.
- `src/panicshield/analyze.py`: the one `analyze()` entry point used by the app.
- `src/panicshield/normalize.py`: shared text cleaning; `rules.py`, `claims.py`, and `context.py` implement transparent offline checks. `model.py` remains a placeholder.
- `scripts/audit_data.py`: local aggregate data audit and optional grouped split creation.
- `scripts/train.py` and `scripts/evaluate.py`: future command entry points.
- `data/reference/`: existing starter datasets, kept private and unused in Stage 1.
- `data/curated/`: future reviewed bank notices.
- `data/examples/`: existing starter examples; the Stage 1 picker uses three fictional messages embedded in the app.
- `models/`, `reports/`, `docs/`, `tests/`: artifacts, documentation and tests.

The earlier `src/analysis.py` and `src/config.py` remain in the folder for preservation, but the current app imports only `src/panicshield/analyze.py`.

## Privacy and scope

Remove OTPs, PINs and account numbers before entering text. Messages remain in the Streamlit session and are not logged, saved or transmitted by the application. The app cannot verify who sent a message or guarantee that it is safe. Dataset preparation, model training and evaluation belong to later stages.
