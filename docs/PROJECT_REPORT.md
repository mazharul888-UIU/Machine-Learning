# PanicShield AI

## Crisis-Aware Financial Scam Detection

University machine learning project<br>
Research and implementation report, 28 December 2026

## Abstract

PanicShield AI reviews English banking SMS for phishing, requests for secrets and service availability claims. The project uses a local classifier alongside explicit safety rules and dated evidence checks. The audit confirmed 7,407 reference records. After excluding general spam, the experiment used 6,974 messages. Five-fold cross-validation on 4,882 training messages selected word TF-IDF with logistic regression. On the 2,092-message test set, the model identified 330 of 337 smishing messages and flagged 46 legitimate messages. Its accuracy was 97.47% and its smishing F1 was 92.57%. The test measures text classification. Evaluating the contribution of crisis context requires messages linked to documented incidents.

## 1. Introduction and problem statement

Smishing is phishing delivered through SMS. A message can imitate a familiar institution, manufacture an urgent problem, or request a credential. Actual service interruptions may make such messages more plausible. For example, the Bangladesh government incident response team reported the Error524 campaign in April 2026, describing attempts to impersonate services and obtain sensitive data. Its December 2026 awareness alert addressed financial-sector digital security and fraudulent communications [3, 4].

PanicShield's research question is whether an SMS review tool can make the interpretation of suspicious messages more informative by combining textual smishing indicators with the action requested in the message and the relevant service context at receipt time. Service availability is a different factual question from sender authentication. A message that accurately mentions a disruption can still request a secret. The prototype is designed to make that distinction visible to the user.

## 2. Objectives and scope

1. Build a reproducible binary SMS classifier using public English examples and a grouped 70/30 split.
2. Identify explicit requests to disclose OTPs, PINs and passwords using understandable rules that account for safety warnings.
3. Extract a stated service availability claim and compare it with reviewed bank notices matching the bank, service and receipt time.
4. Display eligible security-event context independently and provide clear limitations when records are missing.
5. Provide a responsive local interface that keeps redacted user messages in session memory and requires no account or network service at runtime.

The project covers suspicious message review. Its scope excludes server attack detection, live bank monitoring, sender identity verification and a guarantee of message safety. The application is a research prototype, not a replacement for official bank channels.

## 3. Dataset and preparation

The starter collection combines an SMS phishing dataset attributed to Sandhya Mishra and Devpriya Soni (MS22) and the English subset of a Bengali SMS smishing dataset attributed to shariul-islam (SI). The local provenance table records the respective CC BY 4.0 and MIT source terms [1, 2]. The source counts are 5,721 and 1,686. The exact adaptations, source row identifiers and licenses are retained in the reference SQLite and `docs/PanicShield_Sources.pdf`. The canonical CSV contains six fields: message_id, text, label, split, source_id and source_row.

| Original label | Rows | Binary mapping |
| --- | ---: | --- |
| Normal | 5,424 | 0 |
| Promotional | 428 | 0 |
| General spam | 433 | Excluded |
| Smishing | 1,122 | 1 |
| Total | 7,407 | 6,974 included |

General spam is excluded because its fraud status is ambiguous. Smishing represents 16.1% of the binary dataset (1,122 of 6,974). This class imbalance motivates precision, recall and F1 measurement in addition to a confusion matrix.

The original CSV includes 4,854 training, 1,072 validation and 1,048 test messages after spam exclusion. The [structural audit](../reports/data_audit.md) found zero missing fields, duplicate IDs or exact text matches across the supplied partitions. It flagged 144 likely near-duplicate pairs across all labels.

The 70/30 experiment kept all 1,048 original test messages in the test set and added 1,044 from the original development data. The starter pilot had already used the original training and validation partitions, so the expanded test set is only partly independent of that earlier work.

| Experiment partition | Normal and promo | Smishing | Total |
| --- | ---: | ---: | ---: |
| Training | 4,097 | 785 | 4,882 |
| Test | 1,755 | 337 | 2,092 |

The split grouped identical canonical text and linked similar templates using the audit's SimHash and sequence similarity criteria. A seed of 42 fixed the assignment. All 6,786 groups stayed within one partition and, for training groups, within one validation fold. The heuristic may miss some paraphrases.

The shared `normalize()` function masks recognized URLs, emails, phone numbers and secret values using `[URL]`, `[EMAIL]` and `[NUMBER]`. It normalizes whitespace and retains negation. The app asks users to redact personal details before entry because masking is heuristic. Both the classifier and the training script use the shared function. The rules and claim modules inspect original wording in memory.

## 4. System methodology

The prototype runs with Python 3.12, Streamlit and local files. A structural audit command reads the CSV and checks SQLite in read-only mode. The runtime application calls the single `analyze()` boundary, which coordinates the following components. See the [architecture diagram](ARCHITECTURE.md) for both training and runtime paths.

| Component | Method | Current state |
| --- | --- | --- |
| SMS phishing check | Word TF-IDF and logistic regression | Trained and integrated |
| Requested action | Deterministic expressions for secret types, requests and negation | Implemented and checked with fictional cases |
| Service claim | Controlled service vocabulary and state expressions, with abstention | Implemented and checked with fictional cases |
| Bank notices | Exact bank/service and timezone-aware interval comparison | Implemented, human evidence review pending |
| Reported events | Independent lookup against dated reviewed records | Implemented, human evidence review pending |
| Interface | Bank or mobile operator, optional receipt time, Analyze and Clear | Implemented |

A notice can be considered when its publication precedes or equals the receipt time, and its validity starts at or before receipt and ends strictly after receipt. Its bank and service must match the message context. Agreement yields Supported, an explicit opposing state yields Contradicted, and ambiguous or conflicting wording yields Unclear. Missing eligible evidence yields Insufficient evidence. In Standard mode the bank notice must be first-party and reviewed. Event records may also come from a reviewed security authority. Demo uses only explicitly fictional material.

The interface displays one verdict alongside any secret request or conflicting bank notice warning. A strict payment OTP format with a warning against sharing the code can produce a payment notice. The sender remains unverified. The [multilingual experiment](../data/MULTILINGUAL.md) reports separate results for Bangla, Banglish and mixed SMS.

## 5. Official evidence collection

The local evidence collection includes six service records representing four historical notice windows and five cybersecurity or awareness records. The [source register](EVIDENCE_REGISTER.md) documents the source, timing precision, scope and review decision for every row.

HSBC Vietnam has an official archive of scheduled interruptions to banking services [5]. Three historical maintenance windows were recorded, covering four service-level entries. The publications specify dates and maintenance intervals with local time offsets, but omit exact publication times. These entries remain ineligible for the strict timestamp comparison. Monzo's August 2024 incident updates explicitly report card and ATM functionality while its app operated in a backup mode [6]. Two service records use a bounded interval between the relevant update and the resolution update, with complete UTC timestamps. They await student sign-off.

The security collection includes Bangladesh CIRT advisories about Error524, Eid-related awareness, GoldFactory and financial-sector risks [3, 4, 7, 8]. An official Bank DKI recovery statement provides another historical example [9]. These records lack one or more of the specificity, precise interval, or bank attribution requirements needed by the application. They are valuable background material. No one of the five is eligible for an incident-specific Standard-mode result at this stage.

All collected rows currently have `reviewed=0`. A student reviewer must confirm source authenticity, timing and scope before approving a qualifying row. Missing fields remain unknown. The records have no demonstrated linkage to the SMS training corpus and are excluded from classifier features and performance claims. This prevents false correlations between unrelated messages and events.

## 6. Training and evaluation

The experiment used five stratified group folds within the training partition. Each fold fitted its vocabulary and classifier on four folds and predicted the remaining fold. Only message text entered the classifier. The two logistic regression models used balanced class weights, a fixed threshold of 0.50 and a maximum of 40,000 TF-IDF features. We selected by mean fold F1 and refitted the winning pipeline on all 4,882 training messages.

| Method | Precision | Recall | F1 across pooled predictions |
| --- | ---: | ---: | ---: |
| Constant negative | 0.00% | 0.00% | 0.00% |
| Masked token rule | 66.73% | 94.27% | 78.14% |
| Word TF-IDF, unigrams and bigrams | 86.46% | 96.82% | 91.35% |
| Character TF-IDF, 3 to 5 characters | 86.30% | 96.31% | 91.03% |

The mean fold F1 was 91.37% for words and 91.04% for characters. The difference between the mean and pooled F1 reflects the order of aggregation. Removing mask tokens raised pooled precision to 88.65% and reduced recall to 94.52%, with 43 misses instead of 25. Adding the secret request rule produced one extra false alarm and recovered none of the 25 misses. The rule still provides a direct warning about the requested action. [Cross-validation results](../reports/validation.json)

### Frozen test results

The local manifest recorded the model, data and split hashes, settings and package versions. The final evaluation scored the 2,092 test records once after freezing the configuration. [Final evaluation](../reports/final_evaluation.json)

| Measure | Cross-validation, pooled | Test |
| --- | ---: | ---: |
| Accuracy | 97.05% | 97.47% |
| Precision | 86.46% | 87.77% |
| Recall | 96.82% | 97.92% |
| Smishing F1 | 91.35% | 92.57% |

| Actual class | Predicted non-smishing | Predicted smishing |
| --- | ---: | ---: |
| Normal or promotional | 1,709 | 46 |
| Smishing | 7 | 330 |

The SI subset accounted for 36 of the 46 false alarms. Its precision was 83.10%, compared with 93.87% on MS22. The SI subset contained 305 negative examples and MS22 contained 1,450, giving false alarm rates of 11.80% and 0.69% respectively. This difference limits how confidently one can generalize the overall result to new sources.

## 7. Application demonstration

All 12 fictional backend cases matched their expected service and action outcomes. The [demo script](DEMO_SCRIPT.md) illustrates the current interface. The software tests cover payment notices, added disclosure requests, SIM warnings and clearing the result.

## 8. Limitations and conclusion

Rule-based extraction is limited to the implemented English wording and services. The label distribution is imbalanced and the audit identified potential cross-split template similarity. Official incident records may be incomplete, especially where publication time, geographic scope or restoration timing is unavailable. An absence of reviewed records cannot establish that an event did not occur. The app cannot determine sender authenticity or whether a bank's servers have been attacked. A source match alone cannot support a fraud classification.

The classifier identified most smishing messages in the expanded test set. The main error pattern was false alarms on the SI subset. Measuring whether contextual evidence improves detection requires independently labeled messages with receipt times and links to held-out incidents. Standard mode also requires student approval of qualifying evidence.

## References

1. Mishra, Sandhya, and Devpriya Soni. *SMS Phishing Dataset for Machine Learning and Pattern Recognition, V1*. 2022. [Dataset DOI](https://doi.org/10.17632/f45bkkt8pr.1). Attribution as recorded in the starter SQLite sources table.
2. Shariul-islam. *Bengali SMS Smishing Dataset*. [Dataset repository](https://huggingface.co/datasets/shariul-islam/bengali-sms-smishing-dataset). English subset used in the starter collection.
3. BGD e-GOV CIRT. *Global Error524 Smishing Campaign Targeting Multiple Sectors Including Bangladesh*. 13 April 2026. [Advisory](https://cirt.gov.bd/advisories/global-campaign-targeting-bd).
4. BGD e-GOV CIRT. *Situational Awareness December 2026*. 21 December 2026. [Alert](https://cirt.gov.bd/alerts/situational-awareness-december-2026).
5. HSBC Vietnam. *Service Maintenance Notices*. Entries dated 17 June 2025, 14 August 2025 and 4 June 2026. [Official archive](https://www.hsbc.com.vn/en-vn/ways-to-bank/maintenance-schedule/).
6. Monzo. *We're experiencing some issues at the moment*. 13 August 2024. [Official incident updates](https://monzo.statuspage.io/incidents/bqj8x61lhz7w) and [timestamped incident JSON](https://monzo.statuspage.io/api/v2/incidents/bqj8x61lhz7w.json).
7. BGD e-GOV CIRT. *Situational Awareness for Eid-ul-Adha Holidays 2026*. 24 May 2026. [Alert](https://www.cirt.gov.bd/alerts/situational-awareness-eid-ul-adha-2026).
8. BGD e-GOV CIRT. *GoldFactory / GoldPickaxe: Biometric-Stealing Mobile Banking Trojan Targeting e-KYC & Digital Identity Systems*. 21 July 2026. [Advisory](https://cirt.gov.bd/advisories/goldfactory-goldpickaxe-trojan).
9. Bank DKI (Bank Jakarta). *Regarding System Recovery During the Eid Holidays, Following is Bank DKI's Clarification*. 8 April 2025. [Press release](https://www.bankjakarta.co.id/tentang-kami/media/siaran-pers/c571506f-00eb-4b67-8754-2a16374e4c1c?title=Regarding+System+Recovery+During+the+Eid+Holidays%2C+Following+is+Bank+DKI%27s+Clarification).

Web evidence consulted 23 December 2026. The official-source summaries and source-specific applicability decisions are preserved in the evidence register.
