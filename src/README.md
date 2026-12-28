# Source modules

- `panicshield/analyze.py` is the application boundary used by the interface.
- `panicshield/normalize.py` is the shared cleaning function for app input and future training.
- `config.py` contains shared paths and constants.
- The model loader uses the local manifest. The rules, claims and context modules handle the other checks.

Training and evaluation are separate commands under scripts/. The app starts without a trained model.
