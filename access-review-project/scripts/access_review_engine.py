"""
access_review_engine.py

The core detection engine for Meridian General Hospital's Q1 2026
quarterly access review.

Reads users.csv and entitlements.csv, applies five detection rules
modeled on real SOX / HIPAA / ISO 27001 access-review requirements,
assigns a risk rating to each finding, and writes a structured
findings.csv that feeds both the certification simulation (step 5)
and the final audit report (step 6).

Run:
    python3 access_review_engine.py
Output:
    ../reports/findings.csv
"""

import csv
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "data"))
from org_structure import EXPECTED_SYSTEMS_BY_DEPT, SOD_CONFLICTS

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
REVIEW_DATE = date(2026, 4, 1)
DORMANCY_THRESHOLD_DAYS = 90

WEAK_JUSTIFICATIONS = {"", "N/A", "Manager requested"}


def load_data():
    with open(os.path.join(REPORTS_DIR, "users.csv")) as f:
        users = {r["user_id"]: r for r in csv.DictReader(f)}
    with open(os.path.join(REPORTS_DIR, "entitlements.csv")) as f:
        entitlements = list(csv.DictReader(f))
    return users, entitlements


def days_between(d1: date, d2: date) -> int:
    return abs((d1 - d2).days)


def detect_orphaned_accounts(users, entitlements):
    """Rule 1: entitlement still exists for a terminated employee."""
    findings = []
    for e in entitlements:
        u = users[e["user_id"]]
        if u["employment_status"] != "Terminated":
            continue
        term_date = date.fromisoformat(u["termination_date"])
        days_open = days_between(REVIEW_DATE, term_date)
        risk = "High" if e["is_privileged"] == "Yes" or days_open > 60 else "Medium"
        findings.append({
            "finding_type": "Orphaned Account",
            "risk_rating": risk,
            "user_id": u["user_id"],
            "full_name": u["full_name"],
            "department": u["department"],
            "system": e["system"],
            "role_assigned": e["role_assigned"],
            "is_privileged": e["is_privileged"],
            "detail": (
                f"Account terminated {u['termination_date']} "
                f"({days_open} days before review) but {e['system']} "
                f"entitlement '{e['role_assigned']}' was never revoked."
            ),
            "compliance_mapping": (
                "ISO 27001 A.9.2.6 (Removal/adjustment of access rights); "
                "SOX ITGC - logical access controls"
            ),
            "recommended_action": "Revoke immediately",
        })
    return findings


def detect_excessive_privilege(users, entitlements):
    """Rule 2: active user holds access in a system outside their
    department's expected scope."""
    findings = []
    for e in entitlements:
        u = users[e["user_id"]]
        if u["employment_status"] != "Active":
            continue
        expected = EXPECTED_SYSTEMS_BY_DEPT.get(u["department"], set())
        if e["system"] in expected:
            continue
        risk = "High" if e["is_privileged"] == "Yes" else "Medium"
        findings.append({
            "finding_type": "Excessive Privilege",
            "risk_rating": risk,
            "user_id": u["user_id"],
            "full_name": u["full_name"],
            "department": u["department"],
            "system": e["system"],
            "role_assigned": e["role_assigned"],
            "is_privileged": e["is_privileged"],
            "detail": (
                f"{u['department']} employee holds '{e['role_assigned']}' "
                f"in {e['system']}, a system outside this department's "
                f"expected access scope."
            ),
            "compliance_mapping": (
                "ISO 27001 A.9.2.5 (Review of user access rights); "
                "Principle of least privilege"
            ),
            "recommended_action": "Manager to confirm business need or revoke",
        })
    return findings


def detect_dormant_access(users, entitlements):
    """Rule 3: active account/entitlement unused for 90+ days."""
    findings = []
    for e in entitlements:
        u = users[e["user_id"]]
        if u["employment_status"] != "Active":
            continue
        last_used = date.fromisoformat(e["last_used_date"])
        idle_days = days_between(REVIEW_DATE, last_used)
        if idle_days < DORMANCY_THRESHOLD_DAYS:
            continue
        risk = "High" if e["is_privileged"] == "Yes" else "Low"
        findings.append({
            "finding_type": "Dormant Access",
            "risk_rating": risk,
            "user_id": u["user_id"],
            "full_name": u["full_name"],
            "department": u["department"],
            "system": e["system"],
            "role_assigned": e["role_assigned"],
            "is_privileged": e["is_privileged"],
            "detail": (
                f"'{e['role_assigned']}' in {e['system']} not used in "
                f"{idle_days} days (last used {e['last_used_date']})."
            ),
            "compliance_mapping": (
                "ISO 27001 A.9.2.5 (Review of user access rights); "
                "HIPAA Sec. 164.308(a)(4) (Access authorization review)"
            ),
            "recommended_action": "Confirm ongoing need or revoke",
        })
    return findings


def detect_sod_conflicts(users, entitlements):
    """Rule 4: same user holds both halves of a defined SoD conflict pair."""
    findings = []
    by_user_system = {}
    for e in entitlements:
        key = (e["user_id"], e["system"])
        by_user_system.setdefault(key, set()).add(e["role_assigned"])

    for system, role_a, role_b in SOD_CONFLICTS:
        for (uid, sys_), roles in by_user_system.items():
            if sys_ != system:
                continue
            if role_a in roles and role_b in roles:
                u = users[uid]
                findings.append({
                    "finding_type": "Segregation of Duties Conflict",
                    "risk_rating": "High",
                    "user_id": uid,
                    "full_name": u["full_name"],
                    "department": u["department"],
                    "system": system,
                    "role_assigned": f"{role_a} + {role_b}",
                    "is_privileged": "Yes",
                    "detail": (
                        f"User holds both '{role_a}' and '{role_b}' in "
                        f"{system}, allowing the same person to create and "
                        f"approve the same transaction type."
                    ),
                    "compliance_mapping": (
                        "SOX Section 404 (Segregation of duties); "
                        "ISO 27001 A.6.1.2 (Segregation of duties)"
                    ),
                    "recommended_action": "Remove one role immediately; escalate to Finance Director",
                })
    return findings


def detect_weak_privileged_justification(users, entitlements):
    """Rule 5: privileged entitlement with blank/weak business justification."""
    findings = []
    for e in entitlements:
        if e["is_privileged"] != "Yes":
            continue
        if e["business_justification"] not in WEAK_JUSTIFICATIONS:
            continue
        u = users[e["user_id"]]
        if u["employment_status"] != "Active":
            continue  # already captured as orphaned account
        findings.append({
            "finding_type": "Privileged Access - Weak Justification",
            "risk_rating": "Medium",
            "user_id": u["user_id"],
            "full_name": u["full_name"],
            "department": u["department"],
            "system": e["system"],
            "role_assigned": e["role_assigned"],
            "is_privileged": "Yes",
            "detail": (
                f"Privileged role '{e['role_assigned']}' in {e['system']} "
                f"has no documented business justification on file "
                f"(value: '{e['business_justification'] or 'blank'}')."
            ),
            "compliance_mapping": (
                "ISO 27001 A.9.2.3 (Management of privileged access rights); "
                "SOX ITGC - access provisioning documentation"
            ),
            "recommended_action": "Manager to document justification or revoke",
        })
    return findings


def main():
    users, entitlements = load_data()

    all_findings = []
    all_findings += detect_orphaned_accounts(users, entitlements)
    all_findings += detect_excessive_privilege(users, entitlements)
    all_findings += detect_dormant_access(users, entitlements)
    all_findings += detect_sod_conflicts(users, entitlements)
    all_findings += detect_weak_privileged_justification(users, entitlements)

    # Assign a stable finding_id and sort by risk severity for readability
    risk_order = {"High": 0, "Medium": 1, "Low": 2}
    all_findings.sort(key=lambda f: (risk_order[f["risk_rating"]], f["department"]))
    for i, f in enumerate(all_findings, start=1):
        f["finding_id"] = f"F{i:03d}"

    fieldnames = [
        "finding_id", "finding_type", "risk_rating", "user_id", "full_name",
        "department", "system", "role_assigned", "is_privileged", "detail",
        "compliance_mapping", "recommended_action",
    ]
    out_path = os.path.join(REPORTS_DIR, "findings.csv")
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_findings)

    # Console summary for quick sanity-checking
    print(f"Total findings: {len(all_findings)}")
    by_type = {}
    by_risk = {}
    for f in all_findings:
        by_type[f["finding_type"]] = by_type.get(f["finding_type"], 0) + 1
        by_risk[f["risk_rating"]] = by_risk.get(f["risk_rating"], 0) + 1
    print("\nBy type:")
    for t, c in by_type.items():
        print(f"  {t}: {c}")
    print("\nBy risk rating:")
    for r in ["High", "Medium", "Low"]:
        print(f"  {r}: {by_risk.get(r, 0)}")


if __name__ == "__main__":
    main()
