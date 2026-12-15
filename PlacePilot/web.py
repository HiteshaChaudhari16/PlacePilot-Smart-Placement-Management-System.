"""Local Flask client for the same placement database. Start with python web.py."""

from datetime import date, timedelta
from functools import wraps
import math
import secrets
from flask import (
    Flask,
    request,
    render_template,
    session,
    redirect,
    url_for,
    abort,
    flash,
    send_file,
    Response,
)
from waitress import serve
import database as db
import config as cfg
import screens
import reports
import student_management as people

app = Flask(__name__)
app.config.update(
    SECRET_KEY=secrets.token_bytes(32),
    MAX_CONTENT_LENGTH=512 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    TRUSTED_HOSTS=["127.0.0.1", "localhost"],
)
app.jinja_env.filters["display"] = screens.display
app.jinja_env.globals.update(
    titles=screens.TITLES,
    demo_mode=cfg.DEMO,
    actions_map=screens.ACTIONS,
    roles=cfg.ROLES,
    danger=screens.DANGER,
    detail_items=screens.details,
)


@app.before_request
def csrf():
    if request.endpoint in ("static", "art"):
        return
    if request.method == "POST":
        token = request.form.get("csrf", "")
        if not session.get("csrf") or not secrets.compare_digest(
            token.encode(), session["csrf"].encode()
        ):
            abort(400, "Form expired. Reload the page and try again.")
    session.setdefault("csrf", secrets.token_urlsafe(32))


@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
        "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
    )
    if request.endpoint not in ("static", "art"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/campus.png")
def art():
    return send_file(cfg.BASE / "campus.png")


def signed_in(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "uid" not in session:
            return redirect(url_for("login"))
        user = db.User(session["role"], session["uid"], session["version"])
        try:
            return func(user, *args, **kwargs)
        except db.Expired as exc:
            session.clear()
            flash(str(exc), "error")
            return redirect(url_for("login"))
        except (ValueError, OSError) as exc:
            flash(str(exc), "error")
            return render_template("portal.html", screen="error"), 400

    return wrapper


@app.route("/", methods=["GET", "POST"])
def login():
    if "uid" in session:
        return redirect(url_for("workspace", page="dashboard"))
    if request.method == "POST":
        try:
            user = db.call(
                None,
                db.sign_in,
                request.form.get("role"),
                request.form.get("username", ""),
                request.form.get("password", ""),
            )
        except (ValueError, OSError) as exc:
            flash(str(exc), "error")
        else:
            session.clear()
            session.update(
                uid=user.id, role=user.role, version=user.version, csrf=secrets.token_urlsafe(32)
            )
            session.permanent = True
            response = redirect(url_for("workspace", page="dashboard"))
            if request.form.get("remember"):
                response.set_cookie(
                    "remember",
                    user.role + "|" + request.form["username"].strip(),
                    max_age=30 * 86400,
                    httponly=True,
                    samesite="Lax",
                )
            else:
                response.delete_cookie("remember")
            return response
    role, _, username = request.cookies.get("remember", "Admin|").partition("|")
    selected = request.form.get("role", request.args.get("role", role))
    if selected not in cfg.ROLES:
        selected = "Admin"
    if selected != role:
        username = ""
    return render_template(
        "portal.html",
        screen="login",
        role=selected,
        username=request.form.get("username", username),
        remembered=bool(username),
    )


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


def recovery_page(code, back):
    return render_template("portal.html", screen="code", code=code, back=back)


@app.route("/account/<mode>/<role>", methods=["GET", "POST"])
def account(mode, role):
    if "uid" in session:
        return redirect(url_for("workspace", page="dashboard"))
    if (
        role not in cfg.ROLES
        or mode not in ("register", "reset")
        or (role == "Admin" and mode == "register")
    ):
        abort(404)
    reset = mode == "reset"
    if request.method == "POST":
        try:
            if reset:
                code = db.call(None, db.reset, role, request.form)
            else:
                code = db.call(None, people.save_person, role, 0, request.form)
            return recovery_page(code, url_for("login", role=role))
        except (ValueError, OSError) as exc:
            flash(str(exc), "error")
    return render_template(
        "portal.html",
        screen="account",
        role=role,
        mode=mode,
        fields=people.RESET_FIELDS if reset else people.fields(role, True),
    )


def chart(points):
    peak = max(4, math.ceil(max(v for _, v in points) / 20) * 20)
    nodes = [
        (40 + i * 490 / (len(points) - 1), 176 - 157 * n / peak, label, n)
        for i, (label, n) in enumerate(points)
    ]
    line = " ".join(f"{x:.2f},{y:.2f}" for x, y, *_ in nodes)
    return dict(nodes=nodes, line=line, peak=peak)


@app.get("/workspace/<page>")
@signed_in
def workspace(user, page):
    view = db.call(user, screens.load, page)
    if page == "dashboard":
        view["charts"] = {key: chart(series) for key, series in view["trends"].items()}
    return render_template(
        "portal.html", screen="workspace", page=page, today=date.today(), **view
    )


@app.route("/workspace/<page>/<action>/<int:rid>", methods=["GET", "POST"])
@signed_in
def operation(user, page, action, rid):
    back = url_for("workspace", page=page)
    if page not in screens.DASHBOARDS[user.role].NAV:
        abort(403)
    if action == "details":
        view = db.call(user, screens.load, page)
        row = next((r for r in view.get("rows", []) if r["id"] == rid), None)
        if row is None:
            abort(404)
        return render_template("portal.html", screen="details", row=row, back=back)
    if request.method == "POST":
        try:
            code = db.call(user, screens.submit, action, rid, request.form.to_dict())
            if code:
                return recovery_page(code, back)
            flash("Application submitted." if action == "apply" else "Changes saved.", "success")
            return redirect(back)
        except db.Expired:
            raise
        except (ValueError, OSError) as exc:
            flash(str(exc), "error")
    try:
        spec = db.call(user, screens.form, action, rid)
    except db.Expired:
        raise
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(back)
    return render_template("portal.html", screen="edit", back=back, **spec)


@app.post("/reports/export")
@signed_in
def export(user):
    data = db.call(user, screens.load, "reports")
    allowed = {str(r["id"]): r for r in data["rows"]}
    ids = dict.fromkeys(request.form.get("ids", "").split(","))
    rows = [allowed[key] for key in ids if key in allowed]
    if not rows:
        flash("No matching placements to export.", "error")
        return redirect(url_for("workspace", page="reports"))
    return Response(
        reports.export(data["columns"], rows),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=Placements-{date.today()}.csv"},
    )


if __name__ == "__main__":
    db.setup()
    print("PlacePilot is available at http://127.0.0.1:5000  |  Press Ctrl+C to stop")
    serve(app, host="127.0.0.1", port=5000, threads=6)
