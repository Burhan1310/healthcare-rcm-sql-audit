# Healthcare RCM Claims Reconciliation & SQL Audit Pipeline

An end-to-end relational **SQL auditing and reconciliation pipeline** designed to simulate US Healthcare **Revenue Cycle Management (RCM)** operations across EHR clinical encounters, insurance claims, and payer remittances.

Built to demonstrate high-precision data quality assurance, automated discrepancy detection, A/R aging analytics, and executive reporting.

## Executive Audit Dashboard
![Healthcare RCM Audit Dashboard](audit_outputs/rcm_audit_dashboard.png)

> **Full Audited Metrics & Tables:** View the auto-generated [Executive Audit Report](audit_outputs/EXECUTIVE_AUDIT_REPORT.md) and raw CSV exception files inside `audit_outputs/`.

---

## Relational Database Schema (ER Diagram)

```mermaid
erDiagram
    PATIENTS ||--o{ EHR_ENCOUNTERS : "receives care"
    PATIENTS ||--o{ CLAIMS : "insured under"
    EHR_ENCOUNTERS ||--o{ CLAIMS : "billed via"
    CLAIMS ||--o| PAYER_REMITTANCES : "settled by"

    PATIENTS {
        varchar patient_id PK
        varchar payer_name
        varchar insurance_id
        varchar state
    }
    EHR_ENCOUNTERS {
        varchar encounter_id PK
        varchar patient_id FK
        varchar provider_id
        date service_date
        varchar cpt_code
        varchar icd10_code
        decimal expected_charge
    }
    CLAIMS {
        varchar claim_id PK
        varchar encounter_id FK
        varchar patient_id FK
        varchar payer_name
        date submission_date
        varchar cpt_code
        varchar icd10_code
        decimal billed_amount
        varchar claim_status
    }
    PAYER_REMITTANCES {
        varchar remittance_id PK
        varchar claim_id FK
        date remittance_date
        decimal paid_amount
        varchar denial_reason
    }