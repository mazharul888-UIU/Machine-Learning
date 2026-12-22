# PanicShield AI • Student starter kit

This is a plan, source data, a tested baseline and acceptance cases. Codex will build the Streamlit application using the included implementation prompt. Unzip before opening the PanicShield folder. Keep the unpacked folder private.

## Start with Codex

1. Open this whole folder in Codex. Make sure you see data, docs and tools.
2. Paste the following instruction into Codex.

> Read PanicShield_Codex_Prompt.md and implement it in this folder. Run the training, validation checks and tests. Leave the final test set unscored for our Day 17 review.

3. Give one teammate responsibility for reproducing the output. Read docs/PanicShield_Roadmap.pdf together. Codex can finish software tasks early while the team reviews evidence and tests the app.
4. Keep a private copy of the original ZIP for recovery. Do not upload private messages or bank details.

## Reproduce the starter experiment yourself

Windows PowerShell from the unzipped PanicShield folder with Python 3.12 installed

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-pilot.txt
.\.venv\Scripts\python.exe tools\pilot.py
```

macOS or Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-pilot.txt
.venv/bin/python tools/pilot.py
```

The pilot prints a validation comparison and writes no user input, model or test prediction. Compare with reports/pilot.txt. The training step uses the word pairs in the text, not the row ID or source name. The baseline's 168 detections and 13 false alarms describe this validation set only. Keep the final test partition untouched during development.

## What is where

- docs/PanicShield_Roadmap.pdf gives daily tasks, owners and checks.
- docs/PanicShield_Sources.pdf traces both public datasets. The SQLite sources table includes detailed credit and terms.
- data/reference contains the same messages in CSV and SQLite. Count each message once.
- data/README.md explains the three collection templates and two fictional fixture files. The demo cases have service and cue expectations only. They cannot measure phishing performance.
- tools/pilot.py contains the exploratory model. requirements-pilot.txt pins the tested scikit-learn version.
- reports/pilot.txt contains the actual output. The test partition has only been checked for structure.
- PanicShield_Codex_Prompt.md is the complete build specification.
