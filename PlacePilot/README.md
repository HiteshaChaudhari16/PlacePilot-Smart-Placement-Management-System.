# PlacePilot | Smart Placement Management with MongoDB

This package includes the web and desktop clients. The preview video is available separately.

## Windows 11 quick start

1. Use Extract All on the ZIP, or run `py Create_Placement.py` to create the same project folder. Open the folder containing `start.py` in VS Code.
2. Install 64-bit [Python 3.12 or 3.13](https://www.python.org/downloads/windows/) with pip, the launcher and Tcl/Tk.
3. Install [MongoDB Community Server](https://www.mongodb.com/try/download/community) for Windows and choose to run MongoDB as a Windows service. The default connection is `mongodb://127.0.0.1:27017`. Compass is an optional database viewer.
4. Double-click **Demo-Web.bat**. The first run creates a virtual environment, downloads the Python requirements and loads sample data. Allow the first launch to complete before opening the second client. The browser opens once the web server is ready. Keep the terminal open. For the desktop interface, use **Demo-Desktop.bat**.

## Login credentials for practice

| Select this role | Username | Password |
| --- | --- | --- |
| Admin | admin | Demo@2027! |
| Student | student | Demo@2027! |
| Company | company | Demo@2027! |

These public credentials belong only to the demo database. Anyone using these practice accounts can see changes made in Demo Mode. Use fictional information. Changes persist when you reopen the demo. The data loads once, so deleted sample accounts are not recreated on launch.

## Start with your own accounts

Run **Start-Web.bat** or **Start-Desktop.bat**. Set up the first admin in the terminal with a name, email, username and a private password of 10–128 characters. No characters appear while typing the password. Save the recovery code privately. Sign in as Admin using the credentials you just created. Other students and companies can use Sign up. Public admin sign-up is disabled.

Both clients use the same database when started in the same mode. Use Refresh to see changes from the other client. The regular database starts empty except for the administrator. Earlier MySQL records are left intact and are not copied automatically. If your previous system has live data, keep a backup and arrange a separate migration before switching over.

## VS Code commands

Choose Terminal → New Terminal. Use one command per terminal.

| Purpose | Command |
| --- | --- |
| Web demo | `py start.py --demo` |
| Desktop demo | `py start.py --demo --desktop` |
| Regular web | `py start.py` |
| Regular desktop | `py start.py --desktop` |

If you prefer manual setup, use PowerShell in the project folder. These commands start the regular web version.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe database.py
.\.venv\Scripts\python.exe web.py
```

For desktop, replace the last command with `.\.venv\Scripts\python.exe main.py`. For the optional integration checks run `.\.venv\Scripts\python.exe verify.py`. These use a uniquely named temporary database and remove it afterwards. The account running the checks needs permission to create and remove that test database.

## Try a placement

1. Sign in as Student and open Placement drives. Choose the Java Developer position at Skyline Labs. Review Eligibility and apply.
2. Open the desktop demo as Company. In Applications choose Riya Patil for that position, open Update status and select Shortlisted. Schedule an interview from Interviews.
3. Return to Student, refresh and check Interviews. The recruiter can update the application to Selected and specify the offer. Changing away from Shortlisted cancels pending interviews.
4. Sign in as Admin. Filter Reports by student or company and export to CSV. Dashboard totals count unique selected students separately from selected applications.

The three colour buttons on the web version switch themes. The pause control stops decorative motion. On desktop, use Pause motion. The sign-up steps preserve your entries when you go Back. For forgotten passwords, select the correct role and enter your username and private recovery code. Store the new code after a reset.

## Database layout

PyMongo connects to `placement_management` for normal use and `placement_management_demo` for the local demo. Both clients are intended for one Windows user on one computer. Keep the service private. For normal mode you can supply a connection string through the environment variable `PLACEPILOT_MONGO_URI`. Keep credentials outside the source files. A custom account needs permission to read, write, and create indexes and views. The demo launcher always uses the local default address.

| MongoDB object | Purpose |
| --- | --- |
| admin, students, companies | Separate account collections with case-insensitive login keys, unique emails per role, salted password hashes and hashed recovery codes |
| placement_drives | References a company and stores eligibility rules |
| applications | References student and drive, unique per pair, embeds interview rounds and the selected offer |
| interviews, placements | Read-only MongoDB views of embedded data. Edit via the app. Offers and status changes use one atomic application update. |
| counters | Generates numeric identifiers used in forms and URLs |

A local file lock serializes related checks across the two clients on the same Windows account. The project is designed for local use. A distributed deployment would need additional database-level coordination, authentication and hosting configuration.

## Source map

| Files | Responsibility |
| --- | --- |
| start.py, four BAT files, requirements.txt | Windows startup and package installation |
| database.py, config.py, demo.py, verify.py | MongoDB connections, validation, account setup, sample records and tests |
| main.py, login.py, signup.py, ui.py, campus.png | Tkinter, ttk, CustomTkinter, Pillow and the animated account screens |
| web.py, templates/portal.html, static/style.css, static/app.js, static/auth.css, static/auth.js | Flask, Waitress, browser forms and animation |
| screens.py, admin_dashboard.py, student_dashboard.py, company_dashboard.py | Role menus, actions and screen data |
| student_management.py, company_management.py, placement_drives.py | Profiles, openings and eligibility |
| applications.py, interviews.py, reports.py | Hiring workflow and CSV export |

## Troubleshooting

- If MongoDB is unavailable, press Win + R, type `services.msc`, then start the MongoDB service. Restart the launcher.
- If Edge says connection refused, wait for the terminal to print the complete browser address. The launcher chooses a different port if port 5000 is occupied. Use that exact address and keep the terminal running. Port 27017 belongs to the database.
- If a demo password fails, confirm you opened a Demo launcher and selected the matching role. For a regular account, use the password set during setup or registration.
- If the Python launcher is unavailable, use `python` in place of `py`. Internet access is needed for first-time installation.
