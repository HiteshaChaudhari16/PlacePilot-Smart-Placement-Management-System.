"""Run with python main.py. The Tk event loop never waits for MongoDB or password hashing."""

import sys
import tkinter as tk
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import customtkinter as c
from config import NAVY, BLUE, BG, WHITE, TEXT, MUTED, FONT, HOME
import database
import login
import screens
import ui


class PlacePilot(c.CTk):
    def __init__(self):
        c.set_appearance_mode("light")
        super().__init__(fg_color=BG)
        # Preserve room for the navigation and forms on compact high-DPI laptops.
        if sys.platform == "win32":
            scale = self._get_window_scaling()
            fit = min(
                1.0,
                self.winfo_screenwidth() / (1080 * scale),
                (self.winfo_screenheight() - 78) / (665 * scale),
            )
            c.set_widget_scaling(fit)
            c.set_window_scaling(fit)
        self.title("PlacePilot   •   Smart Placement Management System")
        self.geometry(
            f"{min(1400,self.winfo_screenwidth()-36)}x{min(900,self.winfo_screenheight()-85)}"
        )
        self.minsize(1040, 650)
        if sys.platform == "win32":
            self.after(100, lambda: self.state("zoomed"))
        self.export = None
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        self.user = None
        self.toast = None
        self.motion_file = HOME / "motion-disabled"
        self.motion = not self.motion_file.is_file()
        self.nav = {}
        self.protocol("WM_DELETE_WINDOW", self.close)
        login.login(self)

    def motion_control(self, parent):
        def toggle():
            self.motion = not self.motion
            control.configure(text=caption())
            try:
                if self.motion:
                    self.motion_file.unlink(missing_ok=True)
                else:
                    HOME.mkdir(parents=True, exist_ok=True)
                    self.motion_file.touch()
            except OSError:
                self.notify("Motion preference applies to this session only.")
            if self.motion and self.user and self.page == "dashboard":
                self.go(self.page)

        def caption():
            return "Pause motion" if self.motion else "Play motion"

        control = ui.button(parent, caption(), toggle, "light", height=32, width=117)
        return control

    def close(self):
        self.worker.shutdown(wait=False, cancel_futures=True)
        self.destroy()

    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    def notify(self, text, error=False):
        if self.toast and self.toast.winfo_exists():
            self.toast.destroy()
        note = ui.label(
            self,
            text,
            13,
            WHITE,
            True,
            fg_color="#B73552" if error else "#087962",
            corner_radius=10,
            padx=18,
            pady=12,
            wraplength=435,
            justify="left",
        )
        self.toast = note
        note.place(relx=0.985, rely=0.985, anchor="se")
        note.after(4100, note.destroy)

    def job(self, task, success, error_label=None):
        if self.busy:
            return
        self.busy = True
        if error_label:
            error_label.configure(text="")
        progress = c.CTkProgressBar(
            self,
            height=4,
            mode="indeterminate",
            progress_color=BLUE,
            fg_color="#DBEAFE",
            corner_radius=0,
        )
        progress.place(x=0, y=0, relwidth=1)
        if self.motion:
            progress.start()
        else:
            progress.set(0.6)
        future = self.worker.submit(database.call, self.user, *task)

        def poll():
            if not future.done():
                self.after(25, poll)
                return
            self.busy = False
            progress.stop()
            progress.destroy()
            try:
                result = future.result()
            except database.Expired as exc:
                self.logout()
                self.notify(str(exc), True)
            except Exception as exc:
                if isinstance(exc, (ValueError, OSError)):
                    message = str(exc)
                else:
                    traceback.print_exc()
                    message = "Unable to finish. See the VS Code terminal for details."
                if error_label and error_label.winfo_exists():
                    error_label.configure(text=message)
                else:
                    self.notify(message, True)
            else:
                success(result)

        self.after(25, poll)

    def logout(self):
        if self.busy:
            return
        self.user = None
        self.export = None
        self.nav = {}
        self.clear()
        login.login(self)

    def start(self, user):
        self.user = user
        self.clear()
        self.page = "dashboard"
        self.sidebar = ui.frame(self, NAVY, width=224)
        side = self.sidebar
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ui.brand(side).pack(anchor="w", padx=23, pady=(21, 20))
        ui.frame(side, "#293B58", height=1).pack(fill="x", padx=21)
        ui.label(side, "WORKSPACE", 11, "#8094B5", True).pack(anchor="w", padx=26, pady=(17, 9))
        for key in screens.DASHBOARDS[user.role].NAV:
            b = c.CTkButton(
                side,
                text=screens.TITLES[key],
                font=ui.font(14, True),
                text_color="#C5D2EA",
                fg_color=NAVY,
                hover=False,
                height=44,
                anchor="w",
                border_spacing=12,
                image=ui.symbol(key, "#B1C1DD"),
                corner_radius=9,
                command=lambda k=key: self.go(k),
            )
            b.pack(fill="x", padx=14, pady=1)
            b.bind("<Enter>", lambda e, k=key: self.fade(k, True), add="+")
            b.bind("<Leave>", lambda e, k=key: self.fade(k, False), add="+")
            self.nav[key] = b
        out = c.CTkButton(
            side,
            text="Sign out",
            font=ui.font(14, True),
            fg_color="#1B2C48",
            hover_color="#30425F",
            image=ui.symbol("logout", "#C7D6EE"),
            height=39,
            corner_radius=9,
            command=self.logout,
        )
        out.pack(side="bottom", fill="x", padx=16, pady=(6, 15))
        profile = ui.frame(side)
        profile.pack(side="bottom", fill="x", padx=19, pady=(14, 5))
        ui.avatar(profile, user.name).pack(side="left", padx=(0, 11))
        names = ui.frame(profile)
        names.pack(side="left", fill="x", expand=True)
        self.person = ui.label(names, user.name, 13, WHITE, True, width=1)
        self.person.pack(fill="x")
        ui.label(
            names,
            {"Admin": "Administrator", "Company": "Recruiter", "Student": "Student"}[user.role],
            12,
            "#99ABCA",
        ).pack(anchor="w")
        ui.frame(side, "#293B58", height=1).pack(side="bottom", fill="x", padx=20)
        main = ui.frame(self, BG)
        main.pack(side="left", fill="both", expand=True)
        header = ui.frame(main, WHITE, height=66)
        header.pack(fill="x")
        header.pack_propagate(False)
        ui.label(header, "Workspace", 13, MUTED).pack(side="left", padx=(29, 14))
        ui.label(header, "›", 20, "#93A3BA").pack(side="left")
        self.breadcrumb = ui.label(header, "Dashboard", 13, TEXT, True)
        self.breadcrumb.pack(side="left", padx=14)
        ui.button(header, "", lambda: self.go(self.page), "plain", "refresh", 38).pack(
            side="right", padx=(8, 24)
        )
        self.motion_control(header).pack(side="right", padx=(12, 0))
        ui.label(
            header,
            date.today().strftime("%a, %d %b %Y"),
            13,
            MUTED,
            True,
            image=ui.symbol("interviews", MUTED, 17),
            compound="left",
            padx=6,
        ).pack(side="right")
        self.container = ui.frame(main, BG)
        self.container.pack(fill="both", expand=True)
        self.go("dashboard")

    def fade(self, key, enter):
        b = self.nav[key]
        token = object()
        b.animation = token
        colors = [NAVY, "#152540", "#1B2E4B", "#213654", "#283E5E"]
        if not enter:
            colors.reverse()

        def paint(i):
            if b.animation is not token or key == self.page:
                return
            b.configure(fg_color=colors[i])
            if i + 1 < len(colors):
                b.after(20, paint, i + 1)

        paint(0 if self.motion else len(colors) - 1)

    def go(self, page):
        if self.busy:
            return

        def render(data):
            self.user = data["user"]
            self.page = page
            self.export = None
            self.person.configure(text=self.user.name)
            self.breadcrumb.configure(text=screens.TITLES[page])
            for k, b in self.nav.items():
                b.animation = None
                b.configure(
                    fg_color=BLUE if page == k else NAVY,
                    text_color=WHITE if page == k else "#C5D2EA",
                    image=ui.symbol(k, WHITE if page == k else "#B1C1DD"),
                )
            for w in self.container.winfo_children():
                w.destroy()
            scroll = c.CTkScrollableFrame(
                self.container, fg_color=BG, corner_radius=0, scrollbar_button_color="#CBD6E6"
            )
            scroll.pack(fill="both", expand=True)
            root = ui.frame(scroll)
            root.pack(fill="both", expand=True, padx=(25, 13), pady=(21, 16))
            head = ui.frame(root)
            head.pack(fill="x", pady=(0, 19))

            def primary():
                key = data["primary"][0]
                if key == "export":
                    self.export()
                elif key == "drives":
                    self.go(key)
                else:
                    self.action(key)

            if page == "dashboard":
                ui.banner(head, data, primary)
                ui.overview(self, root, data)
            else:
                if data["primary"]:
                    key, title = data["primary"]
                    ui.button(
                        head,
                        title,
                        primary,
                        icon={"export": "export", "drives": "drives"}.get(key, "plus"),
                        height=41,
                        width=128,
                    ).pack(side="right")
                ui.label(head, data["title"], 27, NAVY, True).pack(anchor="w")
                ui.label(head, data["subtitle"], 13, MUTED, wraplength=520, justify="left").pack(
                    anchor="w", pady=(5, 0)
                )
                ui.records(self, root, data)

        self.job((screens.load, page), render)

    def action(self, key, rid=0):
        def show(spec):
            def submit(values, win, error):
                def done(code):
                    win.destroy()
                    self.go(self.page)
                    self.notify("Application submitted." if key == "apply" else "Changes saved.")
                    if code:
                        ui.show_code(self, code)

                self.job((screens.submit, key, rid, values), done, error)

            ui.form_dialog(self, spec, submit)

        self.job((screens.form, key, rid), show)


if __name__ == "__main__":
    database.setup()
    PlacePilot().mainloop()
