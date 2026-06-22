"""
certification_simulation.py

Simulates the human review step of the access certification cycle.
Real access reviews don't stop at "the system flagged this" -- every
finding has to be looked at by someone with authority and given an
explicit, attributable decision. That decision record is what an
auditor actually checks for.

This script applies a deterministic decision policy (not random) so
every outcome is explainable:
  - Orphaned accounts            -> always Revoke (no judgment call needed)
  - SoD conflicts                -> always Escalate to IT Security/CISO
                                     (too high-risk for a single manager
                                     to clear alone)
  - High-risk privileged findings -> Escalate
  - Excessive privilege / weak
    justification (Medium risk)  -> Manager decides Approve or Revoke
  - Dormant access (Low risk)    -> Manager decides Approve (monitor)
                                     or Revoke

Run:
    python3 certification_simulation.py
Output:
    ../reports/certification_log.csv
"""

import csv
import os
import random
from datetime import date

random.seed(7)

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
CERT_DATE = date(2026, 4, 8)  # one week into the review cycle

# Department -> manager name, mirrors users.csv manager assignments
# (kept simple here since findings.csv already carries department).
REVIEWER_BY_DEPT = {
    "Nursing": "Allison Hill, Nurse Manager",
    "Physicians": "Noah Rhodes, Chief of Medicine",
    "Radiology": "Angie Henderson, Radiology Manager",
    "Laboratory": "Daniel Wagner, Lab Supervisor",
    "Pharmacy": "Cristian Santos, Pharmacy Manager",
    "Finance": "Finance Director",
    "Human Resources": "HR Director",
    "IT": "IT Director",
    "Facilities": "Facilities Manager",
    "Patient Records": "Records Supervisor",
}
ESCALATION_REVIEWER = "J. Okafor, IT Security / CISO Office"


def decide(finding):
    """Returns (decision, decided_by, rationale) for a single finding."""
    ftype = finding["finding_type"]
    risk = finding["risk_rating"]
    dept = finding["department"]
    manager = REVIEWER_BY_DEPT.get(dept, "Department Manager")

    if ftype == "Orphaned Account":
        return (
            "Revoke",
            manager,
            "Employee no longer with the organization; access has no valid owner.",
        )

    if ftype == "Segregation of Duties Conflict":
        return (
            "Escalate",
            ESCALATION_REVIEWER,
            "SoD conflicts cannot be cleared by a single department manager; "
            "routed to IT Security for remediation decision.",
        )

    if risk == "High":
        return (
            "Escalate",
            ESCALATION_REVIEWER,
            "High-risk privileged finding requires IT Security sign-off "
            "before remediation.",
        )

    if ftype == "Excessive Privilege":
        # Most excessive-privilege grants turn out to be unneeded once asked.
        if random.random() < 0.7:
            return (
                "Revoke",
                manager,
                "Manager confirmed this access is not required for the "
                "employee's current role.",
            )
        return (
            "Approve",
            manager,
            "Manager confirmed a valid cross-functional business need; "
            "justification added to file.",
        )

    if ftype == "Privileged Access - Weak Justification":
        if random.random() < 0.5:
            return (
                "Approve",
                manager,
                "Manager provided retroactive justification; access confirmed "
                "as still required.",
            )
        return (
            "Revoke",
            manager,
            "No valid justification could be provided; access removed "
            "pending re-request with documentation.",
        )

    if ftype == "Dormant Access":
        if random.random() < 0.75:
            return (
                "Approve (Monitor)",
                manager,
                "Manager confirmed role may require this access seasonally; "
                "flagged for monitoring next cycle.",
            )
        return (
            "Revoke",
            manager,
            "Manager confirmed access is no longer needed; not used in "
            "current role.",
        )

    # Fallback (shouldn't be hit given the five known finding types)
    return ("Escalate", ESCALATION_REVIEWER, "Unclassified finding type.")


def main():
    with open(os.path.join(REPORTS_DIR, "findings.csv")) as f:
        findings = list(csv.DictReader(f))

    log_rows = []
    for finding in findings:
        decision, decided_by, rationale = decide(finding)
        log_rows.append({
            "finding_id": finding["finding_id"],
            "finding_type": finding["finding_type"],
            "risk_rating": finding["risk_rating"],
            "user_id": finding["user_id"],
            "full_name": finding["full_name"],
            "department": finding["department"],
            "system": finding["system"],
            "role_assigned": finding["role_assigned"],
            "decision": decision,
            "decided_by": decided_by,
            "decision_date": CERT_DATE.isoformat(),
            "rationale": rationale,
        })

    fieldnames = [
        "finding_id", "finding_type", "risk_rating", "user_id", "full_name",
        "department", "system", "role_assigned", "decision", "decided_by",
        "decision_date", "rationale",
    ]
    out_path = os.path.join(REPORTS_DIR, "certification_log.csv")
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(log_rows)

    # Console summary
    by_decision = {}
    for r in log_rows:
        by_decision[r["decision"]] = by_decision.get(r["decision"], 0) + 1
    print(f"Total findings certified: {len(log_rows)}")
    print("\nDecisions:")
    for d, c in sorted(by_decision.items(), key=lambda x: -x[1]):
        print(f"  {d}: {c}")


if __name__ == "__main__":
    main()
