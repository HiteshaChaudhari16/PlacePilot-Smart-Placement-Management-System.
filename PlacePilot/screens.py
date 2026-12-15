"""One set of page, form and permission rules for Tk and Flask."""

from datetime import date, datetime
import admin_dashboard
import company_dashboard
import student_dashboard
import applications as apps
import interviews
import placement_drives as drives
import reports
import student_management as people
from company_management import COMPANY_COLUMNS, owner
from config import ACCOUNTS
from database import require, number, choose

DASHBOARDS = {
    "Admin": admin_dashboard,
    "Student": student_dashboard,
    "Company": company_dashboard,
}
TITLES = dict(
    dashboard="Dashboard",
    students="Students",
    companies="Companies",
    profile="My profile",
    drives="Placement drives",
    applications="Applications",
    interviews="Interviews",
    placements="Placements",
    reports="Reports",
)
DESCRIPTIONS = dict(
    students="Manage student accounts and academic information.",
    companies="Manage recruiting partners and their contact details.",
    profile="Keep your contact and profile information up to date.",
    drives="Explore openings, deadlines and eligibility criteria.",
    applications="Review candidates and track placement decisions.",
    interviews="Keep track of rounds, meeting links and scheduled times.",
    placements="Review confirmed selections and annual packages.",
    reports="Filter confirmed offers by company or batch, then export the matching rows.",
)
ACTIONS = dict(
    new_student="Add student",
    edit_student="Edit student",
    delete_student="Delete student",
    new_company="Add company",
    edit_company="Edit company",
    delete_company="Delete company",
    new_drive="New drive",
    edit_drive="Edit drive",
    delete_drive="Delete drive",
    apply="Apply now",
    new_application="Add application",
    decision="Update status",
    delete_application="Delete application",
    withdraw="Withdraw",
    new_interview="Schedule interview",
    edit_interview="Edit interview",
    delete_interview="Delete interview",
    edit_offer="Edit placement",
    revoke="Remove placement",
    details="View details",
    export="Export CSV",
)
CONFIRM = {
    "apply": "Submit your application for this placement drive?",
    "withdraw": "Withdraw this pending application?",
    "revoke": "Remove this offer and return the application to Shortlisted?",
}
DANGER = {k for k in ACTIONS if k.startswith("delete_")} | {"withdraw", "revoke"}
PERSON = {"student": "Student", "company": "Company"}


def display(value):
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y, %H:%M")
    if isinstance(value, date):
        return value.strftime("%d %b %Y")
    return str(value) if value is not None and value != "" else "—"


def form_value(value):
    return value.strftime("%Y-%m-%d %H:%M") if isinstance(value, datetime) else str(value)


def load(db, page):
    user = db.user
    dash = DASHBOARDS[user.role]
    choose(page, dash.NAV)
    if page == "dashboard":
        return dict(
            user=user,
            title=dash.TITLE,
            subtitle=dash.SUBTITLE,
            primary=dash.PRIMARY,
            nav=dash.NAV,
            **reports.dashboard(db)
        )
    managing = user.role != "Student"
    primary, actions, filters = "", ["details"], []
    if page in ("students", "companies", "profile"):
        role = {"students": "Student", "companies": "Company"}.get(page, user.role)
        cols = people.STUDENT_COLUMNS if role == "Student" else COMPANY_COLUMNS
        rows = people.people(db, role)
        actions.append("edit_" + role.lower())
        if page != "profile":
            primary = "new_" + role.lower()
            actions.append("delete_" + role.lower())
        filters = ["course", "grad_year"] if role == "Student" else ["industry"]
    elif page == "drives":
        rows, cols, filters = drives.listing(db), drives.COLUMNS, ["availability"]
        if managing:
            primary = "new_drive"
            actions += ["edit_drive", "delete_drive"]
        else:
            actions.append("apply")
    elif page == "applications":
        rows, cols, filters = apps.listing(db), apps.COLUMNS, ["status"]
        actions.append("decision" if managing else "withdraw")
        if user.role == "Admin":
            primary = "new_application"
            actions.append("delete_application")
    elif page == "interviews":
        rows, cols, filters = interviews.listing(db), interviews.COLUMNS, ["status"]
        if managing:
            primary = "new_interview"
            actions += ["edit_interview", "delete_interview"]
    else:
        rows, cols, filters = reports.placements(db), reports.COLUMNS, ["company", "grad_year"]
        if page == "reports":
            primary = "export"
        elif managing:
            actions += ["edit_offer", "revoke"]
    if page in ("applications", "interviews", "placements"):
        omit = {"Student": "student", "Company": "company"}.get(user.role)
        cols = [(k, v) for k, v in cols if k != omit]
    options = [
        (key, dict(cols)[key], sorted({str(r[key]) for r in rows}))
        for key in filters
        if key in dict(cols)
    ]
    return dict(
        user=user,
        title=TITLES[page],
        subtitle=DESCRIPTIONS[page],
        nav=dash.NAV,
        primary=(primary, ACTIONS[primary]) if primary else None,
        actions=actions,
        rows=rows,
        columns=cols,
        filters=options,
    )


def details(row):
    labels = dict(
        lpa="CTC (₹ LPA)",
        min_cgpa="Minimum CGPA",
        cgpa="CGPA",
        grad_year="Graduation year",
        starts_at="Interview time",
        availability="Drive status",
        state="Publishing status",
    )
    return [
        (labels.get(k, k.replace("_", " ").capitalize()), display(v))
        for k, v in row.items()
        if k != "id" and not k.endswith("_id")
    ]


def form(db, action, rid=0):
    choose(action, ACTIONS)
    new = action.startswith("new_")
    require((new and not rid) or (not new and rid > 0), "Choose a record first.")
    key = action.split("_", 1)[-1]
    row, fields = {}, []
    if key in PERSON:
        role = PERSON[key]
        people.access(db, role, rid)
        if action.startswith("delete"):
            db.allow("Admin")
        fields = people.fields(role, new)
        if rid:
            row = db.get(ACCOUNTS[role], rid)
    elif key == "drive" or action == "apply":
        if rid:
            row = db.get("placement_drives", rid)
        if action == "apply":
            db.allow("Student")
            reasons = drives.eligibility(row, db.get("students", db.user.id))
            require(not reasons, reasons)
        else:
            if rid:
                owner(db, row["company_id"])
            fields = drives.fields(db, rid)
    elif action == "new_application":
        fields = apps.admin_fields(db)
    elif action in ("decision", "withdraw", "delete_application"):
        row = apps.application(db, rid)
        if action == "decision":
            fields = apps.decision_fields(db, rid)
        else:
            db.allow("Student" if action == "withdraw" else "Admin")
    elif key == "interview":
        fields = interviews.fields(db, rid)
        if rid:
            row = interviews.record(db, rid)
    elif action in ("edit_offer", "revoke"):
        db.allow("Admin", "Company")
        row = db.get("placements", rid)
        app = apps.application(db, row["application_id"])
        row.update(student=app["student"], title=app["title"])
        fields = apps.decision_fields(db, row["application_id"])[1:]
        for f in fields:
            f.required = True
    else:
        raise ValueError("Unknown action.")
    context = " · ".join(str(row[k]) for k in ("name", "student", "title", "stage") if row.get(k))
    warning = CONFIRM.get(action, "Permanently delete this record?" if action in DANGER else "")
    if action == "decision":
        context += "  •  Leaving Shortlisted cancels any scheduled interviews."
    if warning:
        fields = []
    else:
        for f in fields:
            if f.key in row:
                f.default = form_value(row[f.key])
    return dict(
        title=ACTIONS[action],
        fields=fields,
        context=context,
        warning=warning,
        danger=action in DANGER,
    )


def submit(db, action, rid, data):
    # Recheck the identifier, session and permissions at write time.
    form(db, action, rid)
    key = action.split("_", 1)[-1]
    if key in PERSON:
        if action.startswith("delete"):
            db.delete(ACCOUNTS[PERSON[key]], rid)
        else:
            return people.save_person(db, PERSON[key], rid, data)
    elif action == "delete_drive":
        db.delete("placement_drives", rid)
    elif key == "drive":
        drives.save(db, rid, data)
    elif action in ("delete_application", "withdraw"):
        apps.remove(db, rid)
    elif action == "new_application":
        apps.apply(
            db, number(data.get("drive_id"), "Drive", 1, 4294967295, True), data.get("student_id")
        )
    elif action == "apply":
        apps.apply(db, rid)
    elif action == "decision":
        apps.decide(db, rid, data)
    elif action == "delete_interview":
        db.delete("interviews", rid)
    elif key == "interview":
        interviews.save(db, rid, data)
    elif action == "edit_offer":
        offer = db.get("placements", rid)
        apps.decide(db, offer["application_id"], dict(data, status="Selected"))
    elif action == "revoke":
        reports.revoke(db, rid)
