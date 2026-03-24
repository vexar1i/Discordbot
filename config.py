# This file contains all changable variables and texts for the bot
import discord
# --------------------------------------------------------------------------------------------
# region Templates and Texts #
# --------------------------------------------------------------------------------------------
# region rules titel and descriptions
rules_title_welcome = "👋 Welcome to /:\ Furry Services!"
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
    f"/:\ Furry Services Team"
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
    "Hello {member.mention}, and welcome to /:\ Furry Services.\n"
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
application_text = (
"{member.mention} Please follow the format provided:\n"
"⚠⚠ Template ⚠⚠\n"
"» Name\n"
"» Age (optional)\n"
"» Position\n"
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
CEO_ROLE_ID = 1464698794452189427 
COO_ROLE_ID = None
MANAGER_ROLE_ID = None 
JUNIOR_MANAGER_ROLE_ID = None  
HEAD_DISCORD_MOD_ROLE_ID = None
HEAD_EVENT_TEAM_ROLE_ID = None 
HEAD_DRIVE_MOD_ROLE_ID = None
HEAD_RECRUITER_ROLE_ID = None
HEAD_WEBSITE_ROLE_ID = None
HEAD_MEDIA_ROLE_ID = None
DISCORD_MOD_ROLE_ID = None
JR_DISCORD_MOD_ROLE_ID = None
EVENT_TEAM_ROLE_ID = 1464698794452189421
JR_EVENT_TEAM_ROLE_ID = 1464698794452189421
DRIVE_MOD_ROLE_ID = None
JR_DRIVE_MOD_ROLE_ID = None
TRACKERS_MANAGER_ROLE_ID = None
RECRUTER_ROLE_ID = None
JR_RECRUTER_ROLE_ID = None
WEBSITE_ROLE_ID = None
JR_WEBSITE_ROLE_ID = None
MEDIA_ROLE_ID = None
JR_MEDIA_ROLE_ID = None
STAFF_ROLE_ID = 1464698794452189421
# endregion
# --------------------------------------------------------------------------------------------
# region other roles
veryfied_role_id = 1464698794351394950
driver_role_id = 1464698794422567088
# --------------------------------------------------------------------------------------------
# region self roles
# --------------------------------------------------------------------------------------------
# region self steering
self_role_keyboard_role_id = [1464698794351394942, "keyboard"]
self_role_mouse_role_id = [1464698794351394941, "mouse"]
self_role_wheel_role_id = [1464698794305388708, "wheel"]
self_role_controller_role_id = [1464698794305388707, "controller"]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region ETS2
self_role_beyond_the_baltic_sea_role_id = [1464698794305388706, "beyond_the_baltic_sea"]
self_role_going_east_role_id = [1464698794305388705, "going_east"]
self_role_iberia_role_id = [1464698794305388704, "iberia"]
self_role_italia_role_id = [1464698794305388703, "italia"]
self_role_road_to_the_black_sea_role_id = [1464698794305388702, "road_to_the_black_sea"]
self_role_scandinavia_role_id = [1464698794305388701, "scandinavia"]
self_role_vive_la_france_role_id = [1464698794305388700, "vive_la_france"]
self_role_greece_role_id = [1464698794305388699, "greece"]
self_role_west_balkans_role_id = [1464698794254794963, "west_balkans"]
self_role_nordic_horizons_role_id = [1464698794254794962, "nordic_horizons"]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region ATS
self_role_arizona_role_id = [1464698794254794961, "arizona"]
self_role_oregon_role_id = [1464698794254794960, "oregon"]
self_role_utah_role_id = [1464698794254794959, "utah"]
self_role_colorado_role_id = [1464698794254794958, "colorado"]
self_role_texas_self_role_id = [1464698794254794957, "texas"]
self_role_oklahoma_role_id = [1464698794254794956, "oklahoma"]
self_role_nebraska_role_id = [1464698794254794955, "nebraska"]
self_role_missouri_role_id = [1464698794254794954, "missouri"]
self_role_new_mexico_role_id = [1464698794175234384, "new_mexico"]
self_role_washington_role_id = [1464698794175234383, "washington"]
self_role_idaho_role_id = [1464698794175234382, "idaho"]
self_role_wyoming_role_id = [1464698794175234381, "wyoming"]
self_role_montana_role_id = [1464698794175234380, "montana"]
self_role_kansas_role_id = [1464698794175234379, "kansas"]
self_role_arkansas_role_id = [1464698794175234378, "arkansas"]
self_role_iowa_role_id = [1464698794175234377, "iowa"]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region self roles layout
self_role_id = None
self_role_massage_nr_1 = [self_role_keyboard_role_id, self_role_mouse_role_id, self_role_wheel_role_id, self_role_controller_role_id]
self_role_massage_nr_2 = [self_role_beyond_the_baltic_sea_role_id, self_role_going_east_role_id, self_role_iberia_role_id, self_role_italia_role_id, self_role_road_to_the_black_sea_role_id, self_role_scandinavia_role_id, self_role_vive_la_france_role_id, self_role_greece_role_id, self_role_west_balkans_role_id, self_role_nordic_horizons_role_id]
self_role_massage_nr_3 = [self_role_arizona_role_id, self_role_oregon_role_id, self_role_utah_role_id, self_role_colorado_role_id, self_role_texas_self_role_id, self_role_oklahoma_role_id, self_role_nebraska_role_id, self_role_missouri_role_id, self_role_new_mexico_role_id, self_role_washington_role_id, self_role_idaho_role_id, self_role_wyoming_role_id, self_role_montana_role_id, self_role_kansas_role_id, self_role_arkansas_role_id, self_role_iowa_role_id]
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
    RECRUTER_ROLE_ID,
    JR_RECRUTER_ROLE_ID,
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
    HEAD_RECRUITER_ROLE_ID,
    HEAD_WEBSITE_ROLE_ID,
    HEAD_MEDIA_ROLE_ID
]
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
    HEAD_RECRUITER_MAX_SLOTS := 1,
    HEAD_WEBSITE_MAX_SLOTS := 1,
    HEAD_MEDIA_MAX_SLOTS := 1,
    DISCORD_MOD_MAX_SLOTS := 1,
    JR_DISCORD_MOD_MAX_SLOTS := 2,
    EVENT_TEAM_MAX_SLOTS := 4,
    JR_EVENT_TEAM_MAX_SLOTS := 2,
    DRIVE_MOD_MAX_SLOTS := 6,
    JR_DRIVE_MOD_MAX_SLOTS := 2,
    TRACKERS_MANAGER_MAX_SLOTS := 1,
    RECRUTER_MAX_SLOTS := 3,
    JR_RECRUTER_MAX_SLOTS := 1,
    WEBSITE_MAX_SLOTS := 2,
    JR_WEBSITE_MAX_SLOTS := 1,
    MEDIA_MAX_SLOTS := 2,
    JR_MEDIA_MAX_SLOTS := 1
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
    f"Recruiter Team:\n"
    f"    Normal: {curent_recruiters}/{RECRUTER_MAX_SLOTS}\n"
    f"    Junior: {curent_jr_recruiters}/{JR_RECRUTER_MAX_SLOTS}\n\n"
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
    RECRUTER_ROLE_ID,
    JR_RECRUTER_ROLE_ID,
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
    recruter := 0,
    jr_recruter := 0,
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
MAX_DRIVES_PER_MONTH = 4
# --------------------------------------------------------------------------------------------
# endregion
# region Drive calender message
drive_calender_title = "📅 Drive Calendar"
drive_calender_description = [
    f"Here you can find the drive calendar for the current months. \n\n"
]
# endregion
# region Drive request message
drive_request_description = (
"{member.mention} Please send your drive request announcement. (By that we mean the message which will get resend in the events channel) via \"!send_request_message\" with the format:\n\n"
"⚠⚠ Template ⚠⚠\n"
"» !send_request_message \"VTC Name\"\n"
"» **NEW LINE** Drive Request Announcement (the message that will get resend in the events channel)\n"
)
# endregion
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
MESSAGE_PURGE_UPTO_3_DAYS_OF_SPECIFIC_USER_PERMISSIONS = [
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
MASSAGE_PURGE_UPTO_3_DAYS_OF_SPECIFIC_USER_IN_SPECIFIC_CHANEL_PERMISSIONS = [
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
MASSAGE_PURGE_UPTO_3_DAYS_IN_SPECIFIC_CHANEL_PERMISSIONS = [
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
MASSAGE_PURGE_ROLES_TO_IGNORE_WHEN_PURGING = [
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
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region channel IDs
welcome_channel_id = 1464698795831984383
application_channel_id = 1464698796792610817
drive_request_channel_id = 1464698796792610818
event_channel_id = 1464698796276449465
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region channel groups IDs
application_group_id = 1464698796792610819
closed_applications_group_id = 1464698801288773651
ticket_group_id = 1464698796792610821
closed_tickets_group_id = 1464698801288773651
drive_request_group_id = 1464698796792610821
closed_drive_requests_group_id = 1464698801288773651
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region log channel IDs
bot_log_channel_id = 1464698800974332016
application_log_channel_id = None
ticket_log_channel_id = None
punishment_log_channel_id = None
warning_log_channel_id = None

timeout_log_channel_id = 1464698800974332016
warn_log_channel_id = 1464698800974332016
kick_log_channel_id = 1464698800974332016
ban_log_channel_id = 1464698800974332016
purge_log_channel_id = 1464698800974332016
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Guild ID
GUILD_ID = discord.Object(1464698794175234375)  # guld(server) ID
# --------------------------------------------------------------------------------------------
# endregion
# # --------------------------------------------------------------------------------------------
# region thubnail and image links
thumbnail = "https://cdn.discordapp.com/avatars/1463926680887361609/b44ce4e195741e9f27d7ef076bd04b41.webp"
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------