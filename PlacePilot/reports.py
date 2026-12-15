"""Live statistics, placement records and spreadsheet-friendly report export."""

import csv
import io
from collections import Counter
from datetime import date, datetime, timedelta
from config import STATUSES
from applications import joined, scope, application, listing

COLUMNS = [
    ("student", "Student"),
    ("company", "Company"),
    ("title", "Position"),
    ("course", "Course"),
    ("grad_year", "Batch"),
    ("lpa", "CTC (LPA)"),
    ("selected_on", "Selected on"),
]


def placements(db):
    return joined(db, "placements", [("selected_on", -1), ("_id", -1)])


def revoke(db, rid):
    db.allow("Company", "Admin")
    offer = db.get("placements", rid)
    application(db, offer["application_id"])
    db.store.applications.update_one(
        {"_id": offer["application_id"]},
        {"$unset": {"offer": ""}, "$set": {"status": "Shortlisted"}},
    )


def statistics(db, apps):
    role = db.user.role
    active = {"state": "Open", "deadline": {"$gte": date.today()}}
    if role == "Company":
        active["company_id"] = db.user.id
    open_drives = db.count("placement_drives", active)
    counts = Counter(r["status"] for r in apps)
    selected = len({a["student_id"] for a in apps if a["status"] == "Selected"})
    count = db.count
    if role == "Admin":
        return [
            ("students", "Total students", count("students")),
            ("companies", "Total companies", count("companies")),
            ("drives", "Active drives", open_drives),
            ("applications", "Applications", len(apps)),
            ("placements", "Selected students", selected),
        ]
    upcoming = db.count(
        "interviews", {**scope(db), "status": "Scheduled", "starts_at": {"$gte": datetime.now()}}
    )
    return [
        ("drives", "Active drives", open_drives),
        ("applications", "Applications", len(apps)),
        ("students", "Shortlisted", counts["Shortlisted"]),
        ("interviews", "Interviews", upcoming),
        (
            "placements",
            "Offers" if role == "Student" else "Selected students",
            counts["Selected"] if role == "Student" else selected,
        ),
    ]


def dashboard(db):
    apps = listing(db)
    today = date.today()
    day_counts = Counter(a["applied_at"].date() for a in apps)
    statuses = Counter(a["status"] for a in apps)
    trends = {}
    for unit, n, step in [("Last 8 weeks", 8, 7), ("Last 7 days", 7, 1)]:
        marks = []
        for i in reversed(range(n)):
            end = today - timedelta(days=i * step)
            marks.append(
                (
                    end.strftime("%d %b"),
                    sum(day_counts[end - timedelta(days=j)] for j in range(step)),
                )
            )
        trends[unit] = marks
    return dict(
        stats=statistics(db, apps),
        trends=trends,
        breakdown=[(s, statuses[s]) for s in STATUSES],
        recent=apps[:5],
        total=len(apps),
    )


def export(columns, rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([title for _, title in columns])
    for row in rows:
        values = []
        for key, _ in columns:
            value = row.get(key, "")
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                value = "'" + value
            values.append(value)
        writer.writerow(values)
    return output.getvalue().encode("utf-8-sig")
