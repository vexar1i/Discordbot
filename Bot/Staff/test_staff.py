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
staff_changing_thread_id = 1567521502029680712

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
    JR_DISCORD_MOD_ROLE_ID,
    DISCORD_MOD_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Event Team
EVENT_TEAM = [
    JR_EVENT_TEAM_ROLE_ID,
    EVENT_TEAM_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Drive Mod
DRIVE_MOD = [
    JR_DRIVE_MOD_ROLE_ID,
    DRIVE_MOD_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Trackers Manager
TRACKERS_MANAGER = [
    JR_TRACKERS_MANAGER_ROLE_ID,
    TRACKERS_MANAGER_ROLE_ID,
    HEAD_TRACKERS_MANAGER_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Recruiter Team
RECRUITER = [
    JR_RECRUITER_ROLE_ID,
    RECRUITER_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Website Team
WEBSITE_TEAM = [
    JR_WEBSITE_ROLE_ID,
    WEBSITE_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Media Team
MEDIA_TEAM = [
    JR_MEDIA_ROLE_ID,
    MEDIA_ROLE_ID,
    HEAD_MEDIA_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Requirements
# --------------------------------------------------------------------------------------------
# region General Requirements
# Possible roles each role can interact with for changes (promotion/demotion)
POSSIBLE_CHANGE_INTERACTION_USER = {
    CEO_ROLE_ID: [COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, HEAD_DISCORD_MOD_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID, HEAD_RECRUITER_ROLE_ID, HEAD_WEBSITE_ROLE_ID, HEAD_MEDIA_ROLE_ID, DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID, EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID, DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID, RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID, WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID, MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID],
    COO_ROLE_ID: [MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, HEAD_DISCORD_MOD_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID, HEAD_RECRUITER_ROLE_ID, HEAD_WEBSITE_ROLE_ID, HEAD_MEDIA_ROLE_ID, DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID, EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID, DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID, RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID, WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID, MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID],
    MANAGER_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID, HEAD_DISCORD_MOD_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID, HEAD_RECRUITER_ROLE_ID, HEAD_WEBSITE_ROLE_ID, HEAD_MEDIA_ROLE_ID, DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID, EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID, DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID, RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID, WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID, MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID],
    JUNIOR_MANAGER_ROLE_ID: [HEAD_DISCORD_MOD_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID, HEAD_RECRUITER_ROLE_ID, HEAD_WEBSITE_ROLE_ID, HEAD_MEDIA_ROLE_ID, DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID, EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID, DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID, RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID, WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID, MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID],
    HEAD_DISCORD_MOD_ROLE_ID: [DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID],
    HEAD_EVENT_TEAM_ROLE_ID: [EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID],
    HEAD_DRIVE_MOD_ROLE_ID: [DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID],
    HEAD_TRACKERS_MANAGER_ROLE_ID: [TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID],
    HEAD_RECRUITER_ROLE_ID: [RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID],
    HEAD_WEBSITE_ROLE_ID: [WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID],
    HEAD_MEDIA_ROLE_ID: [MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID]
}
# Team mapping for role IDs to their corresponding role teams
TEAM_MAPPING = [DISCORD_MODS, EVENT_TEAM, DRIVE_MOD, TRACKERS_MANAGER, RECRUITER, WEBSITE_TEAM, MEDIA_TEAM]
# endregion
# --------------------------------------------------------------------------------------------
# region Recruit requirements
# requirements for member (what he cant have to get recruited)
RECRUIT_REQUIREMENTS_MEMBER = {
    JR_DISCORD_MOD_ROLE_ID: [HEAD_DISCORD_MOD_ROLE_ID, DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID], # Cannot be recruited if already in Discord Mod or Head Discord Mod
    JR_EVENT_TEAM_ROLE_ID: [HEAD_EVENT_TEAM_ROLE_ID, EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID], # Cannot be recruited if already in Event Team or Head Event Team
    JR_DRIVE_MOD_ROLE_ID: [HEAD_DRIVE_MOD_ROLE_ID, DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID], # Cannot be recruited if already in Drive Mod or Head Drive Mod
    JR_TRACKERS_MANAGER_ROLE_ID: [HEAD_TRACKERS_MANAGER_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID], # Cannot be recruited if already in Trackers Manager or Head Trackers Manager
    JR_RECRUITER_ROLE_ID: [HEAD_RECRUITER_ROLE_ID, RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID], # Cannot be recruited if already in Recruiter or Head Recruiter
    JR_WEBSITE_ROLE_ID: [HEAD_WEBSITE_ROLE_ID, WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID], # Cannot be recruited if already in Website or Head Website
    JR_MEDIA_ROLE_ID: [HEAD_MEDIA_ROLE_ID, MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID] # Cannot be recruited if already in Media or Head Media
}
# endregion
# --------------------------------------------------------------------------------------------
# region Promotion requirements
# requirements for member (what he needs have to get promoted) (if role needs itself to be eligible for promotion means he can be promoted)
PROMOTION_REQUIREMENTS_MEMBER = {
    CEO_ROLE_ID: [CEO_ROLE_ID],
    COO_ROLE_ID: [CEO_ROLE_ID],
    MANAGER_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID],
    JUNIOR_MANAGER_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID],
    HEAD_DISCORD_MOD_ROLE_ID: [HEAD_DISCORD_MOD_ROLE_ID],
    HEAD_EVENT_TEAM_ROLE_ID: [HEAD_EVENT_TEAM_ROLE_ID],
    HEAD_DRIVE_MOD_ROLE_ID: [HEAD_DRIVE_MOD_ROLE_ID],
    HEAD_TRACKERS_MANAGER_ROLE_ID: [HEAD_TRACKERS_MANAGER_ROLE_ID],
    HEAD_RECRUITER_ROLE_ID: [HEAD_RECRUITER_ROLE_ID],
    HEAD_WEBSITE_ROLE_ID: [HEAD_WEBSITE_ROLE_ID],
    HEAD_MEDIA_ROLE_ID: [HEAD_MEDIA_ROLE_ID],
    DISCORD_MOD_ROLE_ID: [JR_DISCORD_MOD_ROLE_ID],
    JR_DISCORD_MOD_ROLE_ID: [JR_DISCORD_MOD_ROLE_ID],
    EVENT_TEAM_ROLE_ID: [JR_EVENT_TEAM_ROLE_ID],
    JR_EVENT_TEAM_ROLE_ID: [JR_EVENT_TEAM_ROLE_ID],
    DRIVE_MOD_ROLE_ID: [JR_DRIVE_MOD_ROLE_ID],
    JR_DRIVE_MOD_ROLE_ID: [JR_DRIVE_MOD_ROLE_ID],
    TRACKERS_MANAGER_ROLE_ID: [JR_TRACKERS_MANAGER_ROLE_ID],
    JR_TRACKERS_MANAGER_ROLE_ID: [JR_TRACKERS_MANAGER_ROLE_ID],
    RECRUITER_ROLE_ID: [JR_RECRUITER_ROLE_ID],
    JR_RECRUITER_ROLE_ID: [JR_RECRUITER_ROLE_ID],
    WEBSITE_ROLE_ID: [JR_WEBSITE_ROLE_ID],
    JR_WEBSITE_ROLE_ID: [JR_WEBSITE_ROLE_ID],
    MEDIA_ROLE_ID: [JR_MEDIA_ROLE_ID],
    JR_MEDIA_ROLE_ID: [JR_MEDIA_ROLE_ID]
}
# endregion
# --------------------------------------------------------------------------------------------
# region Demotion requirements
# What roles can be demoted to what (demotion out of the team is always possible if not last team)
DEMOTION_REQUIREMENTS = {
    CEO_ROLE_ID: [CEO_ROLE_ID],
    COO_ROLE_ID: [MANAGER_ROLE_ID,JUNIOR_MANAGER_ROLE_ID,HEAD_DISCORD_MOD_ROLE_ID,HEAD_EVENT_TEAM_ROLE_ID,HEAD_DRIVE_MOD_ROLE_ID,HEAD_TRACKERS_MANAGER_ROLE_ID,HEAD_RECRUITER_ROLE_ID,HEAD_WEBSITE_ROLE_ID,HEAD_MEDIA_ROLE_ID,DISCORD_MOD_ROLE_ID,JR_DISCORD_MOD_ROLE_ID,EVENT_TEAM_ROLE_ID,JR_EVENT_TEAM_ROLE_ID,DRIVE_MOD_ROLE_ID,JR_DRIVE_MOD_ROLE_ID,TRACKERS_MANAGER_ROLE_ID,JR_TRACKERS_MANAGER_ROLE_ID,RECRUITER_ROLE_ID,JR_RECRUITER_ROLE_ID,WEBSITE_ROLE_ID,JR_WEBSITE_ROLE_ID,MEDIA_ROLE_ID,JR_MEDIA_ROLE_ID],
    MANAGER_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID, HEAD_DISCORD_MOD_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID, HEAD_RECRUITER_ROLE_ID, HEAD_WEBSITE_ROLE_ID, HEAD_MEDIA_ROLE_ID, DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID, EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID, DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID, RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID, WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID, MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID],
    JUNIOR_MANAGER_ROLE_ID: [HEAD_DISCORD_MOD_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID, HEAD_RECRUITER_ROLE_ID, HEAD_WEBSITE_ROLE_ID, HEAD_MEDIA_ROLE_ID, DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID, EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID, DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID, RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID, WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID, MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID],
    HEAD_DISCORD_MOD_ROLE_ID: [DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID],
    HEAD_EVENT_TEAM_ROLE_ID: [EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID],
    HEAD_DRIVE_MOD_ROLE_ID: [DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID],
    HEAD_TRACKERS_MANAGER_ROLE_ID: [TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID],
    HEAD_RECRUITER_ROLE_ID: [RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID],
    HEAD_WEBSITE_ROLE_ID: [WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID],
    HEAD_MEDIA_ROLE_ID: [MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID],
    DISCORD_MOD_ROLE_ID: [JR_DISCORD_MOD_ROLE_ID],
    JR_DISCORD_MOD_ROLE_ID: [],
    EVENT_TEAM_ROLE_ID: [JR_EVENT_TEAM_ROLE_ID],
    JR_EVENT_TEAM_ROLE_ID: [],
    DRIVE_MOD_ROLE_ID: [JR_DRIVE_MOD_ROLE_ID],
    JR_DRIVE_MOD_ROLE_ID: [],
    TRACKERS_MANAGER_ROLE_ID: [JR_TRACKERS_MANAGER_ROLE_ID],
    JR_TRACKERS_MANAGER_ROLE_ID: [],
    RECRUITER_ROLE_ID: [JR_RECRUITER_ROLE_ID],
    JR_RECRUITER_ROLE_ID: [],
    WEBSITE_ROLE_ID: [JR_WEBSITE_ROLE_ID],
    JR_WEBSITE_ROLE_ID: [],
    MEDIA_ROLE_ID: [JR_MEDIA_ROLE_ID],
    JR_MEDIA_ROLE_ID: []
}
# endregion
# --------------------------------------------------------------------------------------------
# region Special Recruitment requirements
# endregion
# --------------------------------------------------------------------------------------------
# region Special Promotion requirements
# endregion
# --------------------------------------------------------------------------------------------
# region Special Demotion requirements
# endregion
# --------------------------------------------------------------------------------------------
# region Kick requirements
# endregion
# --------------------------------------------------------------------------------------------
# region Blacklist requirements
# endregion
# --------------------------------------------------------------------------------------------
# region Blacklist requirements
# endregion
# --------------------------------------------------------------------------------------------
# region Set Veteran requirements
# endregion
# --------------------------------------------------------------------------------------------
# region Retire requirements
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
        self.user = SimpleNamespace(id=None, mention="Local test app", roles=())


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

            def resolve_role(value):
                role = value if isinstance(value, discord.Role) else self.roles.get(str(value))
                if role is None:
                    raise ValueError(f"Could not resolve role: {value}")
                if role.guild.id != server_id:
                    raise ValueError(f"Role {role} does not belong to server {server_id}.")
                return role

            for name, kind in params:
                value = raw[name]
                if kind == "user":
                    if not isinstance(value, discord.Member):
                        guild = guild or await client.fetch_guild(server_id)
                        value = await guild.fetch_member(int(value))
                    elif value.guild.id != server_id:
                        raise ValueError(f"Member {value} does not belong to server {server_id}.")
                elif kind == "role":
                    value = resolve_role(value)
                elif kind == "roles":
                    value = [resolve_role(role) for role in value]
                elif kind == "post":
                    value = await client.fetch_channel(int(value))
                elif kind == "thread_id":
                    value = int(value)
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
async def create_chanel(chanel_name, embed):
    forum = await client.fetch_channel(staff_tracking_forum_id)  # Fetch the forum channel where the new channel will be created
    print(f"Creating channel {chanel_name} with embed: {embed}")
    await forum.create_thread(name=chanel_name, embed=embed)

async def change_tags(thread_id, new_tags):
    forum = await client.fetch_channel(staff_tracking_forum_id)
    if not isinstance(forum, discord.ForumChannel):
        raise ValueError(f"Channel {staff_tracking_forum_id} is not a forum channel.")
    print(f"Changing tags to {new_tags} for channel {thread_id}")
    thread = await client.fetch_channel(thread_id)
    if not isinstance(thread, discord.Thread) or thread.parent_id != forum.id:
        raise ValueError(f"Post {thread_id} is not a post in forum {forum.id}.")
    available_tags = {tag.id: tag for tag in forum.available_tags}
    applied_tags = []
    for tag_name in new_tags:
        tag = available_tags.get(FORUM_TAGS[tag_name])
        if tag is None:
            raise ValueError(f"Tag '{tag_name}' is not available in forum {forum.id}.")
        applied_tags.append(tag)
    await thread.edit(applied_tags=applied_tags)

async def recruit(interaction, member, team):
    forum = await client.fetch_channel(staff_tracking_forum_id)
    if not isinstance(forum, discord.ForumChannel):
        raise ValueError(f"Channel {staff_tracking_forum_id} is not a forum channel.")
    team_role_id = getattr(team, "id", team)

    team_group = next(
        (group for group in TEAM_MAPPING if team_role_id in group),
        None,
    )
    if team_group is None:
        raise ValueError(f"Invalid team: {team}")

    junior_role_id = team_group[0]
    if getattr(interaction.user, "id", None) is not None:
        allowed_target_role_ids = {
            target_role_id
            for role in interaction.user.roles
            for target_role_id in POSSIBLE_CHANGE_INTERACTION_USER.get(role.id, ())
            if target_role_id is not None
        }
        if junior_role_id not in allowed_target_role_ids:
            raise ValueError(f"You do not have permission to recruit members to {team_group[1]}.")

    blocked_role_ids = RECRUIT_REQUIREMENTS_MEMBER.get(junior_role_id)
    if blocked_role_ids is None:
        raise ValueError(f"No recruitment requirements are configured for team: {team}")

    member_role_ids = {role.id for role in member.roles}
    if member_role_ids.intersection(blocked_role_ids):
        raise ValueError("This member already has a role in that team.")

    guild_roles = {role.id: role for role in await member.guild.fetch_roles()}
    junior_role = guild_roles.get(junior_role_id)
    if junior_role is None:
        raise ValueError(f"Junior role {junior_role_id} was not found in this server.")

    # Getting the role the promoter promotes as
    promoter_roles = getattr(interaction.user, "roles", ())
    promoter_role = None
    for role in promoter_roles:
        if any(role.id in group for group in TEAM_MAPPING):
            promoter_role = role
            break
    leadership_role_ids = [CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID]
    if any(role.id in leadership_role_ids for role in promoter_roles):
        promoter_role = next((role for role in promoter_roles if role.id in leadership_role_ids), None)

    if promoter_role is None:
        if getattr(interaction.user, "id", None) is None:
            promoter_role = "Local test app"
        else:
            raise ValueError("Promoter role could not be determined.")

    roles_to_add = [junior_role]
    if STAFF_ROLE_ID not in member_role_ids:
        staff_role = guild_roles.get(STAFF_ROLE_ID)
        if staff_role is None:
            raise ValueError(f"Staff role {STAFF_ROLE_ID} was not found in this server.")
        roles_to_add.append(staff_role)

    await member.add_roles(*roles_to_add, reason="Staff recruitment")

    # Create an embed for the recruitment message
    embed = discord.Embed(
        title=f"**Recruitment**",
        description=f"Recruited by: {promoter_role} {interaction.user.mention}\n"
                    f"Recruited to team: {junior_role.mention}\n"
                    f"Date: {discord.utils.format_dt(discord.utils.utcnow())}",
        color=discord.Color.yellow()
    )
    # check if there is already an existing thread for this member in the forum
    existing_threads = [thread for thread in forum.threads if thread.name == str(member)]
    
    if existing_threads:
        # send the embed as a message to the thread
        await existing_threads[0].send(embed=embed)
    else:
        # create a new thread for this member in the forum
        await create_chanel(str(member), embed)
    print(f"Recruited {member} to team {team_group[1]}.")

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

def retire(interaction, member, reason):
    # Implement the retire logic here
    print(f"Retiring {member} from staff for reason: {reason}")


# ---- Test app forms (design only; edit the methods above freely) ----
# Button title -> (method, [(parameter name, input kind)]). Kinds: text, user (ID), post (ID),
# role (one), roles (many), tags (many tag names from FORUM_TAGS), thread_id (numeric ID as int).
ACTION_FORMS = {
    "Change tags": (change_tags, [("thread_id", "thread_id"), ("new_tags", "tags")]),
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
                values = list(app.roles) if kind == "roles" else [f"{tag} ({tag_id})" for tag, tag_id in FORUM_TAGS.items()]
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
                raw[name] = [self.app.roles[item] for item in picked] if kind == "roles" else [item.rsplit(" (", 1)[0] for item in picked]
            elif kind == "role":
                role = self.app.roles.get(widget.get())
                if role is None:
                    messagebox.showerror("Missing value", f"Select a role for '{name}'.", parent=self)
                    return
                raw[name] = role
            else:
                text = widget.get().strip()
                if not text or (kind in ("user", "post", "thread_id") and not text.isdigit()):
                    expected = "a numeric ID" if kind in ("user", "post", "thread_id") else "a value"
                    messagebox.showerror("Invalid value", f"'{name}' needs {expected}.", parent=self)
                    return
                raw[name] = text
        if self.app.run_form(self.action, raw):
            self.destroy()

if __name__ == "__main__":
    StaffTestApp().mainloop()
