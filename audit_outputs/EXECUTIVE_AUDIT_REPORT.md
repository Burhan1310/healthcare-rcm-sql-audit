# Executive RCM SQL Audit Report

## 1. Dataset & Integrity Verification
- **Patients Audited:** 2,500
- **Clinical EHR Encounters:** 10,500
- **Insurance Claims Audited:** 10,345
- **Payer Remittances Audited:** 9,549
- **Referential Integrity Check (Orphan Claims):** 0 *(Passed — Zero FK violations)*

---

## 2. Executive KPI Snapshot

| Metric | Audited Value | Operational Impact |
| :--- | :---: | :--- |
| **Pre-Submission Clean Claim Rate** | **91.93%** | Claims free of duplicates, timeline, coding, or charge errors |
| **Unbilled EHR Encounters (Revenue Leakage)** | **361 encounters ($46,875.00)** | Direct revenue loss unless billed within payer timely-filing limits |
| **Duplicate Claim Submissions** | **206 claims ($25,527.00)** | Causes automatic `CO-18` payer denials and rework overhead |
| **Invalid Billing Timelines** | **156 claims** | Claim submission precedes service date (ETL/sync defect) |
| **Coding & Charge Integrity Exceptions** | **492 claims** | Missing ICD-10, missing Insurance ID, or charge variance |
| **Flagged Payer Underpayments (<75% Paid)** | **394 claims ($18,269.75 gap)** | Candidate claims for payer appeal & contract recovery |
| **Total Pending A/R Exposure** | **$101,128.25** | Outstanding unpaid claims tracked by aging bucket |

---

## 3. Payer Performance & Net Collection Summary

| payer_name | total_claims | denied_claims | denial_rate_pct | total_billed | total_paid | collection_rate_pct |
| --- | --- | --- | --- | --- | --- | --- |
| Medicare | 1793 | 291 | 16.23 | 225757.75 | 156757.89 | 69.44 |
| BlueCross | 1573 | 249 | 15.83 | 198241.75 | 138564.25 | 69.9 |
| Aetna | 1652 | 251 | 15.19 | 206873.0 | 145182.36 | 70.18 |
| Cigna | 1825 | 272 | 14.9 | 227736.0 | 160377.12 | 70.42 |
| UnitedHealthcare | 1657 | 246 | 14.85 | 208682.25 | 146205.8 | 70.06 |
| Medicaid | 1845 | 268 | 14.53 | 233440.0 | 165810.91 | 71.03 |

---

## 4. Pending Accounts Receivable (A/R) Aging Breakdown

| aging_bucket | pending_claims | pending_ar_amount | avg_days_pending |
| --- | --- | --- | --- |
| 0-30 Days | 60 | 8014.75 | 21.5 |
| 31-60 Days | 84 | 10445.75 | 43.5 |
| 61-90 Days | 78 | 10810.0 | 74.4 |
| 90+ Days | 574 | 71857.75 | 187.8 |

---

## 5. Top CARC Denial Reasons by Revenue Impact

| denial_reason | denied_claims | denied_revenue | pct_of_denied_revenue |
| --- | --- | --- | --- |
| CO-97: Benefit Included in Another Service | 325 | 42152.0 | 21.44 |
| CO-18: Duplicate Claim/Service | 328 | 40839.75 | 20.77 |
| PR-1: Deductible Amount | 307 | 39263.0 | 19.97 |
| CO-29: Time Limit for Filing Expired | 315 | 37728.25 | 19.19 |
| CO-16: Missing/Invalid Diagnosis Code | 302 | 36606.5 | 18.62 |
