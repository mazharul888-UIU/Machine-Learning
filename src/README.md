# Source modules

- `panicshield/analyze.py` is the application boundary used by the interface.
- `panicshield/normalize.py` is the shared cleaning function for app input and future training.
- `config.py` contains shared paths and constants.
- Future modules will add model training, evaluation, safety rules, and notice matching.

Training and testing are intentionally not included in this first interface phase.
