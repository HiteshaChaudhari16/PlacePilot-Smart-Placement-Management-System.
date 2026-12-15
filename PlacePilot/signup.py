"""Three-step sign-up for the desktop app."""

import re
import customtkinter as c
import ui
import database as db
import student_management as people
from config import WHITE, TEXT, MUTED, RED


def signup(app, parent, role, tone, close):
    fields = people.fields(role, True)
    pages = (fields[:3], fields[3:-3], fields[-3:])
    names = ("Profile", "Academics" if role == "Student" else "Company", "Security")
    panel = ui.frame(parent, WHITE)
    panel.place(relx=0.5, rely=0.52, anchor="center", relwidth=0.79)
    ui.label(panel, f"JOIN PLACEPILOT    /    {role.upper()}", 12, tone, True).pack(anchor="w")
    ui.label(panel, "Create an account", 30, TEXT, True).pack(anchor="w", pady=(7, 19))
    bar = ui.frame(panel)
    bar.pack(fill="x")
    markers = []
    for i, name in enumerate(names):
        bar.grid_columnconfigure(i, weight=1, uniform="step")
        item = ui.label(bar, f"{i+1}   {name}", 13, MUTED, True)
        item.grid(row=0, column=i, sticky="w")
        markers.append(item)
    progress = c.CTkProgressBar(panel, height=5, progress_color=tone, fg_color="#E9EFFA")
    progress.set(0)
    progress.pack(fill="x", pady=(12, 15))
    content = ui.frame(panel, WHITE)
    content.pack(fill="x")
    hint = ui.label(panel, "", 12, MUTED)
    hint.pack(fill="x", pady=(6, 0))
    error = ui.label(panel, "", 12, RED, wraplength=365, justify="left")
    error.pack(fill="x", pady=(0, 6))
    controls = ui.frame(panel)
    controls.pack(fill="x")
    values, boxes = {}, {}

    def leave(code=None):
        if app.busy:
            return
        app.unbind("<Escape>")
        name = values.get("username", "") if code else ""
        panel.destroy()
        values.clear()
        close(code, name)

    def change(direction):
        if app.busy or not panel.winfo_exists():
            return
        values.update({k: w.get() for k, w in boxes.items()})
        current = panel.step
        if direction < 0:
            render(current - 1)
            return
        try:
            for f in pages[current]:
                db.require(not f.required or values[f.key].strip(), f"Enter {f.label.lower()}.")
            if current == 0:
                db.identity(values)
                phone = db.clean(values, "phone", "phone number", 20)
                db.require(
                    re.fullmatch(r"\+?[\d ()-]+", phone)
                    and 7 <= len(re.sub(r"\D", "", phone)) <= 15,
                    "Enter a phone number with 7–15 digits.",
                )
            elif current == 1 and role == "Student":
                db.number(values["grad_year"], "Graduation year", 2000, 2100, True)
                db.number(values["backlogs"], "Backlogs", 0, 100, True)
                db.number(values["cgpa"], "CGPA", 0, 10)
            elif current == 2:
                db.username(values)
                db.require(values["password"] == values["confirm"], "The passwords do not match.")
        except ValueError as exc:
            error.configure(text=str(exc))
            return
        if current == 2:
            app.job((people.save_person, role, 0, values.copy()), leave, error)
        else:
            render(current + 1)

    def match(event=None):
        pw = boxes["password"].get()
        confirm = boxes["confirm"].get()
        ok = 10 <= len(pw) <= 128 and pw == confirm
        msg = (
            "Passwords match."
            if ok
            else (
                "Use 10–128 characters."
                if not 10 <= len(pw) <= 128
                else "Passwords do not match." if confirm else "Confirm your password."
            )
        )
        hint.configure(text=msg, text_color="#00775C" if ok else MUTED)

    def render(index):
        panel.step = index
        for container in (controls, content):
            for w in container.winfo_children():
                w.destroy()
        boxes.clear()
        error.configure(text="")
        hint.configure(text="", text_color=MUTED)
        for i, marker in enumerate(markers):
            marker.configure(text_color=tone if i == index else "#00826E" if i < index else MUTED)
        section = ui.frame(content, WHITE)
        section.pack(fill="x")
        start = progress.get()
        ui.animate(section, 460, lambda t: progress.set(start + ((index + 1) / 3 - start) * t))
        cols = 2 if len(pages[index]) > 3 else 1
        for i in range(cols):
            section.grid_columnconfigure(i, weight=1, uniform="slot")
        for i, f in enumerate(pages[index]):
            slot = ui.frame(section, WHITE, height=83, width=1)
            slot.grid(
                row=i // cols,
                column=i % cols,
                sticky="ew",
                columnspan=cols if f.key == "skills" else 1,
                padx=(0, 10 if cols == 2 and i % 2 == 0 and f.key != "skills" else 0),
            )
            group = ui.frame(slot, WHITE)

            def move(t, child=group):
                child.place(relx=0.047 * (1 - t), rely=0.025, relwidth=0.99)

            ui.animate(group, 380, move, 45 * i)
            ui.label(group, f.label, 13, TEXT, True).pack(anchor="w", pady=(0, 6))
            entry = ui.entry(group, show="•" if f.kind == "password" else "")
            entry.insert(0, str(values.get(f.key, f.default)))
            entry.pack(fill="x")
            boxes[f.key] = entry
            entry.bind("<FocusIn>", lambda e, w=entry: w.configure(border_color=tone), add="+")
            entry.bind(
                "<FocusOut>", lambda e, w=entry: w.configure(border_color="#CCD8E8"), add="+"
            )
            if f.kind == "password":
                entry.bind("<KeyRelease>", match, add="+")
        if index == 2:
            match()
        if index:
            ui.button(controls, "Back", lambda: change(-1), "light", width=84, height=44).pack(
                side="left", padx=(0, 10)
            )
        forward = ui.button(
            controls,
            "Create account" if index == 2 else "Continue",
            lambda: change(1),
            icon="arrow",
            height=44,
            compound="right",
        )
        forward.configure(fg_color=tone)
        forward.pack(side="left", fill="x", expand=True)
        first = next(iter(boxes.values()))
        app.after(110, lambda: first.focus_set() if first.winfo_exists() else None)

    ui.button(panel, "Back to sign in", leave, "quiet", height=30).pack(pady=(12, 0))
    render(0)
    app.bind("<Return>", lambda event: change(1))
    app.bind("<Escape>", lambda event: leave())
