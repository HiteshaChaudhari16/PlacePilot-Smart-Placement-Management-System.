"""Shared Windows desktop components. All Tk operations run on the UI thread."""

import math
import time
import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path
from functools import lru_cache
from datetime import date
import customtkinter as c
from PIL import Image, ImageDraw, ImageTk
from config import NAVY, BLUE, BG, WHITE, TEXT, ACCENT, FONT, MUTED, BORDER, RED, COLORS
import screens
import reports

STATUS = {"Applied": BLUE, "Shortlisted": "#8545EE", "Selected": "#028775", "Rejected": "#E34F74"}
PASTELS = ["#F0F5FF", "#F6F1FF", "#E9FAF7", "#FFF4EA", "#FFF0F7"]


def animate(widget, duration, draw, delay=0):
    """Use elapsed time so slow machines skip frames instead of queuing them."""
    app = widget.winfo_toplevel()
    if not getattr(app, "motion", True):
        draw(1.0)
        return
    start = time.monotonic() + delay / 1000

    def tick():
        if not widget.winfo_exists():
            return
        fraction = min(1.0, max(0.0, (time.monotonic() - start) * 1000 / duration))
        if not app.motion:
            fraction = 1.0
        if draw(1 - (1 - fraction) ** 3) is False:
            return
        if fraction < 1:
            app.after(24, tick)

    app.after(delay, tick)


def counter(parent, value, size=27, delay=0):
    number = label(parent, "0", size, NAVY, True)

    def step(t):
        number.configure(text=f"{round(t * value):,}")

    animate(number, 940, step, delay)
    return number


def banner(parent, data, primary):
    """Paint the sky on resize. Only the small plane moves during takeoff."""
    height = round(parent._apply_widget_scaling(103))
    sky = tk.Canvas(parent, width=1, height=height, bg=BG, highlightthickness=0)
    sky.pack(fill="x")
    key, caption = data["primary"]
    cta = button(
        sky,
        caption,
        primary,
        "light",
        "drives" if key == "drives" else "plus",
        width=142,
        height=42,
        bg_color="#7153E5",
    )
    cta.place(relx=0.978, rely=0.5, anchor="e")

    def resize(event):
        w, h = event.width, event.height
        if w < 40 or h < 20:
            return
        r = h / 103
        sky.delete("all")
        field = Image.new("RGB", (w, h), BG)
        draw = ImageDraw.Draw(field)
        for x in range(w):
            mix = min(1, x / (w * 0.84))
            draw.line(
                (x, 0, x, h), (round(31 + 82 * mix), round(78 + 5 * mix), round(215 + 14 * mix))
            )
        for j in range(12):
            radius = round(r * (28 + j * 13))
            draw.ellipse((w - radius, -radius, w + radius, radius), outline="#8066EC")
        mask = Image.new("L", field.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, w - 1, h - 1), radius=round(17 * r), fill=255
        )
        sky.bg = ImageTk.PhotoImage(
            Image.composite(field, Image.new("RGB", field.size, BG), mask)
        )
        sky.create_image(0, 0, image=sky.bg, anchor="nw")
        for y, text, size, color in [
            (38, data["title"], 27, WHITE),
            (72, data["subtitle"], 14, "#EFF6FF"),
        ]:
            sky.create_text(
                24 * r,
                y * r,
                anchor="w",
                text=text,
                fill=color,
                tags="copy",
                font=(FONT, -round(size * r), "bold" if size > 15 else "normal"),
            )
        x0 = max(sky.bbox("copy")[2] + 28 * r, w * 0.5)
        x1 = w - 211 * r
        if x1 - x0 < 58 * r:
            return

        def path(t):
            return (x0 + (x1 - x0) * t, h * (0.75 - 0.41 * t - 0.12 * math.sin(2 * math.pi * t)))

        points = [v for n in range(41) for v in path(n / 40)]
        sky.create_line(*points, fill="#CEDFFF", width=2, dash=(3, 5), smooth=True)
        for x, y, size in [
            (x0 + 13 * r, 25 * r, 7 * r),
            (x1 - 40 * r, 76 * r, 6 * r),
            (x1 - 80 * r, 19 * r, 3 * r),
        ]:
            sky.create_polygon(
                x - size,
                y,
                x - 1,
                y - 1,
                x,
                y - size,
                x + 1,
                y - 1,
                x + size,
                y,
                x + 1,
                y + 1,
                x,
                y + size,
                x - 1,
                y + 1,
                fill="#C9EBFF",
            )
        plane = Image.new("RGBA", (176, 144))
        pen = ImageDraw.Draw(plane)
        pen.polygon([(2, 54), (174, 2), (87, 139), (70, 85)], fill="white")
        pen.polygon([(174, 2), (56, 77), (57, 114), (72, 87)], fill="#8AD9FF")
        sky.plane = ImageTk.PhotoImage(
            plane.resize((round(45 * r), round(37 * r)), Image.Resampling.LANCZOS)
        )
        progress = getattr(sky, "progress", 0)
        item = sky.create_image(*path(progress), image=sky.plane)

        def glide(t):
            if not sky.type(item):
                return False
            sky.progress = progress + (1 - progress) * t
            sky.coords(item, *path(sky.progress))

        if progress < 1:
            animate(sky, 1450 * (1 - progress), glide, 80 if progress == 0 else 0)

    sky.bind("<Configure>", resize)


def font(size=14, bold=False):
    return c.CTkFont(family=FONT, size=size, weight="bold" if bold else "normal")


def label(parent, text, size=14, color=TEXT, bold=False, **opts):
    return c.CTkLabel(
        parent,
        text=text,
        font=font(size, bold),
        text_color=color,
        height=size + 5,
        anchor="w",
        **opts,
    )


def frame(parent, color="transparent", radius=0, **opts):
    return c.CTkFrame(parent, fg_color=color, corner_radius=radius, **opts)


def card(parent, **opts):
    return frame(parent, WHITE, 15, border_width=1, border_color=BORDER, **opts)


@lru_cache(maxsize=150)
def symbol(name, color=WHITE, size=20):
    """Draw crisp single-weight navigation symbols at high resolution."""
    s = 5
    img = Image.new("RGBA", (24 * s, 24 * s))
    d = ImageDraw.Draw(img)

    def coords(values):
        return tuple(round(x * s) for x in values)

    def line(*p):
        d.line(coords(p), fill=color, width=9, joint="curve")

    def rect(*p):
        d.rounded_rectangle(coords(p), radius=8, outline=color, width=9)

    def ring(*p):
        d.ellipse(coords(p), outline=color, width=9)

    if name == "brand":
        d.rounded_rectangle(coords((0, 0, 24, 24)), radius=32, fill=BLUE)
        d.polygon(coords((4, 11, 19, 4, 13, 20, 10, 14, 16, 8, 8, 13)), fill=WHITE)
        d.polygon(coords((6, 15, 9, 16, 5, 19)), fill="#8CD6FF")
    elif name == "cap":
        line(2, 9, 12, 4, 22, 9, 12, 14, 2, 9)
        line(6, 11, 6, 16, 12, 19, 18, 16, 18, 11)
        line(22, 9, 22, 16)
    elif name == "dashboard":
        for x in [3, 13]:
            for y in [3, 13]:
                rect(x, y, x + 8, y + 8)
    elif name in ("students", "profile", "user"):
        ring(5, 3, 13, 11)
        line(2, 21, 2, 18, 4, 15, 7, 14, 11, 14, 14, 15, 16, 18, 16, 21)
        if name == "students":
            line(16, 4, 18, 5, 19, 8, 18, 10, 16, 11)
            line(18, 14, 21, 16, 22, 19, 22, 21)
    elif name == "companies":
        rect(3, 3, 15, 21)
        line(15, 9, 21, 9, 21, 20, 15, 20)
        for y in [7, 11, 15]:
            for x in [6, 10]:
                line(x, y, x + 2, y)
    elif name == "drives":
        rect(2, 7, 22, 21)
        line(8, 7, 8, 4, 16, 4, 16, 7)
        line(2, 12, 12, 14, 22, 12)
        line(12, 12, 12, 16)
    elif name in ("applications", "reports"):
        rect(4, 2, 20, 22)
        if name == "applications":
            for y in [8, 12, 16]:
                line(8, y, 16 if y < 16 else 13, y)
        else:
            for x, y in [(8, 13), (12, 7), (16, 10)]:
                line(x, 18, x, y)
    elif name == "interviews":
        rect(2, 5, 22, 22)
        line(2, 10, 22, 10)
        for x in (7, 17):
            line(x, 2, x, 8)
        line(8, 15, 11, 18, 16, 13)
    elif name == "placements":
        ring(2, 2, 22, 22)
        line(7, 12, 11, 16, 17, 9)
    elif name == "logout":
        line(11, 3, 4, 3, 4, 21, 11, 21)
        line(10, 12, 22, 12)
        line(17, 7, 22, 12, 17, 17)
    elif name == "refresh":
        d.arc(coords((3, 3, 21, 21)), -45, 248, fill=color, width=10)
        line(15, 6, 20, 6, 20, 1)
    elif name == "plus":
        line(12, 4, 12, 20)
        line(4, 12, 20, 12)
    elif name == "lock":
        rect(4, 10, 20, 22)
        d.arc(coords((7, 2, 17, 16)), 180, 360, fill=color, width=10)
        line(12, 14, 12, 18)
    elif name == "arrow":
        line(2, 12, 21, 12)
        line(14, 5, 21, 12, 14, 19)
    elif name == "search":
        ring(3, 3, 17, 17)
        line(15, 15, 22, 22)
    elif name == "eye":
        line(1, 12, 5, 7, 9, 5, 15, 5, 19, 7, 23, 12, 19, 17, 15, 19, 9, 19, 5, 17, 1, 12)
        ring(9, 9, 15, 15)
    elif name == "export":
        line(12, 2, 12, 16)
        line(6, 10, 12, 16, 18, 10)
        line(3, 16, 3, 21, 21, 21, 21, 16)
    return c.CTkImage(light_image=img, size=(size, size))


def button(parent, text, command, kind="main", icon="", width=0, height=38, **opts):
    bg, fg, hover = {
        "main": (BLUE, WHITE, "#1B4FC8"),
        "light": ("#EDF4FF", BLUE, "#DBEAFE"),
        "quiet": ("transparent", BLUE, "#EFF5FF"),
        "danger": ("#FFF0F2", RED, "#FFE0E7"),
        "plain": ("transparent", MUTED, BG),
    }[kind]
    return c.CTkButton(
        parent,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=9,
        font=font(13, True),
        text_color=fg,
        fg_color=bg,
        hover_color=hover,
        image=symbol(icon, fg, 18) if icon else None,
        border_spacing=10 if text else 3,
        **opts,
    )


def brand(parent):
    return c.CTkLabel(
        parent,
        text="PlacePilot",
        image=symbol("brand", WHITE, 38),
        compound="left",
        padx=10,
        font=font(23, True),
        text_color=WHITE,
    )


def avatar(parent, name, size=36):
    initials = "".join(part[0] for part in name.split()[:2]).upper()
    return c.CTkLabel(
        parent,
        text=initials,
        font=font(13, True),
        width=size,
        height=size,
        corner_radius=size // 2,
        fg_color=ACCENT,
        text_color="#2655BC",
    )


def entry(parent, **kwargs):
    return c.CTkEntry(
        parent,
        fg_color="#FAFCFF",
        border_width=1,
        border_color="#CCD8E8",
        text_color=TEXT,
        font=font(14),
        height=41,
        corner_radius=9,
        **kwargs,
    )


def select(parent, values, command=None, width=145):
    return c.CTkOptionMenu(
        parent,
        values=values,
        command=command,
        width=width,
        height=36,
        font=font(13),
        dynamic_resizing=False,
        dropdown_font=font(13),
        fg_color="#F1F5FB",
        text_color=TEXT,
        button_color="#E8EFFA",
        button_hover_color=ACCENT,
        dropdown_fg_color=WHITE,
        dropdown_text_color=TEXT,
        corner_radius=8,
    )


def popup(app, title, width=560, height=480):
    win = c.CTkToplevel(app, fg_color=WHITE)
    win.withdraw()
    win.transient(app)
    win.title(title)
    width = min(width, app.winfo_screenwidth() - 50)
    height = min(height, app.winfo_screenheight() - 100)
    x = app.winfo_rootx() + (app.winfo_width() - width) // 2
    y = app.winfo_rooty() + (app.winfo_height() - height) // 2
    win.geometry(f"{width}x{height}+{max(x,0)}+{max(y,0)}")
    win.minsize(min(420, width), min(275, height))
    win.bind("<Escape>", lambda e: win.destroy() if not app.busy else None)
    win.protocol("WM_DELETE_WINDOW", lambda: win.destroy() if not app.busy else None)
    win.deiconify()
    win.grab_set()
    win.focus_force()
    return win


def show_code(app, code):
    win = popup(app, "Recovery code", 520, 294)
    label(win, "Save your recovery code", 22, TEXT, True).pack(padx=26, pady=(28, 10), anchor="w")
    label(
        win,
        "Keep this code private. You will need it to reset your password.",
        13,
        MUTED,
        wraplength=435,
        justify="left",
    ).pack(anchor="w", padx=26)
    value = entry(win)
    value.pack(fill="x", padx=26, pady=16)
    value.insert(0, code)
    value.configure(state="readonly")

    def copy():
        app.clipboard_clear()
        app.clipboard_append(code)
        copy_button.configure(text="Copied")

    actions = frame(win)
    actions.pack(fill="x", padx=26)
    button(actions, "Done", win.destroy, width=90).pack(side="right")
    copy_button = button(actions, "Copy code", copy, "light")
    copy_button.pack(side="right", padx=10)


def form_dialog(app, spec, submit):
    fields = spec["fields"]
    cols = 2 if len(fields) > 5 else 1
    rows = math.ceil(len(fields) / cols)
    win = popup(
        app,
        spec["title"],
        740 if cols == 2 else 520,
        min(800, 225 + rows * 86) if fields else 296,
    )
    label(win, spec["title"], 22, TEXT, True).pack(anchor="w", padx=26, pady=(22, 6))
    if spec.get("context"):
        label(win, spec["context"], 13, MUTED, wraplength=450).pack(
            anchor="w", padx=26, pady=(0, 8)
        )
    if spec.get("warning"):
        label(win, spec["warning"], 15, TEXT, wraplength=435, justify="left").pack(
            anchor="w", padx=26, pady=12
        )
    foot = frame(win)
    foot.pack(side="bottom", fill="x", padx=24, pady=(8, 20))
    err = label(win, "", 13, RED, wraplength=450, justify="left")
    err.pack(side="bottom", fill="x", padx=26, pady=(3, 0))
    area = c.CTkScrollableFrame(win, fg_color=WHITE, corner_radius=0)
    area.pack(fill="both", expand=True, padx=(13, 7), pady=3)
    boxes = {}
    for i in range(cols):
        area.grid_columnconfigure(i, weight=1, uniform="form")
    for i, f in enumerate(fields):
        cell = frame(area)
        cell.grid(row=i // cols, column=i % cols, sticky="ew", padx=9, pady=7)
        label(cell, f.label, 13, TEXT, True).pack(anchor="w", pady=(0, 5))
        if f.kind == "select":
            options = {v: k for k, v in f.options}
            widget = select(cell, list(options))
            widget.set(dict(f.options).get(str(f.default), next(iter(options))))
            boxes[f.key] = lambda w=widget, o=options: o[w.get()]
        else:
            widget = entry(cell, show="•" if f.kind == "password" else "")
            widget.insert(0, str(f.default))
            boxes[f.key] = widget.get
        widget.pack(fill="x")
        if i == 0 and f.kind != "select":
            app.after(150, lambda w=widget: w.focus_set() if w.winfo_exists() else None)

    def save(event=None):
        if not app.busy:
            data = {key: getter() for key, getter in boxes.items()}
            submit(data, win, err)

    button(
        foot,
        spec.get("save") or (spec["title"] if not fields else "Save changes"),
        save,
        "danger" if spec.get("danger") else "main",
        width=125,
    ).pack(side="right")
    button(foot, "Cancel", win.destroy, "plain", width=86).pack(side="right", padx=8)
    win.bind("<Return>", save)
    return win


def trend(canvas, points):
    canvas.delete("all")
    w, h = canvas.winfo_width(), canvas.winfo_height()
    if w < 90 or h < 80:
        return
    peak = max(4, math.ceil(max(v for _, v in points) / 20) * 20)
    bottom = h - 31
    coords = []
    for i, (_, value) in enumerate(points):
        coords.append(
            (39 + i * (w - 72) / (len(points) - 1), bottom - value * (bottom - 16) / peak)
        )
    # Render a translucent-looking gradient below the series, with crisp markers.
    scale = 3
    img = Image.new("RGB", (w * scale, h * scale), WHITE)
    draw = ImageDraw.Draw(img)
    xy = [(round(x * scale), round(y * scale)) for x, y in coords]
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(
        [(xy[0][0], bottom * scale), *xy, (xy[-1][0], bottom * scale)], fill=255
    )
    fill = Image.new("RGB", img.size, WHITE)
    fg = ImageDraw.Draw(fill)
    for y in range(bottom * scale):
        k = 1 - y / (bottom * scale)
        fg.line((0, y, w * scale, y), fill=(255 - int(62 * k), 255 - int(35 * k), 255))
    img.paste(fill, mask=mask)
    for j in range(5):
        y = round((bottom - (bottom - 16) * j / 4) * scale)
        draw.line((xy[0][0], y, xy[-1][0], y), fill="#E6ECF5", width=scale)
    palette = (BLUE, "#494DEF", "#6D42EF", "#8D48EF", "#6145E6", "#3368EB", "#028F9F")
    for i, (start, end) in enumerate(zip(xy, xy[1:])):
        draw.line((start, end), fill=palette[i % len(palette)], width=scale * 3)
    for x, y in xy:
        draw.ellipse((x - 12, y - 12, x + 12, y + 12), fill=WHITE, outline=BLUE, width=6)
    canvas.pic = ImageTk.PhotoImage(img.resize((w, h), Image.Resampling.LANCZOS))
    canvas.create_image(0, 0, image=canvas.pic, anchor="nw")
    if getattr(canvas, "series", None) != points:
        canvas.series = points
        canvas.fraction = 0
    if canvas.fraction < 1:
        base = canvas.fraction
        curtain = canvas.create_rectangle(
            30 + (w - 30) * base, 0, w, bottom + 6, fill=WHITE, outline=""
        )

        def reveal(t):
            if not canvas.type(curtain):
                return False
            canvas.fraction = base + (1 - base) * t
            if t == 1:
                canvas.delete(curtain)
            else:
                canvas.coords(curtain, 30 + (w - 30) * canvas.fraction, 0, w, bottom + 6)

        animate(canvas, 1150 * (1 - base), reveal, 175 if base == 0 else 0)
    for j in range(5):
        canvas.create_text(
            22,
            bottom - (bottom - 16) * j / 4,
            text=str(int(peak * j / 4)),
            anchor="e",
            fill=MUTED,
            font=(FONT, -11),
        )
    for i, (x, y) in enumerate(coords):
        if w >= 445 or i % 2 == 0:
            canvas.create_text(x, h - 12, text=points[i][0], fill=MUTED, font=(FONT, -11))

    def hover(e):
        canvas.delete("tip")
        i = min(range(len(coords)), key=lambda i: abs(e.x - coords[i][0]))
        x, y = coords[i]
        y = max(16, y - 23)
        canvas.create_rectangle(x - 18, y - 11, x + 18, y + 10, fill=NAVY, outline="", tags="tip")
        canvas.create_text(
            x, y, text=str(points[i][1]), fill=WHITE, font=(FONT, -12, "bold"), tags="tip"
        )

    canvas.bind("<Motion>", hover)
    canvas.bind("<Leave>", lambda e: canvas.delete("tip"))


def donut(parent, items, total, diameter):
    area = frame(parent, WHITE, width=diameter, height=diameter)
    area.pack(side="left", expand=True)
    ring = c.CTkLabel(area, text="", width=diameter, height=diameter)
    ring.place(relx=0.5, rely=0.5, anchor="center")

    def sweep(t):
        img = Image.new("RGB", (450, 450), WHITE)
        draw = ImageDraw.Draw(img)
        bounds = (6, 6, 443, 443)
        draw.ellipse(bounds, outline="#EBF1F8", width=58)
        start = -90
        for name, count in items:
            angle = 360 * count / max(1, total)
            gap = min(1.5, angle / 4) if angle < 360 else 0
            end = min(start + angle - gap, 360 * t - 90)
            if end > start:
                draw.arc(bounds, start, end, fill=STATUS[name], width=58)
            start += angle
        ring.configure(image=c.CTkImage(light_image=img, size=(diameter, diameter)))

    animate(ring, 1270, sweep, 170)
    counter(area, total, 25, 180).place(relx=0.5, rely=0.45, anchor="center")
    label(area, "Total", 12, MUTED).place(relx=0.5, rely=0.61, anchor="center")


def overview(app, root, data):
    stats = frame(root)
    stats.pack(fill="x", pady=(0, 17))
    for i, (icon, title, n) in enumerate(data["stats"]):
        stats.grid_columnconfigure(i, weight=1, uniform="stats")
        box = frame(stats, PASTELS[i], 15, border_color=BORDER, border_width=1)
        box.grid(row=0, column=i, sticky="nsew", padx=(0 if not i else 6, 0 if i == 4 else 6))
        row = frame(box)
        row.pack(fill="x", padx=15, pady=(15, 6))
        c.CTkLabel(
            row,
            text="",
            image=symbol(icon, WHITE, 22),
            width=38,
            height=38,
            fg_color=COLORS[i],
            corner_radius=11,
        ).pack(side="left")
        counter(row, n, delay=65 * i).pack(side="left", padx=(11, 0))
        label(box, title, 13, "#495C7C", True).pack(anchor="w", padx=16, pady=(1, 15))
    charts = frame(root)
    charts.pack(fill="x", pady=(0, 17))
    charts.grid_columnconfigure(0, weight=58, uniform="chart")
    charts.grid_columnconfigure(1, weight=42, uniform="chart")
    graph = card(charts)
    graph.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    bar = frame(graph)
    bar.pack(fill="x", padx=19, pady=(14, 4))
    label(bar, "Application activity", 16, TEXT, True).pack(side="left")
    canvas = tk.Canvas(graph, bg=WHITE, highlightthickness=0, height=180, width=150)
    canvas.pack(fill="both", expand=True, padx=12, pady=(2, 16))
    pick = select(bar, list(data["trends"]), lambda v: trend(canvas, data["trends"][v]), 142)
    pick.pack(side="right")
    canvas.bind("<Configure>", lambda e: trend(canvas, data["trends"][pick.get()]))
    ring = card(charts)
    ring.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
    label(ring, "Application status", 16, TEXT, True).pack(anchor="w", padx=20, pady=(20, 8))
    area = frame(ring)
    area.pack(fill="both", expand=True, padx=12, pady=(0, 14))
    donut(area, data["breakdown"], data["total"], 150 if app.winfo_width() > 1190 else 120)
    legend = frame(area)
    legend.pack(side="left", expand=True, fill="x", padx=(12, 10))
    for name, n in data["breakdown"]:
        item = frame(legend)
        item.pack(fill="x", pady=6)
        label(item, "●", 13, STATUS[name]).pack(side="left")
        label(item, name, 12, MUTED).pack(side="left", padx=7)
        label(item, str(n), 13, TEXT, True).pack(side="right")
    recent = card(root)
    recent.pack(fill="x", pady=(0, 12))
    head = frame(recent)
    head.pack(fill="x", padx=20, pady=(10, 7))
    label(head, "Recent applications", 16, TEXT, True).pack(side="left")
    button(head, "View all  →", lambda: app.go("applications"), "quiet", height=32).pack(
        side="right"
    )
    fields = [
        ("student", "Student"),
        ("company", "Company"),
        ("title", "Position"),
        ("applied_at", "Applied on"),
        ("status", "Status"),
    ]
    hide = {"Student": "student", "Company": "company"}.get(app.user.role)
    fields = [p for p in fields if p[0] != hide]
    for i, row in enumerate([None, *data["recent"]]):
        box = frame(recent, "#F6F9FD" if i == 0 else WHITE)
        box.pack(fill="x", padx=2, pady=(0, 10 if i == len(data["recent"]) else 0))
        for j, (key, heading) in enumerate(fields):
            box.grid_columnconfigure(j, weight=1, uniform="recent")
            v = (
                heading
                if not i
                else (row[key].strftime("%d %b %Y") if key == "applied_at" else row[key])
            )
            if key == "status" and i:
                cell = label(
                    box,
                    "  " + v + "  ",
                    12,
                    STATUS[v],
                    True,
                    fg_color=STATUS[v][:1]
                    + "".join(
                        f"{round(int(STATUS[v][x:x+2],16)*.10+229):02x}" for x in (1, 3, 5)
                    ),
                    corner_radius=8,
                )
            else:
                cell = label(
                    box,
                    str(v),
                    12 if not i else 13,
                    MUTED if not i else TEXT,
                    not i or not j,
                    width=1,
                )
            cell.grid(
                row=0, column=j, sticky="w" if key == "status" else "ew", padx=(17, 2), pady=10
            )
    if not data["recent"]:
        label(recent, "Applications will appear here once students apply.", 14, MUTED).pack(
            pady=24
        )


def records(app, root, data):
    if app.page == "profile":
        box = card(root)
        box.pack(fill="x")
        row = data["rows"][0]
        header = frame(box)
        header.pack(fill="x", padx=24, pady=20)
        avatar(header, row["name"], 54).pack(side="left")
        label(header, row["name"], 21, TEXT, True).pack(side="left", padx=12)
        button(
            header, "Edit profile", lambda: app.action(data["actions"][1], row["id"]), "light"
        ).pack(side="right")
        show_details(box, row)
        return
    columns = data["columns"]
    box = card(root)
    box.pack(fill="both", expand=True, pady=(0, 10))
    toolbar = frame(box)
    toolbar.pack(fill="x", padx=15, pady=15)
    query = tk.StringVar()
    search = entry(toolbar, textvariable=query, width=230)
    search.pack(side="left")
    label(toolbar, "", image=symbol("search", MUTED, 17)).pack(side="left", padx=(5, 0))

    def clear():
        for key, pick in filters.items():
            pick.set(pick.cget("values")[0])
        query.set("")
        search.focus_set()

    button(toolbar, "Clear", clear, "quiet", height=33).pack(side="left", padx=3)
    filters = {}
    for key, title, options in data["filters"]:
        pick = select(toolbar, ["All · " + title, *options], lambda v: refresh(), 150)
        pick.pack(side="right", padx=(8, 0))
        filters[key] = pick
    status = label(box, "", 12, MUTED)
    status.pack(anchor="w", padx=18, pady=(0, 10))
    table_area = frame(box, WHITE)
    table_area.pack(fill="both", expand=True, padx=11)
    style = ttk.Style()
    style.theme_use("clam")
    style.configure(
        "Pilot.Treeview",
        font=(FONT, -13),
        rowheight=43,
        background=WHITE,
        fieldbackground=WHITE,
        foreground=TEXT,
        borderwidth=0,
        relief="flat",
    )
    style.configure(
        "Pilot.Treeview.Heading",
        background="#EAF0FA",
        foreground="#435571",
        font=(FONT, -12, "bold"),
        borderwidth=0,
        relief="flat",
        padding=(9, 11),
    )
    style.map(
        "Pilot.Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#184DB7")]
    )
    style.map("Pilot.Treeview.Heading", background=[("active", "#DBEAFE")])
    keys = [k for k, _ in columns]
    table = ttk.Treeview(
        table_area,
        columns=keys,
        show="headings",
        height=max(5, min(14, (app.winfo_height() - 412) // 43)),
        selectmode="browse",
        style="Pilot.Treeview",
    )
    ys = c.CTkScrollbar(table_area, command=table.yview)
    xs = c.CTkScrollbar(table_area, orientation="horizontal", command=table.xview)
    ys.pack(side="right", fill="y")
    xs.pack(side="bottom", fill="x")
    table.pack(fill="both", expand=True)
    table.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
    table.tag_configure("stripe", background="#F6F9FD")
    order = [None, False]
    shown = []

    def sort(key):
        order[:] = [key, not order[1] if order[0] == key else False]
        refresh()

    for key, name in columns:
        width = {
            "email": 215,
            "title": 177,
            "company": 165,
            "applied_at": 165,
            "starts_at": 170,
            "student": 155,
            "course": 95,
            "cgpa": 82,
            "grad_year": 83,
            "backlogs": 90,
            "lpa": 105,
        }.get(key, 133)
        table.column(key, width=width, minwidth=80, anchor="w")
        table.heading(key, text=name, anchor="w", command=lambda k=key: sort(k))

    def refresh(*_):
        q = query.get().strip().casefold()
        shown[:] = [
            row
            for row in data["rows"]
            if (not q or q in " ".join(str(v) for v in row.values()).casefold())
            and all(
                p.get().startswith("All · ") or str(row[k]) == p.get() for k, p in filters.items()
            )
        ]
        if order[0]:
            shown.sort(key=lambda r: r[order[0]], reverse=order[1])
        for key, name in columns:
            table.heading(
                key, text=name + ("  ↓" if order[1] else "  ↑") if order[0] == key else name
            )
        table.delete(*table.get_children())
        for i, row in enumerate(shown):
            table.insert(
                "",
                "end",
                iid=str(row["id"]),
                values=["  " + screens.display(row[k]) for k in keys],
                tags=("stripe",) if i % 2 else (),
            )
        status.configure(
            text=f"{len(shown)} of {len(data['rows'])} records    •    Search by keyword or click a heading to sort"
        )

    query.trace_add("write", refresh)
    refresh()

    def action(key):
        selected = table.selection()
        if not selected:
            app.notify("Select a row first.", True)
            return
        row = next(r for r in shown if str(r["id"]) == selected[0])
        if key == "apply" and row["availability"] != "Eligible":
            app.notify(row["eligibility"], True)
            return
        if key == "details":
            win = popup(app, "Record details", 580, 580)
            label(win, "Record details", 22, TEXT, True).pack(anchor="w", padx=24, pady=18)
            button(win, "Close", win.destroy, width=95).pack(
                side="bottom", anchor="e", padx=22, pady=14
            )
            area = c.CTkScrollableFrame(win, fg_color=WHITE)
            area.pack(fill="both", expand=True)
            show_details(area, row)
        else:
            app.action(key, row["id"])

    table.bind("<Double-1>", lambda e: action("details") if table.identify_row(e.y) else None)
    footer = frame(box)
    footer.pack(fill="x", padx=15, pady=14)
    for key in data["actions"]:
        title = (
            "Check eligibility"
            if key == "details" and app.user.role == "Student" and app.page == "drives"
            else screens.ACTIONS[key]
        )
        button(
            footer, title, lambda k=key: action(k), "danger" if key in screens.DANGER else "light"
        ).pack(side="left", padx=4)

    def export_csv():
        if not shown:
            return app.notify("No matching placement records.", True)
        filename = filedialog.asksaveasfilename(
            parent=app,
            defaultextension=".csv",
            initialfile=f"Placements-{date.today()}.csv",
            filetypes=[("CSV report", "*.csv")],
        )
        if filename:
            try:
                Path(filename).write_bytes(reports.export(columns, shown))
                app.notify(f"Exported {len(shown)} placements.")
            except OSError as exc:
                app.notify(str(exc), True)

    app.export = export_csv


def show_details(parent, row):
    for i, (name, value) in enumerate(screens.details(row)):
        box = frame(parent, WHITE if i % 2 else "#F4F8FE", 7)
        box.pack(fill="x", padx=17)
        label(box, name, 13, MUTED, width=145).pack(side="left", padx=(12, 3), pady=9)
        if len(value) > 42:
            info = tk.Text(
                box,
                wrap="word",
                height=min(9, math.ceil(len(value) / 30) + 1),
                bg=WHITE if i % 2 else "#F4F8FE",
                fg=TEXT,
                bd=0,
                highlightthickness=0,
                relief="flat",
                font=(FONT, -13, "bold"),
            )
            info.insert("1.0", value)
            info.configure(state="disabled")
        else:
            info = tk.Entry(
                box,
                readonlybackground=WHITE if i % 2 else "#F4F8FE",
                fg=TEXT,
                relief="flat",
                font=(FONT, -13, "bold"),
                bd=0,
            )
            info.insert(0, value)
            info.configure(state="readonly")
        info.pack(side="left", fill="x", expand=True, pady=10, padx=(2, 10))
