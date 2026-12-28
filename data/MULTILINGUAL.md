# Bangla and Banglish SMS collection

The local files under `data/private/multilingual/` come from Shariul Islam's [Bengali SMS Smishing Dataset](https://huggingface.co/datasets/shariul-islam/bengali-sms-smishing-dataset), revision `9d7c131cc63187c54dfd069d8070776c82f0be45`. The source lists an MIT license. The [research thesis](https://doi.org/10.60867/00000158) describes machine translation and synthetic generation. Treat these as research examples with source labels.

| File | Normal | Promo | Smishing | Total |
| --- | ---: | ---: | ---: | ---: |
| bangla.csv | 644 | 439 | 707 | 1,790 |
| banglish.csv | 650 | 443 | 708 | 1,801 |
| mixed.csv | 593 | 398 | 688 | 1,679 |
| Total | 1,887 | 1,280 | 2,103 | 5,270 |

The collector preserves source language and split. It maps `smish` to `smishing` and uses the original split and one-based row index for identifiers. The source's 1,735 English records were excluded because the reference collection already uses an English subset. All 5,270 imported IDs are unique. The local summary contains split counts and file hashes.

Run `python -m scripts.collect_multilingual` from the project root with the virtual environment active to collect the files in a fresh workspace. The script reads only the three published Parquet files. The private CSVs contain raw text, including potentially unsafe links. Treat them as untrusted data.

## Local 70/30 experiment

The multilingual model uses 3,689 training records and 1,581 test records. All 1,054 original test records stayed in the holdout. A seed of 42 fixed the split. The grouping step kept each of 4,870 text template groups in one partition and one fold. Similarity matching can miss translations and paraphrases.

Five-fold cross-validation selected word TF-IDF with balanced logistic regression at threshold 0.50. Its mean fold F1 was 96.02%, compared with 95.72% for character TF-IDF. The vocabulary was fitted separately on the training rows of each fold. The final classifier was fitted on all 3,689 training rows.

| Test subset | SMS | Accuracy | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bangla | 537 | 96.28% | 92.86% | 98.11% | 95.41% |
| Banglish | 540 | 97.96% | 96.74% | 98.11% | 97.42% |
| Mixed | 504 | 96.43% | 93.12% | 98.54% | 95.75% |
| Overall | 1,581 | 96.90% | 94.22% | 98.25% | 96.19% |

The model correctly flagged 619 smishing messages, missed 11 and flagged 38 normal or promotional messages. The [validation report](../reports/multilingual_validation.json) and [test report](../reports/multilingual_test.json) contain the detailed counts.

These scores measure the multilingual classifier on the source labels. The app selects a classifier using Bengali script and common Banglish words. The automatic check recognized 958 of 1,261 Banglish training messages. The remaining 303 would use the English classifier. Real-world performance and the accuracy of the complete app remain unmeasured.

To inspect the saved results and recompute validation locally, run `python -m scripts.check_accuracy --multilingual`. For a fresh workspace with the collected CSVs, run `python -m scripts.train_multilingual split`, then `python -m scripts.train_multilingual train`, then `python -m scripts.train_multilingual test` once. The experiment stores local artifacts under `models/multilingual/`.
