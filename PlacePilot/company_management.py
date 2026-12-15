"""Company profiles and ownership checks."""

from database import Field, clean, require

COMPANY_COLUMNS = [
    ("name", "Company"),
    ("industry", "Industry"),
    ("city", "Location"),
    ("contact", "Recruiter"),
    ("email", "Email"),
]
COMPANY_FIELDS = [
    Field("industry", "Industry"),
    Field("city", "City"),
    Field("contact", "Recruiter name"),
]


def company_values(data):
    return dict(
        industry=clean(data, "industry", "industry", 90),
        city=clean(data, "city", "city", 90),
        contact=clean(data, "contact", "recruiter name"),
    )


def owner(db, company_id):
    db.allow("Admin", "Company")
    require(
        db.user.role == "Admin" or db.user.id == company_id,
        "This drive belongs to another company.",
    )


def company_choices(db):
    db.allow("Admin")
    return [
        (r["id"], f'{r["name"]} · #{r["id"]}')
        for r in db.rows("companies", sort=[("name", 1)], projection={"name": 1})
    ]
