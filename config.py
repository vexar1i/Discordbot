# This file contains all changable variables and texts for the bot
import discord
# --------------------------------------------------------------------------------------------
# region Templates and Texts #
# --------------------------------------------------------------------------------------------
# region rules text
rules_text = (
    f"__***GENERAL RULES***__\n"
    f"§1. No slurs or hate speech.\n\n"
    f"§2. Advertising is not allowed.\n\n"
    f"§3. No sexist, racist, discriminatory, extremist or otherwise harmful comments.\n\n"
    f"§4. Do not share private or personal data without the explicit consent of the person concerned.\n\n"
    f"§5. Do not insult or provoke moderators or staff members.\n\n"
    f"§6. No aggressive behavior or harassment.\n\n"
    f"§7. Conflicts with the team must be discussed privately, not publicly.\n\n"
    f"§8. Threats of any kind (real-life, digital, emotional, etc.) are prohibited.\n\n"
    f"§9. Use all channels only for their intended purposes.\n\n"
    f"§10. GIFs are allowed as long as they remain youth-friendly.\n\n"
    f"§11. Begging for ranks, roles, or special privileges is forbidden.\n\n"
    f"§12. Minimum age for server access is 13+.\n\n"
    f"§13. No political or religious debates to avoid unnecessary conflict.\n\n"
    f"§14.  Follow staff instructions immediately when given.\n\n"
    f"§15. Use common sense. (if you think something might be a problem, don’t do it.)\n\n"
    f"__***CHAT RULES***__\n"
    f"§1. No unnecessary pinging of members or staff.\n\n"
    f"§2. Any image sent in the Discord may be used for the VTC website (by posting it, you give permission).\n\n"
    f"§3. Avoid spamming reactions, emojis, or repeated messages.\n\n"
    f"§4. English or the server’s main language only, unless the channel allows otherwise.\n\n"
    f"__***VOICE CHANNEL RULES***__\n"
    f"§1. No recording voices without permission.\n"
    f"ㅤㅤ§1.1. Drives may be recorded; by participating, you\n"
    f"ㅤㅤconsent to your voice being used (e.g., YouTube, videos).\n"
    f"§2. Bots may not be exploited or manipulated.\n\n"
    f"§3. Soundboards are allowed, but do not overuse them.\n\n"
    f"§4. Avoid loud background noises (construction, yelling, fans, etc.). [we know sometimes you can\'t avoid it]\n"
    f"ㅤㅤ$4.1. But maybe use push-to-talk if your background noise\n"
    f"ㅤㅤcannot be controlled.\n\n"
    f"$5. Microphone abuse is prohibited.\n\n"
    f"$6. Keep conversations friendly and avoid talking over others.\n\n"
    f"__***GAME RULES***__\n"
    f"§1. Be nice and respectful to all players.\n\n"
    f"§2. No speeding beyond the event/game rules.\n\n"
    f"§3. Do not abuse the horn.\n\n"
    f"§4. Follow traffic rules during convoys unless instructed otherwise.\n\n"
    f"§5. Keep a safe distance to avoid collisions.\n\n"
    f"__***DRIVE / EVENT RULES***__\n"
    f"§1. The event planner has the highest authority during the drive.\n"
    f"ㅤㅤ§1.1. The organizer may remove participants from an\n"
    f"ㅤㅤevent for misbehavior.\n"
    f"ㅤㅤ§1.2. Only the CEO and COO outrank the organizer.\n"
    f"ㅤㅤ§1.3. Default hierarchy:\n"
    f"ㅤㅤCEO ← COO ← Organizer ←\n"
    f"ㅤㅤ← Event-Team ← Staff ← Drivers\n\n"
    f"§2. Follow convoy instructions immediately to prevent disruptions. (As long as they play by the TMP rules.)\n\n"
    f"§3. No overtaking unless explicitly permitted.\n\n"
    f"§4. Stay in your position/slot unless told otherwise or unless ther is no given position/slot.\n\n"
    f"§5. Please try  to join on time.\n\n"
    f"__***FINAL NOTES***__\n"
    f"The Discord ToS always apply. Not knowing the rules does not protect you from consequences.\n"
    f"If you have any further questions or need clarification, feel free to contact the team."
)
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
MANAGER_ROLE_ID = None 
JUNIOR_MANAGER_ROLE_ID = None  
TRACKERS_MANAGER_ROLE_ID = None  
HEAD_RECRUITER_ROLE_ID = None  
HEAD_DISCORD_MODERATOR_ROLE_ID = None  
WEBSITE_ROLE_ID = None  
EVENT_TEAM_ROLE_ID = None  
RECRUTER_ROLE_ID = None  
DISCORD_MODERATOR_ROLE_ID = None  
DRIVE_MODERATOR_ROLE_ID = None  
JUNIOR_DISCORD_MODERATOR_ROLE_ID = None  
JUNIOR_DRIVE_MODERATOR_ROLE_ID = None
# --------------------------------------------------------------------------------------------
# region other roles
veryfied_role_id = None
driver_role_id = None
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
# --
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
# --
self_role_nebraska_role_id = [1464698794254794955, "nebraska"]
self_role_missouri_role_id = [1464698794254794954, "missouri"]
self_role_new_mexico_role_id = [1464698794175234384, "new_mexico"]
self_role_washington_role_id = [1464698794175234383, "washington"]
self_role_idaho_role_id = [1464698794175234382, "idaho"]
self_role_wyoming_role_id = [1464698794175234381, "wyoming"]
# --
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
self_role_massage_nr_2 = [self_role_beyond_the_baltic_sea_role_id, self_role_going_east_role_id, self_role_iberia_role_id, self_role_italia_role_id, self_role_road_to_the_black_sea_role_id, self_role_scandinavia_role_id]
self_role_massage_nr_3 = [self_role_vive_la_france_role_id, self_role_greece_role_id, self_role_west_balkans_role_id, self_role_nordic_horizons_role_id]
self_role_massage_nr_4 = [self_role_arizona_role_id, self_role_oregon_role_id, self_role_utah_role_id, self_role_colorado_role_id, self_role_texas_self_role_id, self_role_oklahoma_role_id]
self_role_massage_nr_5 = [self_role_nebraska_role_id, self_role_missouri_role_id, self_role_new_mexico_role_id, self_role_washington_role_id, self_role_idaho_role_id, self_role_wyoming_role_id]
self_role_massage_nr_6 = [self_role_montana_role_id, self_role_kansas_role_id, self_role_arkansas_role_id, self_role_iowa_role_id]
self_role_numbers = 6
self_role_number_layout = [self_role_massage_nr_1, self_role_massage_nr_2, self_role_massage_nr_3, self_role_massage_nr_4, self_role_massage_nr_5, self_role_massage_nr_6]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region self tietles
self_role_title_1 = "Steering"
self_role_title_2 = "ETS DLC 001"
self_role_title_3 = "ETS DLC 002"
self_role_title_4 = "ATS DLC 001"
self_role_title_5 = "ATS DLC 002"
self_role_title_6 = "ATS DLC 003"
self_role_title = [self_role_title_1, self_role_title_2, self_role_title_3, self_role_title_4, self_role_title_5, self_role_title_6]
# --------------------------------------------------------------------------------------------
# endregion
# # --------------------------------------------------------------------------------------------
# region self discriptions
self_role_description_1 = "Choose your steering wheel, mouse, keyboard or controller role to let other members know how you play!"
self_role_description_2 = f"Chose the Map dlc's you have for ETS2  (here from <@&{self_role_beyond_the_baltic_sea_role_id[0]}> to <@&{self_role_scandinavia_role_id[0]}>)"
self_role_description_3 = f"Chose the Map dlc's you have for ETS2  (here from <@&{self_role_vive_la_france_role_id[0]}> to <@&{self_role_nordic_horizons_role_id[0]}>)"
self_role_description_4 = f"Chose the Map dlc's you have for ATS (here from <@&{self_role_arizona_role_id[0]}> to <@&{self_role_oklahoma_role_id[0]}>)"
self_role_description_5 = f"Chose the Map dlc's you have for ATS (here from <@&{self_role_nebraska_role_id[0]}> to <@&{self_role_wyoming_role_id[0]}>)"
self_role_description_6 = f"Chose the Map dlc's you have for ATS (here from <@&{self_role_montana_role_id[0]}> to <@&{self_role_iowa_role_id[0]}>)"
self_role_description = [self_role_description_1, self_role_description_2, self_role_description_3, self_role_description_4, self_role_description_5, self_role_description_6]
# --------------------------------------------------------------------------------------------
# endregion
# # ------------------------------------------------------------------------------------------
# region self colors
self_role_color_1 = discord.Color.yellow()
self_role_color_2 = discord.Color.green()
self_role_color_3 = discord.Color.green()
self_role_color_4 = discord.Color.dark_green()
self_role_color_5 = discord.Color.dark_green()
self_role_color_6 = discord.Color.dark_green()
self_role_color = [self_role_color_1, self_role_color_2, self_role_color_3, self_role_color_4, self_role_color_5, self_role_color_6]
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
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    TRACKERS_MANAGER_ROLE_ID,
    HEAD_RECRUITER_ROLE_ID,
    WEBSITE_ROLE_ID,
    EVENT_TEAM_ROLE_ID,
    RECRUTER_ROLE_ID,
    DISCORD_MODERATOR_ROLE_ID,
    DRIVE_MODERATOR_ROLE_ID,
    JUNIOR_DISCORD_MODERATOR_ROLE_ID,
    JUNIOR_DRIVE_MODERATOR_ROLE_ID
]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application team roles that will have access to application channels
APPLICATION_CHANNEL_ROLES_DEFAULT = [
    CEO_ROLE_ID, 
    JUNIOR_MANAGER_ROLE_ID,
    MANAGER_ROLE_ID
    ]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ticket team roles that will have access to ticket channels
TICKET_CHANNEL_ROLES_DEFAULT = [
    CEO_ROLE_ID,
    MANAGER_ROLE_ID,
    JUNIOR_MANAGER_ROLE_ID,
    DISCORD_MODERATOR_ROLE_ID,
    DRIVE_MODERATOR_ROLE_ID,
    JUNIOR_DISCORD_MODERATOR_ROLE_ID,
    JUNIOR_DRIVE_MODERATOR_ROLE_ID
    ]
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region channel IDs
welcome_channel_id = 1464698795831984383
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region channel groups IDs
applications_groop_id = 1464698796792610819
closed_applications_groop_id = 1464698801288773651
ticket_groop_id = 1464698796792610821
closed_tickets_groop_id = 1464698801288773651
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region log channel IDs
bot_log_channel_id = None
application_log_channel_id = None
ticket_log_channel_id = None
punishment_log_channel_id = None
warning_log_channel_id = None
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Guild ID
GUILD_ID = discord.Object(1464698794175234375)  # guld(server) ID
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------