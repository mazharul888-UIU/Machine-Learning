# Repository guidance

- Stage 1 covers project structure and interface only. Do not train or evaluate models unless the user explicitly requests a later stage.
- Keep `data/reference/` and the existing starter files unchanged. Do not commit datasets, generated models or the virtual environment.
- Use Python 3.12 and the pinned versions in `requirements.txt`.
- The app calls `src/panicshield/analyze.py` only. Until implemented, analysis returns explicit "Not ready yet" statuses.
- Keep user message text in session memory only. No logging, network calls, external APIs or rendered message HTML.
- Do not use demo messages as evidence of real detection performance.
