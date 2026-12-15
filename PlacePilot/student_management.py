"""Student records and account forms shared by both clients."""

from datetime import date
from copy import deepcopy
import re
from config import ACCOUNTS
from database import (
    Field,
    Problem,
    choose,
    clean,
    credentials,
    identity,
    number,
    require,
    username,
)

STUDENT_COLUMNS = [
    ("name", "Student"),
    ("course", "Course"),
    ("grad_year", "Batch"),
    ("cgpa", "CGPA"),
    ("backlogs", "Backlogs"),
    ("email", "Email"),
]
STUDENT_FIELDS = [
    Field("course", "Course (e.g. MCA)"),
    Field("grad_year", "Graduation year", "number", date.today().year + 1),
    Field("cgpa", "CGPA out of 10", "decimal"),
    Field("backlogs", "Backlogs", "number", 0),
    Field("skills", "Skills (optional)", required=False),
]
PASSWORD_FIELDS = [
    Field("password", "Password (10+ characters)", "password"),
    Field("confirm", "Confirm password", "password"),
]
RESET_FIELDS = [Field("username", "Username"), Field("code", "Recovery code"), *PASSWORD_FIELDS]


def fields(role, new):
    from company_management import COMPANY_FIELDS

    extra = STUDENT_FIELDS if role == "Student" else COMPANY_FIELDS
    return [
        Field("name", "Full name" if role == "Student" else "Company name"),
        Field("email", "Email address", "email"),
        Field("phone", "Phone number"),
        *deepcopy(extra),
        *([Field("username", "Username"), *PASSWORD_FIELDS] if new else []),
    ]


def access(db, role, rid):
    choose(role, ("Student", "Company"))
    if db.user and db.user.role == "Admin":
        return
    if rid:
        db.allow(role)
        require(db.user.id == rid, "You can only edit your own profile.")
    else:
        require(db.user is None, "Sign out to register.")


def people(db, role):
    access(db, role, db.user.id)
    collection = ACCOUNTS[role]
    query = {} if db.user.role == "Admin" else {"_id": db.user.id}
    return db.rows(
        collection,
        query,
        [("name", 1)],
        {"password_hash": 0, "recovery_hash": 0, "login_key": 0, "version": 0},
    )


def save_person(db, role, rid, data):
    from company_management import company_values

    access(db, role, rid)
    values = identity(data)
    phone = clean(data, "phone", "phone number", 20)
    require(
        re.fullmatch(r"\+?[\d ()-]+", phone) and 7 <= len(re.sub(r"\D", "", phone)) <= 15,
        "Enter a phone number with 7–15 digits.",
    )
    values["phone"] = phone
    if role == "Student":
        values.update(
            course=clean(data, "course", "course", 60).upper(),
            grad_year=number(data.get("grad_year"), "Graduation year", 2000, 2100, True),
            cgpa=number(data.get("cgpa"), "CGPA", 0, 10),
            backlogs=number(data.get("backlogs"), "Backlogs", 0, 100, True),
            skills=clean(data, "skills", "skills", 300, True),
        )
    else:
        values.update(company_values(data))
    code = None
    if rid:
        db.get(ACCOUNTS[role], rid)
    else:
        values["username"] = username(data)
        hashes, code = credentials(data)
        values.update(hashes)
    db.write(ACCOUNTS[role], values, rid)
    return code
