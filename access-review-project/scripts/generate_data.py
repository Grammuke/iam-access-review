"""
generate_data.py

Generates a synthetic but internally-consistent identity + entitlement
dataset for Meridian General Hospital's Q1 2026 access review.

Deliberately seeds realistic findings into the data (orphaned accounts,
dormant access, excessive privilege, SoD conflicts, unjustified privileged
access) so the review engine has real signal to detect, the same way a
real hospital's access sprawl would look after a few years of joiners,
movers, and leavers.

Run:
    python3 generate_data.py
Output:
    ../reports/users.csv
    ../reports/entitlements.csv
(Files are written to ../reports so the same folder feeds the report builder.)
"""

import csv
import random
from datetime import date, timedelta

from faker import Faker
import sys, os
sys.path.insert(0, os.path.dirname(__file__) + "/../data")
from org_structure import (
    DEPARTMENTS, JOB_TITLES, SYSTEMS, ROLES_BY_SYSTEM,
    PRIVILEGED_ROLES, SOD_CONFLICTS, EXPECTED_SYSTEMS_BY_DEPT,
)

random.seed(42)
fake = Faker()
Faker.seed(42)

NUM_USERS = 50
TODAY = date(2026, 4, 1)  # Q1 2026 review "as-of" date

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def random_date(start: date, end: date) -> date:
    delta = (end - start).days
    if delta <= 0:
        return start
    return start + timedelta(days=random.randint(0, delta))


def make_users():
    users = []
    # Build managers first (one per department) so staff can report to them.
    managers = {}
    for dept in DEPARTMENTS:
        mgr_id = f"U{len(users) + 1:03d}"
        title = JOB_TITLES[dept][-1]  # most senior title in the dept
        created = random_date(date(2018, 1, 1), date(2022, 1, 1))
        user = {
            "user_id": mgr_id,
            "full_name": fake.name(),
            "email": "",
            "department": dept,
            "job_title": title,
            "manager_id": "",  # dept heads report to CISO/COO, out of scope
            "employment_status": "Active",
            "termination_date": "",
            "account_created_date": created.isoformat(),
            "last_login_date": random_date(date(2026, 3, 1), TODAY).isoformat(),
        }
        user["email"] = (
            user["full_name"].lower().replace(" ", ".") + "@meridiangeneral.org"
        )
        users.append(user)
        managers[dept] = mgr_id

    # Fill out remaining staff across departments
    while len(users) < NUM_USERS:
        dept = random.choice(DEPARTMENTS)
        non_manager_titles = JOB_TITLES[dept][:-1] or JOB_TITLES[dept]
        title = random.choice(non_manager_titles)
        uid = f"U{len(users) + 1:03d}"
        created = random_date(date(2019, 1, 1), date(2025, 9, 1))

        # ~12% of staff are terminated but we will (deliberately, realistically)
        # forget to clean up some of their access -> orphaned account findings.
        is_terminated = random.random() < 0.12
        if is_terminated:
            term_date = random_date(date(2025, 10, 1), date(2026, 3, 20))
            last_login = random_date(created, term_date)
            status = "Terminated"
        else:
            term_date = None
            status = "Active"
            # ~15% of active staff are dormant (no login in 90+ days)
            if random.random() < 0.15:
                last_login = random_date(date(2025, 6, 1), date(2025, 12, 15))
            else:
                last_login = random_date(date(2026, 3, 1), TODAY)

        name = fake.name()
        user = {
            "user_id": uid,
            "full_name": name,
            "email": name.lower().replace(" ", ".") + "@meridiangeneral.org",
            "department": dept,
            "job_title": title,
            "manager_id": managers[dept],
            "employment_status": status,
            "termination_date": term_date.isoformat() if term_date else "",
            "account_created_date": created.isoformat(),
            "last_login_date": last_login.isoformat(),
        }
        users.append(user)

    return users


def pick_business_justification(role, privileged):
    generic = [
        "Required for role responsibilities",
        "Approved during onboarding",
        "Departmental standard access",
    ]
    weak = [
        "N/A",
        "",
        "Manager requested",
    ]
    if privileged:
        # Privileged access should have a strong justification.
        # ~35% of the time we seed a weak/missing one on purpose (a finding).
        return random.choice(weak) if random.random() < 0.35 else random.choice(generic)
    return random.choice(generic)


def make_entitlements(users):
    entitlements = []
    eid_counter = 1
    granters = ["A. Reyes (IAM Team)", "J. Okafor (IT Security)", "System Auto-Provision"]

    for user in users:
        dept = user["department"]
        expected_systems = EXPECTED_SYSTEMS_BY_DEPT[dept]
        is_terminated = user["employment_status"] == "Terminated"

        # Every active user gets entitlements in their expected systems.
        systems_to_grant = set(expected_systems)

        # ~10% chance of excessive privilege: grant one extra, unrelated system.
        other_systems = [s for s in SYSTEMS if s not in expected_systems]
        if other_systems and random.random() < 0.10:
            systems_to_grant.add(random.choice(other_systems))

        for system in systems_to_grant:
            roles_available = ROLES_BY_SYSTEM[system]

            # Pick how many roles in this system the person holds.
            # Usually 1, but Finance occasionally gets 2 (seeds SoD conflicts).
            num_roles = 1
            sod_pair = next(
                (pair for pair in SOD_CONFLICTS if pair[0] == system), None
            )
            if (
                dept == "Finance"
                and sod_pair
                and random.random() < 0.18
                and not is_terminated
            ):
                num_roles = 2

            if num_roles == 2 and sod_pair:
                roles_granted = [sod_pair[1], sod_pair[2]]
            else:
                is_leadership = user["job_title"].endswith(
                    ("Manager", "Director", "Supervisor", "Chief of Medicine")
                )
                # Leadership in IT, or leadership within the role's OWN expected
                # system, can plausibly hold a privileged role there.
                # Everyone else (including leadership in unrelated systems,
                # e.g. a Nurse Manager touching Finance ERP via excess-privilege
                # grant) only gets non-privileged roles -- so any privileged
                # access they DO have came from a more deliberate seed below.
                system_is_home_turf = system in expected_systems
                if is_leadership and (dept == "IT" or system_is_home_turf):
                    roles_granted = [random.choice(roles_available)]
                else:
                    non_priv = [r for r in roles_available if r not in PRIVILEGED_ROLES]
                    roles_granted = [random.choice(non_priv or roles_available)]

            for role in roles_granted:
                privileged = role in PRIVILEGED_ROLES
                grant_date = random_date(
                    date.fromisoformat(user["account_created_date"]), TODAY
                )

                if is_terminated:
                    # Orphaned entitlement: never revoked, last used before termination.
                    last_used = random_date(
                        grant_date, date.fromisoformat(user["termination_date"])
                    )
                else:
                    if random.random() < 0.15:
                        # Stale/unused entitlement even though the account itself is active.
                        last_used = random_date(date(2025, 6, 1), date(2025, 12, 1))
                    else:
                        last_used = random_date(date(2026, 3, 1), TODAY)

                entitlements.append({
                    "entitlement_id": f"E{eid_counter:04d}",
                    "user_id": user["user_id"],
                    "system": system,
                    "role_assigned": role,
                    "permission_level": "Admin" if privileged else random.choice(["Read", "Write"]),
                    "is_privileged": "Yes" if privileged else "No",
                    "grant_date": grant_date.isoformat(),
                    "granted_by": random.choice(granters),
                    "last_used_date": last_used.isoformat(),
                    "business_justification": pick_business_justification(role, privileged),
                })
                eid_counter += 1

    return entitlements


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    users = make_users()
    entitlements = make_entitlements(users)

    user_fields = [
        "user_id", "full_name", "email", "department", "job_title",
        "manager_id", "employment_status", "termination_date",
        "account_created_date", "last_login_date",
    ]
    ent_fields = [
        "entitlement_id", "user_id", "system", "role_assigned",
        "permission_level", "is_privileged", "grant_date", "granted_by",
        "last_used_date", "business_justification",
    ]

    write_csv(os.path.join(OUTPUT_DIR, "users.csv"), users, user_fields)
    write_csv(os.path.join(OUTPUT_DIR, "entitlements.csv"), entitlements, ent_fields)

    print(f"Generated {len(users)} users and {len(entitlements)} entitlements.")
    print(f"Terminated users: {sum(1 for u in users if u['employment_status'] == 'Terminated')}")
