CREATE TABLE patients (
    patient_id VARCHAR(20) PRIMARY KEY,
    payer_name VARCHAR(50) NOT NULL,
    insurance_id VARCHAR(30),
    state VARCHAR(10)
);

CREATE TABLE ehr_encounters (
    encounter_id VARCHAR(20) PRIMARY KEY,
    patient_id VARCHAR(20) NOT NULL,
    provider_id VARCHAR(20) NOT NULL,
    service_date DATE NOT NULL,
    cpt_code VARCHAR(10) NOT NULL,
    icd10_code VARCHAR(15),
    expected_charge DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE claims (
    claim_id VARCHAR(20) PRIMARY KEY,
    encounter_id VARCHAR(20) NOT NULL,
    patient_id VARCHAR(20) NOT NULL,
    payer_name VARCHAR(50) NOT NULL,
    submission_date DATE NOT NULL,
    cpt_code VARCHAR(10) NOT NULL,
    icd10_code VARCHAR(15),
    billed_amount DECIMAL(10, 2) NOT NULL,
    claim_status VARCHAR(20) NOT NULL,
    FOREIGN KEY (encounter_id) REFERENCES ehr_encounters(encounter_id),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE payer_remittances (
    remittance_id VARCHAR(20) PRIMARY KEY,
    claim_id VARCHAR(20) NOT NULL,
    remittance_date DATE NOT NULL,
    paid_amount DECIMAL(10, 2) NOT NULL,
    denial_reason VARCHAR(100),
    FOREIGN KEY (claim_id) REFERENCES claims(claim_id)
);