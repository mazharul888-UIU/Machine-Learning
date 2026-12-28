# Official-source evidence register

Collected and checked against the issuing organizations' public material on 23 December 2026. The collection includes six service records from four historical notice windows and five security records. The historical bank examples span Vietnam and the UK since their first-party archives provide useful maintenance or incident details. Bangladesh's CIRT advisories provide local threat context. These records do not describe the current service state of a Bangladeshi bank.

All rows have `reviewed=0` until a student reviewer independently confirms the precise source and scope. Only records meeting every field requirement can become eligible for the application's Standard mode. The source checks in this register are complete for the material cited below. No publication timestamps, timezone offsets, bank names, or end times have been invented.

## Bank notices

Source H: [HSBC Vietnam service maintenance notices](https://www.hsbc.com.vn/en-vn/ways-to-bank/maintenance-schedule/). The page archives the publication date and scheduled windows in Vietnam time (UTC+07:00). Each row below is a service-level representation of an archived planned maintenance notice.

| Record | Published (date only) | Scheduled interval (UTC+07:00) | Service and stated status | Review decision |
| --- | --- | --- | --- | --- |
| RN01 | 2026-06-04 | Jun 6 23:00 to Jun 7 05:00 | Online banking, paused | Publication time missing |
| RN02 | 2026-06-04 | Jun 6 23:00 to Jun 7 05:00 | App unavailable, hence app login affected | Publication time missing |
| RN03 | 2025-08-14 | Aug 17 02:00 to 07:30 | Online banking, paused | Publication time missing |
| RN04 | 2025-06-17 | Jun 23 02:30 to 06:30 | All ATM services, including withdrawals, paused | Publication time missing |

The HSBC notices describe planned outages. Preserve their stated periods and publication dates. The exact publication instant is unavailable, so these rows cannot be used as timed evidence under the current schema even after a human has checked the source. They also do not prove the actual duration of an outage.

Source M: [Monzo incident report, 13 August 2024](https://monzo.statuspage.io/incidents/bqj8x61lhz7w), corroborated by [the bank's public incident JSON](https://monzo.statuspage.io/api/v2/incidents/bqj8x61lhz7w.json). Monzo describes its status page in its [2018 reliability report](https://monzo.com/blog/2018/07/25/monzo-reliability-report).

| Record | Publication timestamp (UTC) | Evidence interval (UTC) | Service and state | Review decision |
| --- | --- | --- | --- | --- |
| RN05 | 2024-08-13 11:55:23.379 | 11:55:23.379 to 12:37:25.743 | Card payments, operational | Timing and scope present, human sign-off pending |
| RN06 | 2024-08-13 11:55:23.379 | 11:55:23.379 to 12:37:25.743 | ATM withdrawals, operational | Timing and scope present, human sign-off pending |

The identified update at the first timestamp described the app's backup mode and confirmed card and cash withdrawal functionality. The next update at the second timestamp announced resolution. The interval is a conservative **reported-status window**, bounded by those two publication times. It does not assert an actual outage or recovery instant for unrelated services. In Asia/Dhaka the same window is 17:55:23.379 to 18:37:25.743 on 13 August 2024. These two records share the same incident identifier; do not count them as independent incidents.

## Reported security events and advisories

| Record | Issuing organization and publication as displayed | Reported scope | Evidence limitation |
| --- | --- | --- | --- |
| RE01 | BGD e-GOV CIRT, 13 Apr 2026 15:00 | Global Error524 SMS phishing campaign, including Bangladesh financial services | No named bank, exact validity period or explicit publication offset |
| RE02 | BGD e-GOV CIRT, 24 May 2026 15:00 | Eid-ul-Adha cyber awareness, including financial fraud lures | Sector guidance, no bank-specific interval or explicit offset |
| RE03 | BGD e-GOV CIRT, 21 Jul 2026 11:00 | GoldFactory campaign, mobile banking and identity systems | No specific Bangladeshi system compromise established, no exact end or explicit offset |
| RE04 | BGD e-GOV CIRT, 21 Dec 2026 16:44 | Sector-wide financial cybersecurity awareness | No particular bank outage, interval or explicit offset |
| RE05 | Bank DKI, 8 Apr 2025 | Protective recovery activated 29 Mar, with other-bank ATM service restored from 7 Apr | Retrospective, date-only, specific cross-network scope |

Primary sources:

- RE01: [Global Error524 smishing campaign](https://cirt.gov.bd/advisories/global-campaign-targeting-bd).
- RE02: [Situational awareness for Eid-ul-Adha holidays 2026](https://www.cirt.gov.bd/alerts/situational-awareness-eid-ul-adha-2026).
- RE03: [GoldFactory / GoldPickaxe advisory](https://cirt.gov.bd/advisories/goldfactory-goldpickaxe-trojan).
- RE04: [Situational awareness December 2026](https://cirt.gov.bd/alerts/situational-awareness-december-2026).
- RE05: [Bank DKI's clarification concerning recovery during the Eid holidays](https://www.bankjakarta.co.id/tentang-kami/media/siaran-pers/c571506f-00eb-4b67-8754-2a16374e4c1c?title=Regarding+System+Recovery+During+the+Eid+Holidays%2C+Following+is+Bank+DKI%27s+Clarification).

The CIRT records explain the threat environment in Bangladesh. They have no single-bank attribution or complete validity interval. RE05 describes the bank's protective recovery process and restrictions. It does not establish a cyberattack or a bank-specific threat during a particular SMS's receipt time. Unknown fields remain empty or retain only the source's stated date precision. All five are background records, ineligible for Standard mode's time-specific event check as currently documented.

For further background, Eastern Bank PLC's [Skybanking terms, section 4.6](https://ebl.com.bd/admin_assets/image_upload/files/Terms_Conditions_SKYBANKING.pdf#page=9) explain its policy against asking customers to disclose app PINs or OTPs. This is relevant to the app's rule design and does not establish a dated incident.

## Student review and activation

1. Open the issuer's original source and confirm the exact bank, service, times, and stated status. For RN05 and RN06 compare the two status updates against the incident JSON.
2. Record the reviewer and review date in the team's review register. Confirm separately whether the row has a complete, timezone-aware publication time and validity interval.
3. Set `reviewed=1` in the local CSV only for a record whose complete evidence meets the schema. RN05 and RN06 are candidates for this step. RN01–RN04 and RE01–RE05 require additional primary evidence to qualify.
4. Keep the review record local. If eligibility cannot be established, leave `reviewed=0`. Do not assign any of these notices or event records as labels to the 7,407 reference messages.

There are no human-approved eligible records. The app abstains from confirming service claims. Backend tests use fictional records separately.
