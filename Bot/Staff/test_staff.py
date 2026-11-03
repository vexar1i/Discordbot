import asyncio
import contextlib
import inspect
import io
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from types import SimpleNamespace

import discord
from discord import app_commands

# Standalone local test app (window with buttons): run with `python Bot/Staff/test_staff.py`.
# ---- LOCAL CONFIG ----
TEST_TOKEN = "MTU2NzE0Njg5MzQzODM1MzQ4OQ.Gn6TGm.kgdiKHJdUfTMrKAIHI3jnPs4urwZJnyqMCWFro"
GUILD_ID = discord.Object(1464698794175234375)
staff_tracking_forum_id = 1567152477797613629

# Role IDs
# --------------------------------------------------------------------------------------------
# region Role IDs
CEO_ROLE_ID = 1567153255367057449 
COO_ROLE_ID = 1567153264107987044
MANAGER_ROLE_ID = 1567153265240702997 
JUNIOR_MANAGER_ROLE_ID = 1567153266033303582  
HEAD_DISCORD_MOD_ROLE_ID = 1567153267115556985
HEAD_EVENT_TEAM_ROLE_ID =  1567153267744444536
HEAD_DRIVE_MOD_ROLE_ID = 1567153268596015134
HEAD_TRACKERS_MANAGER_ROLE_ID = 1567153268596015134
HEAD_RECRUITER_ROLE_ID = 1567153269061451857
HEAD_WEBSITE_ROLE_ID = 1567153269975814195
HEAD_MEDIA_ROLE_ID = 1567153524578713830
DISCORD_MOD_ROLE_ID = 1567153602915606528
JR_DISCORD_MOD_ROLE_ID = 1567153604505108541
EVENT_TEAM_ROLE_ID = 1567153604551385189
JR_EVENT_TEAM_ROLE_ID = 1567153610020884611
DRIVE_MOD_ROLE_ID = 1567153610834583683
JR_DRIVE_MOD_ROLE_ID = 1567153611744743425
TRACKERS_MANAGER_ROLE_ID = 1567153613204234432
JR_TRACKERS_MANAGER_ROLE_ID = 1567153614521110669
RECRUITER_ROLE_ID = 1567153615288672366
JR_RECRUITER_ROLE_ID = 1567153615519359048
WEBSITE_ROLE_ID = 1567153938279440514
JR_WEBSITE_ROLE_ID = 1567153945275662416
MEDIA_ROLE_ID = 1567153950149320816
JR_MEDIA_ROLE_ID = 1567153952217243759
STAFF_ROLE_ID = 1567171658626900011
# endregion
# --------------------------------------------------------------------------------------------
# region Role hierarchy list
ROLE_HIERARCHY = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_TRACKERS_MANAGER_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID,
    JR_DISCORD_MOD_ROLE_ID,
    EVENT_TEAM_ROLE_ID,
    JR_EVENT_TEAM_ROLE_ID,
    DRIVE_MOD_ROLE_ID,
    JR_DRIVE_MOD_ROLE_ID,
    TRACKERS_MANAGER_ROLE_ID,
    JR_TRACKERS_MANAGER_ROLE_ID,
    RECRUITER_ROLE_ID,
    JR_RECRUITER_ROLE_ID,
    WEBSITE_ROLE_ID,
    JR_WEBSITE_ROLE_ID,
    MEDIA_ROLE_ID,
    JR_MEDIA_ROLE_ID
]
# --------------------------------------------------------------------------------------------
HEAD_ROLES_PLUSS_IDS = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_TRACKERS_MANAGER_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# region Discrod Mods
DISCORD_MODS = [
    HEAD_DISCORD_MOD_ROLE_ID,
    DISCORD_MOD_ROLE_ID,
    JR_DISCORD_MOD_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Event Team
EVENT_TEAM = [
    HEAD_EVENT_TEAM_ROLE_ID,
    EVENT_TEAM_ROLE_ID,
    JR_EVENT_TEAM_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Drive Mod
DRIVE_MOD = [
    HEAD_DRIVE_MOD_ROLE_ID,
    DRIVE_MOD_ROLE_ID,
    JR_DRIVE_MOD_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Trackers Manager
TRACKERS_MANAGER = [
    HEAD_TRACKERS_MANAGER_ROLE_ID,
    TRACKERS_MANAGER_ROLE_ID,
    JR_TRACKERS_MANAGER_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Recruiter Team
RECRUITER = [
    HEAD_RECRUITER_ROLE_ID,
    RECRUITER_ROLE_ID,
    JR_RECRUITER_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Website Team
WEBSITE_TEAM = [
    HEAD_WEBSITE_ROLE_ID,
    WEBSITE_ROLE_ID,
    JR_WEBSITE_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Media Team
MEDIA_TEAM = [
    HEAD_MEDIA_ROLE_ID,
    MEDIA_ROLE_ID,
    JR_MEDIA_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------

# Forum tag IDs (tag name -> ID)
FORUM_TAGS = {
    "Retired": 1567152707393822720,
    "band": 1567152752151494757,
    "kicked": 1567152736578052227,
    "Current": 1567152793368793189,
    "Veteran": 1567152803934380083,
}



STAFF_DIR = Path(__file__).resolve().parent

if not TEST_TOKEN or not GUILD_ID.id or not staff_tracking_forum_id:
    raise RuntimeError("Fill in TEST_TOKEN, GUILD_ID and staff_tracking_forum_id at the top of test_staff.py.")

class TestClient(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        # forum_handeling.py registers slash commands on client.tree; they are never synced here.
        self.tree = app_commands.CommandTree(self)

    async def on_ready(self):
        post_to_gui("log", f"Bot ready as {self.user}.")
        post_to_gui("reload_roles", None)


client = TestClient()
gui_queue: queue.Queue = queue.Queue()


def post_to_gui(kind: str, payload) -> None:
    gui_queue.put((kind, payload))


# ---- Test app: only the window lives below; the methods under "# code" are yours and are called as they are ----
class LocalInteraction:
    """Stands in for a Discord interaction when a method is run from this window."""

    def __init__(self, server_id: int, forum_id: int):
        self.client = client
        self.guild_id = server_id
        self.guild = client.get_guild(server_id)
        self.forum_id = forum_id
        self.user = SimpleNamespace(id=None, mention="Local test app")


class StaffTestApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Staff test app")
        self.geometry("720x520")
        self.roles: dict[str, discord.Role] = {}
        self.bot_loop = asyncio.new_event_loop()

        self.server_var = tk.StringVar(value=str(GUILD_ID.id))
        self.forum_var = tk.StringVar(value=str(staff_tracking_forum_id))
        self._build()

        threading.Thread(target=self._run_bot, daemon=True).start()
        self.after(100, self._poll_queue)

    def _build(self) -> None:
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)

        def entry(row: int, label: str, var: tk.StringVar) -> None:
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=2)
            ttk.Entry(frame, textvariable=var).grid(row=row, column=1, sticky="ew", pady=2)

        entry(0, "Server ID", self.server_var)
        entry(1, "Forum ID", self.forum_var)

        buttons = ttk.Frame(frame)
        buttons.grid(row=2, column=0, columnspan=2, sticky="ew", pady=8)
        for index, title in enumerate(ACTION_FORMS):
            ttk.Button(buttons, text=title, command=lambda t=title: self.open_form(t)).grid(
                row=index // 4, column=index % 4, padx=3, pady=3, sticky="ew"
            )
        ttk.Button(buttons, text="Reload roles", command=self.reload_roles).grid(
            row=len(ACTION_FORMS) // 4 + 1, column=0, padx=3, pady=3, sticky="ew"
        )

        self.log_box = tk.Text(frame, height=14, state="disabled", wrap="word")
        self.log_box.grid(row=3, column=0, columnspan=2, sticky="nsew")
        frame.rowconfigure(3, weight=1)

    def log(self, text: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _run_bot(self) -> None:
        asyncio.set_event_loop(self.bot_loop)
        try:
            self.bot_loop.run_until_complete(client.start(TEST_TOKEN))
        except Exception as error:
            post_to_gui("log", f"Bot stopped: {error!r}")

    def _poll_queue(self) -> None:
        while True:
            try:
                kind, payload = gui_queue.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                self.log(payload)
            elif kind == "roles":
                self._set_roles(payload)
            elif kind == "reload_roles":
                self.reload_roles()
        self.after(100, self._poll_queue)

    def _set_roles(self, roles: list[discord.Role]) -> None:
        ordered = sorted(roles, key=lambda role: role.position, reverse=True)
        self.roles = {f"{role.name} ({role.id})": role for role in ordered if not role.is_default()}
        self.log(f"Loaded {len(self.roles)} roles.")

    def _submit(self, coroutine) -> None:
        if not client.is_ready():
            coroutine.close()
            self.log("Bot is not ready yet.")
            return
        asyncio.run_coroutine_threadsafe(coroutine, self.bot_loop)

    def reload_roles(self) -> None:
        try:
            server_id = int(self.server_var.get().strip())
        except ValueError:
            self.log("Server ID must be a number.")
            return
        self._submit(self._load_roles(server_id))

    async def _load_roles(self, server_id: int) -> None:
        try:
            guild = await client.fetch_guild(server_id)
            post_to_gui("roles", await guild.fetch_roles())
        except discord.HTTPException as error:
            post_to_gui("log", f"Could not load roles: {error}")

    def _ids(self) -> tuple[int, int] | None:
        try:
            return int(self.server_var.get().strip()), int(self.forum_var.get().strip())
        except ValueError:
            self.log("Server ID and Forum ID must be numbers.")
            return None

    def open_form(self, title: str) -> None:
        if self._ids() is not None:
            ActionDialog(self, title)

    def run_form(self, title: str, raw: dict) -> bool:
        ids = self._ids()
        if ids is None:
            return False
        func, params = ACTION_FORMS[title]
        self.log(f"Running {title}...")
        self._submit(self._run_form(func, ids[0], ids[1], params, raw))
        return True

    async def _run_form(self, func, server_id: int, forum_id: int, params, raw: dict) -> None:
        # Resolve the picked values into the objects the method expects, then call it unchanged.
        output = io.StringIO()
        try:
            values = {}
            guild = None
            forum = None
            for name, kind in params:
                value = raw[name]
                if kind == "user":
                    guild = guild or await client.fetch_guild(server_id)
                    value = await guild.fetch_member(int(value))
                elif kind == "post":
                    value = await client.fetch_channel(int(value))
                elif kind == "tags":
                    forum = forum or await client.fetch_channel(forum_id)
                    value = [forum.get_tag(FORUM_TAGS[tag]) or tag for tag in value]
                values[name] = value
            if "interaction" in inspect.signature(func).parameters:
                values["interaction"] = LocalInteraction(server_id, forum_id)
            with contextlib.redirect_stdout(output):
                result = func(**values)
                if inspect.isawaitable(result):
                    result = await result
            printed = output.getvalue().strip()
            post_to_gui("log", "\n".join(part for part in (printed, str(result) if result is not None else "") if part) or "Done.")
        except Exception as error:
            post_to_gui("log", f"Error: {error!r}")


# code
def create_chanel(chanel_name, message):
    # Implement the channel creation logic here
    print(f"Creating channel {chanel_name} with message: {message}")
    
def add_tags(chanel, tags_to_add):
    # Implement the add tags logic here
    print(f"Adding tags {tags_to_add} to channel {chanel}")

def remove_tags(chanel, tags_to_remove):
    # Implement the remove tags logic here
    print(f"Removing tags {tags_to_remove} from channel {chanel}")

def recruit(interaction, member, team):
    # Implement the recruitment logic here
    print(f"Recruiting {member} to team {team}")

def promote(interaction, member, team, reason):
    # Implement the promotion logic here
    print(f"Promoting {member} in team {team} for reason: {reason}")

def demote(interaction, member, team, reason):
    # Implement the demotion logic here
    print(f"Demoting {member} in team {team} for reason: {reason}")

def special_recruit(interaction, member, reason, to_role):
    # Implement the special recruit logic here
    print(f"Special recruiting {member} for reason: {reason} to role: {to_role}")

def special_promote(interaction, member, reason, from_roles, to_roles):
    # Implement the special promote logic here
    print(f"Special promoting {member} for reason: {reason} from roles: {from_roles} to roles: {to_roles}")

def special_demote(interaction, member, reason, from_roles, to_roles):
    # Implement the special demote logic here
    print(f"Special demoting {member} for reason: {reason} from roles: {from_roles} to roles: {to_roles}")

def kick(interaction, member, reason):
    # Implement the kick logic here
    print(f"Kicking {member} from staff for reason: {reason}")

def blacklist(interaction, member, reason):
    # Implement the blacklist logic here
    print(f"Blacklisting {member} from staff for reason: {reason}")

def set_veteran(interaction, member, reason):
    # Implement the set veteran logic here
    print(f"Setting {member} as veteran for reason: {reason}")


# ---- Test app forms (design only; edit the methods above freely) ----
# Button title -> (method, [(parameter name, input kind)]). Kinds: text, user (ID), post (ID),
# role (one), roles (many), tags (many from FORUM_TAGS).
ACTION_FORMS = {
    "Create post": (create_chanel, [("chanel_name", "text"), ("message", "text")]),
    "Add tags": (add_tags, [("chanel", "post"), ("tags_to_add", "tags")]),
    "Remove tags": (remove_tags, [("chanel", "post"), ("tags_to_remove", "tags")]),
    "Recruit": (recruit, [("member", "user"), ("team", "role")]),
    "Promote": (promote, [("member", "user"), ("team", "role"), ("reason", "text")]),
    "Demote": (demote, [("member", "user"), ("team", "role"), ("reason", "text")]),
    "Special recruit": (special_recruit, [("member", "user"), ("reason", "text"), ("to_role", "role")]),
    "Special promote": (
        special_promote,
        [("member", "user"), ("reason", "text"), ("from_roles", "roles"), ("to_roles", "roles")],
    ),
    "Special demote": (
        special_demote,
        [("member", "user"), ("reason", "text"), ("from_roles", "roles"), ("to_roles", "roles")],
    ),
    "Kick": (kick, [("member", "user"), ("reason", "text")]),
    "Blacklist": (blacklist, [("member", "user"), ("reason", "text")]),
    "Set veteran": (set_veteran, [("member", "user"), ("reason", "text")]),
}


class ActionDialog(tk.Toplevel):
    """Popup that asks for exactly the parameters of the chosen method."""

    def __init__(self, app: StaffTestApp, title: str) -> None:
        super().__init__(app)
        self.app = app
        self.action = title
        self.title(title)
        self.transient(app)
        _, params = ACTION_FORMS[title]
        self.widgets: dict[str, tuple[str, tk.Widget]] = {}

        form = ttk.Frame(self, padding=10)
        form.pack(fill="both", expand=True)
        form.columnconfigure(1, weight=1)
        for row, (name, kind) in enumerate(params):
            ttk.Label(form, text=name).grid(row=row, column=0, sticky="nw", padx=(0, 8), pady=3)
            if kind in ("roles", "tags"):
                values = list(app.roles) if kind == "roles" else list(FORUM_TAGS)
                widget = tk.Listbox(form, selectmode="multiple", exportselection=False, width=50,
                                    height=min(8, max(len(values), 1)))
                for value in values:
                    widget.insert("end", value)
            elif kind == "role":
                widget = ttk.Combobox(form, state="readonly", values=list(app.roles), width=47)
            else:
                widget = ttk.Entry(form, width=50)
            widget.grid(row=row, column=1, sticky="ew", pady=3)
            self.widgets[name] = (kind, widget)
        ttk.Button(form, text="Run", command=self.submit).grid(row=len(params), column=1, sticky="e", pady=8)
        self.grab_set()

    def submit(self) -> None:
        raw: dict = {}
        for name, (kind, widget) in self.widgets.items():
            if kind in ("roles", "tags"):
                picked = [widget.get(index) for index in widget.curselection()]
                if not picked:
                    messagebox.showerror("Missing value", f"Select at least one entry for '{name}'.", parent=self)
                    return
                raw[name] = [self.app.roles[item] for item in picked] if kind == "roles" else picked
            elif kind == "role":
                role = self.app.roles.get(widget.get())
                if role is None:
                    messagebox.showerror("Missing value", f"Select a role for '{name}'.", parent=self)
                    return
                raw[name] = role
            else:
                text = widget.get().strip()
                if not text or (kind in ("user", "post") and not text.isdigit()):
                    expected = "a numeric ID" if kind in ("user", "post") else "a value"
                    messagebox.showerror("Invalid value", f"'{name}' needs {expected}.", parent=self)
                    return
                raw[name] = text
        if self.app.run_form(self.action, raw):
            self.destroy()

if __name__ == "__main__":
    StaffTestApp().mainloop()
