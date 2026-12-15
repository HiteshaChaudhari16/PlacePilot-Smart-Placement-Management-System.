"""Scope every pipeline query to the signed-in account."""

from datetime import date
from database import choose, dropdown, Field, number, parse_date, require
from placement_drives import eligibility, listing as drives
from config import STATUSES

COLUMNS = [
    ("student", "Student"),
    ("company", "Company"),
    ("title", "Position"),
    ("applied_at", "Applied on"),
    ("status", "Status"),
]


def scope(db):
    db.allow("Student", "Admin", "Company")
    if db.user.role == "Student":
        return {"student_id": db.user.id}
    if db.user.role == "Company":
        ids = db.store.placement_drives.distinct("_id", {"company_id": db.user.id})
        return {"drive_id": {"$in": ids}}
    return {}


def joined(db, collection, sort, extra=None):
    """Fetch referenced people and jobs in batches with explicit public fields."""
    rows = db.rows(collection, {**scope(db), **(extra or {})}, sort, {"rounds": 0, "offer": 0})

    def related(name, records, key, fields):
        query = {"_id": {"$in": list({r[key] for r in records})}}
        return {r["id"]: r for r in db.rows(name, query, projection=fields)}

    students = related(
        "students",
        rows,
        "student_id",
        ["name", "course", "grad_year", "phone", "email", "skills", "cgpa", "backlogs"],
    )
    drives = related(
        "placement_drives", rows, "drive_id", ["title", "location", "lpa", "company_id"]
    )
    companies = related("companies", drives.values(), "company_id", ["name", "email"])
    for row in rows:
        person = students[row["student_id"]]
        drive = drives[row["drive_id"]]
        employer = companies[drive["company_id"]]
        row.update(
            student=person["name"],
            company=employer["name"],
            title=drive["title"],
            location=drive["location"],
            recruiter_email=employer["email"],
        )
        for key in ("email", "phone", "cgpa", "skills", "course", "grad_year", "backlogs"):
            row[key] = person[key]
        if collection == "applications":
            row["lpa"] = drive["lpa"]
    return rows


def listing(db):
    return joined(db, "applications", [("applied_at", -1), ("_id", -1)])


def application(db, rid):
    records = joined(db, "applications", None, {"_id": rid})
    require(records, "Application unavailable.")
    return records[0]


def apply(db, drive_id, student_id=None):
    db.allow("Student", "Admin")
    sid = (
        db.user.id
        if db.user.role == "Student"
        else number(student_id, "Student", 1, 4294967295, True)
    )
    student = db.get("students", sid)
    drive = db.get("placement_drives", drive_id)
    reasons = eligibility(drive, student)
    require(not reasons, reasons)
    require(
        not db.one("applications", {"student_id": sid, "drive_id": drive_id}),
        "An application already exists for this drive.",
    )
    db.write("applications", dict(student_id=sid, drive_id=drive_id))


def admin_fields(db):
    db.allow("Admin")
    return [
        dropdown(
            "student_id",
            "Student",
            [
                (s["id"], f'{s["name"]} · {s["username"]}')
                for s in db.rows("students", sort=[("name", 1)], projection=["name", "username"])
            ],
        ),
        dropdown(
            "drive_id",
            "Open drive",
            [
                (d["id"], f'{d["title"]} · {d["company"]} · #{d["id"]}')
                for d in sorted(drives(db), key=lambda row: row["title"])
                if d["availability"] == "Open"
            ],
        ),
    ]


def decision_fields(db, rid):
    db.allow("Admin", "Company")
    app = application(db, rid)
    offer = db.one("placements", {"application_id": rid})
    return [
        dropdown("status", "Application status", STATUSES, app["status"]),
        Field(
            "lpa", "Offer in LPA (if selected)", "decimal", (offer or app)["lpa"], required=False
        ),
        Field(
            "selected_on",
            "Selection date (if selected)",
            "date",
            offer["selected_on"] if offer else date.today(),
            required=False,
        ),
    ]


def decide(db, rid, data):
    db.allow("Admin", "Company")
    app = application(db, rid)
    status = choose(data.get("status"), STATUSES)
    current = db.get("applications", rid)
    if current.get("offer") and status != "Selected":
        raise ValueError("Remove the placement before changing this selection.")
    update = {"status": status}
    if status == "Selected":
        day = parse_date(data.get("selected_on"))
        require(
            app["applied_at"].date() <= day <= date.today(),
            "Selection must be between application day and today.",
        )
        update["offer"] = dict(
            id=rid, selected_on=day, lpa=number(data.get("lpa"), "Offer", 0.01, 99999)
        )
    if status != "Shortlisted":
        rounds = current["rounds"]
        for event in rounds:
            if event["status"] == "Scheduled":
                event["status"] = "Cancelled"
        update["rounds"] = rounds
    # Status, offer and all cancelled interviews change in one atomic document write.
    db.write("applications", update, rid)


def remove(db, rid):
    app = application(db, rid)
    if db.user.role != "Admin":
        db.allow("Student")
        require(app["status"] == "Applied", "Only pending applications can be withdrawn.")
    db.delete("applications", rid)
