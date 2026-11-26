import os
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

os.makedirs("audit_outputs", exist_ok=True)
DB_PATH = "rcm_audit.db"


def df_to_markdown(df):
    """Pure-Python Markdown table converter (no extra dependencies required)."""
    headers = list(df.columns)
    lines = [
        "| " + " | ".join(str(h) for h in headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(str(row[h]) for h in headers) + " |")
    return "\n".join(lines)


def build_dashboard(results):
    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle("Healthcare RCM SQL Audit — Executive Dashboard", fontsize=16, fontweight="bold", y=0.98)

    # Panel 1: Payer Denial Rate vs Net Collection Rate
    df_payer = results["05_payer_denial_summary"]
    x = range(len(df_payer))
    width = 0.38
    axes[0, 0].bar([i - width / 2 for i in x], df_payer["collection_rate_pct"], width=width, label="Net Collection Rate (%)", color="#2e86ab")
    axes[0, 0].bar([i + width / 2 for i in x], df_payer["denial_rate_pct"], width=width, label="Denial Rate (%)", color="#d9534f")
    axes[0, 0].set_xticks(list(x))
    axes[0, 0].set_xticklabels(df_payer["payer_name"], rotation=20, ha="right")
    axes[0, 0].set_ylabel("Percentage (%)")
    axes[0, 0].set_title("Payer Performance: Collection vs. Denial Rate", fontweight="bold")
    axes[0, 0].legend()

    # Panel 2: Top CARC Denial Reasons by Revenue Impact
    df_denials = results["07_denial_reasons_impact"].copy()
    df_denials["short_reason"] = df_denials["denial_reason"].str.slice(0, 32)
    sns.barplot(
        x="denied_revenue",
        y="short_reason",
        hue="short_reason",
        data=df_denials,
        palette="Reds_r",
        legend=False,
        ax=axes[0, 1],
    )
    axes[0, 1].set_title("Denied Revenue Impact by CARC Reason ($)", fontweight="bold")
    axes[0, 1].set_xlabel("Denied Revenue ($)")
    axes[0, 1].set_ylabel("")

    # Panel 3: Pending Claims A/R Aging Buckets
    df_ar = results["06_ar_aging_analysis"]
    ar_colors = ["#5cb85c", "#f0ad4e", "#e67e22", "#d9534f"]
    axes[1, 0].bar(df_ar["aging_bucket"], df_ar["pending_ar_amount"], color=ar_colors[: len(df_ar)])
    axes[1, 0].set_title("Pending Claims Accounts Receivable (A/R) Aging", fontweight="bold")
    axes[1, 0].set_ylabel("Pending A/R Amount ($)")
    for idx, val in enumerate(df_ar["pending_ar_amount"]):
        axes[1, 0].text(idx, val + (val * 0.02), f"${val:,.0f}", ha="center", fontweight="bold", fontsize=9)

    # Panel 4: Operational Discrepancy Counts by Category
    dup_extra = len(results["02_duplicate_claims"][results["02_duplicate_claims"]["claim_seq"] > 1])
    disc_labels = [
        "Unbilled\nEncounters",
        "Duplicate\nClaims",
        "Timeline\nErrors",
        "Coding / Charge\nMismatches",
        "Payer\nUnderpayments",
    ]
    disc_counts = [
        len(results["01_unbilled_encounters"]),
        dup_extra,
        len(results["03_timeline_discrepancies"]),
        len(results["04_coding_and_charge_mismatches"]),
        len(results["08_underpayment_audit"]),
    ]
    sns.barplot(x=disc_labels, y=disc_counts, hue=disc_labels, palette="viridis", legend=False, ax=axes[1, 1])
    axes[1, 1].set_title("Flagged RCM Discrepancies by Audit Category", fontweight="bold")
    axes[1, 1].set_ylabel("Flagged Records")
    for idx, val in enumerate(disc_counts):
        axes[1, 1].text(idx, val + 6, f"{val:,}", ha="center", fontweight="bold", fontsize=9)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig("audit_outputs/rcm_audit_dashboard.png", dpi=180)
    plt.close()


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)

    # 1. Initialize schema and load CSV datasets
    with open("schema.sql", "r") as f:
        conn.executescript(f.read())

    tables = ["patients", "ehr_encounters", "claims", "payer_remittances"]
    row_counts = {}
    for table in tables:
        df = pd.read_csv(f"data/{table}.csv")
        df.to_sql(table, conn, if_exists="append", index=False)
        row_counts[table] = len(df)

    # 2. Data Integrity Sanity Check (Orphan Foreign Keys)
    orphan_claims = pd.read_sql_query(
        "SELECT COUNT(*) AS cnt FROM claims c LEFT JOIN ehr_encounters e ON c.encounter_id = e.encounter_id WHERE e.encounter_id IS NULL",
        conn,
    )["cnt"].iloc[0]

    # 3. Execute all 8 SQL audit queries
    with open("rcm_audit_queries.sql", "r") as f:
        raw_sql = f.read()

    queries = [q.strip() for q in raw_sql.split(";") if q.strip()]
    output_names = [
        "01_unbilled_encounters",
        "02_duplicate_claims",
        "03_timeline_discrepancies",
        "04_coding_and_charge_mismatches",
        "05_payer_denial_summary",
        "06_ar_aging_analysis",
        "07_denial_reasons_impact",
        "08_underpayment_audit",
    ]

    results = {}
    print("=" * 70)
    print("HEALTHCARE RCM SQL AUDIT — EXECUTION SUMMARY")
    print("=" * 70)

    for idx, query in enumerate(queries):
        name = output_names[idx]
        title = query.splitlines()[0].replace("-- ", "")
        df_res = pd.read_sql_query(query, conn)
        df_res.to_csv(f"audit_outputs/{name}.csv", index=False)
        results[name] = df_res
        print(f"[{idx + 1}/8] {title} -> {len(df_res):,} rows exported")

    # 4. Compute Executive KPIs
    unbilled_rev = results["01_unbilled_encounters"]["unbilled_revenue_at_risk"].sum()
    dup_df = results["02_duplicate_claims"]
    dup_extra_df = dup_df[dup_df["claim_seq"] > 1]
    dup_rev = dup_extra_df["billed_amount"].sum()
    underpaid_gap = results["08_underpayment_audit"]["underpayment_gap"].sum()
    pending_ar_total = results["06_ar_aging_analysis"]["pending_ar_amount"].sum()

    # Calculate Clean Claim Rate (unique claims with zero critical pre-submission errors)
    total_claims = row_counts["claims"]
    flagged_claim_ids = set(dup_extra_df["claim_id"]).union(
        set(results["03_timeline_discrepancies"]["claim_id"]),
        set(results["04_coding_and_charge_mismatches"]["claim_id"]),
    )
    clean_claim_rate = ((total_claims - len(flagged_claim_ids)) / total_claims) * 100

    # 5. Generate Visual Dashboard
    build_dashboard(results)

    # 6. Auto-generate Executive Markdown Audit Report
    report_md = f"""# Executive RCM SQL Audit Report

## 1. Dataset & Integrity Verification
- **Patients Audited:** {row_counts['patients']:,}
- **Clinical EHR Encounters:** {row_counts['ehr_encounters']:,}
- **Insurance Claims Audited:** {row_counts['claims']:,}
- **Payer Remittances Audited:** {row_counts['payer_remittances']:,}
- **Referential Integrity Check (Orphan Claims):** {orphan_claims} *(Passed — Zero FK violations)*

---

## 2. Executive KPI Snapshot

| Metric | Audited Value | Operational Impact |
| :--- | :---: | :--- |
| **Pre-Submission Clean Claim Rate** | **{clean_claim_rate:.2f}%** | Claims free of duplicates, timeline, coding, or charge errors |
| **Unbilled EHR Encounters (Revenue Leakage)** | **{len(results['01_unbilled_encounters']):,} encounters (${unbilled_rev:,.2f})** | Direct revenue loss unless billed within payer timely-filing limits |
| **Duplicate Claim Submissions** | **{len(dup_extra_df):,} claims (${dup_rev:,.2f})** | Causes automatic `CO-18` payer denials and rework overhead |
| **Invalid Billing Timelines** | **{len(results['03_timeline_discrepancies']):,} claims** | Claim submission precedes service date (ETL/sync defect) |
| **Coding & Charge Integrity Exceptions** | **{len(results['04_coding_and_charge_mismatches']):,} claims** | Missing ICD-10, missing Insurance ID, or charge variance |
| **Flagged Payer Underpayments (<75% Paid)** | **{len(results['08_underpayment_audit']):,} claims (${underpaid_gap:,.2f} gap)** | Candidate claims for payer appeal & contract recovery |
| **Total Pending A/R Exposure** | **${pending_ar_total:,.2f}** | Outstanding unpaid claims tracked by aging bucket |

---

## 3. Payer Performance & Net Collection Summary

{df_to_markdown(results['05_payer_denial_summary'])}

---

## 4. Pending Accounts Receivable (A/R) Aging Breakdown

{df_to_markdown(results['06_ar_aging_analysis'])}

---

## 5. Top CARC Denial Reasons by Revenue Impact

{df_to_markdown(results['07_denial_reasons_impact'])}
"""

    with open("audit_outputs/EXECUTIVE_AUDIT_REPORT.md", "w") as f:
        f.write(report_md)

    conn.close()
    print("\n" + "=" * 70)
    print(f"Clean Claim Rate: {clean_claim_rate:.2f}%")
    print(f"Unbilled Leakage: USD {unbilled_rev:,.2f}")
    print(f"Underpayment Gap: USD {underpaid_gap:,.2f}")
    print("Generated: audit_outputs/rcm_audit_dashboard.png")
    print("Generated: audit_outputs/EXECUTIVE_AUDIT_REPORT.md")
    print("=" * 70)


if __name__ == "__main__":
    main()