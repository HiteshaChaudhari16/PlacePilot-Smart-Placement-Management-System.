"""Local settings shared by the desktop client and Flask."""

import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PlacePilot"
DEMO = os.getenv("PLACEPILOT_DEMO") == "1"
DB_NAME = "placement_management_demo" if DEMO else "placement_management"
MONGO_URI = os.getenv("PLACEPILOT_MONGO_URI", "mongodb://127.0.0.1:27017")
HOME = HOME / DB_NAME
ROLES = ("Admin", "Student", "Company")
ACCOUNTS = dict(zip(ROLES, ("admin", "students", "companies")))
STATUSES = ("Applied", "Shortlisted", "Selected", "Rejected")
COLORS = ("#2563EB", "#8044E3", "#078578", "#D96017", "#CD327E")
NAVY, BLUE, BG, WHITE, TEXT, ACCENT = (
    "#101D35",
    "#2563EB",
    "#F1F5F9",
    "#FFFFFF",
    "#1E293B",
    "#DBEAFE",
)
MUTED, BORDER, RED = "#63748D", "#DFE7F2", "#C43853"
FONT = "Segoe UI" if os.name == "nt" else "Inter"
