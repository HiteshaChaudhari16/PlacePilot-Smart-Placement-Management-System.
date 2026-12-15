"""Placement opportunities and eligibility rules."""

from datetime import date, timedelta
from database import Field, choose, clean, dropdown, number, parse_date, require
from company_management import company_choices, owner

COLUMNS = [
    ("title", "Position"),
    ("company", "Company"),
    ("location", "Location"),
    ("lpa", "CTC (LPA)"),
    ("deadline", "Apply by"),
    ("availability", "Status"),
]


def fields(db, rid):
    db.allow("Admin", "Company")
    company = (
        [dropdown("company_id", "Company", company_choices(db))]
        if (db.user.role == "Admin" and not rid)
        else []
    )
    return [
        *company,
        Field("title", "Position"),
        Field("location", "Location"),
        Field("lpa", "Annual CTC (₹ lakh)", "decimal"),
        Field("courses", "Courses, comma-separated or All", default="All"),
        Field("min_cgpa", "Minimum CGPA", "decimal", "6.00"),
        Field("grad_year", "Graduation year (0 for all)", "number", "0"),
        Field("max_backlogs", "Maximum backlogs", "number", "0"),
        Field("deadline", "Deadline (YYYY-MM-DD)", "date", date.today() + timedelta(days=14)),
        dropdown("state", "Status", ["Open", "Closed"]),
        Field("description", "Role description (optional)", required=False),
    ]


def save(db, rid, data):
    db.allow("Admin", "Company")
    if rid:
        company = db.get("placement_drives", rid)["company_id"]
    elif db.user.role == "Company":
        company = db.user.id
    else:
        company = number(data.get("company_id"), "Company", 1, 4294967295, True)
    owner(db, company)
    deadline = parse_date(data.get("deadline"))
    state = choose(data.get("state"), ("Open", "Closed"))
    require(
        state == "Closed" or deadline >= date.today(),
        "An open drive needs a current or future deadline.",
    )
    courses = [
        c.strip().upper()
        for c in clean(data, "courses", "eligible courses", 240).split(",")
        if c.strip()
    ]
    require(
        courses and len(", ".join(courses)) <= 240, "Enter a course list up to 240 characters."
    )
    year = number(data.get("grad_year"), "Graduation year", 0, 2100, True)
    require(year == 0 or year >= 2000, "Use 0 or a year from 2000 to 2100.")
    db.write(
        "placement_drives",
        dict(
            company_id=company,
            title=clean(data, "title", "position"),
            location=clean(data, "location", "location", 90),
            lpa=number(data.get("lpa"), "CTC", 0.01, 99999),
            min_cgpa=number(data.get("min_cgpa"), "CGPA", 0, 10),
            courses=", ".join(courses),
            grad_year=year,
            state=state,
            deadline=deadline,
            max_backlogs=number(data.get("max_backlogs"), "Backlogs", 0, 100, True),
            description=clean(data, "description", "description", 1000, True),
        ),
        rid,
    )


def eligibility(drive, student):
    failures = []
    if drive["state"] != "Open" or drive["deadline"] < date.today():
        failures.append("Applications are closed")
    courses = {c.strip().upper() for c in drive["courses"].split(",")}
    if "ALL" not in courses and student["course"].upper() not in courses:
        failures.append("Eligible courses: " + drive["courses"])
    if student["cgpa"] < drive["min_cgpa"]:
        failures.append(f'Minimum CGPA: {drive["min_cgpa"]}')
    if drive["grad_year"] and drive["grad_year"] != student["grad_year"]:
        failures.append(f'Graduation year: {drive["grad_year"]}')
    if student["backlogs"] > drive["max_backlogs"]:
        failures.append(f'Maximum backlogs: {drive["max_backlogs"]}')
    return " • ".join(failures)


def listing(db):
    user = db.user
    where = {"company_id": user.id} if user.role == "Company" else {}
    drives = db.rows("placement_drives", where, [("deadline", -1), ("_id", -1)])
    firms = {
        c["id"]: c
        for c in db.rows(
            "companies",
            {"_id": {"$in": list({d["company_id"] for d in drives})}},
            projection={"name": 1, "email": 1},
        )
    }
    for d in drives:
        company = firms[d["company_id"]]
        d.update(company=company["name"], recruiter_email=company["email"])
    if user.role == "Student":
        student = db.get("students", user.id)
        applied = {
            a["drive_id"]
            for a in db.rows("applications", {"student_id": user.id}, projection={"drive_id": 1})
        }
    for d in drives:
        active = d["state"] == "Open" and d["deadline"] >= date.today()
        d["availability"] = "Open" if active else "Closed"
        if user.role == "Student":
            reasons = eligibility(d, student)
            if d["id"] in applied:
                d["availability"], d["eligibility"] = "Applied", "Application submitted"
            elif active:
                d["availability"] = "Ineligible" if reasons else "Eligible"
                d["eligibility"] = reasons or "All eligibility requirements met."
            else:
                d["eligibility"] = reasons
    return drives
