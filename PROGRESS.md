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

## Official evidence and academic materials

- Collected six service records from four historical notice windows (HSBC Vietnam and Monzo), plus five security or awareness records (BGD e-GOV CIRT and Bank DKI). Cross-checked their official source publications, dates and scope. Two Monzo service records contain complete timing and await student approval. Other records have incomplete timing or applicability and remain background candidates. All 11 records retain `reviewed=0`.
- Stored the real-source CSVs locally under `data/curated/`; documented provenance, scope and review requirements in `docs/EVIDENCE_REGISTER.md`. The app has no eligible real records until a human approves a qualifying row.
- Prepared `docs/PROJECT_REPORT.md`, `docs/ARCHITECTURE.md`, and the standalone 11-slide `docs/PRESENTATION.html` for the university project, with PDF copies of the report and slides. The report and slides have explicit pending model results.
- This update did not train, evaluate or behaviorally test the model or application.

## 70/30 experiment, 28 December 2026

- Grouped 6,974 SMS into 4,882 training and 2,092 test records. The original 1,048 test messages stayed in the holdout. The split and trained artifacts are local under `models/`.
- Selected word TF-IDF with balanced logistic regression by five-fold mean F1 of 91.37%. The character model reached 91.04%.
- Froze the selected model and evaluated once. Test accuracy was 97.47%, precision 87.77%, recall 97.92% and F1 92.57%. The classifier missed 7 smishing messages and flagged 46 negative examples.
- All 24 software tests passed. The trained model loaded in Streamlit and the fictional secret request retained its warning alongside a supported outage claim.
- The [current report](docs/PROJECT_REPORT.md) records the results and limits. Standard mode still needs human approval of qualifying evidence.

## Multilingual experiment, 29 December 2026

The separate Bangla, Banglish and mixed model used 3,689 training and 1,581 test records. Five-fold validation selected word TF-IDF and logistic regression. The held-out accuracy was 96.90% and smishing F1 was 96.19%. The app uses script and vocabulary cues to select the language model. See [the multilingual results](data/MULTILINGUAL.md) for the routing limitation.

## SMS interface and payment notices, 29 December 2026

- Simplified the page to a single result with optional bank or mobile operator details and receipt time. Added rules for SIM requests and large payout offers.
- Added a payment OTP notice for messages that explicitly warn against sharing a code and match the payment format. Extra links and disclosure requests prevent the match.
- Verified the interface with 43 passing software tests. The reported holdout scores measure the classifiers before the interface applies its rules.

## Borderline predictions, 30 December 2026

- Inspected grouped training-fold errors. A higher hard threshold reduced false warnings but also missed more smishing. Lower logistic regression regularization strength worsened both models' validation results.
- The interface now labels positive scores from 0.50 to below 0.70 in English, or below 0.60 in the multilingual model, as **Needs review** and advises independent verification. This changes presentation, not the frozen classifier or its reported accuracy.
- On grouped training folds, the English review band contained 74 normal and 50 smishing SMS. The multilingual band contained 31 normal and 62 smishing SMS. These messages remain cautions rather than safety confirmations.
- The software suite passed 44 checks.
