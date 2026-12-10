# This file contains all changable variables and texts for the bot
from pathlib import Path

import discord
# --------------------------------------------------------------------------------------------
# region Templates and Texts #
# --------------------------------------------------------------------------------------------
# region rules titel and descriptions
rules_title_welcome = "👋 Welcome to /:\\ Furry Services!"
rules_description_welcome = (
    f"Welcome to our community! 🚛\n\n"
    f"These rules apply to Discord, in-game, and during events.\n"
    f"We’re here to have fun, drive together, and keep things respectful.\n\n"
    f"If you’re unsure about something, just use common sense ^^"
)
rules_title_general = "🌐 General Rules"
rules_description_general = (
    f"• Be respectful, no hate speech or discrimination\n"
    f"• No advertising or self-promo without permission\n"
    f"• No harassment, toxicity, or drama\n"
    f"• No threats (seriously, just don’t)\n"
    f"• Respect staff and listen when asked\n"
    f"• Keep problems in DMs, not public chats\n"
    f"• No impersonating others\n"
    f"• No political/religious debates\n"
    f"• Don’t share personal info without consent\n"
    f"• Keep content friendly\n"
    f"• You must be 13+\n"
    f"• Use common sense at all times\n"
)
rules_title_chat = "💬 Chat Rules"
rules_description_chat = (
    f"• No spam (messages, emojis, reactions)\n"
    f"• Don’t ping people/staff for no reason\n"
    f"• Use the main language of the server\n"
    f"• Stay in the right channels\n"
    f"• Don’t type in ALL CAPS or weird spammy text\n"
    f"• Screenshots/images may be used for VTC media\n"
    f"• No NSFW content\n"
    f"• Use threads for long discussions"
)
rules_title_voice = "🔊 Voice Chat"
rules_description_voice = (
    f"• Don’t record people without permission\n"
    f"• Events/drives may be recorded (you joining = okay with it)\n"
    f"• Try to avoid loud background noise\n"
    f"• Use push-to-talk if needed\n"
    f"• No mic spamming or ear-rape\n"
    f"• Soundboards are fine, don’t overdo it\n"
    f"• Don’t talk over others"
)
rules_title_in_game = "🎮 In-Game Rules"
rules_description_in_game = (
    f"• Follow TruckersMP rules\n"
    f"• Be respectful to everyone on the road\n"
    f"• Stick to event speed limits\n"
    f"• Don’t spam your horn\n"
    f"• Drive safe and stay in control"
)
rules_title_convoys_events = "🚛 Convoys & Events"
rules_description_convoys_events = (
    f"• Please come on time if you are looking to participate in a convoy\n"
    f"• Don't cause unnecessary drama that can lead to punishments if you don't stop when told to\n"
    f"• Follow only the Event/Drive team members and no one else\n"
    f"• Cars are only for Event/Drive team members\n"
    f"• If you see an Event/Drive team member trying to merge into the drive, please let them merge in\n"
    f"• Overtaking is prohibited unless something else is specified\n"
    f"• Please try to come prepared with a truck that is fully fueled and has low damage\n"
    f"• Follow the rules, for an example if the light is ready stop and if it's 80km/h speed limit we are gonna go 80km/h\n"
    f"• All other TMP rules apply\n"
)
rules_title_vtc = "🏢 VTC rules"
rules_description_vtc = (
    f"• Represent the VTC in a good way\n"
    f"• Stay somewhat active\n"
    f"• Be chill with other members\n"
    f"• Don’t do anything that makes the VTC look bad\n"
    f"• Join events when you can"
)
rules_title_breaking = "⚠️ Breaking Rules"
rules_description_breaking = (
    f"If you break the rules, it can lead to:\n"
    f"• Warning\n"
    f"• Kick\n"
    f"• Ban\n\n"
    f"Staff decisions are final... just don’t make it that far 😄"
)
rules_title_end = "❤️ That’s It"
rules_description_end = (
    f"We’re here to have fun, drive together, and enjoy the game 🚛\n"
    f"Don’t overthink it... just be a decent fluff or human ^^\n"
    f"Welcome to the family! 🐾\n\n"
    f"Kind regards,\n"
    f"/:\\ Furry Services Team"
)

rules_titles = [
    rules_title_welcome,
    rules_title_general,
    rules_title_chat,
    rules_title_voice,
    rules_title_in_game,
    rules_title_convoys_events,
    rules_title_vtc,
    rules_title_breaking,
    rules_title_end
]
rules_descriptions = [
    rules_description_welcome,
    rules_description_general,
    rules_description_chat,
    rules_description_voice,
    rules_description_in_game,
    rules_description_convoys_events,
    rules_description_vtc,
    rules_description_breaking,
    rules_description_end
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region welcome message text
welcome_message = (
    "Hello {member.mention}, and welcome to /:\\ Furry Services.\n"
    "Please enjoy your time here and have a nice stay!\n\n"
    "Remember to keep your hands on the wheel and your eyes on the road!"
)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region extra info welcome message
extra_info_welcome = (
    f"Go to \'self-roles\' and set up your roles. \n Then go to \'rules\' and accept them."
)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region application text template
WEBSITE_ACKNOWLEDGMENT = (
    "If you become or remain staff, your Discord display name, staff roles and veteran status "
    "may appear on the Furry Services website with a random public identifier and a generic profile image. "
    "The staff listing does not include your Discord user ID or email. "
)

application_text = (
"{member.mention} Please follow the format provided:\n"
"⚠⚠ Template ⚠⚠\n"
"» Name\n"
"» Age (optional)\n"
"» Additional Information (optional)"
)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region application text template
approve_text = (
"The team has decided to welcome you {applican.mention} as {role.mention}!\n\n"
"Please remember to always follow the rules and respect the team and other members.\n"
"Congratulations and welcome aboard!\n\n"
"In case you have any questions, feel free to reach out to other members or to the person who accepted you ({member.mention}) directly."
)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region application text template
deny_text = (
"The team has unfortunately decided not to welcome you as a {role.mention}.\n\n"
"Reason:\n"
"{reason}"
)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region ticket text template
ticket_text = (
"{member.mention} Please describe your issue or question in detail so that we can assist you effectively."
)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region other config variables
# --------------------------------------------------------------------------------------------
# region Role IDs
CEO_ROLE_ID = 1234503365589733425 
COO_ROLE_ID = 1486511921057370246
MANAGER_ROLE_ID = 1234503365589733422 
JUNIOR_MANAGER_ROLE_ID = 1234503365589733424  
HEAD_DISCORD_MOD_ROLE_ID = 1486512175873785917
HEAD_EVENT_TEAM_ROLE_ID = 1486512283109556274 
HEAD_DRIVE_MOD_ROLE_ID = 1486512281344020600
HEAD_TRACKERS_MANAGER_ROLE_ID = 1488170407260586156
HEAD_RECRUITER_ROLE_ID = 1486771380904136804
HEAD_WEBSITE_ROLE_ID = 1486771385471733770
HEAD_MEDIA_ROLE_ID = 1486771382690779208
DISCORD_MOD_ROLE_ID = 1486771386679824627
JR_DISCORD_MOD_ROLE_ID = 1486771379864076428
EVENT_TEAM_ROLE_ID = 1486771384293003474
JR_EVENT_TEAM_ROLE_ID = 1486771393143246959
DRIVE_MOD_ROLE_ID = 1486771381168242818
JR_DRIVE_MOD_ROLE_ID = 1486771381940256868
TRACKERS_MANAGER_ROLE_ID = 1445561875843645440
JR_TRACKERS_MANAGER_ROLE_ID = 1488170414927777863
RECRUITER_ROLE_ID = 1486773065412120589
JR_RECRUITER_ROLE_ID = 1486773074153181274
WEBSITE_ROLE_ID = 1486771386369441903
JR_WEBSITE_ROLE_ID = 1486771383559262218
MEDIA_ROLE_ID = 1486772294561960028
JR_MEDIA_ROLE_ID = 1486512281813520386
STAFF_ROLE_ID = 1234503365581340680
# endregion
# --------------------------------------------------------------------------------------------
# region other roles
veryfied_role_id = 1234503365581340678
driver_role_id = 1234503365581340677
veteran_role_id = 1547302375251779724
# --------------------------------------------------------------------------------------------
# region self roles
# --------------------------------------------------------------------------------------------
# region self steering
self_role_keyboard_role_id = [1234506039114862712, "keyboard"]
self_role_mouse_role_id = [1234506160837496925, "mouse"]
self_role_wheel_role_id = [1234506359584723016, "wheel"]
self_role_controller_role_id = [1234506526710956142, "controller"]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region ETS2
self_role_beyond_the_baltic_sea_role_id = [1325614328669540384, "beyond_the_baltic_sea"]
self_role_going_east_role_id = [1325614707674972292, "going_east"]
self_role_iberia_role_id = [1325614710955180072, "iberia"]
self_role_italia_role_id = [1325614711680794645, "italia"]
self_role_road_to_the_black_sea_role_id = [1325614711944777741, "road_to_the_black_sea"]
self_role_scandinavia_role_id = [1325614712716656751, "scandinavia"]
self_role_vive_la_france_role_id = [1325615318281883699, "vive_la_france"]
self_role_greece_role_id = [1336224646466375702, "greece"]
self_role_west_balkans_role_id = [1336224907423518731, "west_balkans"]
self_role_nordic_horizons_role_id = [1445524395471667251, "nordic_horizons"]#
self_role_iceland_role_id = [1569716565425786920, "iceland"]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region ATS
self_role_arizona_role_id = [1325617725154005034, "arizona"]
self_role_oregon_role_id = [1325617726877597807, "oregon"]
self_role_utah_role_id = [1325617729000046783, "utah"]
self_role_colorado_role_id = [1325617730472120341, "colorado"]
self_role_texas_self_role_id = [1325617732569399328, "texas"]
self_role_oklahoma_role_id = [1325617734553178143, "oklahoma"]
self_role_nebraska_role_id = [1325617736507723856, "nebraska"]
self_role_missouri_role_id = [1325617738281914388, "missouri"]
self_role_new_mexico_role_id = [1325617740182196304, "new_mexico"]
self_role_washington_role_id = [1325617741880627302, "washington"]
self_role_idaho_role_id = [1325617743374061719, "idaho"]
self_role_wyoming_role_id = [1325617745441718382, "wyoming"]
self_role_montana_role_id = [1325617747165450251, "montana"]
self_role_kansas_role_id = [1325617748797165660, "kansas"]
self_role_arkansas_role_id = [1325617750718021693, "arkansas"]
self_role_iowa_role_id = [1325617752735748126, "iowa"]
self_role_louisiana_role_id = [1487268893511913533, "louisiana"]
self_role_illinois_role_id = [1569716648699625553, "illinois"]
self_role_south_dakota_role_id = [1569716666647060502, "south_dakota"]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region self roles layout
self_role_id = None
self_role_massage_nr_1 = [self_role_keyboard_role_id, self_role_mouse_role_id, self_role_wheel_role_id, self_role_controller_role_id]
self_role_massage_nr_2 = [self_role_beyond_the_baltic_sea_role_id, self_role_going_east_role_id, self_role_iberia_role_id, self_role_italia_role_id, self_role_road_to_the_black_sea_role_id, self_role_scandinavia_role_id, self_role_vive_la_france_role_id, self_role_greece_role_id, self_role_west_balkans_role_id, self_role_nordic_horizons_role_id, self_role_iceland_role_id]
self_role_massage_nr_3 = [self_role_arizona_role_id, self_role_oregon_role_id, self_role_utah_role_id, self_role_colorado_role_id, self_role_texas_self_role_id, self_role_oklahoma_role_id, self_role_nebraska_role_id, self_role_missouri_role_id, self_role_new_mexico_role_id, self_role_washington_role_id, self_role_idaho_role_id, self_role_wyoming_role_id, self_role_montana_role_id, self_role_kansas_role_id, self_role_arkansas_role_id, self_role_iowa_role_id, self_role_louisiana_role_id, self_role_illinois_role_id, self_role_south_dakota_role_id]
self_role_numbers = 3
self_role_number_layout = [self_role_massage_nr_1, self_role_massage_nr_2, self_role_massage_nr_3]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region self tietles
self_role_title_1 = "Steering"
self_role_title_2 = "ETS DLC "
self_role_title_3 = "ATS DLC"
self_role_title = [self_role_title_1, self_role_title_2, self_role_title_3]
# --------------------------------------------------------------------------------------------
# endregion
# # --------------------------------------------------------------------------------------------
# region self discriptions
self_role_description_1 = "Choose your steering wheel, mouse, keyboard or controller role to let other members know how you play!"
self_role_description_2 = f"Chose the Map dlc's you have for ETS2"
self_role_description_3 = f"Chose the Map dlc's you have for ATS"
self_role_description = [self_role_description_1, self_role_description_2, self_role_description_3]
# --------------------------------------------------------------------------------------------
# endregion
# # ------------------------------------------------------------------------------------------
# region self colors
self_role_color_1 = discord.Color.yellow()
self_role_color_2 = discord.Color.green()
self_role_color_3 = discord.Color.dark_green()
self_role_color = [self_role_color_1, self_role_color_2, self_role_color_3]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region self button styles
# Available styles: discord.ButtonStyle.primary, success, secondary
self_role_button_style_1 = discord.ButtonStyle.primary
self_role_button_style_2 = discord.ButtonStyle.success
self_role_button_style_3 = discord.ButtonStyle.secondary
self_role_button_style = [self_role_button_style_1, self_role_button_style_2, self_role_button_style_3]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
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
# region Application stuff
# --------------------------------------------------------------------------------------------
# region Role max slots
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
    EVENT_TEAM_MAX_SLOTS := 6,
    JR_EVENT_TEAM_MAX_SLOTS := 5,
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
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region application slots and template variables
curent_discord_mods = 0
curent_jr_discord_mods = 0
curent_event_team = 0
curent_jr_event_team = 0
curent_drive_mods = 0
curent_jr_drive_mods = 0
curent_trackers_manager = 0
curent_jr_trackers_manager = 0
curent_recruiters = 0
curent_jr_recruiters = 0
curent_website_team = 0
curent_jr_website_team = 0
curent_media_team = 0
curent_jr_media_team = 0

application_slots_text = (
    f"Slots location for positions are as follows:\n\n"
    f"Discord Moderator Team:\n"
    f"    Normal: {curent_discord_mods}/{DISCORD_MOD_MAX_SLOTS}\n"
    f"    Junior: {curent_jr_discord_mods}/{JR_DISCORD_MOD_MAX_SLOTS}\n\n"
    f"Event Team:\n"
    f"    Normal: {curent_event_team}/{EVENT_TEAM_MAX_SLOTS}\n"
    f"    Junior: {curent_jr_event_team}/{JR_EVENT_TEAM_MAX_SLOTS}\n\n"
    f"Drive Moderator Team:\n"
    f"    Normal: {curent_drive_mods}/{DRIVE_MOD_MAX_SLOTS}\n"
    f"    Junior: {curent_jr_drive_mods}/{JR_DRIVE_MOD_MAX_SLOTS}\n\n"
    f"Tracker Manager Team:\n"
    f"    Normal: {curent_trackers_manager}/{TRACKERS_MANAGER_MAX_SLOTS}\n"
    f"    Junior: {curent_jr_trackers_manager}/{JR_TRACKERS_MANAGER_MAX_SLOTS}\n\n"
    f"Recruiter Team:\n"
    f"    Normal: {curent_recruiters}/{RECRUITER_MAX_SLOTS}\n"
    f"    Junior: {curent_jr_recruiters}/{JR_RECRUITER_MAX_SLOTS}\n\n"
    f"Website Team:\n"
    f"    Normal: {curent_website_team}/{WEBSITE_MAX_SLOTS}\n"
    f"    Junior: {curent_jr_website_team}/{JR_WEBSITE_MAX_SLOTS}\n\n"
    f"Media Team:\n"
    f"    Normal: {curent_media_team}/{MEDIA_MAX_SLOTS}\n"
    f"    Junior: {curent_jr_media_team}/{JR_MEDIA_MAX_SLOTS}\n\n"
)
# endregion
# --------------------------------------------------------------------------------------------
# region Application team roles that will have access to application channels
APPLICATION_CHANNEL_ROLES_DEFAULT = [
    CEO_ROLE_ID, 
    COO_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    MANAGER_ROLE_ID,
    ]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application team roles that will have access to application channels
APPLICATION_CHANNEL_ROLES_HEAD = [
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_TRACKERS_MANAGER_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID
    ]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application team roles that will be showing at the application slots message
APPLICATION_CHANNEL_ROLES_SLOTS = [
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
# endregion
# --------------------------------------------------------------------------------------------
# region Application slots saved curent number of member
APPLICATION_CHANNEL_ROLES_SLOTS = [
    discord_mods := 0,
    jr_discord_mods := 0,
    event_team := 0,
    jr_event_team := 0,
    drive_mod := 0,
    jr_drive_mod := 0,
    trackers_manager := 0,
    jr_trackers_manager := 0,
    recruiter := 0,
    jr_recruiter := 0,
    website := 0,
    jr_website := 0,
    media := 0,
    jr_media := 0
    ]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ticket stuff
# --------------------------------------------------------------------------------------------
# region Ticket team roles that will have access to ticket channels
TICKET_CHANNEL_ROLES_DEFAULT = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID,
    JR_DISCORD_MOD_ROLE_ID,
    EVENT_TEAM_ROLE_ID,
    JR_EVENT_TEAM_ROLE_ID,
    ]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Drive Request stuff
# --------------------------------------------------------------------------------------------
# region Drive Request team roles that will have access to drive request channels
DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID,
    JR_DISCORD_MOD_ROLE_ID,
    EVENT_TEAM_ROLE_ID,
    JR_EVENT_TEAM_ROLE_ID,
    DRIVE_MOD_ROLE_ID,
    JR_DRIVE_MOD_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# Max drives per month
MAX_DRIVES_PER_MONTH = 8
# --------------------------------------------------------------------------------------------
# endregion
# region Drive request message
drive_request_description = (
"{member.mention} Your drive request has been submitted for staff review.\n"
)
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Webhook permissions
WEBHOOK_PERMISSIONS = [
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
WEBHOOK_PERMISSIONS_USER_ID = [
    496722557454778368
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region mod comand permissions
# region timeout command permissions
TIMEOUT_PERMISSION = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID,
    JR_DISCORD_MOD_ROLE_ID
]
REMOVE_TIMEOUT_PERMISSION = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID,
    JR_DISCORD_MOD_ROLE_ID
]
# endregion
# --------------------------------------------------------------------------------------------
# region warn command permissions
WARN_PERMISSION = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID,
    JR_DISCORD_MOD_ROLE_ID
]
REMOVE_WARN_PERMISSION = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID,
    JR_DISCORD_MOD_ROLE_ID
]
# endregion
# --------------------------------------------------------------------------------------------
# region kick command permissions
KICK_PERMISSION = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID
]
# endregion
# --------------------------------------------------------------------------------------------
# region ban command permissions
BAN_PERMISSION = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID
]
TEMP_BAN_UPTO_2_WEEKS_PERMISSION = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID
]
REMOVE_BAN_PERMISSION = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID
]
# endregion
# --------------------------------------------------------------------------------------------
# region message purge command permissions and roles to ignore when purging
MESSAGE_PURGE_NO_RESTRICTIONS_PERMISSIONS = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID
]
MESSAGE_PURGE_RESTRICTED_PERMISSIONS = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID,
    DISCORD_MOD_ROLE_ID
]
MESSAGE_PURGE_ROLES_TO_IGNORE_WHEN_PURGING = [
    CEO_ROLE_ID,
    COO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    HEAD_DISCORD_MOD_ROLE_ID,
    HEAD_EVENT_TEAM_ROLE_ID,
    HEAD_DRIVE_MOD_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID
]
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region channel IDs
welcome_channel_id = 1486797070055641319
application_channel_id = 1234503366172872777
drive_request_channel_id = 1486801196080566402 # will be in importand.json once the calender is created
event_channel_id = 1466787857351049401
fom_event_channel_id = 1547551560962408448 # will be changed in importand via /set_fom_event channel
pic_of_the_month_channel_id = 1234503366172872782 # will be changed in importand via /set_potm channel
staff_tracking_forum_id = 1488256031673810964
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region event IDS
events_calender = 1547551560962408448
ours_tag_id = 1569729335383031948
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region channel groups IDs
application_group_id = 1486801537048121414
closed_applications_group_id = 1486804194361868370
ticket_group_id = 1486801786257018960
drive_request_group_id = 1486801669219160275
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region log channel IDs
startup_log_channel_id = 1486805269684945066
random_log_channel_id = 1499910086670291116

timeout_log_channel_id = 1486806321473786077
warn_log_channel_id = 1486805750193061958
kick_log_channel_id = 1486805893923209450
ban_log_channel_id = 1486805949841670144
purge_log_channel_id = 1486806139847971007
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Guild ID
GUILD_ID = discord.Object(1234503365480681574)  # guld(server) ID
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region thubnail and image links
thumbnail = "https://i.postimg.cc/B6LTHtX9/Default-no-text.png"
thumbnail_text = "https://i.postimg.cc/G28FG99f/Default.png"
thumbnail_Bot = "https://i.postimg.cc/nzj4BMMg/Bot.png"
thumbnail_Event_Team = "https://i.postimg.cc/bJDxkddF/Event-Team.png"
thumbnail_Media_Team = "https://i.postimg.cc/W3FGgttH/Media-Team.png"
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region 
general_notifications_role_id = 1499417705038741554
monthly_notifications_role_id = 1499417439740497920
event_notifications_role_id = 1234503365505978490
update_notifications_role_id = 1234503365505978492
applications_notifications_role_id = 1499870666348826714
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Random other config variables
max_pic_of_the_month = 15 # changable via /set_max_potm command (changes in important.json)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Staff management
RECORDS_PATH = Path(__file__).resolve().parent / "infosaves" / "staff.json"
ACTIVITY_PATH = Path(__file__).resolve().parent / "infosaves" / "activity.json"
DRIVES_PATH = Path(__file__).resolve().parent / "infosaves" / "drives.json"
WEBSITE_GITHUB_REPOSITORY = "FurryServices/FurryServices.github.io"
WEBSITE_GITHUB_BRANCH = "main"
WEBSITE_GITHUB_PATH = "website_html_code/data/staff.json"
MANAGEMENT_ROLES = [CEO_ROLE_ID, COO_ROLE_ID, MANAGER_ROLE_ID, JUNIOR_MANAGER_ROLE_ID]
TEAM_MAPPING = [
    [JR_DISCORD_MOD_ROLE_ID, DISCORD_MOD_ROLE_ID, HEAD_DISCORD_MOD_ROLE_ID],
    [JR_EVENT_TEAM_ROLE_ID, EVENT_TEAM_ROLE_ID, HEAD_EVENT_TEAM_ROLE_ID],
    [JR_DRIVE_MOD_ROLE_ID, DRIVE_MOD_ROLE_ID, HEAD_DRIVE_MOD_ROLE_ID],
    [JR_TRACKERS_MANAGER_ROLE_ID, TRACKERS_MANAGER_ROLE_ID, HEAD_TRACKERS_MANAGER_ROLE_ID],
    [JR_RECRUITER_ROLE_ID, RECRUITER_ROLE_ID, HEAD_RECRUITER_ROLE_ID],
    [JR_WEBSITE_ROLE_ID, WEBSITE_ROLE_ID, HEAD_WEBSITE_ROLE_ID],
    [JR_MEDIA_ROLE_ID, MEDIA_ROLE_ID, HEAD_MEDIA_ROLE_ID],
]

POSSIBLE_CHANGE_INTERACTION_USER = {
    CEO_ROLE_ID: ROLE_HIERARCHY[1:],
    COO_ROLE_ID: ROLE_HIERARCHY[2:],
    MANAGER_ROLE_ID: ROLE_HIERARCHY[3:],
    JUNIOR_MANAGER_ROLE_ID: ROLE_HIERARCHY[4:],
    HEAD_DISCORD_MOD_ROLE_ID: [DISCORD_MOD_ROLE_ID, JR_DISCORD_MOD_ROLE_ID],
    HEAD_EVENT_TEAM_ROLE_ID: [EVENT_TEAM_ROLE_ID, JR_EVENT_TEAM_ROLE_ID],
    HEAD_DRIVE_MOD_ROLE_ID: [DRIVE_MOD_ROLE_ID, JR_DRIVE_MOD_ROLE_ID],
    HEAD_TRACKERS_MANAGER_ROLE_ID: [TRACKERS_MANAGER_ROLE_ID, JR_TRACKERS_MANAGER_ROLE_ID],
    HEAD_RECRUITER_ROLE_ID: [RECRUITER_ROLE_ID, JR_RECRUITER_ROLE_ID],
    HEAD_WEBSITE_ROLE_ID: [WEBSITE_ROLE_ID, JR_WEBSITE_ROLE_ID],
    HEAD_MEDIA_ROLE_ID: [MEDIA_ROLE_ID, JR_MEDIA_ROLE_ID],
}
RECRUIT_REQUIREMENTS_MEMBER = {team[0]: list(team) for team in TEAM_MAPPING}
PROMOTION_REQUIREMENTS_MEMBER = {
    CEO_ROLE_ID: [CEO_ROLE_ID],
    COO_ROLE_ID: [CEO_ROLE_ID],
    MANAGER_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID],
    JUNIOR_MANAGER_ROLE_ID: [JUNIOR_MANAGER_ROLE_ID],
    **{team[2]: [team[1]] for team in TEAM_MAPPING},
    **{team[1]: [team[0]] for team in TEAM_MAPPING},
    **{team[0]: [team[0]] for team in TEAM_MAPPING},
}
DEMOTION_REQUIREMENTS = {
    CEO_ROLE_ID: [CEO_ROLE_ID],
    COO_ROLE_ID: ROLE_HIERARCHY[2:],
    MANAGER_ROLE_ID: ROLE_HIERARCHY[3:],
    JUNIOR_MANAGER_ROLE_ID: ROLE_HIERARCHY[4:],
    **{team[2]: [team[1], team[0]] for team in TEAM_MAPPING},
    **{team[1]: [team[0]] for team in TEAM_MAPPING},
    **{team[0]: [] for team in TEAM_MAPPING},
}

SPECIAL_RECRUIT_REQUIREMENTS_MEMBER = {
    **{role_id: list(MANAGEMENT_ROLES) for role_id in MANAGEMENT_ROLES},
    **{role_id: list(team) for team in TEAM_MAPPING for role_id in team},
}
SPECIAL_PROMOTION_REQUIREMENTS_MEMBER = {
    CEO_ROLE_ID: [],
    COO_ROLE_ID: [],
    MANAGER_ROLE_ID: [COO_ROLE_ID],
    JUNIOR_MANAGER_ROLE_ID: [MANAGER_ROLE_ID, COO_ROLE_ID],
    **{team[2]: [JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID] for team in TEAM_MAPPING},
    **{team[1]: [team[2], JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID] for team in TEAM_MAPPING},
    **{team[0]: [team[1], team[2], JUNIOR_MANAGER_ROLE_ID, MANAGER_ROLE_ID, COO_ROLE_ID] for team in TEAM_MAPPING},
}
SPECIAL_PROMOTION_INTERACTION_USER_ROLES = list(MANAGEMENT_ROLES)
REMOVE_BLACKLIST_INTERACTION_USER_ROLES = list(MANAGEMENT_ROLES)

FORUM_TAG_IDS = {}
FORUM_TAG_NAMES = {
    "Current": ("Current",),
    "Kicked": ("Kicked", "kiked"),
    "Blacklist": ("Blacklist", "Banned", "band"),
    "Retired": ("Retired", "retierd"),
    "Veteran": ("Veteran",),
}
# endregion
# --------------------------------------------------------------------------------------------