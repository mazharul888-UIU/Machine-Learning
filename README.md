# PanicShield AI

Stage 1 is a local Streamlit interface for a university project about suspicious banking SMS. The four result cards deliberately say **Not ready yet**. This version makes no predictions and reads no dataset.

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

## Project layout

- `app.py`: single page interface.
- `src/panicshield/analyze.py`: the one `analyze()` entry point used by the app.
- `src/panicshield/normalize.py`, `model.py`, `rules.py`, `claims.py`, `context.py`: future components, currently explicit placeholders.
- `scripts/train.py` and `scripts/evaluate.py`: future command entry points.
- `data/reference/`: existing starter datasets, kept private and unused in Stage 1.
- `data/curated/`: future reviewed bank notices.
- `data/examples/`: existing starter examples; the Stage 1 picker uses three fictional messages embedded in the app.
- `models/`, `reports/`, `docs/`, `tests/`: artifacts, documentation and tests.

The earlier `src/analysis.py` and `src/config.py` remain in the folder for preservation, but the current app imports only `src/panicshield/analyze.py`.

## Privacy and scope

Remove OTPs, PINs and account numbers before entering text. Messages remain in the Streamlit session and are not logged, saved or transmitted by the application. The app cannot verify who sent a message or guarantee that it is safe. Dataset preparation, model training and evaluation belong to later stages.
