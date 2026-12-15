"""MongoDB integration tests in a disposable, randomly named test database."""

import secrets
from datetime import date, timedelta

import database as db
import screens
import reports
import student_management as people


def check(ok, what):
    if not ok:
        raise RuntimeError(what)
    print("PASS", what)


def denied(action, what):
    try:
        action()
    except db.Problem:
        check(True, what)
    else:
        raise RuntimeError(what)


def exercise(cursor):
    base = db.DB(cursor)
    key = secrets.token_hex(5)
    password = secrets.token_urlsafe(20)

    def details(prefix):
        name = prefix + key
        return dict(
            name=name,
            username=name,
            email=name + "@example.org",
            phone="9000000000",
            password=password,
            confirm=password,
        )

    def account(role, data):
        return db.DB(cursor, db.sign_in(base, role, data["username"], password))

    company = dict(details("company"), industry="IT", city="Pune", contact="Recruiter")
    other = dict(details("other"), industry="IT", city="Pune", contact="Other recruiter")
    year = date.today().year + 1
    student = dict(details("student"), course="MCA", cgpa="7.90", grad_year=year, backlogs=0)
    code = people.save_person(base, "Student", 0, student)
    for values in (company, other):
        people.save_person(base, "Company", 0, values)
    denied(
        lambda: people.save_person(base, "Admin", 0, student), "Public admin registration blocked"
    )
    denied(
        lambda: db.sign_in(base, "Student", student["username"], "wrong"),
        "Wrong password blocked",
    )
    recruiter = account("Company", company)
    second = account("Company", other)
    candidate = account("Student", student)
    db.create_admin(base, details("admin"))
    admin_info = base.one("admin", {})
    office = db.DB(cursor, db.User("Admin", admin_info["id"], admin_info["version"]))

    def save(who, action, rid=0, **data):
        return screens.submit(who, action, rid, data)

    def rows(who, page):
        return screens.load(who, page)["rows"]

    def first(who, page):
        return rows(who, page)[0]["id"]

    drive = dict(
        title="Graduate developer",
        location="Pune",
        lpa="7.50",
        courses="MCA, BCA",
        min_cgpa="8.0",
        grad_year=year,
        max_backlogs=0,
        deadline=str(date.today() + timedelta(days=6)),
        state="Open",
    )
    save(recruiter, "new_drive", **drive)
    did = first(recruiter, "drives")
    denied(lambda: save(second, "delete_drive", did), "Other company cannot delete a drive")
    denied(lambda: save(candidate, "apply", did), "Low CGPA blocked")
    save(candidate, "edit_student", candidate.user.id, **dict(student, cgpa="8.50"))
    save(candidate, "apply", did)
    aid = first(candidate, "applications")
    denied(lambda: save(candidate, "apply", did), "Duplicate application blocked")
    denied(
        lambda: save(candidate, "decision", aid, status="Selected"), "Student cannot self-select"
    )
    denied(
        lambda: save(second, "decision", aid, status="Rejected"),
        "Other company cannot change a decision",
    )
    denied(lambda: screens.load(candidate, "reports"), "Student cannot view campus reports")
    save(candidate, "withdraw", aid)
    check(not rows(candidate, "applications"), "Pending application withdrawal")
    save(office, "new_application", student_id=candidate.user.id, drive_id=did)
    aid = first(recruiter, "applications")
    save(recruiter, "decision", aid, status="Shortlisted")
    when = str(date.today() + timedelta(days=1)) + " 10:00"
    event = dict(
        application_id=aid,
        stage="Technical",
        starts_at=when,
        mode="On campus",
        venue="Room 1",
        status="Scheduled",
    )
    save(recruiter, "new_interview", **event)
    iid = first(candidate, "interviews")
    save(office, "edit_interview", iid, **dict(event, venue="Room 2"))
    check(
        rows(candidate, "interviews")[0]["venue"] == "Room 2",
        "Interview creation and rescheduling",
    )
    offer = dict(status="Selected", lpa="8.70", selected_on=str(date.today()))
    save(recruiter, "decision", aid, **offer)
    pid = first(candidate, "placements")
    save(office, "edit_offer", pid, **dict(offer, lpa="9.10"))
    check(
        str(rows(candidate, "placements")[0]["lpa"]) == "9.10",
        "Selected candidate and salary update",
    )
    view = screens.load(office, "reports")
    check(
        student["name"].encode() in reports.export(view["columns"], view["rows"]),
        "CSV report includes selected student",
    )
    check(not rows(second, "placements"), "Company sees only its own offers")
    save(office, "revoke", pid)
    check(
        rows(candidate, "applications")[0]["status"] == "Shortlisted",
        "Offer removal restores shortlist",
    )
    save(office, "delete_interview", iid)
    save(office, "delete_application", aid)
    save(recruiter, "delete_drive", did)
    reset_data = dict(student, code=code)
    db.reset(base, "Student", reset_data)
    denied(lambda: db.reset(base, "Student", reset_data), "Recovery code cannot be reused")
    denied(lambda: db.DB(cursor, candidate.user), "Old session invalidated after reset")
    save(office, "delete_company", recruiter.user.id)
    save(office, "delete_student", candidate.user.id)
    check(not rows(second, "drives"), "Linked test records removed")


if __name__ == "__main__":
    test_name = "placepilot_test_" + secrets.token_hex(10)
    store = db.client()[test_name]
    try:
        db.initialize(store)
        exercise(store)
    finally:
        db.client().drop_database(test_name)
