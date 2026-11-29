"""Winux desktop application."""

from pathlib import Path
from shutil import which
import subprocess
from threading import Thread

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk

from . import core

CSS = """
window { background: #10151e; color: #edf2f9; }
.sidebar { background: #141b26; border-right: 1px solid #273141; padding: 24px 16px; }
.brand { font-size: 29px; font-weight: 800; color: #b2f4dd; }
.nav { min-height: 40px; margin: 2px 0; }
.active { background: #273b3c; color: #b2f4dd; }
.top { padding: 12px 22px; background: #141b26; border-bottom: 1px solid #273141; }
.page { padding: 28px; }
.title { font-size: 33px; font-weight: 800; }
.subtitle { font-size: 17px; font-weight: 700; }
.muted { color: #aebbcf; }
.panel { background: #1a2331; padding: 18px; border-radius: 15px; border: 1px solid #2a374a; }
.hero { background: #1b3436; border-color: #365b55; padding: 25px; }
button { border-radius: 9px; }
.suggested-action { background: #a9ebd4; color: #10251f; font-weight: 700; }
.status { padding: 8px 22px; background: #141b26; border-top: 1px solid #273141; }
"""


def box(vertical=True, spacing=12):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                   spacing=spacing)


def label(text, style=None):
    widget = Gtk.Label(label=text, xalign=0, wrap=True)
    widget.set_max_width_chars(68)
    if style:
        widget.add_css_class(style)
    return widget


def button(text, callback, style=None):
    widget = Gtk.Button(label=text)
    if style:
        widget.add_css_class(style)
    widget.connect("clicked", lambda _widget: callback())
    return widget


def actions(*widgets):
    flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, column_spacing=8, row_spacing=4)
    flow.set_max_children_per_line(4)
    flow.set_halign(Gtk.Align.START)
    for widget in widgets:
        flow.append(widget)
    return flow


def panel(title, detail=None):
    row = box(spacing=9)
    row.add_css_class("panel")
    row.append(label(title, "subtitle"))
    if detail:
        row.append(label(detail, "muted"))
    return row


def dropdown(values, selected):
    selector = Gtk.DropDown.new_from_strings(list(values.values()))
    selector.set_selected(list(values).index(selected))
    return selector


class Winux(Gtk.Application):
    def __init__(self, smoke=False):
        super().__init__(application_id="com.nuttyinc.Winux", flags=Gio.ApplicationFlags.NON_UNIQUE if smoke else Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.smoke = smoke
        self.page = "Library"
        self.bottle = None
        self.jobs = set()

    def do_activate(self):
        if self.get_active_window():
            self.get_active_window().present()
            return

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode())
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), provider,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.window = Gtk.ApplicationWindow(application=self, title="Winux")
        self.window.set_default_size(1050, 720)
        self.window.set_size_request(640, 460)
        root = box(False, 0)
        self.window.set_child(root)

        sidebar = box(spacing=5)
        sidebar.add_css_class("sidebar")
        sidebar.set_size_request(155, -1)
        root.append(sidebar)
        wordmark = label("winux", "brand")
        wordmark.set_margin_bottom(26)
        sidebar.append(wordmark)
        self.nav = {}
        for name in ("Library", "Runners", "Optimize", "Recharge"):
            widget = button(name, lambda name=name: self.open(name), "nav")
            sidebar.append(widget)
            self.nav[name] = widget

        main = box(spacing=0)
        main.set_hexpand(True)
        root.append(main)
        top = box(False)
        top.add_css_class("top")
        main.append(top)
        self.location = label("Library")
        self.location.set_hexpand(True)
        top.append(self.location)
        top.append(button("New bottle", self.bottle_form, "suggested-action"))

        self.scroll = Gtk.ScrolledWindow(vexpand=True)
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        main.append(self.scroll)
        bar = box(False, 8)
        bar.add_css_class("status")
        self.spinner = Gtk.Spinner()
        self.status = label("Ready", "muted")
        bar.append(self.spinner)
        bar.append(self.status)
        main.append(bar)
        self.render()
        self.window.present()
        if self.smoke:
            GLib.idle_add(self.smoke_test)

    def smoke_test(self):
        for page in ("Runners", "Optimize", "Recharge", "Library"):
            self.open(page)
        self.quit()
        return GLib.SOURCE_REMOVE

    def open(self, page, bottle=None):
        self.page, self.bottle = page, bottle
        self.render()
        self.scroll.get_vadjustment().set_value(0)

    def render(self):
        for name, widget in self.nav.items():
            widget.remove_css_class("active")
            if name == ("Library" if self.page == "Bottle" else self.page):
                widget.add_css_class("active")
        self.location.set_text("Library  /  " + self.bottle["name"] if self.bottle else self.page)
        body = box(spacing=15)
        body.add_css_class("page")
        self.scroll.set_child(body)
        try:
            view = {"Library": self.library, "Bottle": self.details, "Runners": self.runners,
                    "Optimize": self.optimize, "Recharge": self.recharge}[self.page]
            view(body)
        except (OSError, ValueError, RuntimeError) as error:
            body.append(panel("Couldn’t load this view", str(error)))

    def intro(self, body, title, detail):
        body.append(label(title, "title"))
        body.append(label(detail, "muted"))

    def library(self, body):
        self.intro(body, "Your Windows library", "Run Windows apps and games in their own environments.")
        bottles = core.list_bottles()
        if not bottles:
            hero = panel("Create your first bottle",
                         "Start with a fresh Windows environment or bring over an existing Wine prefix.")
            hero.add_css_class("hero")
            hero.append(actions(button("Create a bottle", self.bottle_form, "suggested-action"),
                                button("Import a prefix", self.import_prefix)))
            body.append(hero)
        else:
            body.append(actions(button("Import a prefix", self.import_prefix)))
        for bottle in bottles:
            row = panel(bottle["name"], f'{bottle["runner"]}  ·  {core.PROFILES[bottle["profile"]]}')
            row.append(actions(button("Open bottle", lambda bottle=bottle: self.open("Bottle", bottle))))
            body.append(row)

    def details(self, body):
        path = core.bottle_path(self.bottle)
        if not path.exists():
            self.open("Library")
            return
        bottle = self.bottle = core.read_json(path / "bottle.json")
        self.intro(body, bottle["name"], f'{bottle["runner"]}  ·  {core.PROFILES[bottle["profile"]]}')
        body.append(actions(button("Run .exe or .msi", lambda: self.pick_program(bottle), "suggested-action"),
                            button("Add to library", lambda: self.pick_program(bottle, save=True)),
                            button("Stop session", lambda: self.confirm(
                                "Stop all Windows processes in this bottle?",
                                "Save your work in the running programs first.",
                                lambda: self.work("stop", "Stopping Wine…", lambda: core.stop_session(bottle)))),
                            button("Settings", lambda: self.bottle_form(bottle=bottle))))
        library = panel("Programs")
        if not bottle["programs"]:
            library.append(label("Add an executable to launch it again from here.", "muted"))
        for program in bottle["programs"]:
            library.append(label(Path(program).name))
            library.append(actions(button("Launch", lambda program=program: self.run_program(bottle, program)),
                                   button("Remove shortcut", lambda program=program: self.work(
                                       bottle["id"], "Updating library…",
                                       lambda: core.change_program(bottle, program, remove=True)))))
        body.append(library)

        tools = panel("Bottle tools")
        tools.append(actions(button("Wine configuration", lambda: self.bottle_action(bottle, "configure")),
                             button("Uninstall programs", lambda: self.bottle_action(bottle, "uninstall")),
                             button("Open files", lambda: self.open_file(path / "prefix" / "drive_c")),
                             button("View launch log", lambda: self.show_log(path / "launch.log"))))
        dependency = Gtk.DropDown.new_from_strings(list(core.DEPENDENCIES.values()))
        tools.append(dependency)
        tools.append(actions(button("Install dependency", lambda: self.confirm(
            "Install this dependency?", "This updates the selected bottle. Close its Windows programs first.",
            lambda: self.bottle_action(bottle, "dependency", list(core.DEPENDENCIES)[dependency.get_selected()])))))
        body.append(tools)

        snapshots = panel("Snapshots", "Restore a snapshot as a new bottle.")
        snapshots.append(actions(button("Take snapshot", lambda: self.work(
            bottle["id"], "Copying bottle…", lambda: core.snapshot_create(bottle)))))
        for snapshot, created in core.snapshots(bottle):
            snapshots.append(label(created.replace("T", " "), "muted"))
            snapshots.append(actions(button("Restore copy", lambda snapshot=snapshot: self.work(
                "restore", "Restoring snapshot…", lambda: core.snapshot_restore(bottle, snapshot.name)))))
        body.append(snapshots)
        body.append(actions(button("Archive bottle", lambda: self.confirm(
            "Move this bottle to the archive?", "The bottle files will be kept in Winux’s data directory.",
            lambda: self.work(bottle["id"], "Archiving bottle…", lambda: core.archive_bottle(bottle))))))

    def runners(self, body):
        self.intro(body, "Compatibility runners", "Choose the Wine build each bottle uses.")
        runner_status = core.runner_status()
        soda = panel("Soda", runner_status["soda"])
        soda.append(actions(button("Install latest stable", lambda: self.work(
            "soda", "Checking and downloading Soda…", core.install_soda), "suggested-action")))
        versions = core.soda_installed()
        if versions:
            soda.append(label("Installed  •  " + ", ".join(versions), "muted"))
        body.append(soda)
        custom = panel("NuttyRedux 1.0", runner_status["nuttyredux"])
        custom.append(actions(button("Import runner folder", lambda: self.choose(
            "Import NuttyRedux 1.0", True, lambda path: self.work("nuttyredux", "Importing runner…",
                                                                 lambda: core.install_nuttyredux(path))))))
        body.append(custom)
        body.append(panel("System Wine", runner_status["system"]))

    def optimize(self, body):
        self.intro(body, "Optimize", "Apply the Performance profile to reduce Wine logging and use GameMode when available.")
        body.append(panel("Host tools", "\n".join(f"{name}  ·  {'Detected' if which(command) else 'Unavailable'}"
                                                 for name, command in (("GameMode", "gamemoderun"),
                                                                       ("Vulkan tools", "vulkaninfo"),
                                                                       ("Winetricks", "winetricks"))))
        bottles = core.list_bottles()
        if not bottles:
            body.append(panel("No bottles yet", "Create a bottle to tune its launch profile."))
        for bottle in bottles:
            row = panel(bottle["name"], core.PROFILES[bottle["profile"]])
            row.append(actions(button("Enable Performance", lambda bottle=bottle: self.work(
                bottle["id"], "Applying profile…", lambda: core.optimize_bottle(bottle)))))
            body.append(row)

    def recharge(self, body):
        self.intro(body, "Recharge", "Check the upstream catalog for a newer stable runner.")
        state = core.STATE / "recharge.json"
        info = core.read_json(state) if state.exists() else {}
        current = panel("Soda releases", info.get("latest", "No release check yet"))
        if "checked" in info:
            current.append(label("Last checked  •  " + info["checked"], "muted"))
        if "error" in info:
            current.append(label(info["error"], "muted"))
        current.append(actions(button("Check now", lambda: self.work("recharge", "Checking Soda…", core.recharge),
                                      "suggested-action"),
                               button("Enable daily checks", lambda: self.set_timer(True)),
                               button("Disable daily checks", lambda: self.set_timer(False))))
        current.append(label("Daily checks require a systemd user session.", "muted"))
        body.append(current)

    def set_timer(self, enable):
        def update():
            args = ["systemctl", "--user", "enable" if enable else "disable", "--now", "winux-recharge.timer"]
            result = subprocess.run(args, capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(result.stderr.strip() or "The systemd user session is unavailable.")
            return "Daily checks enabled" if enable else "Daily checks disabled"
        self.work("timer", "Updating Recharge timer…", update)

    def bottle_form(self, source=None, bottle=None):
        dialog = Gtk.Dialog(title="Bottle settings" if bottle else ("Import prefix" if source else "New bottle"),
                            transient_for=self.window, modal=True)
        dialog.set_default_size(420, -1)
        content = dialog.get_content_area()
        content.set_spacing(10)
        for edge in ("top", "bottom", "start", "end"):
            getattr(content, "set_margin_" + edge)(18)
        name = Gtk.Entry(placeholder_text="Bottle name", max_length=80)
        if source:
            name.set_text(Path(source).name)
        if not bottle:
            content.append(label("Name"))
            content.append(name)
        family = core.runner_family(bottle["runner"]) if bottle else (
            "soda" if core.soda_installed() else "system")
        runner = dropdown(core.RUNNERS, family)
        profile = dropdown(core.PROFILES, bottle["profile"] if bottle else "balanced")
        content.append(label("Runner"))
        content.append(runner)
        content.append(label("Launch profile"))
        content.append(profile)
        upgrade = Gtk.CheckButton(label="Switch to the newest installed Soda version")
        if bottle:
            content.append(upgrade)
            upgrade.set_sensitive(family == "soda")
            runner.connect("notify::selected", lambda widget, _: upgrade.set_sensitive(widget.get_selected() == 0))
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        submit = dialog.add_button("Save" if bottle else "Import" if source else "Create", Gtk.ResponseType.ACCEPT)
        submit.add_css_class("suggested-action")
        submit.set_sensitive(bool(bottle or name.get_text().strip()))
        name.connect("changed", lambda widget: submit.set_sensitive(bool(widget.get_text().strip())))
        dialog.set_default_response(Gtk.ResponseType.ACCEPT)
        name.set_activates_default(True)

        def respond(widget, response):
            selected_runner = list(core.RUNNERS)[runner.get_selected()]
            selected_profile = list(core.PROFILES)[profile.get_selected()]
            update_runner = upgrade.get_active() and selected_runner == "soda"
            bottle_name = name.get_text()
            widget.close()
            if response == Gtk.ResponseType.ACCEPT:
                if bottle:
                    self.work(bottle["id"], "Saving settings…", lambda: core.save_settings(
                        bottle, selected_runner, selected_profile, update_runner))
                else:
                    self.work("create", "Preparing bottle…", lambda: core.new_bottle(
                        bottle_name, selected_runner, selected_profile, source))

        dialog.connect("response", respond)
        dialog.present()

    def import_prefix(self):
        self.choose("Select a Wine or Bottles prefix", True, lambda path: self.bottle_form(source=path))

    def choose(self, title, folders, callback):
        action = Gtk.FileChooserAction.SELECT_FOLDER if folders else Gtk.FileChooserAction.OPEN
        dialog = Gtk.FileChooserNative(title=title, transient_for=self.window, modal=True, action=action,
                                       accept_label="Select", cancel_label="Cancel")
        if not folders:
            windows = Gtk.FileFilter(name="Windows programs")
            windows.add_suffix("exe")
            windows.add_suffix("msi")
            dialog.add_filter(windows)
        def picked(widget, response):
            chosen = widget.get_file()
            if response == Gtk.ResponseType.ACCEPT and chosen and chosen.get_path():
                callback(chosen.get_path())
            widget.destroy()
        dialog.connect("response", picked)
        dialog.show()

    def pick_program(self, bottle, save=False):
        def selected(path):
            if save:
                self.work(bottle["id"], "Adding program…", lambda: core.change_program(bottle, path))
            else:
                self.run_program(bottle, path)
        self.choose("Select a Windows program", False, selected)

    def run_program(self, bottle, path):
        self.bottle_action(bottle, "program", path)

    def bottle_action(self, bottle, kind, value=None):
        messages = {"program": "Windows program running…", "configure": "Wine configuration is open…",
                    "uninstall": "Windows uninstaller is open…", "dependency": "Installing dependency…"}
        self.work(bottle["id"], messages[kind], lambda: core.run_bottle(bottle, kind, value))

    def open_file(self, path):
        try:
            Gio.AppInfo.launch_default_for_uri(path.as_uri(), None)
        except GLib.Error as error:
            self.message("Couldn’t open files", str(error))

    def show_log(self, log):
        try:
            with log.open("rb") as stream:
                stream.seek(max(0, log.stat().st_size - 96_000))
                text = stream.read().decode(errors="replace")
        except OSError as error:
            self.message("Launch log unavailable", str(error))
            return
        dialog = Gtk.Dialog(title="Launch log", transient_for=self.window, modal=True)
        dialog.set_default_size(740, 470)
        scrolled = Gtk.ScrolledWindow(vexpand=True)
        view = Gtk.TextView(editable=False, monospace=True)
        view.get_buffer().set_text(text)
        scrolled.set_child(view)
        dialog.get_content_area().append(scrolled)
        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        dialog.connect("response", lambda widget, _: widget.close())
        dialog.present()

    def confirm(self, title, detail, callback):
        self.message(title, detail, callback)

    def message(self, title, detail, callback=None):
        dialog = Gtk.MessageDialog(transient_for=self.window, modal=True, text=title, secondary_text=detail)
        dialog.add_button("Cancel" if callback else "Close", Gtk.ResponseType.CLOSE)
        if callback:
            dialog.add_button("Continue", Gtk.ResponseType.ACCEPT)
        def respond(widget, response):
            widget.close()
            if response == Gtk.ResponseType.ACCEPT and callback:
                callback()
        dialog.connect("response", respond)
        dialog.present()

    def work(self, key, message, operation):
        if key in self.jobs:
            self.message("Work in progress", "Wait for the current operation to finish.")
            return
        self.jobs.add(key)
        self.status.set_text(message)
        self.spinner.start()
        self.hold()

        def finish(result, error):
            self.jobs.discard(key)
            if not self.jobs:
                self.spinner.stop()
            if self.window.get_visible():
                self.status.set_text("Action failed" if error else str(result) if isinstance(result, str) else "Ready")
                if error:
                    self.message("Couldn’t complete the action", str(error))
                elif isinstance(result, dict):
                    self.open("Bottle", result)
                else:
                    self.render()
            self.release()
            return GLib.SOURCE_REMOVE

        def worker():
            try:
                result = operation()
            except Exception as error:
                GLib.idle_add(finish, None, error)
            else:
                GLib.idle_add(finish, result, None)

        Thread(target=worker, daemon=True).start()
