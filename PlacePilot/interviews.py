"""Schedule and track recruitment rounds."""

from datetime import datetime, timedelta
from database import Field, clean, dropdown, choose, require, number, parse_date
from applications import application, joined

COLUMNS = [
    ("starts_at", "Date & time"),
    ("student", "Student"),
    ("company", "Company"),
    ("stage", "Round"),
    ("mode", "Mode"),
    ("status", "Status"),
]
MODES = ("Online", "On campus", "On site")
STATES = ("Scheduled", "Completed", "Cancelled")


def listing(db):
    rows = joined(db, "interviews", [("starts_at", 1)])
    return sorted(rows, key=lambda r: r["status"] != "Scheduled")


def record(db, rid):
    db.allow("Company", "Admin")
    interview = db.get("interviews", rid)
    application(db, interview["application_id"])
    return interview


def fields(db, rid):
    db.allow("Company", "Admin")
    if rid:
        record(db, rid)
        applicants = []
    else:
        rows = joined(db, "applications", [("_id", 1)], {"status": "Shortlisted"})
        require(rows, "Shortlist a candidate in Applications before scheduling an interview.")
        applicants = [
            dropdown(
                "application_id",
                "Candidate and position",
                [
                    (r["id"], f'{r["student"]} · {r["title"]} · {r["company"]} (#{r["id"]})')
                    for r in rows
                ],
            )
        ]
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d 10:00")
    return [
        *applicants,
        Field("stage", "Round", default="Technical"),
        Field("starts_at", "Date & time (YYYY-MM-DD HH:MM)", "datetime-local", tomorrow),
        dropdown("mode", "Mode", MODES),
        Field("venue", "Meeting link or address"),
        dropdown("status", "Status", STATES),
    ]


def save(db, rid, data):
    db.allow("Company", "Admin")
    aid = (
        record(db, rid)["application_id"]
        if rid
        else number(data.get("application_id"), "Application", 1, 4294967295, True)
    )
    app = application(db, aid)
    start = parse_date(data.get("starts_at"), True)
    state = choose(data.get("status"), STATES)
    if state == "Scheduled":
        require(app["status"] == "Shortlisted", "Shortlist the candidate first.")
        require(start > datetime.now(), "Choose a future interview time.")
        clash = db.one(
            "interviews",
            {
                "student_id": app["student_id"],
                "starts_at": start,
                "status": "Scheduled",
                "_id": {"$ne": rid or 0},
            },
        )
        require(not clash, "This student already has an interview at that time.")
    elif state == "Completed":
        require(start <= datetime.now(), "Future interviews cannot be completed.")
    require(
        not db.one(
            "interviews", {"application_id": aid, "starts_at": start, "_id": {"$ne": rid or 0}}
        ),
        "This application already has an interview at that time.",
    )
    rounds = db.get("applications", aid)["rounds"]
    event = dict(
        id=rid or db.next_id("interviews"),
        stage=clean(data, "stage", "round", 80),
        starts_at=start,
        mode=choose(data.get("mode"), MODES),
        venue=clean(data, "venue", "venue", 240),
        status=state,
    )
    rounds = [item for item in rounds if item["id"] != rid]
    db.write("applications", {"rounds": rounds + [event]}, aid)
