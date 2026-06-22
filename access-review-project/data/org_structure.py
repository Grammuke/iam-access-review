"""
Meridian General Hospital - Org structure reference
Used by generate_data.py to build a realistic, internally consistent
identity + entitlement dataset for the Q1 2026 access review.

This continues the fictional hospital from Project 3 (RBAC in Entra ID).
"""

DEPARTMENTS = [
    "Nursing",
    "Physicians",
    "Radiology",
    "Laboratory",
    "Pharmacy",
    "Finance",
    "Human Resources",
    "IT",
    "Facilities",
    "Patient Records",
]

# Job titles per department, with a rough seniority tag used to scale
# how much access a person "should" have.
JOB_TITLES = {
    "Nursing": ["Registered Nurse", "Charge Nurse", "Nurse Manager"],
    "Physicians": ["Attending Physician", "Resident Physician", "Chief of Medicine"],
    "Radiology": ["Radiology Technician", "Radiologist", "Radiology Manager"],
    "Laboratory": ["Lab Technician", "Lab Supervisor"],
    "Pharmacy": ["Pharmacist", "Pharmacy Technician", "Pharmacy Manager"],
    "Finance": ["AP Clerk", "Financial Analyst", "Finance Manager", "Controller"],
    "Human Resources": ["HR Coordinator", "HR Business Partner", "HR Director"],
    "IT": ["IT Support Technician", "Systems Administrator", "IT Security Analyst", "IT Director"],
    "Facilities": ["Facilities Technician", "Facilities Manager"],
    "Patient Records": ["Records Clerk", "Records Supervisor"],
}

# Systems in scope for this review, mirroring a real hospital's
# fragmented identity landscape across clinical, IT, and back-office tools.
SYSTEMS = ["Entra ID", "Epic EHR", "Finance ERP"]

# Roles per system, continuing the Entra ID custom roles built in Project 3
# and extending equivalent logic to Epic EHR and the Finance ERP.
ROLES_BY_SYSTEM = {
    "Entra ID": [
        "EntraID-User",
        "EntraID-AppOwner",
        "EntraID-Helpdesk",
        "EntraID-GlobalAdmin",
    ],
    "Epic EHR": [
        "Epic-ClinicalViewer",
        "Epic-ClinicalDocumenter",
        "Epic-OrderEntry",
        "Epic-RecordsAdmin",
    ],
    "Finance ERP": [
        "ERP-APClerk",
        "ERP-APApprover",
        "ERP-GLViewer",
        "ERP-FinanceAdmin",
    ],
}

# Which roles count as "privileged" (admin-tier or sensitive-data access).
# These get reviewed every cycle regardless of usage, per policy.
PRIVILEGED_ROLES = {
    "EntraID-GlobalAdmin",
    "Epic-RecordsAdmin",
    "Epic-OrderEntry",
    "ERP-FinanceAdmin",
    "ERP-APApprover",
}

# Segregation-of-duties (SoD) conflict pairs: holding BOTH roles in the same
# system is itself a finding, regardless of usage. Modeled on classic
# Finance SoD conflicts (create vs approve the same transaction).
SOD_CONFLICTS = [
    ("Finance ERP", "ERP-APClerk", "ERP-APApprover"),
]

# Department -> "home system" mapping: the system(s) a person in this
# department is expected to need access to as part of their normal job.
# Anything outside this set is a candidate for an excessive-privilege flag.
EXPECTED_SYSTEMS_BY_DEPT = {
    "Nursing": {"Entra ID", "Epic EHR"},
    "Physicians": {"Entra ID", "Epic EHR"},
    "Radiology": {"Entra ID", "Epic EHR"},
    "Laboratory": {"Entra ID", "Epic EHR"},
    "Pharmacy": {"Entra ID", "Epic EHR"},
    "Finance": {"Entra ID", "Finance ERP"},
    "Human Resources": {"Entra ID", "Finance ERP"},
    "IT": {"Entra ID", "Epic EHR", "Finance ERP"},  # IT legitimately touches everything
    "Facilities": {"Entra ID"},
    "Patient Records": {"Entra ID", "Epic EHR"},
}
