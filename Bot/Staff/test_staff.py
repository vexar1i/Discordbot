import argparse

import os
import asyncio
import contextlib
import inspect
import io
import json
import queue
import threading
import tkinter as tk
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
from tkinter import messagebox, ttk
from types import SimpleNamespace

import discord
from discord import app_commands

# Standalone local test app (window with buttons): run with `python Bot/Staff/test_staff.py`.
# ---- LOCAL CONFIG ----
TEST_TOKEN = os.getenv("STAFF_TEST_BOT_TOKEN")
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
# limits
ROLE_MAX_SLOTS = [
    CEO_MAX_SLOTS := 1,
    COO_MAX_SLOTS := 1,
    MANAGER_MAX_SLOTS := 1,
    JUNIOR_MANAGER_MAX_SLOTS := 1,
    HEAD_DISCORD_MOD_MAX_SLOTS := 1,
    HEAD_EVENT_TEAM_MAX_SLOTS := 1,
    HEAD_DRIVE_MOD_MAX_SLOTS := 1,
    HEAD_TRACKERS_MANAGER_MAX_SLOTS := 1,
    HEAD_RECRUITER_MAX_SLOTS := 1,
    HEAD_WEBSITE_MAX_SLOTS := 1,
    HEAD_MEDIA_MAX_SLOTS := 1,
    DISCORD_MOD_MAX_SLOTS := 3,
    JR_DISCORD_MOD_MAX_SLOTS := 2,
    EVENT_TEAM_MAX_SLOTS := 4,
    JR_EVENT_TEAM_MAX_SLOTS := 2,
    DRIVE_MOD_MAX_SLOTS := 15,
    JR_DRIVE_MOD_MAX_SLOTS := 8,
    TRACKERS_MANAGER_MAX_SLOTS := 1,
    JR_TRACKERS_MANAGER_MAX_SLOTS := 2,
    RECRUITER_MAX_SLOTS := 3,
    JR_RECRUITER_MAX_SLOTS := 1,
    WEBSITE_MAX_SLOTS := 2,
    JR_WEBSITE_MAX_SLOTS := 2,
    MEDIA_MAX_SLOTS := 2,
    JR_MEDIA_MAX_SLOTS := 2
]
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
    HEAD_DISCORD_MOD_ROLE_ID: [DISCORD_MOD_ROLE_ID],
    HEAD_EVENT_TEAM_ROLE_ID: [EVENT_TEAM_ROLE_ID],
    HEAD_DRIVE_MOD_ROLE_ID: [DRIVE_MOD_ROLE_ID],
    HEAD_TRACKERS_MANAGER_ROLE_ID: [TRACKERS_MANAGER_ROLE_ID],
    HEAD_RECRUITER_ROLE_ID: [RECRUITER_ROLE_ID],
    HEAD_WEBSITE_ROLE_ID: [WEBSITE_ROLE_ID],
    HEAD_MEDIA_ROLE_ID: [MEDIA_ROLE_ID],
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
# Destination rank -> member roles that block recruitment into that rank.
SPECIAL_RECRUIT_REQUIREMENTS_MEMBER = {
    CEO_ROLE_ID: [CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID],
    COO_ROLE_ID: [CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID],
    MANAGER_ROLE_ID: [CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID],
    JUNIOR_MANAGER_ROLE_ID: [CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID],
    HEAD_DISCORD_MOD_ROLE_ID: [JR_DISCORD_MOD_ROLE_ID, DISCORD_MOD_ROLE_ID, HEAD_DISCORD_MOD_ROLE_ID],
    DISCORD_MOD_ROLE_ID: [JR_DISCORD_MOD_ROLE_ID, DISCORD_MOD_ROLE_ID, HEAD_DISCORD_MOD_ROLE_ID],
    JR_DISCORD_MOD_ROLE_ID: [JR_DISCORD_MOD_ROLE_ID, DISCORD_MOD_ROLE_ID, HEAD_DISCORD_MOD_ROLE_ID],
    HEAD_EVENT_TEAM_ROLE_ID: [JR_EVENT_TEAM_ROLE_ID, EVENT_TEAM_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID],
    EVENT_TEAM_ROLE_ID: [JR_EVENT_TEAM_ROLE_ID, EVENT_TEAM_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID],
    JR_EVENT_TEAM_ROLE_ID: [JR_EVENT_TEAM_ROLE_ID, EVENT_TEAM_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID],
    HEAD_DRIVE_MOD_ROLE_ID: [JR_DRIVE_MOD_ROLE_ID, DRIVE_MOD_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID],
    DRIVE_MOD_ROLE_ID: [JR_DRIVE_MOD_ROLE_ID, DRIVE_MOD_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID],
    JR_DRIVE_MOD_ROLE_ID: [JR_DRIVE_MOD_ROLE_ID, DRIVE_MOD_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID],
    HEAD_TRACKERS_MANAGER_ROLE_ID: [JR_TRACKERS_MANAGER_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID],
    TRACKERS_MANAGER_ROLE_ID: [JR_TRACKERS_MANAGER_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID],
    JR_TRACKERS_MANAGER_ROLE_ID: [JR_TRACKERS_MANAGER_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID],
    HEAD_RECRUITER_ROLE_ID: [JR_RECRUITER_ROLE_ID, RECRUITER_ROLE_ID, HEAD_RECRUITER_ROLE_ID],
    RECRUITER_ROLE_ID: [JR_RECRUITER_ROLE_ID, RECRUITER_ROLE_ID, HEAD_RECRUITER_ROLE_ID],
    JR_RECRUITER_ROLE_ID: [JR_RECRUITER_ROLE_ID, RECRUITER_ROLE_ID, HEAD_RECRUITER_ROLE_ID],
    HEAD_WEBSITE_ROLE_ID: [JR_WEBSITE_ROLE_ID, WEBSITE_ROLE_ID, HEAD_WEBSITE_ROLE_ID],
    WEBSITE_ROLE_ID: [JR_WEBSITE_ROLE_ID, WEBSITE_ROLE_ID, HEAD_WEBSITE_ROLE_ID],
    JR_WEBSITE_ROLE_ID: [JR_WEBSITE_ROLE_ID, WEBSITE_ROLE_ID, HEAD_WEBSITE_ROLE_ID],
    HEAD_MEDIA_ROLE_ID: [JR_MEDIA_ROLE_ID, MEDIA_ROLE_ID, HEAD_MEDIA_ROLE_ID],
    MEDIA_ROLE_ID: [JR_MEDIA_ROLE_ID, MEDIA_ROLE_ID, HEAD_MEDIA_ROLE_ID],
    JR_MEDIA_ROLE_ID: [JR_MEDIA_ROLE_ID, MEDIA_ROLE_ID, HEAD_MEDIA_ROLE_ID],
}
# endregion
# --------------------------------------------------------------------------------------------
# region Special Promotion requirements
# Previous rank -> permitted destination ranks. An empty list disables promotion from that rank.
SPECIAL_PROMOTION_REQUIREMENTS_MEMBER = {
    CEO_ROLE_ID: [],
    COO_ROLE_ID: [],
    MANAGER_ROLE_ID: [COO_ROLE_ID],
    JUNIOR_MANAGER_ROLE_ID: [MANAGER_ROLE_ID, COO_ROLE_ID],
    HEAD_DISCORD_MOD_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    HEAD_EVENT_TEAM_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    HEAD_DRIVE_MOD_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    HEAD_TRACKERS_MANAGER_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    HEAD_RECRUITER_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    HEAD_WEBSITE_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    HEAD_MEDIA_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    DISCORD_MOD_ROLE_ID: [HEAD_DISCORD_MOD_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    JR_DISCORD_MOD_ROLE_ID: [DISCORD_MOD_ROLE_ID, HEAD_DISCORD_MOD_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    EVENT_TEAM_ROLE_ID: [HEAD_EVENT_TEAM_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    JR_EVENT_TEAM_ROLE_ID: [EVENT_TEAM_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    DRIVE_MOD_ROLE_ID: [HEAD_DRIVE_MOD_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    JR_DRIVE_MOD_ROLE_ID: [DRIVE_MOD_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    TRACKERS_MANAGER_ROLE_ID: [HEAD_TRACKERS_MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    JR_TRACKERS_MANAGER_ROLE_ID: [TRACKERS_MANAGER_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    RECRUITER_ROLE_ID: [HEAD_RECRUITER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    JR_RECRUITER_ROLE_ID: [RECRUITER_ROLE_ID, HEAD_RECRUITER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    WEBSITE_ROLE_ID: [HEAD_WEBSITE_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    JR_WEBSITE_ROLE_ID: [WEBSITE_ROLE_ID, HEAD_WEBSITE_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    MEDIA_ROLE_ID: [HEAD_MEDIA_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
    JR_MEDIA_ROLE_ID: [MEDIA_ROLE_ID, HEAD_MEDIA_ROLE_ID, JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID],
}
SPECIAL_PROMOTION_INTERACTION_USER_ROLES = [
    CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID,
]
REMOVE_BLACKLIST_INTERACTION_USER_ROLES = [
    CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID,
]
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
STAFF_RECORDS_PATH = STAFF_DIR.parent / "infosaves" / "staff.json"
STAFF_RECORDS_LOCK = threading.RLock()

if not TEST_TOKEN or not GUILD_ID.id or not staff_tracking_forum_id:
    raise RuntimeError("Fill in TEST_TOKEN, GUILD_ID and staff_tracking_forum_id at the top of test_staff.py.")

class TestClient(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync(guild=GUILD_ID)
        post_to_gui("log", "Synced /staff for the configured server.")

    async def on_ready(self):
        try:
            guild = self.get_guild(GUILD_ID.id) or await self.fetch_guild(GUILD_ID.id)
            members = [member async for member in guild.fetch_members(limit=None)]
            await _sync_veterans_from_forum(guild, members)
            await _staff_role_counts(guild, members)
        except Exception as error:
            post_to_gui("log", f"Could not sync the staff roster: {error}")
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
        self._closing = False
        self._bot_task = None

        self.server_var = tk.StringVar(value=str(GUILD_ID.id))
        self.forum_var = tk.StringVar(value=str(staff_tracking_forum_id))
        self._build()

        self._bot_thread = threading.Thread(target=self._run_bot, daemon=True)
        self.protocol("WM_DELETE_WINDOW", self._close_window)
        self._bot_thread.start()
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

        async def run_client():
            async with client:
                if not self._closing:
                    await client.start(TEST_TOKEN)

        self._bot_task = self.bot_loop.create_task(run_client())
        try:
            self.bot_loop.run_until_complete(self._bot_task)
        except asyncio.CancelledError:
            pass
        except Exception as error:
            post_to_gui("log", f"Bot stopped: {error!r}")
        finally:
            pending = asyncio.all_tasks(self.bot_loop)
            for task in pending:
                task.cancel()
            if pending:
                self.bot_loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            self.bot_loop.run_until_complete(self.bot_loop.shutdown_asyncgens())
            self.bot_loop.run_until_complete(self.bot_loop.shutdown_default_executor())
            self.bot_loop.close()

    def _request_shutdown(self) -> None:
        if self._closing:
            return
        self._closing = True
        if self._bot_task is not None and not self._bot_task.done():
            try:
                self.bot_loop.call_soon_threadsafe(self._bot_task.cancel)
            except RuntimeError:
                pass

    def _close_window(self) -> None:
        self._request_shutdown()
        if self._bot_thread.is_alive():
            self.after(100, self._close_window)
        else:
            self.destroy()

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
        if self._closing or not client.is_ready():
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
                elif kind == "staff_scope":
                    value = None if value == "Whole staff" else resolve_role(value)
                elif kind in ("roles", "optional_roles"):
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
def _staff_status_tags(forum, status, post=None):
    tag_key = {"Blacklist": "band", "Kicked": "kicked"}.get(status, status)
    tag_id = FORUM_TAGS[tag_key]
    tag = next((tag for tag in forum.available_tags if tag.id == tag_id), None)
    if tag is None:
        raise ValueError(f"The {status} tag is not configured in the staff forum.")
    status_ids = set(FORUM_TAGS.values())
    tags = [tag for tag in post.applied_tags if tag.id not in status_ids] if post is not None else []
    tags.append(tag)
    if len(tags) > 5:
        raise ValueError("The post has too many unrelated tags to apply the staff status.")
    return tags


async def _resolve_staff_post(member):
    forum = await client.fetch_channel(staff_tracking_forum_id)
    if not isinstance(forum, discord.ForumChannel) or forum.guild.id != member.guild.id:
        raise ValueError("The staff forum must belong to the member's server.")
    post = next((thread for thread in forum.threads if thread.name == str(member)), None)
    if post is None:
        async for thread in forum.archived_threads(limit=None):
            if thread.name == str(member):
                post = thread
                break
    if post is not None and post.archived:
        post = await post.edit(archived=False)
    return forum, post


async def _send_staff_status(forum, post, member, embed, status):
    if post is None:
        if status == "Current":
            await forum.create_thread(name=str(member), embed=embed)
        else:
            await forum.create_thread(name=str(member), embed=embed, applied_tags=_staff_status_tags(forum, status))
        return
    tags = _staff_status_tags(forum, status, post)
    if {tag.id for tag in post.applied_tags} != {tag.id for tag in tags}:
        await post.edit(applied_tags=tags)
    await post.send(embed=embed)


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

async def _check_role_capacity(guild, role):
    if len(ROLE_MAX_SLOTS) != len(ROLE_HIERARCHY):
        raise ValueError("ROLE_MAX_SLOTS must have one limit for every role in ROLE_HIERARCHY.")
    if role.id not in ROLE_HIERARCHY:
        raise ValueError(f"No slot limit is configured for {role}.")
    max_slots = ROLE_MAX_SLOTS[ROLE_HIERARCHY.index(role.id)]
    counts = await _staff_role_counts(guild)
    occupied_slots = counts.get(role.id, 0)
    if occupied_slots >= max_slots:
        raise ValueError(f"Role {role} is full ({occupied_slots}/{max_slots} slots occupied).")


def _load_staff_records():
    with STAFF_RECORDS_LOCK:
        text = STAFF_RECORDS_PATH.read_text(encoding="utf-8") if STAFF_RECORDS_PATH.exists() else ""
    records = json.loads(text) if text.strip() else {}
    if (
        not isinstance(records, dict)
        or not isinstance(records.get("staff_bans", {}), dict)
        or not isinstance(records.get("staff_members", {}), dict)
    ):
        raise ValueError("Invalid staff records: expected an object containing staff_bans and staff_members.")
    return records


def _staff_member_record(member):
    return _load_staff_records().get("staff_members", {}).get(str(member.guild.id), {}).get(str(member.id))


def _is_veteran(member):
    record = _staff_member_record(member)
    return record is not None and record.get("status") == "Veteran"


def _save_staff_member(member, status, role_ids=None):
    staff_role_ids = set(ROLE_HIERARCHY) | {STAFF_ROLE_ID}
    if role_ids is None:
        role_ids = {role.id for role in member.roles}
    saved_roles = sorted(set(role_ids).intersection(staff_role_ids))
    with STAFF_RECORDS_LOCK:
        records = _load_staff_records()
        roster = records.setdefault("staff_members", {}).setdefault(str(member.guild.id), {})
        roster[str(member.id)] = {
            "name": str(member),
            "role_ids": saved_roles,
            "status": status,
            "updated_at": discord.utils.utcnow().isoformat(),
        }
        _write_staff_records(records)


async def _staff_role_counts(guild, members=None):
    if members is None:
        members = [member async for member in guild.fetch_members(limit=None)]
    records = _load_staff_records()
    roster = records.setdefault("staff_members", {}).setdefault(str(guild.id), {})
    changed = False
    active_staff_role_ids = set(ROLE_HIERARCHY) | {STAFF_ROLE_ID}
    for member in members:
        role_ids = {role.id for role in member.roles}.intersection(active_staff_role_ids)
        existing = roster.get(str(member.id), {})
        if role_ids:
            status = "Veteran" if existing.get("status") == "Veteran" else "Current"
            updated = {"name": str(member), "role_ids": sorted(role_ids), "status": status}
        elif existing.get("status") == "Current":
            updated = {"name": str(member), "role_ids": [], "status": "Inactive"}
        else:
            continue
        if any(existing.get(key) != value for key, value in updated.items()):
            updated["updated_at"] = discord.utils.utcnow().isoformat()
            roster[str(member.id)] = updated
            changed = True
    if changed:
        _write_staff_records(records)

    counts = {}
    for member in members:
        if roster.get(str(member.id), {}).get("status") == "Veteran":
            continue
        for role in member.roles:
            if role.id in ROLE_HIERARCHY:
                counts[role.id] = counts.get(role.id, 0) + 1
    return counts


async def _sync_veterans_from_forum(guild, members):
    forum = await client.fetch_channel(staff_tracking_forum_id)
    if not isinstance(forum, discord.ForumChannel) or forum.guild.id != guild.id:
        return
    veteran_tag_id = FORUM_TAGS.get("Veteran")
    members_by_name = {str(member): member for member in members}
    posts = list(forum.threads)
    async for post in forum.archived_threads(limit=None):
        posts.append(post)
    for post in posts:
        if veteran_tag_id not in {tag.id for tag in post.applied_tags}:
            continue
        member = members_by_name.get(post.name)
        if member is None:
            continue
        record = _staff_member_record(member)
        if record is None or record.get("status") != "Veteran":
            _save_staff_member(member, "Veteran")


def _staff_ban_record(member):
    return _load_staff_records().get("staff_bans", {}).get(str(member.guild.id), {}).get(str(member.id))


def _ensure_not_self_managed(interaction, member):
    actor_id = getattr(interaction.user, "id", None)
    if actor_id is not None and actor_id == member.id:
        raise ValueError("You cannot manage yourself. Ask another authorized staff manager.")


def _ensure_not_staff_banned(member):
    if _staff_ban_record(member) is not None:
        raise ValueError("This member is banned from staff and cannot receive staff ranks.")


def _save_staff_ban(interaction, member, reason):
    records = _load_staff_records()
    records.setdefault("staff_bans", {}).setdefault(str(member.guild.id), {})[str(member.id)] = {
        "reason": reason,
        "banned_by": getattr(interaction.user, "id", None),
        "date": discord.utils.utcnow().isoformat(),
    }
    _write_staff_records(records)


def _write_staff_records(records):
    with STAFF_RECORDS_LOCK:
        STAFF_RECORDS_PATH.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = STAFF_RECORDS_PATH.with_suffix(".tmp")
        temporary_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
        temporary_path.replace(STAFF_RECORDS_PATH)


def _remove_staff_ban(member):
    records = _load_staff_records()
    bans = records.get("staff_bans", {}).get(str(member.guild.id), {})
    if str(member.id) not in bans:
        raise ValueError("This member is not blacklisted from staff.")
    del bans[str(member.id)]
    _write_staff_records(records)


async def recruit(interaction, member, team):
    _ensure_not_self_managed(interaction, member)
    _ensure_not_staff_banned(member)
    forum, post = await _resolve_staff_post(member)
    if post is not None:
        _staff_status_tags(forum, "Current", post)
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

    await _check_role_capacity(member.guild, junior_role)
    await member.add_roles(*roles_to_add, reason="Staff recruitment")
    _save_staff_member(member, "Current", member_role_ids | {role.id for role in roles_to_add})

    # Create an embed for the recruitment message
    embed = discord.Embed(
        title=f"**Recruitment**",
        description=f"Recruited by: [{promoter_role}] {interaction.user.mention}\n"
                    f"Recruited to team: {junior_role.mention}\n"
                    f"Date: {discord.utils.format_dt(discord.utils.utcnow())}",
        color=discord.Color.yellow()
    )
    await _send_staff_status(forum, post, member, embed, "Current")
    print(f"Recruited {member} to team {team_group[1]}.")

async def promote(interaction, member, team, reason):
    _ensure_not_self_managed(interaction, member)
    _ensure_not_staff_banned(member)
    target_role_id = getattr(team, "id", team)
    required_role_ids = PROMOTION_REQUIREMENTS_MEMBER.get(target_role_id)
    if not required_role_ids:
        raise ValueError(f"No promotion requirements are configured for {team}.")

    actor_roles = {role.id: role for role in getattr(interaction.user, "roles", ())}
    is_local = isinstance(interaction, LocalInteraction)
    if not is_local and not any(
        target_role_id in POSSIBLE_CHANGE_INTERACTION_USER.get(role_id, ())
        for role_id in actor_roles
    ):
        raise ValueError("You do not have permission to promote members to this rank.")

    member_role_ids = {role.id for role in member.roles}
    was_veteran = _is_veteran(member)
    if target_role_id in member_role_ids:
        raise ValueError("This member already has the destination rank.")
    if not set(required_role_ids).issubset(member_role_ids):
        raise ValueError("This member does not have the required rank for this promotion.")
    if STAFF_ROLE_ID in required_role_ids:
        raise ValueError("A promotion cannot replace the staff role.")
    if not reason.strip():
        raise ValueError("A promotion reason is required.")

    guild_roles = {role.id: role for role in await member.guild.fetch_roles()}
    target_role = guild_roles.get(target_role_id)
    if target_role is None:
        raise ValueError("The destination role was not found in this server.")
    await _check_role_capacity(member.guild, target_role)
    previous_roles = [role for role in member.roles if role.id in required_role_ids]
    promoter_role = next(
        (actor_roles[role_id] for role_id in ROLE_HIERARCHY if role_id in actor_roles),
        None,
    )
    promoter_label = promoter_role.mention if promoter_role is not None else "Local test app"

    forum = await client.fetch_channel(staff_tracking_forum_id)
    if not isinstance(forum, discord.ForumChannel):
        raise ValueError(f"Channel {staff_tracking_forum_id} is not a forum channel.")
    if forum.guild.id != member.guild.id:
        raise ValueError("The staff forum and member must belong to the same server.")
    post = next((thread for thread in forum.threads if thread.name == str(member)), None)
    if post is None:
        async for thread in forum.archived_threads(limit=None):
            if thread.name == str(member):
                post = thread
                break
    if post is not None and post.archived:
        post = await post.edit(archived=False)

    updated_roles = [
        role for role in member.roles
        if role.id not in required_role_ids and not role.is_default()
    ]
    updated_roles.append(target_role)
    if was_veteran:
        staff_role = guild_roles.get(STAFF_ROLE_ID)
        if staff_role is None:
            raise ValueError(f"Staff role {STAFF_ROLE_ID} was not found in this server.")
        updated_roles.append(staff_role)
    await member.edit(roles=updated_roles, reason=reason)
    _save_staff_member(member, "Current", {role.id for role in updated_roles})

    previous_mentions = ", ".join(role.mention for role in previous_roles)
    embed = discord.Embed(
        title="**Promotion**",
        description=f"Promoted by: {promoter_label} {interaction.user.mention}\n"
                    f"Previous and new rank: {previous_mentions} \N{RIGHTWARDS ARROW} {target_role.mention}\n"
                    f"Date: {discord.utils.format_dt(discord.utils.utcnow())}\n"
                    f"Reason: {reason}",
        color=discord.Color.green(),
    )
    if was_veteran:
        await _send_staff_status(forum, post, member, embed, "Current")
    elif post is not None:
        await post.send(embed=embed)
    else:
        await forum.create_thread(name=str(member), embed=embed)
    print(f"Promoted {member} to {target_role}.")

async def demote(interaction, member, from_role, to_roles, reason):
    _ensure_not_self_managed(interaction, member)
    if _is_veteran(member):
        raise ValueError("Veterans are normal team members and cannot be demoted as active staff.")
    source_id = getattr(from_role, "id", from_role)
    target_ids = {getattr(role, "id", role) for role in (to_roles or [])}
    member_roles = {role.id: role for role in member.roles}
    if source_id not in member_roles or source_id not in DEMOTION_REQUIREMENTS:
        raise ValueError("Select a configured rank that this member currently holds.")
    if source_id in target_ids or not target_ids.issubset(DEMOTION_REQUIREMENTS[source_id]):
        raise ValueError("The selected replacement ranks are not allowed for this demotion.")
    if target_ids.intersection(member_roles):
        raise ValueError("This member already holds a selected replacement rank.")
    if not reason.strip():
        raise ValueError("A demotion reason is required.")

    actor_roles = {role.id: role for role in getattr(interaction.user, "roles", ())}
    allowed_ids = {
        target_id for role_id in actor_roles
        for target_id in POSSIBLE_CHANGE_INTERACTION_USER.get(role_id, ())
    }
    if not isinstance(interaction, LocalInteraction) and not ({source_id} | target_ids).issubset(allowed_ids):
        raise ValueError("You do not have permission to manage the selected ranks.")

    remaining_ids = (set(member_roles) - {source_id}) | target_ids
    management_ids = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
    if len(remaining_ids.intersection(management_ids)) > 1:
        raise ValueError("A member can hold only one management rank at a time.")

    guild_roles = {role.id: role for role in await member.guild.fetch_roles()}
    if not target_ids.issubset(guild_roles):
        raise ValueError("A selected replacement rank was not found in this server.")
    replacements = [guild_roles[role_id] for role_id in sorted(target_ids, key=ROLE_HIERARCHY.index)]
    for role in replacements:
        await _check_role_capacity(member.guild, role)

    forum = await client.fetch_channel(staff_tracking_forum_id)
    if not isinstance(forum, discord.ForumChannel) or forum.guild.id != member.guild.id:
        raise ValueError("The staff forum must belong to the member's server.")
    post = next((thread for thread in forum.threads if thread.name == str(member)), None)
    if post is None:
        async for thread in forum.archived_threads(limit=None):
            if thread.name == str(member):
                post = thread
                break
    if post is not None and post.archived:
        post = await post.edit(archived=False)

    updated_roles = [role for role in member.roles if role.id != source_id and not role.is_default()]
    updated_roles.extend(replacements)
    await member.edit(roles=updated_roles, reason=reason)
    _save_staff_member(member, "Current", {role.id for role in updated_roles})
    promoter_role = next(
        (actor_roles[role_id] for role_id in ROLE_HIERARCHY if role_id in actor_roles), None,
    )
    promoter_label = promoter_role.mention if promoter_role is not None else "Local test app"
    new_mentions = ", ".join(role.mention for role in replacements) or "None"
    embed = discord.Embed(
        title="**Demotion**",
        description=f"Demoted by: {promoter_label} {interaction.user.mention}\n"
                    f"Previous and new rank: {member_roles[source_id].mention} \N{RIGHTWARDS ARROW} {new_mentions}\n"
                    f"Date: {discord.utils.format_dt(discord.utils.utcnow())}\n"
                    f"Reason: {reason}",
        color=discord.Color.red(),
    )
    if post is not None:
        await post.send(embed=embed)
    else:
        await forum.create_thread(name=str(member), embed=embed)
    print(f"Demoted {member} from {member_roles[source_id]} to {new_mentions}.")

def _special_recruit_targets(member):
    if _staff_ban_record(member) is not None:
        return set()
    held_ids = {role.id for role in member.roles}
    management = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
    return {
        role_id for role_id, blocked_ids in SPECIAL_RECRUIT_REQUIREMENTS_MEMBER.items()
        if role_id in ROLE_HIERARCHY
        and role_id not in held_ids
        and not held_ids.intersection(blocked_ids)
        and not (role_id in management and held_ids.intersection(management))
        and not any(role_id in group and held_ids.intersection(group) for group in TEAM_MAPPING)
    }


async def special_recruit(interaction, member, reason, to_role):
    _ensure_not_self_managed(interaction, member)
    _ensure_not_staff_banned(member)
    target_id = getattr(to_role, "id", to_role)
    if target_id not in _special_recruit_targets(member):
        raise ValueError("Select a configured rank in a team the member has not already joined, or an available management rank.")
    if not reason.strip():
        raise ValueError("A special recruitment reason is required.")
    actor_roles = {role.id: role for role in getattr(interaction.user, "roles", ())}
    if not isinstance(interaction, LocalInteraction) and not any(
        target_id in POSSIBLE_CHANGE_INTERACTION_USER.get(role_id, ()) for role_id in actor_roles
    ):
        raise ValueError("You do not have permission to recruit members to this rank.")
    guild_roles = {role.id: role for role in await member.guild.fetch_roles()}
    target_role = guild_roles.get(target_id)
    if target_role is None:
        raise ValueError("The destination rank was not found in this server.")
    roles_to_add = [target_role]
    if STAFF_ROLE_ID not in {role.id for role in member.roles}:
        staff_role = guild_roles.get(STAFF_ROLE_ID)
        if staff_role is None:
            raise ValueError("The staff role was not found in this server.")
        roles_to_add.append(staff_role)
    await _check_role_capacity(member.guild, target_role)

    forum, post = await _resolve_staff_post(member)
    if post is not None:
        _staff_status_tags(forum, "Current", post)

    await member.add_roles(*roles_to_add, reason=reason)
    _save_staff_member(member, "Current", {role.id for role in member.roles} | {role.id for role in roles_to_add})
    promoter_role = next(
        (actor_roles[role_id] for role_id in ROLE_HIERARCHY if role_id in actor_roles), None,
    )
    promoter_label = promoter_role.mention if promoter_role is not None else "Local test app"
    embed = discord.Embed(
        title="**Special Recruitment**",
        description=f"Recruited by: {promoter_label} {interaction.user.mention}\n"
                    f"Recruited to team: {target_role.mention}\n"
                    f"Date: {discord.utils.format_dt(discord.utils.utcnow())}\n"
                    f"Reason: {reason}",
        color=discord.Color.yellow(),
    )
    await _send_staff_status(forum, post, member, embed, "Current")
    print(f"Special recruited {member} to {target_role}.")

def _special_promotion_targets(member, source_ids):
    if _staff_ban_record(member) is not None:
        return set()
    held_ids = {role.id for role in member.roles}
    if not source_ids or not source_ids.issubset(held_ids):
        return set()
    if not source_ids.issubset(SPECIAL_PROMOTION_REQUIREMENTS_MEMBER):
        return set()
    management = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
    remaining_management = (held_ids - source_ids).intersection(management)
    possible = set().union(*(_special_promotion_options(role_id) for role_id in source_ids))
    assignable_ids = {
        role_id for permitted_roles in POSSIBLE_CHANGE_INTERACTION_USER.values()
        for role_id in permitted_roles
    }
    return {
        role_id for role_id in possible
        if role_id not in held_ids
        and role_id in assignable_ids
        and not (remaining_management and role_id in management)
    }

def _special_promotion_options(source_id):
    return set(SPECIAL_PROMOTION_REQUIREMENTS_MEMBER.get(source_id, ())).intersection(ROLE_HIERARCHY)

def _special_promotion_selection_valid(member, source_ids, target_ids):
    if not target_ids or not target_ids.issubset(_special_promotion_targets(member, source_ids)):
        return False
    if not all(target_ids.intersection(_special_promotion_options(role_id)) for role_id in source_ids):
        return False
    management = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
    held_ids = {role.id for role in member.roles}
    if len(((held_ids - source_ids) | target_ids).intersection(management)) > 1:
        return False
    return not any(len(target_ids.intersection(group)) > 1 for group in TEAM_MAPPING)

async def special_promote(interaction, member, reason, from_roles, to_roles):
    _ensure_not_self_managed(interaction, member)
    _ensure_not_staff_banned(member)
    source_ids = {getattr(role, "id", role) for role in from_roles}
    target_ids = {getattr(role, "id", role) for role in to_roles}
    if not _special_promotion_selection_valid(member, source_ids, target_ids):
        raise ValueError("Each previous rank needs a destination allowed by SPECIAL_PROMOTION_REQUIREMENTS_MEMBER; select at most one new rank per team and one management rank.")
    if not reason.strip():
        raise ValueError("A special promotion reason is required.")
    actor_roles = {role.id: role for role in getattr(interaction.user, "roles", ())}
    management = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
    if not isinstance(interaction, LocalInteraction) and not set(SPECIAL_PROMOTION_INTERACTION_USER_ROLES).intersection(actor_roles):
        raise ValueError("Your roles do not permit special promotion.")
    allowed_ids = {
        target_id for role_id in actor_roles
        for target_id in POSSIBLE_CHANGE_INTERACTION_USER.get(role_id, ())
    }
    if not isinstance(interaction, LocalInteraction) and not (source_ids | target_ids).issubset(allowed_ids):
        raise ValueError("You do not have permission to manage the selected ranks.")
    held_ids = {role.id for role in member.roles}
    management = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
    if len(((held_ids - source_ids) | target_ids).intersection(management)) > 1:
        raise ValueError("A member can hold only one management rank at a time.")
    guild_roles = {role.id: role for role in await member.guild.fetch_roles()}
    if not target_ids.issubset(guild_roles):
        raise ValueError("A selected destination rank was not found in this server.")
    replacements = [guild_roles[role_id] for role_id in sorted(target_ids, key=ROLE_HIERARCHY.index)]
    for role in replacements:
        await _check_role_capacity(member.guild, role)

    forum = await client.fetch_channel(staff_tracking_forum_id)
    if not isinstance(forum, discord.ForumChannel) or forum.guild.id != member.guild.id:
        raise ValueError("The staff forum must belong to the member's server.")
    post = next((thread for thread in forum.threads if thread.name == str(member)), None)
    if post is None:
        async for thread in forum.archived_threads(limit=None):
            if thread.name == str(member):
                post = thread
                break
    if post is not None and post.archived:
        post = await post.edit(archived=False)

    previous_roles = [role for role in member.roles if role.id in source_ids]
    preserved_roles = [role for role in member.roles if role.id not in source_ids and not role.is_default()]
    was_veteran = _is_veteran(member)
    updated_roles = [*preserved_roles, *replacements]
    if was_veteran:
        staff_role = guild_roles.get(STAFF_ROLE_ID)
        if staff_role is None:
            raise ValueError(f"Staff role {STAFF_ROLE_ID} was not found in this server.")
        updated_roles.append(staff_role)
    await member.edit(roles=updated_roles, reason=reason)
    _save_staff_member(member, "Current", {role.id for role in updated_roles})
    promoter_role = next(
        (actor_roles[role_id] for role_id in ROLE_HIERARCHY if role_id in actor_roles), None,
    )
    promoter_label = promoter_role.mention if promoter_role is not None else "Local test app"
    previous_mentions = ", ".join(role.mention for role in previous_roles)
    new_mentions = ", ".join(role.mention for role in replacements)
    embed = discord.Embed(
        title="**Special Promotion**",
        description=f"Promoted by: {promoter_label} {interaction.user.mention}\n"
                    f"Previous and new rank: {previous_mentions} \N{RIGHTWARDS ARROW} {new_mentions}\n"
                    f"Date: {discord.utils.format_dt(discord.utils.utcnow())}\n"
                    f"Reason: {reason}",
        color=discord.Color.green(),
    )
    if was_veteran:
        await _send_staff_status(forum, post, member, embed, "Current")
    elif post is not None:
        await post.send(embed=embed)
    else:
        await forum.create_thread(name=str(member), embed=embed)
    print(f"Special promoted {member} to {new_mentions}.")

async def kick(interaction, member, reason, team=None):
    _ensure_not_self_managed(interaction, member)
    if not reason.strip():
        raise ValueError("A staff kick reason is required.")
    held_roles = {role.id: role for role in member.roles}
    staff_rank_ids = set(ROLE_HIERARCHY).intersection(held_roles)
    if team is None:
        removed_ids = staff_rank_ids | ({STAFF_ROLE_ID} & set(held_roles))
    else:
        role_id = getattr(team, "id", team)
        if role_id not in staff_rank_ids:
            raise ValueError("Select a staff rank this member currently holds.")
        removed_ids = {role_id}
        if not (staff_rank_ids - removed_ids) and STAFF_ROLE_ID in held_roles:
            removed_ids.add(STAFF_ROLE_ID)
    if not removed_ids:
        raise ValueError("This member has no staff roles to remove.")

    actor_roles = {role.id: role for role in getattr(interaction.user, "roles", ())}
    allowed_ids = {
        target_id for role_id in actor_roles
        for target_id in POSSIBLE_CHANGE_INTERACTION_USER.get(role_id, ())
    }
    if not isinstance(interaction, LocalInteraction):
        if not allowed_ids or not (removed_ids - {STAFF_ROLE_ID}).issubset(allowed_ids):
            raise ValueError("You do not have permission to remove all selected staff ranks.")

    was_veteran = _is_veteran(member)
    loses_all_staff = not (staff_rank_ids - removed_ids)
    forum, post = await _resolve_staff_post(member)
    if loses_all_staff and not was_veteran:
        _staff_status_tags(forum, "Kicked", post)

    removed_roles = [role for role in member.roles if role.id in removed_ids]
    await member.remove_roles(*removed_roles, reason=reason)
    remaining_role_ids = {role.id for role in member.roles} - removed_ids
    _save_staff_member(member, "Veteran" if was_veteran else "Current" if not loses_all_staff else "Kicked", remaining_role_ids)
    actor_role = next(
        (actor_roles[role_id] for role_id in ROLE_HIERARCHY if role_id in actor_roles), None,
    )
    actor_label = actor_role.mention if actor_role is not None else "Local test app"
    removed_mentions = ", ".join(role.mention for role in removed_roles if role.id != STAFF_ROLE_ID) or "None"
    scope = "Whole staff" if team is None else "Single rank"
    embed = discord.Embed(
        title="**Staff Kick**",
        description=f"Kicked by: {actor_label} {interaction.user.mention}\n"
                    f"Removed ranks: {removed_mentions}\n"
                    f"Date: {discord.utils.format_dt(discord.utils.utcnow())}\n"
                    f"Reason: {reason}",
        color=discord.Color.red(),
    )
    if was_veteran:
        await _send_staff_status(forum, post, member, embed, "Veteran")
    elif loses_all_staff:
        await _send_staff_status(forum, post, member, embed, "Kicked")
    elif post is not None:
        await post.send(embed=embed)
    else:
        await forum.create_thread(name=str(member), embed=embed)
    print(f"Removed {member} from {scope.lower()}: {removed_mentions}.")

async def blacklist(interaction, member, reason):
    _ensure_not_self_managed(interaction, member)
    if not reason.strip():
        raise ValueError("A staff ban reason is required.")
    removed_roles = [role for role in member.roles if role.id in {*ROLE_HIERARCHY, STAFF_ROLE_ID}]
    actor_roles = {role.id: role for role in getattr(interaction.user, "roles", ())}
    allowed_ids = {
        target_id for role_id in actor_roles
        for target_id in POSSIBLE_CHANGE_INTERACTION_USER.get(role_id, ())
    }
    removed_rank_ids = {role.id for role in removed_roles if role.id != STAFF_ROLE_ID}
    if not isinstance(interaction, LocalInteraction) and (not allowed_ids or not removed_rank_ids.issubset(allowed_ids)):
        raise ValueError("You do not have permission to ban this member from staff.")

    forum, post = await _resolve_staff_post(member)
    _staff_status_tags(forum, "Blacklist", post)

    _save_staff_ban(interaction, member, reason)
    if removed_roles:
        try:
            await member.remove_roles(*removed_roles, reason=reason)
        except discord.HTTPException as error:
            raise RuntimeError("Staff ban saved, but Discord role removal failed. Retry the staff ban to finish removal.") from error
    _save_staff_member(member, "Blacklist", {role.id for role in member.roles} - {role.id for role in removed_roles})

    actor_role = next(
        (actor_roles[role_id] for role_id in ROLE_HIERARCHY if role_id in actor_roles), None,
    )
    actor_label = f"{actor_role.mention} {interaction.user.mention}" if actor_role is not None else interaction.user.mention
    removed_mentions = ", ".join(role.mention for role in removed_roles if role.id != STAFF_ROLE_ID) or "None"
    embed = discord.Embed(
        title="**Staff Ban**",
        description=f"Banned by: {actor_label}\n"
                    f"Removed ranks: {removed_mentions}\n"
                    f"Date: {discord.utils.format_dt(discord.utils.utcnow())}\n"
                    f"Reason: {reason}",
        color=discord.Color.red(),
    )
    await _send_staff_status(forum, post, member, embed, "Blacklist")
    print(f"Banned {member} from staff.")

async def remove_blacklist(interaction, member, reason):
    _ensure_not_self_managed(interaction, member)
    if not reason.strip():
        raise ValueError("A reason for removing the staff blacklist is required.")
    if _staff_ban_record(member) is None:
        raise ValueError("This member is not blacklisted from staff.")
    actor_roles = {role.id: role for role in getattr(interaction.user, "roles", ())}
    if not isinstance(interaction, LocalInteraction) and not set(REMOVE_BLACKLIST_INTERACTION_USER_ROLES).intersection(actor_roles):
        raise ValueError("You do not have permission to remove staff blacklists.")
    forum, post = await _resolve_staff_post(member)
    tags = _staff_status_tags(forum, "Retired", post)
    if post is not None:
        if {tag.id for tag in tags} != {tag.id for tag in post.applied_tags}:
            await post.edit(applied_tags=tags)
    _remove_staff_ban(member)
    _save_staff_member(member, "Retired", {role.id for role in member.roles})
    actor_role = next(
        (actor_roles[role_id] for role_id in ROLE_HIERARCHY if role_id in actor_roles), None,
    )
    actor_label = f"{actor_role.mention} {interaction.user.mention}" if actor_role is not None else interaction.user.mention
    embed = discord.Embed(
        title="**Staff Ban Removed**",
        description=f"Unbanned by: {actor_label}\n"
                    f"Date: {discord.utils.format_dt(discord.utils.utcnow())}\n"
                    f"Reason: {reason}",
        color=discord.Color.green(),
    )
    if post is not None:
        await post.send(embed=embed)
    else:
        await forum.create_thread(name=str(member), embed=embed, applied_tags=tags)
    print(f"Removed {member}'s staff blacklist. No roles were restored.")


async def _change_staff_status(interaction, member, reason, status):
    _ensure_not_self_managed(interaction, member)
    if not reason.strip():
        raise ValueError("A staff status change reason is required.")
    if _staff_ban_record(member) is not None:
        raise ValueError("A staff-banned member cannot be marked retired or veteran.")
    staff_role_ids = {*ROLE_HIERARCHY, STAFF_ROLE_ID}
    staff_roles = [role for role in member.roles if role.id in staff_role_ids]
    if status == "Retired" and not staff_roles:
        raise ValueError("This member has no staff roles to retire from.")
    actor_roles = {role.id: role for role in getattr(interaction.user, "roles", ())}
    allowed_ids = {
        target_id for role_id in actor_roles
        for target_id in POSSIBLE_CHANGE_INTERACTION_USER.get(role_id, ())
    }
    member_rank_ids = {role.id for role in staff_roles if role.id != STAFF_ROLE_ID}
    if not isinstance(interaction, LocalInteraction) and (not allowed_ids or not member_rank_ids.issubset(allowed_ids)):
        raise ValueError("You do not have permission to change this member's staff status.")
    forum, post = await _resolve_staff_post(member)
    _staff_status_tags(forum, status, post)
    if status == "Veteran":
        member_role_ids = {role.id for role in member.roles}
        normal_role_ids = {
            team[1] for team in TEAM_MAPPING if member_role_ids.intersection(team)
        }
        guild_roles = {role.id: role for role in await member.guild.fetch_roles()}
        if not normal_role_ids.issubset(guild_roles):
            raise ValueError("A normal team role required for Veteran status was not found in this server.")
        updated_roles = [
            role for role in member.roles
            if role.id not in staff_role_ids and not role.is_default()
        ]
        updated_roles.extend(guild_roles[role_id] for role_id in sorted(normal_role_ids))
        await member.edit(roles=updated_roles, reason=reason)
        _save_staff_member(member, "Veteran", {role.id for role in updated_roles})
    elif staff_roles:
        await member.remove_roles(*staff_roles, reason=reason)
        _save_staff_member(member, "Retired", {role.id for role in member.roles} - staff_role_ids)
    else:
        _save_staff_member(member, "Retired", {role.id for role in member.roles})
    actor_role = next(
        (actor_roles[role_id] for role_id in ROLE_HIERARCHY if role_id in actor_roles), None,
    )
    actor_label = f"{actor_role.mention} {interaction.user.mention}" if actor_role is not None else interaction.user.mention
    if status == "Retired":
        removed_mentions = ", ".join(role.mention for role in staff_roles if role.id != STAFF_ROLE_ID) or "None"
        title = "**Retirement**"
        description = f"Retired by: {actor_label}\nRemoved ranks: {removed_mentions}\n"
    else:
        title = "**Veteran**"
        normal_mentions = ", ".join(
            role.mention for role in updated_roles if role.id in {team[1] for team in TEAM_MAPPING}
        ) or "No team roles retained"
        description = f"Set by: {actor_label}\nRetained as a normal team member: {normal_mentions}\n"
        if staff_roles:
            removed_mentions = ", ".join(role.mention for role in staff_roles if role.id != STAFF_ROLE_ID) or "None"
            description += f"Previous ranks: {removed_mentions}\n"
    embed = discord.Embed(
        title=title,
        description=description + f"Date: {discord.utils.format_dt(discord.utils.utcnow())}\nReason: {reason}",
        color=discord.Color.blue() if status == "Retired" else discord.Color.gold(),
    )
    await _send_staff_status(forum, post, member, embed, status)
    print(f"Set {member}'s staff status to {status}.")


async def retire(interaction, member, reason):
    await _change_staff_status(interaction, member, reason, "Retired")


async def set_veteran(interaction, member, reason):
    await _change_staff_status(interaction, member, reason, "Veteran")


# ---- Test app forms (design only; edit the methods above freely) ----
# Button title -> (method, [(parameter name, input kind)]). Kinds: text, user (ID), post (ID),
# role (one), roles (many), tags (many tag names from FORUM_TAGS), thread_id (numeric ID as int).
ACTION_FORMS = {
    "Change tags": (change_tags, [("thread_id", "thread_id"), ("new_tags", "tags")]),
    "Recruit": (recruit, [("member", "user"), ("team", "role")]),
    "Promote": (promote, [("member", "user"), ("team", "role"), ("reason", "text")]),
    "Demote": (demote, [("member", "user"), ("from_role", "role"), ("to_roles", "optional_roles"), ("reason", "text")]),
    "Special recruit": (special_recruit, [("member", "user"), ("reason", "text"), ("to_role", "role")]),
    "Special promote": (
        special_promote,
        [("member", "user"), ("reason", "text"), ("from_roles", "roles"), ("to_roles", "roles")],
    ),
    "Kick": (kick, [("member", "user"), ("team", "staff_scope"), ("reason", "text")]),
    "Blacklist": (blacklist, [("member", "user"), ("reason", "text")]),
    "Remove blacklist": (remove_blacklist, [("member", "user"), ("reason", "text")]),
    "Retire": (retire, [("member", "user"), ("reason", "text")]),
    "Set veteran": (set_veteran, [("member", "user"), ("reason", "text")]),
}


class StaffPanelSelect(discord.ui.Select):
    def __init__(self, panel, field, options, row, multiple=False, optional=False):
        super().__init__(
            placeholder={"action": "Action", "sources": "Previous ranks", "targets": "Destination ranks", "tags": "Forum tags"}[field],
            options=options,
            min_values=0 if optional else 1,
            max_values=len(options) if multiple else 1,
            row=row,
        )
        self.panel = panel
        self.field = field

    async def callback(self, interaction):
        if self.panel.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer()
        async with self.panel.lock:
            if self.field == "action":
                self.panel.action = self.values[0]
                self.panel.sources.clear()
                self.panel.targets.clear()
                self.panel.tags.clear()
                self.panel.reason = ""
            else:
                setattr(self.panel, self.field, set(self.values))
            await self.panel.refresh(interaction)


class StaffReasonModal(discord.ui.Modal, title="Staff action reason"):
    reason = discord.ui.TextInput(label="Reason", style=discord.TextStyle.paragraph, max_length=1000)

    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.reason.default = panel.reason

    async def on_submit(self, interaction):
        if interaction.user.id != self.panel.owner_id or self.panel.is_finished():
            await interaction.response.send_message("This staff panel is no longer available.", ephemeral=True)
            return
        if self.panel.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer()
        async with self.panel.lock:
            self.panel.reason = self.reason.value.strip()
            await self.panel.refresh(interaction)


class StaffPanel(discord.ui.View):
    def __init__(self, guild, owner_id, member_id):
        super().__init__(timeout=600)
        self.guild = guild
        self.owner_id = owner_id
        self.member_id = member_id
        self.action = None
        self.sources = set()
        self.targets = set()
        self.tags = set()
        self.reason = ""
        self.message = None
        self.lock = asyncio.Lock()
        self.roles = {}
        self.counts = {}
        self.allowed = set()
        self.member = None
        self.actor = None

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id or interaction.guild_id != self.guild.id:
            await interaction.response.send_message("This staff panel belongs to its command sender.", ephemeral=True)
            return False
        return True

    async def load(self):
        if self.owner_id == self.member_id:
            raise ValueError("You cannot manage yourself. Ask another authorized staff manager.")
        self.actor = await self.guild.fetch_member(self.owner_id)
        self.member = await self.guild.fetch_member(self.member_id)
        self.roles = {str(role.id): role for role in await self.guild.fetch_roles()}
        self.allowed = {
            target_id for role in self.actor.roles
            for target_id in POSSIBLE_CHANGE_INTERACTION_USER.get(role.id, ())
        }
        self.banned = _staff_ban_record(self.member) is not None
        self.held = {role.id for role in self.member.roles}
        members = [member async for member in self.guild.fetch_members(limit=None)]
        self.counts = await _staff_role_counts(self.guild, members)
        self.build()

    def has_space(self, role_id):
        return (
            len(ROLE_MAX_SLOTS) == len(ROLE_HIERARCHY)
            and role_id in ROLE_HIERARCHY
            and self.counts.get(role_id, 0) < ROLE_MAX_SLOTS[ROLE_HIERARCHY.index(role_id)]
        )

    def source_choices(self, action):
        if action == "Demote":
            if _is_veteran(self.member):
                return set()
            return self.held.intersection(DEMOTION_REQUIREMENTS, self.allowed)
        if action == "Special promote" and not self.banned:
            if any(role.id in SPECIAL_PROMOTION_INTERACTION_USER_ROLES for role in self.actor.roles):
                return self.held.intersection(SPECIAL_PROMOTION_REQUIREMENTS_MEMBER, self.allowed)
        return set()

    def target_choices(self, action, enforce_permissions=True):
        candidates = set()
        if action == "Kick":
            candidates = {str(role_id) for role_id in self.held.intersection(ROLE_HIERARCHY, self.allowed)}
            if self.allowed and self.held.intersection([*ROLE_HIERARCHY, STAFF_ROLE_ID]) and self.held.intersection(ROLE_HIERARCHY).issubset(self.allowed):
                candidates.add("all")
            return candidates
        if action == "Recruit" and not self.banned:
            candidates = {role_id for role_id, blocked in RECRUIT_REQUIREMENTS_MEMBER.items() if not self.held.intersection(blocked)}
        elif action == "Promote" and not self.banned:
            candidates = {
                role_id for role_id, required in PROMOTION_REQUIREMENTS_MEMBER.items()
                if required and role_id not in self.held and STAFF_ROLE_ID not in required and set(required).issubset(self.held)
            }
        elif action == "Special recruit" and not self.banned:
            candidates = _special_recruit_targets(self.member)
        elif action == "Demote" and len(self.sources) == 1:
            source_id = int(next(iter(self.sources)))
            candidates = set(DEMOTION_REQUIREMENTS.get(source_id, ())) - self.held
            management = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
            if (self.held - {source_id}).intersection(management):
                candidates -= management
        elif action == "Special promote" and self.sources:
            candidates = _special_promotion_targets(self.member, {int(value) for value in self.sources})
        if enforce_permissions:
            candidates.intersection_update(self.allowed)
        return {str(role_id) for role_id in candidates if self.has_space(role_id) and str(role_id) in self.roles}

    def status_allowed(self, action):
        actor_ids = {role.id for role in self.actor.roles}
        if action == "Remove blacklist":
            return self.banned and bool(actor_ids.intersection(REMOVE_BLACKLIST_INTERACTION_USER_ROLES))
        manageable = bool(self.allowed) and self.held.intersection(ROLE_HIERARCHY).issubset(self.allowed)
        if action == "Blacklist":
            return manageable
        if action == "Retire":
            return manageable and not self.banned and bool(self.held.intersection([*ROLE_HIERARCHY, STAFF_ROLE_ID]))
        if action == "Set veteran":
            return manageable and not self.banned
        if action == "Change tags":
            return self.actor.guild_permissions.administrator
        return False

    def available_actions(self):
        return [
            action for action in ACTION_FORMS
            if action in ("Recruit", "Special recruit", "Set veteran") or
                    (action == "Remove blacklist" and self.banned) or
               (self.source_choices(action) if action in ("Demote", "Special promote") else
                self.target_choices(action) if action in ("Recruit", "Promote", "Special recruit", "Kick") else
                self.status_allowed(action))
        ]

    def role_options(self, values, selected, capacity=False):
        options = []
        for value in sorted(values, key=lambda value: ROLE_HIERARCHY.index(int(value)) if value != "all" else len(ROLE_HIERARCHY)):
            if value == "all":
                options.append(discord.SelectOption(label="Whole staff", value=value, default=value in selected))
            elif value in self.roles:
                role = self.roles[value]
                description = None
                if capacity:
                    limit = ROLE_MAX_SLOTS[ROLE_HIERARCHY.index(role.id)]
                    description = f"Slots: {self.counts.get(role.id, 0)}/{limit}"
                options.append(discord.SelectOption(label=role.name[:100], value=value, default=value in selected, description=description))
        return options

    def can_execute(self):
        if self.owner_id == self.member_id:
            return False
        if self.action not in self.available_actions():
            return False
        if self.action not in ("Recruit", "Change tags") and not self.reason:
            return False
        if self.action == "Change tags":
            return bool(self.tags)
        if self.action == "Demote":
            management = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
            result = (self.held - {int(value) for value in self.sources}) | {int(value) for value in self.targets}
            return len(self.sources) == 1 and len(result.intersection(management)) <= 1
        if self.action == "Special promote":
            return _special_promotion_selection_valid(self.member, {int(value) for value in self.sources}, {int(value) for value in self.targets})
        if self.action in ("Recruit", "Promote", "Special recruit", "Kick"):
            return len(self.targets) == 1 and self.targets.issubset(self.target_choices(self.action))
        return self.status_allowed(self.action)

    def build(self):
        self.clear_items()
        actions = self.available_actions()
        if self.action not in actions:
            self.action = None
            self.sources.clear()
            self.targets.clear()
        if actions:
            self.add_item(StaffPanelSelect(self, "action", [discord.SelectOption(label="Staff ban" if action == "Blacklist" else action, value=action, default=action == self.action) for action in actions], 0))
        source_ids = {str(role_id) for role_id in self.source_choices(self.action)}
        self.sources.intersection_update(source_ids)
        if source_ids:
            self.add_item(StaffPanelSelect(self, "sources", self.role_options(source_ids, self.sources), 1, multiple=self.action == "Special promote"))
        target_ids = self.target_choices(
            self.action, enforce_permissions=self.action not in ("Recruit", "Special recruit"),
        )
        self.targets.intersection_update(target_ids)
        if target_ids:
            self.add_item(StaffPanelSelect(self, "targets", self.role_options(target_ids, self.targets, capacity=self.action != "Kick"), 2, multiple=self.action in ("Demote", "Special promote"), optional=self.action == "Demote"))
        elif self.action in ("Recruit", "Promote", "Special recruit", "Kick"):
            self.add_item(discord.ui.Select(
                placeholder="Member is banned from staff" if self.banned and self.action in ("Recruit", "Promote", "Special recruit") else "No eligible ranks with free slots",
                options=[discord.SelectOption(label="No eligible rank", value="unavailable")],
                disabled=True,
                row=2,
            ))
        if self.action == "Change tags":
            self.add_item(StaffPanelSelect(self, "tags", [discord.SelectOption(label=name, value=name, default=name in self.tags) for name in FORUM_TAGS], 2, multiple=True))
        for label, style, callback, disabled in [
            ("Reason", discord.ButtonStyle.secondary, self.enter_reason, self.action in (None, "Recruit", "Change tags")),
            ("Staff ban" if self.action == "Blacklist" else self.action or "Apply", discord.ButtonStyle.danger if self.action in ("Kick", "Blacklist", "Retire", "Set veteran") else discord.ButtonStyle.success, self.execute, not self.can_execute()),
            ("Refresh", discord.ButtonStyle.secondary, self.reload, False),
            ("Close", discord.ButtonStyle.secondary, self.close_panel, False),
        ]:
            button = discord.ui.Button(label=label, style=style, disabled=disabled, row=3)
            button.callback = callback
            self.add_item(button)

    def embed(self, result=None):
        embed = discord.Embed(title="Staff Management", color=discord.Color.green())
        embed.add_field(name="Member", value=self.member.mention, inline=False)
        embed.add_field(name="Action", value=self.action or "No action selected", inline=False)
        if not self.allowed:
            embed.add_field(
                name="Staff permissions required",
                value="Your Discord roles do not match a configured staff management role. Administrator permission alone only grants tag editing; staff actions still require the configured roles.",
                inline=False,
            )
        if self.banned and self.action in ("Recruit", "Promote", "Special recruit", "Special promote", "Set veteran"):
            embed.add_field(name="Unavailable", value="This member is banned from staff. Remove the blacklist first.", inline=False)
        elif self.action in ("Recruit", "Special recruit") and not self.target_choices(self.action):
            embed.add_field(name="Unavailable", value="No eligible destination ranks with free slots are available to you.", inline=False)
        if self.sources:
            embed.add_field(name="Previous ranks", value=", ".join(self.roles[value].mention for value in sorted(self.sources)), inline=False)
        if self.targets:
            embed.add_field(name="Selected ranks", value=", ".join("Whole staff" if value == "all" else self.roles[value].mention for value in sorted(self.targets)), inline=False)
        if self.reason:
            embed.add_field(name="Reason", value=self.reason, inline=False)
        if result:
            embed.add_field(name="Result", value=result[:1000], inline=False)
        return embed

    async def refresh(self, interaction, result=None):
        try:
            await self.load()
            await interaction.edit_original_response(embed=self.embed(result), view=self)
        except Exception as error:
            await interaction.followup.send(f"Could not refresh staff panel: {error}"[:1800], ephemeral=True)

    async def enter_reason(self, interaction):
        await interaction.response.send_modal(StaffReasonModal(self))

    async def reload(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer()
        async with self.lock:
            await self.refresh(interaction)

    async def execute(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer()
        async with self.lock:
            try:
                await self.load()
                if not self.can_execute():
                    raise ValueError("The selection is no longer eligible. Review the refreshed choices.")
                action = self.action
                if action == "Change tags":
                    _, post = await _resolve_staff_post(self.member)
                    if post is None:
                        raise ValueError("This member does not have a staff forum post.")
                    await change_tags(post.id, list(self.tags))
                else:
                    func, params = ACTION_FORMS[action]
                    values = {"interaction": SimpleNamespace(user=self.actor, guild=self.guild, guild_id=self.guild.id, client=client)}
                    for name, kind in params:
                        if kind == "user":
                            values[name] = self.member
                        elif kind == "text":
                            values[name] = self.reason
                        elif kind == "staff_scope":
                            value = next(iter(self.targets))
                            values[name] = None if value == "all" else self.roles[value]
                        elif kind == "role":
                            values[name] = self.roles[next(iter(self.sources if name == "from_role" else self.targets))]
                        elif kind in ("roles", "optional_roles"):
                            values[name] = [self.roles[value] for value in sorted(self.sources if name == "from_roles" else self.targets)]
                    await func(**values)
                self.sources.clear()
                self.targets.clear()
                self.tags.clear()
                self.reason = ""
                self.action = None
                await self.refresh(interaction, f"{action} completed.")
            except Exception as error:
                await self.refresh(interaction, f"{type(error).__name__}: {error}")

    async def close_panel(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        self.stop()
        await interaction.response.edit_message(content="Staff panel closed.", embed=None, view=None)

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass

    async def on_error(self, interaction, error, item):
        message = f"Staff panel error: {error}"[:1800]
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)


@client.tree.command(name="staff", description="Open your private staff management panel.", guild=GUILD_ID)
@app_commands.guild_only()
async def staff_command(interaction: discord.Interaction, member: discord.Member):
    await interaction.response.defer(ephemeral=True, thinking=True)
    if interaction.user.id == member.id:
        await interaction.followup.send("You cannot manage yourself. Ask another authorized staff manager.", ephemeral=True)
        return
    if interaction.guild_id != GUILD_ID.id or interaction.guild is None:
        await interaction.followup.send("Use this command in the configured staff server.", ephemeral=True)
        return
    panel = StaffPanel(interaction.guild, interaction.user.id, member.id)
    try:
        await panel.load()
        if not panel.available_actions():
            panel.stop()
            await interaction.followup.send("No staff actions are available for this member with your roles.", ephemeral=True)
            return
        panel.message = await interaction.followup.send(embed=panel.embed(), view=panel, ephemeral=True, wait=True)
    except Exception as error:
        panel.stop()
        await interaction.followup.send(f"Could not open staff panel: {error}"[:1800], ephemeral=True)


class MultiRoleDropdown(ttk.Menubutton):
    def __init__(self, parent):
        self._summary = tk.StringVar(value="Select roles")
        super().__init__(parent, textvariable=self._summary, width=47, direction="below")
        self._menu = tk.Menu(self, tearoff=False)
        self.configure(menu=self._menu)
        self._choices = {}

    def selected_values(self):
        return [label for label, variable in self._choices.items() if variable.get()]

    def set_values(self, values):
        selected = set(self.selected_values())
        self._menu.delete(0, "end")
        self._choices = {}
        for label in values:
            variable = tk.BooleanVar(value=label in selected)
            self._choices[label] = variable
            self._menu.add_checkbutton(
                label=label, variable=variable, command=self._selection_changed,
            )
        self.configure(state="normal" if self._choices else "disabled")
        self._update_summary()

    def _update_summary(self):
        selected = self.selected_values()
        if len(selected) == 1:
            label = selected[0]
            self._summary.set(label if len(label) <= 47 else label[:44] + "...")
        else:
            self._summary.set(f"{len(selected)} roles selected" if selected else "Select roles")

    def _selection_changed(self):
        self._update_summary()
        self.event_generate("<<RoleSelectionChanged>>")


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
        self._member_refresh = None
        self._member_future = None
        self._eligible_teams = set()
        self._loaded_member = None
        self._role_counts = {}

        form = ttk.Frame(self, padding=10)
        form.pack(fill="both", expand=True)
        form.columnconfigure(1, weight=1)
        for row, (name, kind) in enumerate(params):
            ttk.Label(form, text=name).grid(row=row, column=0, sticky="nw", padx=(0, 8), pady=3)
            if self.action == "Special promote" and kind == "roles":
                widget = MultiRoleDropdown(form)
            elif kind in ("roles", "optional_roles", "tags"):
                values = list(app.roles) if kind in ("roles", "optional_roles") else [f"{tag} ({tag_id})" for tag, tag_id in FORUM_TAGS.items()]
                widget = tk.Listbox(form, selectmode="multiple", exportselection=False, width=50,
                                    height=min(8, max(len(values), 1)))
                for value in values:
                    widget.insert("end", value)
            elif kind in ("role", "staff_scope"):
                widget = ttk.Combobox(form, state="readonly", values=list(app.roles), width=47)
            else:
                widget = ttk.Entry(form, width=50)
            widget.grid(row=row, column=1, sticky="ew", pady=3)
            self.widgets[name] = (kind, widget)
        self.run_button = ttk.Button(form, text="Run", command=self.submit)
        self.run_button.grid(row=len(params), column=1, sticky="e", pady=8)
        if self.action == "Special promote":
            self._special_status = tk.StringVar()
            ttk.Label(form, textvariable=self._special_status, wraplength=390).grid(
                row=len(params) + 1, column=0, columnspan=2, sticky="w", pady=3,
            )
        if self.action in ("Recruit", "Promote", "Demote", "Special promote", "Kick", "Blacklist", "Remove blacklist", "Retire", "Set veteran"):
            self._member_var = tk.StringVar()
            self.widgets["member"][1].configure(textvariable=self._member_var)
            self._member_var.trace_add("write", self._member_changed)
            if self.action == "Special promote":
                self.widgets["from_roles"][1].bind("<<RoleSelectionChanged>>", self._update_special_promotion_targets)
                self.widgets["to_roles"][1].bind("<<RoleSelectionChanged>>", self._update_special_promotion_targets)
            elif self.action == "Demote":
                self.widgets["from_role"][1].bind("<<ComboboxSelected>>", self._update_demotion_targets)
                self.widgets["to_roles"][1].bind("<<ListboxSelect>>", self._update_demotion_targets)
            elif self.action not in ("Blacklist", "Remove blacklist", "Retire", "Set veteran"):
                self.widgets["team"][1].bind("<<ComboboxSelected>>", self._team_selected)
            self._member_changed()
        self.grab_set()

    def _member_changed(self, *args) -> None:
        if self._member_refresh is not None:
            self.after_cancel(self._member_refresh)
        self._member_future = None
        self._eligible_teams.clear()
        self._loaded_member = None
        self._role_counts = {}
        if self.action in ("Blacklist", "Remove blacklist", "Retire", "Set veteran"):
            self.run_button.configure(state="disabled")
            self._member_refresh = self.after(350, self._load_member_teams)
            return
        if self.action == "Special promote":
            self._special_status.set("")
            for name in ("from_roles", "to_roles"):
                widget = self.widgets[name][1]
                widget.set_values([])
            self.run_button.configure(state="disabled")
            self._member_refresh = self.after(350, self._load_member_teams)
            return
        field = "from_role" if self.action == "Demote" else "team"
        team_widget = self.widgets[field][1]
        team_widget.set("")
        team_widget.configure(values=(), state="disabled")
        if self.action == "Demote":
            targets = self.widgets["to_roles"][1]
            targets.configure(state="normal")
            targets.delete(0, "end")
            targets.configure(state="disabled")
        self.run_button.configure(state="disabled")
        self._member_refresh = self.after(350, self._load_member_teams)

    def _load_member_teams(self) -> None:
        self._member_refresh = None
        member_id = self.widgets["member"][1].get().strip()
        ids = self.app._ids()
        if not member_id.isdigit() or ids is None or not client.is_ready():
            return

        async def fetch_member():
            guild = await client.fetch_guild(ids[0])
            member = await guild.fetch_member(int(member_id))
            counts = await _staff_role_counts(guild)
            return member, counts

        self._member_future = asyncio.run_coroutine_threadsafe(fetch_member(), self.app.bot_loop)
        self._poll_member_teams(self._member_future, ids[0])

    def _poll_member_teams(self, future, server_id) -> None:
        if not self.winfo_exists() or future is not self._member_future:
            return
        if not future.done():
            self.app.after(100, lambda: self._poll_member_teams(future, server_id))
            return
        try:
            member, counts = future.result()
        except Exception as error:
            self.app.log(f"Could not load member teams: {error}")
            self._member_changed()
            if self._member_refresh is not None:
                self.after_cancel(self._member_refresh)
            self._member_refresh = self.after(10000, self._load_member_teams)
            return
        if self.app._ids() is None or self.app._ids()[0] != server_id:
            self._member_changed()
            return
        self._loaded_member = member
        self._role_counts = counts
        if self.action in ("Blacklist", "Remove blacklist", "Retire", "Set veteran"):
            if self.action == "Remove blacklist":
                eligible = _staff_ban_record(member) is not None
            else:
                eligible = self.action == "Blacklist" or _staff_ban_record(member) is None
            if self.action == "Retire":
                eligible = eligible and any(role.id in {*ROLE_HIERARCHY, STAFF_ROLE_ID} for role in member.roles)
            self.run_button.configure(state="normal" if eligible else "disabled")
            self._member_refresh = self.after(10000, self._load_member_teams)
            return
        if self.action == "Special promote":
            sources = self.widgets["from_roles"][1]
            held_ids = {role.id for role in member.roles}
            available_sources = []
            for label, role in self.app.roles.items():
                if role.guild.id != member.guild.id or role.id not in held_ids or _staff_ban_record(member) is not None:
                    continue
                if role.id not in SPECIAL_PROMOTION_REQUIREMENTS_MEMBER:
                    continue
                available_sources.append(label)
            sources.set_values(available_sources)
            self._update_special_promotion_targets()
            self._member_refresh = self.after(10000, self._load_member_teams)
            return
        self._eligible_teams = set(self._available_teams(member))
        field = "from_role" if self.action == "Demote" else "team"
        picker = self.widgets[field][1]
        if picker.get() not in self._eligible_teams:
            picker.set("")
        picker.configure(
            values=[label for label in self.app.roles if label in self._eligible_teams]
                   + (["Whole staff"] if "Whole staff" in self._eligible_teams else []),
            state="readonly" if self._eligible_teams else "disabled",
        )
        if self.action == "Demote":
            self._update_demotion_targets()
        else:
            self._team_selected()
        if not self._eligible_teams:
            self.app.log(f"No available teams for this member for {self.action.lower()}.")
        self._member_refresh = self.after(10000, self._load_member_teams)

    def _role_has_space(self, role_id):
        if len(ROLE_MAX_SLOTS) != len(ROLE_HIERARCHY) or role_id not in ROLE_HIERARCHY:
            return False
        return self._role_counts.get(role_id, 0) < ROLE_MAX_SLOTS[ROLE_HIERARCHY.index(role_id)]

    def _available_teams(self, member):
        if self.action in ("Recruit", "Promote") and _staff_ban_record(member) is not None:
            return []
        member_role_ids = {role.id for role in member.roles}
        available = []
        for label, role in self.app.roles.items():
            if role.guild.id != member.guild.id:
                continue
            if self.action == "Recruit":
                blocked = RECRUIT_REQUIREMENTS_MEMBER.get(role.id)
                eligible = blocked is not None and not member_role_ids.intersection(blocked)
                eligible = eligible and self._role_has_space(role.id)
            elif self.action == "Demote":
                eligible = role.id in member_role_ids and role.id in DEMOTION_REQUIREMENTS
            elif self.action == "Kick":
                eligible = role.id in member_role_ids and role.id in ROLE_HIERARCHY
            else:
                required = PROMOTION_REQUIREMENTS_MEMBER.get(role.id)
                eligible = (
                    bool(required)
                    and role.id not in member_role_ids
                    and STAFF_ROLE_ID not in required
                    and set(required).issubset(member_role_ids)
                    and self._role_has_space(role.id)
                )
            if eligible:
                available.append(label)
        if self.action == "Kick" and member_role_ids.intersection([*ROLE_HIERARCHY, STAFF_ROLE_ID]):
            available.append("Whole staff")
        return available

    def _update_demotion_targets(self, event=None) -> None:
        picker = self.widgets["from_role"][1]
        targets = self.widgets["to_roles"][1]
        selected = {targets.get(index) for index in targets.curselection()}
        source = self.app.roles.get(picker.get())
        targets.configure(state="normal")
        targets.delete(0, "end")
        valid_source = self._loaded_member is not None and picker.get() in self._eligible_teams
        if not valid_source:
            targets.configure(state="disabled")
            self.run_button.configure(state="disabled")
            return
        held_ids = {role.id for role in self._loaded_member.roles}
        management_ids = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
        remaining_management = (held_ids - {source.id}).intersection(management_ids)
        candidates = [
            label for label, role in self.app.roles.items()
            if role.guild.id == self._loaded_member.guild.id
            and role.id in DEMOTION_REQUIREMENTS[source.id]
            and role.id not in held_ids
            and self._role_has_space(role.id)
            and not (remaining_management and role.id in management_ids)
        ]
        selected_management = next(
            (label for label in candidates if label in selected and self.app.roles[label].id in management_ids), None,
        )
        for label in candidates:
            if selected_management is not None and self.app.roles[label].id in management_ids and label != selected_management:
                continue
            targets.insert("end", label)
            if label in selected:
                targets.selection_set(targets.size() - 1)
        targets.configure(state="normal" if targets.size() else "disabled")
        self.run_button.configure(state="disabled" if len(remaining_management) > 1 else "normal")

    def _update_special_promotion_targets(self, event=None) -> None:
        sources = self.widgets["from_roles"][1]
        targets = self.widgets["to_roles"][1]
        source_ids = {self.app.roles[label].id for label in sources.selected_values()}
        selected = set(targets.selected_values())
        possible = (
            _special_promotion_targets(self._loaded_member, source_ids)
            if self._loaded_member is not None else set()
        )
        candidates = [
            label for label, role in self.app.roles.items()
            if role.id in possible and self._role_has_space(role.id)
            and role.guild.id == self._loaded_member.guild.id
        ]
        management = {CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID}
        selected_management = next(
            (label for label in candidates if label in selected and self.app.roles[label].id in management), None,
        )
        available_targets = []
        for label in candidates:
            if selected_management is not None and self.app.roles[label].id in management and label != selected_management:
                continue
            if any(
                self.app.roles[label].id in group
                and any(other in selected and other != label and self.app.roles[other].id in group for other in candidates)
                for group in TEAM_MAPPING
            ):
                continue
            available_targets.append(label)
        targets.set_values(available_targets)
        target_ids = {self.app.roles[label].id for label in targets.selected_values()}
        valid = self._loaded_member is not None and _special_promotion_selection_valid(self._loaded_member, source_ids, target_ids)
        self.run_button.configure(state="normal" if valid else "disabled")
        status = ""
        if source_ids and self._loaded_member is not None:
            remaining_management = [
                role for role in self._loaded_member.roles
                if role.id in management and role.id not in source_ids
            ]
            if remaining_management:
                names = ", ".join(str(role) for role in remaining_management)
                status = f"Management destinations unavailable: member already holds {names}."
            elif possible and not candidates:
                status = "No free slots in eligible destination ranks."
            elif not possible:
                status = "No higher assignable rank for the selected previous ranks."
        self._special_status.set(status)

    def _team_selected(self, event=None) -> None:
        selected = self.widgets["team"][1].get()
        self.run_button.configure(state="normal" if selected in self._eligible_teams else "disabled")

    def submit(self) -> None:
        if self.action in ("Blacklist", "Remove blacklist", "Retire", "Set veteran") and self._loaded_member is None:
            return
        if self.action == "Special promote":
            source_ids = {self.app.roles[label].id for label in self.widgets["from_roles"][1].selected_values()}
            target_ids = {self.app.roles[label].id for label in self.widgets["to_roles"][1].selected_values()}
            if self._loaded_member is None or not _special_promotion_selection_valid(self._loaded_member, source_ids, target_ids):
                return
        if self.action == "Demote":
            if self.widgets["from_role"][1].get() not in self._eligible_teams:
                return
        if self.action in ("Recruit", "Promote", "Kick"):
            if self.widgets["team"][1].get() not in self._eligible_teams:
                return
        raw: dict = {}
        for name, (kind, widget) in self.widgets.items():
            if kind in ("roles", "optional_roles", "tags"):
                picked = widget.selected_values() if isinstance(widget, MultiRoleDropdown) else [widget.get(index) for index in widget.curselection()]
                if not picked and kind != "optional_roles":
                    messagebox.showerror("Missing value", f"Select at least one entry for '{name}'.", parent=self)
                    return
                raw[name] = [self.app.roles[item] for item in picked] if kind in ("roles", "optional_roles") else [item.rsplit(" (", 1)[0] for item in picked]
            elif kind == "staff_scope":
                selection = widget.get()
                if selection not in self._eligible_teams:
                    return
                raw[name] = selection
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
        if self.action == "Kick" and raw["team"] == "Whole staff":
            if not messagebox.askyesno(
                "Remove from whole staff?",
                "Remove all configured staff ranks and the staff role from this member?",
                parent=self,
            ):
                return
        if self.action == "Blacklist":
            if not messagebox.askyesno(
                "Ban from staff?",
                "Remove all configured staff ranks and the staff role, and block future staff recruitment? This does not ban the member from the server.",
                parent=self,
            ):
                return
        if self.action == "Retire":
            if not messagebox.askyesno(
                "Retire from staff?",
                "Remove all configured staff ranks and the staff role, and mark this member as retired?",
                parent=self,
            ):
                return
        if self.action == "Set veteran":
            if not messagebox.askyesno(
                "Set veteran status?",
                "Replace each team rank with its normal team role, remove the Staff role, and mark this member as veteran? Veterans do not use staff slots.",
                parent=self,
            ):
                return
        if self.action == "Remove blacklist":
            if not messagebox.askyesno(
                "Remove staff blacklist?",
                "Lift this member's staff ban? No staff roles will be restored.",
                parent=self,
            ):
                return
        if self.app.run_form(self.action, raw):
            self.destroy()

    def destroy(self) -> None:
        if self._member_refresh is not None:
            self.after_cancel(self._member_refresh)
            self._member_refresh = None
        if self._member_future is not None:
            self._member_future.cancel()
        super().destroy()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--discord-only", action="store_true", help="Run the Discord /staff command without the local window.")
    args = parser.parse_args()
    if args.discord_only:
        async def run_discord_only():
            async with client:
                await client.start(TEST_TOKEN)
        discord.utils.setup_logging()
        asyncio.run(run_discord_only())
    else:
        app = StaffTestApp()
        try:
            app.mainloop()
        finally:
            app._request_shutdown()
            app._bot_thread.join()
