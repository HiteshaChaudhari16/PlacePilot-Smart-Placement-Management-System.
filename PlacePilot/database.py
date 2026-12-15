"""MongoDB access and shared account security. Run directly for initial setup."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from getpass import getpass
import hashlib
import hmac
import os
import re
import secrets
from functools import lru_cache
from bson.decimal128 import Decimal128
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError, ServerSelectionTimeoutError
from filelock import FileLock, Timeout
import config as cfg


class Problem(ValueError):
    """A validation or business rule that can safely be shown to a user."""


class Expired(Problem):
    pass


def require(ok, message):
    if not ok:
        raise Problem(message)


def clean(data, key, label, limit=100, optional=False):
    value = str(data.get(key, "")).strip()
    require(optional or value, f"Enter {label}.")
    require(len(value) <= limit, f"{label.capitalize()} allows up to {limit} characters.")
    return value


def number(value, label, low, high, integer=False):
    try:
        result = int(str(value)) if integer else Decimal(str(value))
        if not integer and (not result.is_finite() or result.as_tuple().exponent < -2):
            raise ValueError
        if Decimal(str(low)) <= result <= Decimal(str(high)):
            return result
    except (InvalidOperation, ValueError, OverflowError):
        pass
    fmt = "a whole number" if integer else "a number with up to two decimal places"
    raise Problem(f"{label} must be {fmt} between {low} and {high}.")


def parse_date(value, timed=False):
    try:
        if timed:
            return datetime.strptime(str(value).replace("T", " "), "%Y-%m-%d %H:%M")
        return date.fromisoformat(str(value))
    except (ValueError, TypeError):
        raise Problem("Use YYYY-MM-DD" + (" HH:MM (24-hour time)." if timed else ".")) from None


def choose(value, allowed):
    require(value in allowed, "Choose a valid option.")
    return value


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000)
    return salt + "$" + digest.hex()


def recovery_hash(code):
    return hashlib.sha256(code.strip().encode()).hexdigest()


def credentials(data):
    pw = data.get("password", "")
    require(10 <= len(pw) <= 128 and not pw.isspace(), "Use a password of 10–128 characters.")
    require(pw == data.get("confirm"), "The passwords do not match.")
    code = secrets.token_hex(16)
    return dict(password_hash=password_hash(pw), recovery_hash=recovery_hash(code)), code


@dataclass(frozen=True)
class User:
    role: str
    id: int
    version: int
    name: str = ""


@dataclass
class Field:
    key: str
    label: str
    kind: str = "text"
    default: object = ""
    options: tuple = ()
    required: bool = True


def dropdown(key, label, options, default=""):
    pairs = tuple(
        (str(o[0]), str(o[1])) if isinstance(o, tuple) else (str(o), str(o)) for o in options
    )
    require(pairs, "There are no available options for " + label.lower() + ".")
    return Field(key, label, "select", str(default) if default != "" else pairs[0][0], pairs)


@lru_cache(maxsize=1)
def client():
    return MongoClient(
        cfg.MONGO_URI,
        serverSelectionTimeoutMS=3500,
        connectTimeoutMS=3500,
        socketTimeoutMS=15000,
        appname="PlacePilot",
    )


def initialize(store):
    """Create indexes and derive read-only lists from embedded records."""
    store.command("ping")
    for name in cfg.ACCOUNTS.values():
        store[name].create_index("login_key", unique=True)
        store[name].create_index("email", unique=True)
    store.placement_drives.create_index([("company_id", 1), ("deadline", -1)])
    store.applications.create_index([("student_id", 1), ("drive_id", 1)], unique=True)
    store.applications.create_index("drive_id")
    store.applications.create_index("rounds.id", unique=True, sparse=True)
    existing = set(store.list_collection_names())
    for name, sub in (("interviews", "rounds"), ("placements", "offer")):
        if name not in existing:
            store.command(
                "create",
                name,
                viewOn="applications",
                pipeline=[
                    {"$unwind": "$" + sub},
                    {
                        "$replaceRoot": {
                            "newRoot": {
                                "$mergeObjects": [
                                    "$" + sub,
                                    {
                                        "_id": "$" + sub + ".id",
                                        "application_id": "$_id",
                                        "student_id": "$student_id",
                                        "drive_id": "$drive_id",
                                    },
                                ]
                            }
                        }
                    },
                ],
            )


def encode(value):
    if isinstance(value, Decimal):
        return Decimal128(value.quantize(Decimal("0.01")))
    if type(value) is date:
        return datetime.combine(value, datetime.min.time())
    if isinstance(value, dict):
        return {k: encode(v) for k, v in value.items()}
    if isinstance(value, list):
        return [encode(v) for v in value]
    return value


def decode(row):
    if row is None:
        return None
    row["id"] = row.pop("_id")
    for k, v in row.items():
        if isinstance(v, Decimal128):
            row[k] = v.to_decimal()
        if k in ("selected_on", "deadline") and isinstance(v, datetime):
            row[k] = v.date()
    return row


class DB:
    def __init__(self, store, user=None):
        self.store, self.user = store, user
        if user:
            name = cfg.ACCOUNTS[choose(user.role, cfg.ROLES)]
            record = self.one(name, {"_id": user.id})
            if not record or record["version"] != user.version:
                raise Expired("Please sign in again.")
            self.user = User(user.role, user.id, user.version, record["name"])

    def allow(self, *roles):
        require(
            self.user and self.user.role in roles, "You do not have permission for this action."
        )

    def one(self, name, query):
        return decode(self.store[name].find_one(encode(query)))

    def get(self, name, rid):
        record = self.one(name, {"_id": rid})
        require(record, "This record is no longer available.")
        return record

    def rows(self, name, query=None, sort=None, projection=None):
        records = self.store[name].find(encode(query or {}), projection)
        if sort:
            records = records.sort(sort)
        return [decode(doc) for doc in records]

    def count(self, name, query=None):
        return self.store[name].count_documents(encode(query or {}))

    def next_id(self, name):
        return self.store.counters.find_one_and_update(
            {"_id": name},
            {"$inc": {"value": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )["value"]

    def write(self, name, values, rid=None):
        values = encode(values)
        if name in cfg.ACCOUNTS.values() and "username" in values:
            values["login_key"] = values["username"].casefold()
            if not rid:
                values["version"] = 1
        if name == "placement_drives":
            self.get("companies", values["company_id"])
        if rid:
            changed = self.store[name].update_one({"_id": rid}, {"$set": values})
            require(changed.matched_count, "The record no longer exists.")
            return rid
        if name == "applications":
            values.setdefault("applied_at", datetime.now())
            values.setdefault("status", "Applied")
            values.setdefault("rounds", [])
        values["_id"] = self.next_id(name)
        return self.store[name].insert_one(values).inserted_id

    def delete(self, name, rid):
        links = {
            "companies": ("placement_drives", "company_id"),
            "students": ("applications", "student_id"),
            "placement_drives": ("applications", "drive_id"),
        }
        if name in links:
            child, key = links[name]
            require(not self.one(child, {key: rid}), "Remove linked records first.")
        if name == "interviews":
            result = self.store.applications.update_one(
                {"rounds.id": rid}, {"$pull": {"rounds": {"id": rid}}}
            )
            require(result.modified_count, "Interview unavailable.")
            return
        if name == "applications":
            app = self.get(name, rid)
            require(
                not app.get("rounds") and not app.get("offer"), "Remove linked records first."
            )
        require(self.store[name].delete_one({"_id": rid}).deleted_count, "Record unavailable.")


def call(user, function, *args):
    """Serialize the local desktop and web clients during cross-document checks."""
    try:
        cfg.HOME.mkdir(parents=True, exist_ok=True)
        with FileLock(str(cfg.HOME / "workspace.lock"), timeout=15):
            return function(DB(client()[cfg.DB_NAME], user), *args)
    except DuplicateKeyError:
        raise Problem("That username, email or application already exists.") from None
    except ServerSelectionTimeoutError:
        raise Problem("Start the MongoDB service and retry. Default port is 27017.") from None
    except Timeout:
        raise Problem("The workspace is busy. Please try again.") from None
    except PyMongoError:
        raise Problem(
            "MongoDB could not complete the request. Check your connection and access."
        ) from None


def sign_in(db, role, username, password):
    collection = cfg.ACCOUNTS[choose(role, cfg.ROLES)]
    row = db.one(collection, {"login_key": username.strip().casefold()})
    saved = row["password_hash"] if row else "0" * 32 + "$" + "0" * 64
    check = password_hash(password[:129], saved.split("$")[0])
    require(hmac.compare_digest(saved, check) and row, "Check the role, username and password.")
    return User(role, row["id"], row["version"], row["name"])


def reset(db, role, data):
    collection = cfg.ACCOUNTS[choose(role, cfg.ROLES)]
    row = db.one(collection, {"login_key": data.get("username", "").strip().casefold()})
    require(
        row and hmac.compare_digest(row["recovery_hash"], recovery_hash(data.get("code", ""))),
        "The username or recovery code is incorrect.",
    )
    values, code = credentials(data)
    db.write(collection, dict(**values, version=row["version"] + 1), row["id"])
    return code


def identity(data):
    name = clean(data, "name", "name")
    email = clean(data, "email", "email", 150).lower()
    require(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email), "Enter a valid email address.")
    return dict(name=name, email=email)


def username(data):
    value = clean(data, "username", "username", 40)
    require(
        re.fullmatch(r"[A-Za-z0-9_.-]{3,40}", value),
        "Use 3–40 letters, numbers, dots, dashes or underscores for the username.",
    )
    return value


def create_admin(db, data):
    require(not db.count("admin"), "An administrator already exists.")
    hashes, code = credentials(data)
    db.write("admin", dict(**identity(data), username=username(data), **hashes))
    return code


def setup():
    call(None, lambda db: initialize(db.store))
    if cfg.DEMO:
        from demo import seed

        call(None, seed)
        return
    if not call(None, lambda db: db.count("admin")):
        print("Create the first PlacePilot administrator")
        data = dict(
            name=input("Full name: "),
            email=input("Email: "),
            username=input("Username: "),
            password=getpass("New password (10-128 characters): "),
            confirm=getpass("Confirm: "),
        )
        print("Save this recovery code privately:", call(None, create_admin, data))
    print("MongoDB ready:", cfg.DB_NAME)


if __name__ == "__main__":
    try:
        setup()
    except (Problem, OSError) as exc:
        raise SystemExit(str(exc))
