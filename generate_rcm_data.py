import os
import random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

os.makedirs("data", exist_ok=True)

NUM_PATIENTS = 2500
NUM_ENCOUNTERS = 10500

PAYERS = ["Aetna", "BlueCross", "UnitedHealthcare", "Cigna", "Medicare", "Medicaid"]
CPT_CODES = {
    "99213": 120.00,
    "99214": 185.00,
    "99204": 240.00,
    "93000": 95.00,
    "80053": 65.00,
    "71046": 150.00,
    "36415": 30.00,
}
ICD10_CODES = ["E11.9", "I10", "J06.9", "M54.5", "Z00.00", "E78.5", "F41.9"]
DENIAL_REASONS = [
    "CO-16: Missing/Invalid Diagnosis Code",
    "CO-18: Duplicate Claim/Service",
    "CO-29: Time Limit for Filing Expired",
    "CO-97: Benefit Included in Another Service",
    "PR-1: Deductible Amount",
]

# 1. Patients Table
patients = []
for i in range(1, NUM_PATIENTS + 1):
    patients.append({
        "patient_id": f"PAT-{i:05d}",
        "payer_name": random.choice(PAYERS),
        "insurance_id": f"INS-{random.randint(100000, 999999)}" if random.random() > 0.015 else None,
        "state": random.choice(["CA", "TX", "NY", "FL", "MA", "IL"]),
    })
df_patients = pd.DataFrame(patients)

# 2. EHR Encounters Table
start_date = datetime(2026, 1, 1)
encounters = []
for i in range(1, NUM_ENCOUNTERS + 1):
    service_dt = start_date + timedelta(days=random.randint(0, 270))
    cpt = random.choice(list(CPT_CODES.keys()))
    icd = random.choice(ICD10_CODES) if random.random() > 0.012 else None  # Inject missing ICD-10
    encounters.append({
        "encounter_id": f"ENC-{i:06d}",
        "patient_id": f"PAT-{random.randint(1, NUM_PATIENTS):05d}",
        "provider_id": f"PRV-{random.randint(101, 160)}",
        "service_date": service_dt.strftime("%Y-%m-%d"),
        "cpt_code": cpt,
        "icd10_code": icd,
        "expected_charge": CPT_CODES[cpt],
    })
df_encounters = pd.DataFrame(encounters)

# 3. Claims Table (with intentional RCM discrepancies)
claims = []
claim_counter = 1
patient_payer_map = df_patients.set_index("patient_id")["payer_name"].to_dict()

for _, enc in df_encounters.iterrows():
    # Inject ~3.5% unbilled encounters (revenue leakage)
    if random.random() < 0.035:
        continue

    service_dt = datetime.strptime(enc["service_date"], "%Y-%m-%d")

    # Inject ~1.5% invalid timeline (claim submitted BEFORE service date)
    if random.random() < 0.015:
        submission_dt = service_dt - timedelta(days=random.randint(1, 10))
    else:
        submission_dt = service_dt + timedelta(days=random.randint(1, 25))

    billed_amt = enc["expected_charge"]
    # Inject ~2% charge mismatch
    if random.random() < 0.02:
        billed_amt = round(billed_amt * random.choice([0.5, 1.35]), 2)

    status = np.random.choice(["Paid", "Denied", "Pending"], p=[0.78, 0.14, 0.08])

    claim_record = {
        "claim_id": f"CLM-{claim_counter:06d}",
        "encounter_id": enc["encounter_id"],
        "patient_id": enc["patient_id"],
        "payer_name": patient_payer_map[enc["patient_id"]],
        "submission_date": submission_dt.strftime("%Y-%m-%d"),
        "cpt_code": enc["cpt_code"],
        "icd10_code": enc["icd10_code"],
        "billed_amount": billed_amt,
        "claim_status": status,
    }
    claims.append(claim_record)
    claim_counter += 1

    # Inject ~2% duplicate claims for the exact same encounter
    if random.random() < 0.02:
        dup_claim = claim_record.copy()
        dup_claim["claim_id"] = f"CLM-{claim_counter:06d}"
        dup_claim["submission_date"] = (submission_dt + timedelta(days=random.randint(1, 5))).strftime("%Y-%m-%d")
        dup_claim["claim_status"] = "Denied"
        claims.append(dup_claim)
        claim_counter += 1

df_claims = pd.DataFrame(claims)

# 4. Payer Remittances Table
remittances = []
remit_counter = 1
for _, clm in df_claims.iterrows():
    if clm["claim_status"] == "Pending":
        continue

    sub_dt = datetime.strptime(clm["submission_date"], "%Y-%m-%d")
    remit_dt = sub_dt + timedelta(days=random.randint(7, 40))

    if clm["claim_status"] == "Paid":
        # Inject occasional underpayment
        paid_ratio = random.uniform(0.55, 0.72) if random.random() < 0.05 else random.uniform(0.85, 1.0)
        paid_amt = round(clm["billed_amount"] * paid_ratio, 2)
        denial_reason = None
    else:
        paid_amt = 0.00
        denial_reason = random.choice(DENIAL_REASONS)

    remittances.append({
        "remittance_id": f"REM-{remit_counter:06d}",
        "claim_id": clm["claim_id"],
        "remittance_date": remit_dt.strftime("%Y-%m-%d"),
        "paid_amount": paid_amt,
        "denial_reason": denial_reason,
    })
    remit_counter += 1

df_remittances = pd.DataFrame(remittances)

# Save to CSV
df_patients.to_csv("data/patients.csv", index=False)
df_encounters.to_csv("data/ehr_encounters.csv", index=False)
df_claims.to_csv("data/claims.csv", index=False)
df_remittances.to_csv("data/payer_remittances.csv", index=False)

print("Synthetic Healthcare RCM datasets generated successfully:")
print(f" - Patients: {len(df_patients):,}")
print(f" - EHR Encounters: {len(df_encounters):,}")
print(f" - Claims: {len(df_claims):,}")
print(f" - Payer Remittances: {len(df_remittances):,}")