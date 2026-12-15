"""Optional, public practice accounts in a separate local database only."""

from datetime import date, datetime, timedelta
import config
import database as db
import student_management as people

PASSWORD = "Demo@2027!"


def seed(base):
    db.require(
        config.DEMO and base.store.name == "placement_management_demo",
        "Sample records require Demo Mode.",
    )
    if base.count("admin"):
        return

    def account(login, name):
        return dict(
            name=name,
            email=login + "@example.org",
            username=login,
            phone="9000000000",
            password=PASSWORD,
            confirm=PASSWORD,
        )

    # Use only the dedicated demo database. Existing demo records survive restarts.
    def register(role, data):
        collection = config.ACCOUNTS[role]
        row = base.one(collection, {"login_key": data["username"]})
        if not row:
            people.save_person(base, role, 0, data)
            row = base.one(collection, {"login_key": data["username"]})
        return row["id"]

    firms = []
    for i, name in enumerate(["Skyline Labs", "Nova Studio", "Pixel Grove", "Aster Systems"]):
        firms.append(
            register(
                "Company",
                dict(
                    account("company" if i == 0 else "firm" + str(i), name),
                    city="Pune",
                    industry="Technology",
                    contact="Aarav Rao",
                ),
            )
        )
    batch = date.today().year + 1
    students = []
    for i, name in enumerate(
        [
            "Riya Patil",
            "Isha Joshi",
            "Ved Rao",
            "Sana Iyer",
            "Dev Sharma",
            "Aditi Shah",
            "Ravi Desai",
            "Aman Mehta",
            "Mira Patil",
            "Kiran Rao",
            "Kriti Singh",
            "Om Shah",
        ]
    ):
        students.append(
            register(
                "Student",
                dict(
                    account("student" if i == 0 else "demo" + str(i), name),
                    course="MCA",
                    grad_year=batch,
                    cgpa="8.60",
                    backlogs=0,
                    skills="Python, Java, MongoDB",
                ),
            )
        )
    drives = []
    for i, title in enumerate(
        [
            "Java Developer",
            "Data Analyst",
            "Web Developer",
            "Python Engineer",
            "Software Trainee",
            "UX Designer",
        ]
    ):
        position = dict(company_id=firms[i % 4], title=title)
        row = base.one("placement_drives", position)
        drives.append(
            row["id"]
            if row
            else base.write(
                "placement_drives",
                dict(
                    **position,
                    location=["Pune", "Mumbai", "Bengaluru"][i % 3],
                    lpa=db.number(5 + i / 2, "CTC", 1, 100),
                    min_cgpa=db.number(7, "CGPA", 1, 10),
                    courses="MCA, B.TECH",
                    grad_year=batch,
                    deadline=date.today() + timedelta(days=14 + i),
                    state="Open",
                    max_backlogs=0,
                    description="Entry-level position for the next graduating batch."
                ),
            )
        )
    for i in range(32):
        sid, did = students[i % 12], drives[(i + i // 12 + 1) % len(drives)]
        if base.one("applications", {"student_id": sid, "drive_id": did}):
            continue
        status = [
            "Shortlisted",
            "Selected",
            "Applied",
            "Applied",
            "Rejected",
            "Shortlisted",
            "Applied",
        ][i % 7]
        if i in (0, 1, 2):
            did = drives[0] if i else drives[1]
        if base.one("applications", {"student_id": sid, "drive_id": did}):
            continue
        aid = base.write(
            "applications",
            dict(
                student_id=sid,
                drive_id=did,
                applied_at=datetime.now() - timedelta(days=(i * 11) % 54, hours=i % 8),
                status=status,
            ),
        )
        if status == "Selected":
            base.write(
                "applications",
                {
                    "offer": dict(
                        id=aid,
                        lpa=base.get("placement_drives", did)["lpa"],
                        selected_on=date.today(),
                    )
                },
                aid,
            )
        if i == 0:
            base.write(
                "applications",
                {
                    "rounds": [
                        dict(
                            id=base.next_id("interviews"),
                            stage="Technical",
                            mode="On campus",
                            venue="Seminar Hall 2",
                            status="Scheduled",
                            starts_at=(datetime.now() + timedelta(days=3)).replace(
                                hour=10, minute=0, second=0, microsecond=0
                            ),
                        )
                    ]
                },
                aid,
            )
    db.create_admin(base, account("admin", "Meera Desai"))
