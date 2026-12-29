# PanicShield AI

PanicShield reviews bank and SIM-related SMS locally in English, Bangla and Banglish. The English word TF-IDF and logistic regression classifier achieved **97.47% accuracy and 92.57% smishing F1** on 2,092 test messages. [Results and limitations](docs/PROJECT_REPORT.md)

Paste the redacted SMS, choose **Bank** or **Mobile operator**, and select **Analyze**. The claimed sender name and receipt date and time are optional. The model uses the SMS text. A link alone prompts for the surrounding message because the model masks addresses.

The app combines the classifier with rules for SIM scams, large payout offers and requests for secrets. A payment message that warns against sharing an OTP and matches the expected format can display **Payment OTP notice**. Additional instructions or links prevent that match. A borderline model score displays **Needs review** with verification guidance. The reported holdout accuracy measures the classifier at its original 0.50 decision threshold. The sender remains unverified.

## Run on Windows PowerShell

Install Python 3.12, then from this folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If `py -3.12` does not recognize a newly installed Python on Windows, create the environment with `& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv` instead. This was needed on the development machine.

Open the localhost address printed by Streamlit. The configuration binds to `127.0.0.1` and disables Streamlit usage telemetry. After installation, the app itself requires no network access.

The repository includes code and aggregate reports. Datasets and trained models stay local. To enable predictions in a fresh clone, follow the [English training steps](#reproducing-the-7030-experiment) and the [multilingual setup](data/MULTILINGUAL.md). Until the required model is available, the app displays **Not ready yet**.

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

## Learning the training process

The [Bengali preprocessing notebook](PanicShield_Preprocessing.ipynb) uses fictional SMS examples and shows aggregate project counts when run locally. You can open it in Colab without uploading the dataset.

The [training walkthrough](training_walkthrough.py) uses the local CSV files and saved splits to compare word and character TF-IDF across five folds. It fits the selected classifier in memory. From the project root, run `python training_walkthrough.py english` or `python training_walkthrough.py multilingual` inside the virtual environment.

## Reproducing the 70/30 experiment

The app now also loads a separate Bangla, Banglish and mixed SMS classifier. Its 1,581-message holdout accuracy was 96.90%. See [multilingual data, results and limitations](data/MULTILINGUAL.md). The English experiment below uses its own dataset and model.

Use a fresh workspace with the private reference CSV. The split keeps the original 1,048 test messages and expands the holdout to 2,092. It groups similar templates and assigns the remaining 4,882 messages to five stratified folds. The experiment compares two baselines and two TF-IDF classifiers at threshold 0.5. The selected model is refitted on the full training partition.

```powershell
.\.venv\Scripts\python.exe -m scripts.split_data
.\.venv\Scripts\python.exe -m scripts.train
```

The app loads the resulting local artifact and manifest on the next analysis. Only use files generated in this workspace. A joblib file can execute code when loaded. Hash checks detect accidental changes and require a trusted manifest.

The completed run is frozen. For a fresh experiment, review `reports/validation.json` before running `python -m scripts.evaluate freeze` and then `python -m scripts.evaluate final` once. The command verifies the code, dependencies, data, split, validation report and model hashes. It reserves `reports/final_evaluation.json` before scoring. On macOS and Linux use `.venv/bin/python` for these commands. Archive existing run outputs before reproducing a run.

## Rule and evidence checks

`src/panicshield/rules.py` identifies an explicit request to share an OTP, PIN or password separately from a warning never to share one. `claims.py` extracts one clear claim about a supported service and its availability; ambiguous or conflicting wording yields `Unclear`. `context.py` compares that claim with a dated notice only when bank, service, publication time and validity interval match. A supported outage can still appear in a fraudulent message and never verifies the sender.

The app uses Standard mode and reads eligible reviewed local evidence from `data/curated/`. The local collection contains six service records and five security/advisory records awaiting human review. The backend supports fictional records for software checks under `data/examples/`. See [data/SCHEMAS.md](data/SCHEMAS.md) and [the source register](docs/EVIDENCE_REGISTER.md).

The interface keeps user text in its active session. It does not log, save or transmit messages or activate links from them. A missing or incompatible local model yields **Not ready yet**.

## Project layout

- `app.py`: single page interface.
- `src/panicshield/analyze.py`: the one `analyze()` entry point used by the app.
- `src/panicshield/normalize.py`: shared text cleaning. `rules.py`, `claims.py`, and `context.py` implement offline checks. `model.py` loads the local classifier when available.
- `scripts/audit_data.py`: local aggregate data audit and optional grouped split creation.
- `scripts/train.py` and `scripts/evaluate.py`: explicit training, freeze and final evaluation commands.
- `data/reference/`: existing starter datasets, kept private and audited structurally.
- `data/curated/`: local official-source candidate records awaiting review, CSVs excluded from Git.
- `data/examples/`: fictional records for offline rule and context checks.
- `models/`, `reports/`, `docs/`, `tests/`: artifacts, documentation and tests.

The earlier `src/analysis.py` and `src/config.py` remain in the folder for preservation, but the current app imports only `src/panicshield/analyze.py`.

## Academic materials

- [Project report](docs/PROJECT_REPORT.md) includes the completed experiment. The [PDF](docs/PanicShield_Project_Report.pdf) is the earlier pre-training edition.
- [Architecture diagram](docs/ARCHITECTURE.md) shows the offline training pipeline and application data flow.
- [Presentation](docs/PRESENTATION.html) ([PDF](docs/PanicShield_Presentation.pdf)) covers the pre-training design. Open in a browser and use the arrow keys or navigation buttons.
- [Evidence register](docs/EVIDENCE_REGISTER.md): source links, precise dates, scope and outstanding review decisions.
- [Demo script](docs/DEMO_SCRIPT.md): short fictional walkthrough.

## Privacy and scope

Remove OTPs, PINs and account numbers before entering text. Messages remain in the Streamlit session and are not logged, saved or transmitted by the application. The app cannot verify who sent a message or guarantee that it is safe. Human evidence approval remains pending.
