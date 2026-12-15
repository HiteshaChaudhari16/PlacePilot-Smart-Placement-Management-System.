"""Split-screen sign-in, registration and recovery."""

import math
import time
import tkinter as tk
import customtkinter as c
from PIL import Image, ImageDraw, ImageTk
import database
from signup import signup
from ui import animate
from config import DEMO
import student_management as people
from config import BASE, BLUE, TEXT, MUTED, WHITE, BORDER, ROLES, HOME, FONT
from ui import frame, label, font, brand, button, symbol, form_dialog, show_code


def login(app):
    body = frame(app, WHITE)
    body.pack(fill="both", expand=True)
    left = frame(body, "#2049B9")
    left.place(x=0, y=0, relwidth=0.51, relheight=1)
    hero = tk.Canvas(left, highlightthickness=0, bg="#2049B9")
    hero.pack(fill="both", expand=True)
    art = Image.open(BASE / "campus.png").convert("RGB")

    colors = {"Admin": BLUE, "Student": "#7439CF", "Company": "#007972"}
    skies = {
        "Admin": ("Campus hiring,", "connected.", "#8046ED", "#93EDFF", "dashboard"),
        "Student": ("Your career", "starts here.", "#A336CD", "#FFD0F0", "cap"),
        "Company": ("Meet your", "future team.", "#008E87", "#75FCE5", "companies"),
    }

    def paint():
        w, h = hero.winfo_width(), hero.winfo_height()
        if w < 10 or h < 10:
            return
        heading, second, hue, tint, badge = skies[role.get()]
        pic = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(pic)
        for y in range(h):
            k = min(1, y / (h * 0.6))
            d.line(
                (0, y, w, y), fill=(round(15 + 17 * k), round(36 + 37 * k), round(94 + 91 * k))
            )
        violet = Image.new("RGB", (w, h), hue)
        glow = Image.radial_gradient("L").crop((0, 128, 128, 256))
        glow = glow.point(lambda x: max(0, 244 - 2 * x)).resize((w, h), Image.Resampling.BICUBIC)
        pic.paste(violet, (0, 0), glow)
        for radius in (67, 103, 144, 190, 238):
            d.ellipse((w - radius, -radius, w + radius, radius), outline=hue, width=1)
        target_h = round(h * 0.61)
        sw = max(w, round(target_h * art.width / art.height))
        sh = round(sw * art.height / art.width)
        crop = art.resize((sw, sh), Image.Resampling.LANCZOS)
        if sh > h * 0.68:
            sh = round(h * 0.68)
            crop = crop.crop((0, 0, sw, sh))
        fade = Image.new("L", (sw, sh), 255)
        fd = ImageDraw.Draw(fade)
        for y in range(max(1, int(sh * 0.15))):
            fd.line((0, y, sw, y), fill=int(255 * y / (sh * 0.15)))
        pic.paste(crop, ((w - sw) // 2, h - sh), fade)
        hero.image = ImageTk.PhotoImage(pic)
        hero.delete("all")
        hero.create_image(0, 0, anchor="nw", image=hero.image)
        hero.logo = ImageTk.PhotoImage(
            symbol("brand", WHITE, 38)._light_image.resize((40, 40), Image.Resampling.LANCZOS)
        )
        x = int(w * 0.09)
        hero.create_image(x, round(h * 0.085), anchor="w", image=hero.logo)
        hero.create_text(
            x + 51,
            round(h * 0.085),
            text="PlacePilot",
            fill=WHITE,
            anchor="w",
            font=(FONT, -26, "bold"),
        )
        size = min(int(w * 0.066), int(h * 0.057))
        hero.create_text(
            x,
            int(h * 0.195),
            text=heading,
            fill=WHITE,
            anchor="nw",
            font=(FONT, -size, "bold"),
        )
        hero.create_text(
            x,
            int(h * 0.195) + int(size * 1.17),
            text=second,
            fill=tint,
            anchor="nw",
            font=(FONT, -size, "bold"),
        )

        cx, cy = round(w * 0.81), round(h * 0.235)
        radius = min(w * 0.134, h * 0.12)
        hero.orbit = (cx, cy, radius)
        trajectory = [number for i in range(101) for number in path(i * math.pi / 50)]
        hero.create_line(*trajectory, fill=tint, width=1, dash=(2, 4), smooth=True)
        tile = Image.new("RGBA", (240, 240))
        pen = ImageDraw.Draw(tile)
        pen.rounded_rectangle(
            (3, 3, 236, 236),
            radius=62,
            fill=(255, 255, 255, 49),
            outline=(255, 255, 255, 163),
            width=4,
        )
        art_icon = symbol(badge, WHITE, 25)._light_image.resize(
            (132, 132), Image.Resampling.LANCZOS
        )
        tile.alpha_composite(art_icon, (54, 54))
        dim = max(40, round(0.85 * radius))
        hero.medal = ImageTk.PhotoImage(tile.resize((dim, dim), Image.Resampling.LANCZOS))
        hero.create_image(cx, cy, image=hero.medal, tags="medal")
        twinkle()

    def path(angle):
        x, y, radius = hero.orbit
        return (
            x + radius * (0.87 * math.cos(angle) + 0.28 * math.sin(angle)),
            y + radius * (-0.5 * math.cos(angle) + 0.5 * math.sin(angle)),
        )

    def twinkle():
        hero.delete("star")
        w, h = hero.winfo_width(), hero.winfo_height()
        if hasattr(hero, "orbit"):
            t = time.monotonic() if app.motion else 0
            cx, cy, radius = hero.orbit
            hero.coords("medal", cx, cy + math.sin(t * 1.65) * 4)
            theta = t * 0.81
            x, y = path(theta)
            dx, dy = path(theta + 0.02)
            course = math.atan2(dy - y, dx - x)
            size = radius * 0.14

            def point(a, scale):
                return (
                    x + size * math.cos(course + a) * scale,
                    y + size * math.sin(course + a) * scale,
                )

            hero.create_polygon(
                *point(0, 1.25),
                *point(2.5, 1),
                *point(math.pi, 0.48),
                *point(-2.5, 1),
                fill=WHITE,
                outline="",
                tags="star",
            )
        stars = [
            (0.54, 0.08, 5),
            (0.68, 0.135, 6),
            (0.94, 0.32, 7),
            (0.73, 0.37, 6),
            (0.12, 0.385, 4),
            (0.38, 0.40, 5),
        ]
        for i, (a, b, r) in enumerate(stars):
            x, y = w * a, h * b
            k = math.sin(time.monotonic() * 2.45 + i * 1.8) if app.motion else 0
            z = r * (0.8 + 0.35 * k)
            hero.create_polygon(
                x - z,
                y,
                x - z / 5,
                y - z / 5,
                x,
                y - z,
                x + z / 5,
                y - z / 5,
                x + z,
                y,
                x + z / 5,
                y + z / 5,
                x,
                y + z,
                x - z / 5,
                y + z / 5,
                fill=WHITE,
                outline="",
                tags="star",
            )

    def pulse():
        if not hero.winfo_exists():
            return
        if app.motion or getattr(hero, "animated", True):
            twinkle()
        hero.animated = app.motion
        app.after(33 if app.motion else 400, pulse)

    app.after(230, pulse)

    def resize(e):
        if getattr(hero, "timer", None):
            hero.after_cancel(hero.timer)
        hero.timer = hero.after(75, paint)

    hero.bind("<Configure>", resize)
    right = frame(body, WHITE)
    right.place(relx=0.51, rely=0, relwidth=0.49, relheight=1)
    app.motion_control(right).place(relx=0.96, rely=0.025, anchor="ne")
    form = frame(right, WHITE)
    form.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.73)
    remember_path = HOME / "remembered.txt"
    try:
        r, u = remember_path.read_text(encoding="utf-8").splitlines()
        if r not in ROLES:
            r, u = "Admin", ""
    except (OSError, ValueError):
        r, u = "Admin", ""
    role = tk.StringVar(value=r)
    remember = tk.BooleanVar(value=bool(u))
    label(form, "DEMO WORKSPACE" if DEMO else "SMART PLACEMENT MANAGEMENT", 12, BLUE, True).pack(
        anchor="w", pady=(0, 10)
    )
    label(form, "Welcome back", 34, TEXT, True).pack(anchor="w")
    hint = label(form, "Sign in to your placement workspace.", 14, MUTED)
    hint.pack(anchor="w", pady=(7, 25))
    label(form, "Sign in as", 13, TEXT, True).pack(anchor="w", pady=(0, 8))
    roles = c.CTkSegmentedButton(
        form,
        values=list(ROLES),
        variable=role,
        font=font(14, True),
        height=44,
        fg_color="#F0F4FA",
        selected_color=BLUE,
        selected_hover_color="#1E58D8",
        unselected_color="#F0F4FA",
        unselected_hover_color="#E3EDFC",
        text_color=TEXT,
        corner_radius=10,
        border_width=4,
    )
    roles.pack(fill="x")

    def color_roles(*_):
        tone = {"Admin": BLUE, "Student": "#7540D8", "Company": "#04796E"}[role.get()]
        roles.configure(selected_color=tone, selected_hover_color=tone)
        for name, b in roles._buttons_dict.items():
            b.configure(text_color=WHITE if role.get() == name else MUTED)

        submit_button.configure(fg_color=tone)
        if DEMO:
            hint.configure(text=f"Username {role.get().lower()}    ·    Password Demo@2027!")
        if hero.winfo_width() > 10:
            paint()

    def field(title, icon, hint, secret=False):
        label(form, title, 13, TEXT, True).pack(anchor="w", pady=(18, 7))
        box = frame(form, "#FBFCFF", 10, border_color="#D0DBE9", border_width=1, height=48)
        box.pack(fill="x")
        box.pack_propagate(False)
        label(box, "", image=symbol(icon, MUTED, 20)).pack(side="left", padx=(14, 6))
        w = c.CTkEntry(
            box,
            border_width=0,
            fg_color="#FBFCFF",
            text_color=TEXT,
            placeholder_text=hint,
            placeholder_text_color="#8998AD",
            font=font(14),
            show="•" if secret else "",
        )
        if secret:

            def toggle():
                w.configure(show="" if w.cget("show") else "•")
                eye.configure(image=symbol("eye", MUTED if w.cget("show") else BLUE, 20))

            eye = button(box, "", toggle, "plain", "eye", 36, 34)
            eye.pack(side="right", padx=(0, 6))
        w.pack(side="left", fill="x", expand=True, padx=(0, 7))
        w.bind("<FocusIn>", lambda e: box.configure(border_color=BLUE), add="+")
        w.bind("<FocusOut>", lambda e: box.configure(border_color="#D0DBE9"), add="+")
        return w

    username = field("Username", "user", "Enter your username")
    if u:
        username.insert(0, u)
    password = field("Password", "lock", "Enter your password", True)
    options = frame(form)
    options.pack(fill="x", pady=(11, 4))
    c.CTkCheckBox(
        options,
        text="Remember me",
        variable=remember,
        font=font(13),
        text_color=MUTED,
        fg_color=BLUE,
        checkbox_width=18,
        checkbox_height=18,
        border_width=1,
        border_color=MUTED,
        corner_radius=5,
    ).pack(side="left")

    def account(recover=False):
        kind = role.get()
        if app.busy:
            return
        if not recover:
            if kind == "Admin":
                return
            form.place_forget()
            password.delete(0, "end")
            error.configure(text="")

            def restore(code, name):
                app.bind("<Return>", submit)
                show_login()
                if code:
                    username.delete(0, "end")
                    username.insert(0, name)
                    show_code(app, code)

            signup(app, right, kind, colors[kind], restore)
            return

        def done(data, win, error):
            def success(code):
                win.destroy()
                role.set(kind)
                username.delete(0, "end")
                username.insert(0, data["username"])
                password.delete(0, "end")
                show_code(app, code)

            task = (database.reset, kind, data)
            app.job(task, success, error)

        spec = dict(
            title=f"Reset {kind.lower()} password",
            fields=people.RESET_FIELDS,
            save="Reset password",
        )
        form_dialog(app, spec, done)

    button(options, "Forgot password?", lambda: account(True), "quiet", height=30).pack(
        side="right"
    )
    error = label(form, "", 12, "#BB2B45", wraplength=350, justify="left")
    error.pack(fill="x", pady=2)

    def submit(event=None):
        if app.busy or not body.winfo_exists():
            return
        name, kind = username.get().strip(), role.get()

        def success(user):
            try:
                if remember.get():
                    HOME.mkdir(parents=True, exist_ok=True)
                    remember_path.write_text(kind + "\n" + name, encoding="utf-8")
                else:
                    remember_path.unlink(missing_ok=True)
            except OSError:
                app.notify("Could not save your username.", True)
            app.unbind("<Return>")
            app.start(user)

        app.job((database.sign_in, kind, name, password.get()), success, error)

    submit_button = button(form, "Sign in", submit, icon="arrow", height=48, compound="right")
    submit_button.pack(fill="x", pady=(4, 14))
    role.trace_add("write", color_roles)
    color_roles()
    app.bind("<Return>", submit)
    footer = frame(form)
    footer.pack()
    label(footer, "New here?", 13, MUTED).pack(side="left")
    for kind in ("Student", "Company"):

        def create(k=kind):
            role.set(k)
            account()

        button(footer, kind + " sign up", create, "quiet", height=30).pack(side="left")

    def show_login():
        def slide(t):
            if form.winfo_manager() != "place":
                return False
            form.place(relx=0.5 + 0.044 * (1 - t), rely=0.5, anchor="center", relwidth=0.73)

        form.place(relx=0.544 if app.motion else 0.5, rely=0.5, anchor="center", relwidth=0.73)
        animate(form, 490, slide)

    show_login()
