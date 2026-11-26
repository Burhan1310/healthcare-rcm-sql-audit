-- QUERY 1: Unbilled EHR Encounters (Revenue Leakage Detection)
SELECT
    e.encounter_id,
    e.patient_id,
    e.provider_id,
    e.service_date,
    e.cpt_code,
    e.expected_charge AS unbilled_revenue_at_risk
FROM ehr_encounters e
LEFT JOIN claims c ON e.encounter_id = c.encounter_id
WHERE c.claim_id IS NULL
ORDER BY e.service_date DESC;

-- QUERY 2: Duplicate Claims Detection Using Window Functions (ROW_NUMBER)
WITH ranked_claims AS (
    SELECT
        claim_id,
        encounter_id,
        patient_id,
        submission_date,
        billed_amount,
        claim_status,
        ROW_NUMBER() OVER (
            PARTITION BY encounter_id
            ORDER BY submission_date ASC, claim_id ASC
        ) AS claim_seq,
        COUNT(*) OVER (PARTITION BY encounter_id) AS total_submissions
    FROM claims
)
SELECT
    claim_id,
    encounter_id,
    patient_id,
    submission_date,
    billed_amount,
    claim_status,
    claim_seq,
    total_submissions
FROM ranked_claims
WHERE total_submissions > 1
ORDER BY encounter_id, claim_seq;

-- QUERY 3: Timeline Discrepancies (Claim Submitted Prior to Service Date)
SELECT
    c.claim_id,
    c.encounter_id,
    e.service_date,
    c.submission_date,
    c.billed_amount
FROM claims c
INNER JOIN ehr_encounters e ON c.encounter_id = e.encounter_id
WHERE c.submission_date < e.service_date
ORDER BY c.submission_date ASC;

-- QUERY 4: Coding & Charge Integrity Audit (Missing ICD-10, Insurance ID, Charge Mismatch)
SELECT
    c.claim_id,
    c.encounter_id,
    e.expected_charge,
    c.billed_amount,
    ROUND(c.billed_amount - e.expected_charge, 2) AS charge_variance,
    CASE
        WHEN c.icd10_code IS NULL OR TRIM(c.icd10_code) = '' THEN 'Missing ICD-10 Diagnosis'
        WHEN p.insurance_id IS NULL OR TRIM(p.insurance_id) = '' THEN 'Missing Patient Insurance ID'
        WHEN c.billed_amount <> e.expected_charge THEN 'Billed vs Expected Charge Mismatch'
        ELSE 'Other'
    END AS discrepancy_type
FROM claims c
INNER JOIN ehr_encounters e ON c.encounter_id = e.encounter_id
INNER JOIN patients p ON c.patient_id = p.patient_id
WHERE c.icd10_code IS NULL
   OR TRIM(c.icd10_code) = ''
   OR p.insurance_id IS NULL
   OR TRIM(p.insurance_id) = ''
   OR c.billed_amount <> e.expected_charge;

-- QUERY 5: Payer-Level Claim Denial & Net Collection Rate Summary (CTE)
WITH payer_metrics AS (
    SELECT
        c.payer_name,
        COUNT(c.claim_id) AS total_claims,
        SUM(CASE WHEN c.claim_status = 'Denied' THEN 1 ELSE 0 END) AS denied_claims,
        ROUND(SUM(c.billed_amount), 2) AS total_billed,
        ROUND(SUM(COALESCE(r.paid_amount, 0)), 2) AS total_paid
    FROM claims c
    LEFT JOIN payer_remittances r ON c.claim_id = r.claim_id
    GROUP BY c.payer_name
)
SELECT
    payer_name,
    total_claims,
    denied_claims,
    ROUND((denied_claims * 100.0) / total_claims, 2) AS denial_rate_pct,
    total_billed,
    total_paid,
    ROUND((total_paid * 100.0) / total_billed, 2) AS collection_rate_pct
FROM payer_metrics
ORDER BY denial_rate_pct DESC;

-- QUERY 6: Accounts Receivable (A/R) Aging Analysis for Pending Claims
-- Note: Uses SQLite julianday() (equivalent to DATEDIFF() in MySQL / SQL Server)
WITH ref_date AS (
    SELECT MAX(submission_date) AS snapshot_date FROM claims
),
pending_aging AS (
    SELECT
        c.claim_id,
        c.payer_name,
        c.submission_date,
        c.billed_amount,
        CAST(julianday(r.snapshot_date) - julianday(c.submission_date) AS INTEGER) AS days_in_ar
    FROM claims c
    CROSS JOIN ref_date r
    WHERE c.claim_status = 'Pending'
)
SELECT
    CASE
        WHEN days_in_ar <= 30 THEN '0-30 Days'
        WHEN days_in_ar <= 60 THEN '31-60 Days'
        WHEN days_in_ar <= 90 THEN '61-90 Days'
        ELSE '90+ Days'
    END AS aging_bucket,
    COUNT(claim_id) AS pending_claims,
    ROUND(SUM(billed_amount), 2) AS pending_ar_amount,
    ROUND(AVG(days_in_ar), 1) AS avg_days_pending
FROM pending_aging
GROUP BY aging_bucket
ORDER BY
    CASE aging_bucket
        WHEN '0-30 Days' THEN 1
        WHEN '31-60 Days' THEN 2
        WHEN '61-90 Days' THEN 3
        ELSE 4
    END;

-- QUERY 7: Top CARC Denial Reasons & Revenue Impact (Window Function Share)
WITH denial_totals AS (
    SELECT
        r.denial_reason,
        COUNT(c.claim_id) AS denied_claims,
        ROUND(SUM(c.billed_amount), 2) AS denied_revenue
    FROM claims c
    INNER JOIN payer_remittances r ON c.claim_id = r.claim_id
    WHERE c.claim_status = 'Denied'
      AND r.denial_reason IS NOT NULL
    GROUP BY r.denial_reason
)
SELECT
    denial_reason,
    denied_claims,
    denied_revenue,
    ROUND(denied_revenue * 100.0 / SUM(denied_revenue) OVER (), 2) AS pct_of_denied_revenue
FROM denial_totals
ORDER BY denied_revenue DESC;

-- QUERY 8: Payer Underpayment Detection (Paid < 75% of Billed Amount)
SELECT
    c.claim_id,
    c.encounter_id,
    c.payer_name,
    c.cpt_code,
    c.billed_amount,
    r.paid_amount,
    ROUND(c.billed_amount - r.paid_amount, 2) AS underpayment_gap,
    ROUND((r.paid_amount * 100.0) / c.billed_amount, 2) AS reimbursement_pct
FROM claims c
INNER JOIN payer_remittances r ON c.claim_id = r.claim_id
WHERE c.claim_status = 'Paid'
  AND r.paid_amount < (c.billed_amount * 0.75)
ORDER BY underpayment_gap DESC;