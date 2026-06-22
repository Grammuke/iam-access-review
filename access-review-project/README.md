# Access Review & Certification Simulation

A simulated quarterly access review for a fictional hospital, built to show how identity governance actually works in practice — not just provisioning access, but proving on a recurring basis that the access people have still makes sense.

This is Project 4 in my IAM portfolio. It continues the same fictional organization, Meridian General Hospital, from [Project 3 (RBAC Design in Microsoft Entra ID)](https://github.com/Grammuke/meridian-rbac) — so this reads less like four disconnected labs and more like one environment maturing over time: roles get designed, then access gets governed.

## Why this project exists

Most IAM portfolios stop at provisioning — SSO, role design, joiner/mover/leaver automation. That's the easy half of the story. The other half, the one auditors actually care about, is proving that access doesn't just get granted correctly once and then forgotten. Access reviews are a hard requirement under SOX, HIPAA, and ISO 27001, and "we did a review" only counts if you can show who looked at what, what they decided, and why.

So this project simulates an entire quarterly review cycle end to end:

1. Generate a realistic (synthetic) identity and entitlement dataset
2. Run a detection engine that flags five categories of access risk
3. Route every finding to a manager for an actual decision — approve, revoke, or escalate
4. Produce an audit-ready report a CISO could plausibly sign

## What it actually catches

The dataset covers 50 identities and 102 entitlements across three systems — Entra ID, Epic EHR, and a Finance ERP — and the engine found 32 findings across five risk categories:

| Finding type | What it means | Why it matters |
|---|---|---|
| **Orphaned account** | A terminated employee's access was never revoked | Classic offboarding failure — and a direct HIPAA/SOX exposure if it's clinical or financial access |
| **Excessive privilege** | Someone has access to a system that has nothing to do with their job | Bigger blast radius than necessary if that account is ever compromised |
| **Dormant access** | Access that hasn't been used in 90+ days | Not an active threat, but it's the kind of thing that quietly piles up for years |
| **Segregation of duties (SoD) conflict** | One person can both create *and* approve the same transaction | Removes the check that catches fraud or honest mistakes — this is the one auditors flag hardest |
| **Privileged access, weak justification** | High-level access (e.g. Global Admin) with no documented reason on file | Even if the access is legitimate, "we don't know why they have it" is itself a control failure |

## How the review cycle works

```
generate_data.py
      │
      ▼
users.csv + entitlements.csv  (synthetic but internally consistent)
      │
      ▼
access_review_engine.py  →  findings.csv  (32 findings, risk-rated, mapped to compliance controls)
      │
      ▼
certification_simulation.py  →  certification_log.csv  (every finding gets a decision + a name attached to it)
      │
      ▼
build_report.js  →  Q1_2026_Access_Review_Report.docx  (the actual deliverable)
```

Every finding gets routed by a deterministic policy, not randomness dressed up as judgment:

- **Orphaned accounts** always get revoked — there's no judgment call to make once someone's no longer employed.
- **SoD conflicts** always escalate to IT Security. A single department manager doesn't get to clear those alone, on purpose.
- **High-risk privileged findings** escalate too, regardless of department.
- Everything else (excessive privilege, weak justification, dormant access) goes to the relevant manager, who approves, revokes, or flags it to monitor.

That escalation rule is itself a control worth naming if you're reading this in an interview context: the riskiest categories are structurally prevented from being closed by one person acting alone.

## The deliverable

[`Q1_2026_Access_Review_Report.docx`](./reports/Q1_2026_Access_Review_Report.docx) — a full audit report with an executive summary, scope and methodology, every finding broken out by category with its risk rating and compliance mapping, a certification summary, and a sign-off page for IT Security and the CISO.

## Repo structure

```
data/
  org_structure.py          # departments, roles, systems, and the rules connecting them
scripts/
  generate_data.py          # builds the synthetic users.csv / entitlements.csv
  access_review_engine.py   # the five detection rules + compliance mapping
  certification_simulation.py  # routes findings to managers, records decisions
  build_report.js           # generates the final Word report
reports/
  users.csv
  entitlements.csv
  findings.csv
  certification_log.csv
  Q1_2026_Access_Review_Report.docx
```

## Running it yourself

```bash
# 1. Install dependencies
pip install -r requirements.txt --break-system-packages
npm install docx

# 2. Generate the dataset
cd scripts
python3 generate_data.py

# 3. Run the detection engine
python3 access_review_engine.py

# 4. Simulate the certification step
python3 certification_simulation.py

# 5. Build the report
node build_report.js
```

## What's simulated vs. what's real methodology

Worth being upfront about this, since it's the kind of question that comes up in an interview: the **data is synthetic** and the **Approve/Revoke split for medium- and low-risk findings is randomized** within a defined policy, since there's no actual manager to ask. What's *not* simulated is the methodology itself — the five detection rules, the compliance mappings, and the escalation logic all reflect how real quarterly access reviews are actually structured. The goal was to demonstrate the framework, not to fake a live audit.

## Compliance frameworks referenced

- **SOX** — Section 404 (segregation of duties), general IT controls around logical access
- **HIPAA** — §164.308(a)(4), access authorization and periodic review
- **ISO 27001** — A.9.2.3, A.9.2.5, A.9.2.6 (privileged access management, access rights review, removal of access on termination), A.6.1.2 (segregation of duties)

---

Part of an ongoing IAM portfolio:
- [SSO Implementation Lab](https://github.com/Grammuke/okta-sso-lab) — Okta + Salesforce (SAML), Grafana (OIDC), AWS IAM Identity Center
- [JML Lifecycle Automation](https://github.com/Grammuke/jml-automation) — Python + Microsoft Graph API
- [RBAC Design in Microsoft Entra ID](https://github.com/Grammuke/meridian-rbac) — role-permission matrix, governance policy, custom app roles
- Access Review & Certification Simulation — this repo
