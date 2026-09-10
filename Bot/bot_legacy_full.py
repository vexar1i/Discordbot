# region Imports
# import the discord library and commands extension
import os
import re
import asyncio
import discord
import importlib
import sys
import types
import time
import random
from pathlib import Path
from datetime import timedelta
from discord.ext import commands
from discord import app_commands, utils
from dotenv import load_dotenv

import Bot.config as config
from Bot.config import *
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Bot Token Loading
# --------------------------------------------------------------------------------------------
# Load environment variables from .env file in this script's directory
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
# --------------------------------------------------------------------------------------------
# Define the bot token
TOKEN: str = os.getenv("DISCORD_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError(
        "DISCORD_BOT_TOKEN is not set. Create a .env file next to main.py with DISCORD_BOT_TOKEN=your_token "
        "or export DISCORD_BOT_TOKEN in the environment."
    )
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Config Reload Function
# --------------------------------------------------------------------------------------------
# Reloading of config file without restarting the bot
def reload_config():
    """
    Reload config.py and inject all its variables into the global namespace.
    After calling this, you can use all variables without 'texts.' prefix.
    """
    global config
    config = importlib.reload(config)  # reload module
    # Inject all variables into globals()
    for name, value in vars(config).items():
        if not name.startswith("__"):  # ignore built-in attributes
            globals()[name] = value
            
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Intents Setup
# --------------------------------------------------------------------------------------------
# Set up the bot client with intents
intents = discord.Intents.default() # Start with default intents
intents.message_content = True  # Enable message content intent
intents.members = True  # Enable members intent
intents.guilds = True  # Enable guilds intent
intents.reactions = True  # Enable reactions intent
intents.bans = True  # Enable bans intent
intents.messages = True  # Enable messages intent
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Bot Client Class
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Main class for Bot & bot instance #
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region The main bot client class
class Client(commands.Bot):
    def __init__(self,):
        super().__init__(intents=intents, command_prefix='!')
        self.synced = False  # We use this to check if the bot has synced the commands
        self.added = False  # We use this to check if the bot has added the commands

    def set_temp_unbans_on_startup(self):
        set_temp_unbans_on_startup()
        
    async def on_ready(self):
        await self.wait_until_ready()
        global application_slots_refresh_task
        global drive_request_calendar_refresh_task
        await self.change_presence(status=discord.Status.idle, activity=discord.Game(name="Starting up... Please wait!"))
        try:
            if not self.synced:  # Check if the commands have been synced
                try:
                    synced = await self.tree.sync(guild=GUILD_ID) # Sync commands to the specified guild
                    self.synced = True
                    print(f'Synced {len(synced)} command(s) to the guild.')
                except Exception as e: # Catch exceptions during syncing
                    print(f'Error syncing commands: {e}')
            if not self.added:
                try:
                    self.set_temp_unbans_on_startup()
                    await refresh_application_dropdown()
                    await refresh_drive_request_dropdown()
                    self.add_view(RuleButton())  # Add the view to the bot
                    self.add_view(ApplicationDropdown())  # Add the view to the bot
                    self.add_view(TicketButton())  # Add the view to the bot
                    self.add_view(CloseTicketButton())  # Add the view to the bot
                    self.add_view(ConfirmCloseTicketButton())  # Add the view to the bot
                    self.add_view(DenyApplicationButton())  # Add the view to the bot
                    self.add_view(ApproveApplicationButton())  # Add the view to the bot
                    self.add_view(DriveDropdown())  # Add the view to the bot
                    self.add_view(DenyDriveRequestButton())  # Add the view to the bot
                    self.add_view(ApproveDriveRequestButton())  # Add the view to the bot
                    self.add_view(CloseDriveRequestButton())  # Add the view to the bot
                    self.add_view(UnbanButton())  # Add the view to the bot
                    for message_index, role_entries in enumerate(self_role_number_layout):
                        style = get_self_role_button_style(message_index)
                        self.add_view(SelfRoleView(role_entries, message_index=message_index, button_style=style))  # Register persistent self-role views
                    self.added = True
                    print('Commands added to the bot.')
                except Exception as e: # Catch exceptions during adding commands
                    print(f'Error adding commands: {e}')

            if application_slots_refresh_task is None or application_slots_refresh_task.done():
                application_slots_refresh_task = asyncio.create_task(application_slots_refresh_loop())
                print('Application slots refresh loop started.')
            if drive_request_calendar_refresh_task is None or drive_request_calendar_refresh_task.done():
                drive_request_calendar_refresh_task = asyncio.create_task(drive_request_calendar_and_selection_refresh_loop())
                print('Drive request calendar refresh loop started.')
            channel = self.get_channel(startup_log_channel_id)
            if channel:
                embed = discord.Embed(
                    title="Bot Started",
                    description=f"The bot has started and is ready to use. Logged in as {self.user}.",
                    color=discord.Color.green()
                )
                embed.set_thumbnail(url=f"{thumbnail}")
                embed.set_footer(text=f"Bot started at {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())} MET Thanks to Cutie Ashien")
                await channel.send(embed=embed)
            else:
                print("Bot log channel not found. Cannot send startup message.")
            await self.change_presence(status=discord.Status.online, activity=discord.Game(name="Ets2 and ATS"))
            print(f'Bot is ready. Logged in as {self.user}.') # Print bot's username

        except Exception as e: # Catch any other exceptions
            print(f'Error in on_ready: {e}')
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
client = Client()
application_slots_refresh_task = None
drive_request_calendar_refresh_task = None
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Restarting the bot
# --------------------------------------------------------------------------------------------
async def restart_bot():
    """Restarts the bot by terminating the current process."""
    print("Restarting bot...")
    await client.close()  # Gracefully close the bot connection
    os.execv(sys.executable, ['python'] + sys.argv)  # Restart the entire process
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Commands & Functions 
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Rules system & Rules command
# --------------------------------------------------------------------------------------------
# region Rule button class
class RuleButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Verify", style=discord.ButtonStyle.success, custom_id="verify_button")
    async def verify_button_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        if veryfied_role_id is not None:
            try:
                role = interaction.guild.get_role(veryfied_role_id)
                if role is None:
                    await interaction.response.send_message("Verification role not found. Please contact an administrator.", ephemeral=True)
                    return
                await interaction.user.add_roles(role)
                await interaction.response.send_message("You have been verified!", ephemeral=True)
            except discord.errors.Forbidden:
                await interaction.response.send_message("I don't have permission to assign roles. Please contact an administrator.", ephemeral=True)
            except Exception as e:
                await interaction.response.send_message(f"An error occurred: {str(e)}", ephemeral=True)
                print(f"Verify button error: {e}")
        else:
            await interaction.response.send_message("Verification role is not set up yet.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Rules command with button
@client.tree.command(name="setup_rules", description="Sends Rules", guild=GUILD_ID)
async def setup_rules(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.defer(ephemeral=True)
        channel = interaction.channel # get current channel
        for index, (title, description) in enumerate(zip(rules_titles, rules_descriptions)):
            embed = discord.Embed(
                title=title,
                description=description,
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=f"{thumbnail}")

            is_last = index == (len(rules_titles) - 1)
            if is_last:
                await channel.send(embed=embed, view=RuleButton())
            else:
                await channel.send(embed=embed)

        await interaction.followup.send("Rules setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Refresh rules command to delet old rules messages and resend them with the updated rules from config
@client.tree.command(name="refresh_rules", description="Refreshes the rules message", guild=GUILD_ID)
async def refresh_rules(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.defer(ephemeral=True)
        channel = interaction.channel # get current channel
        async for message in channel.history(limit=200):
            if message.author == client.user and message.embeds and message.embeds[0].title in rules_titles:
                await message.delete()

        for index, (title, description) in enumerate(zip(rules_titles, rules_descriptions)):
            embed = discord.Embed(
                title=title,
                description=description,
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=f"{thumbnail}")

            is_last = index == (len(rules_titles) - 1)
            if is_last:
                await channel.send(embed=embed, view=RuleButton())
            else:
                await channel.send(embed=embed)

        await interaction.followup.send("Rules refreshed successfully.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Application system & Application commands
# --------------------------------------------------------------------------------------------
# region refreshing the curent slots by checking the how many members have the role and updating the curent value and message
def get_application_slots_text(guild: discord.Guild) -> str:
    def role_count(role_id: int | None) -> int:
        if role_id is None:
            return 0
        role = guild.get_role(role_id)
        return len(role.members) if role else 0

    return (
        f"Slots location for positions are as follows:\n\n"
        f"Discord Moderator Team:\n"
        f"    Normal: {role_count(DISCORD_MOD_ROLE_ID)}/{DISCORD_MOD_MAX_SLOTS}\n"
        f"    Junior: {role_count(JR_DISCORD_MOD_ROLE_ID)}/{JR_DISCORD_MOD_MAX_SLOTS}\n\n"
        f"Event Team:\n"
        f"    Normal: {role_count(EVENT_TEAM_ROLE_ID)}/{EVENT_TEAM_MAX_SLOTS}\n"
        f"    Junior: {role_count(JR_EVENT_TEAM_ROLE_ID)}/{JR_EVENT_TEAM_MAX_SLOTS}\n\n"
        f"Drive Moderator Team:\n"
        f"    Normal: {role_count(DRIVE_MOD_ROLE_ID)}/{DRIVE_MOD_MAX_SLOTS}\n"
        f"    Junior: {role_count(JR_DRIVE_MOD_ROLE_ID)}/{JR_DRIVE_MOD_MAX_SLOTS}\n\n"
        f"Tracker Manager Team:\n"
        f"    Normal: {role_count(TRACKERS_MANAGER_ROLE_ID)}/{TRACKERS_MANAGER_MAX_SLOTS}\n"
        f"    Junior: {role_count(JR_TRACKERS_MANAGER_ROLE_ID)}/{JR_TRACKERS_MANAGER_MAX_SLOTS}\n\n"
        f"Recruiter Team:\n"
        f"    Normal: {role_count(RECRUITER_ROLE_ID)}/{RECRUITER_MAX_SLOTS}\n"
        f"    Junior: {role_count(JR_RECRUITER_ROLE_ID)}/{JR_RECRUITER_MAX_SLOTS}\n\n"
        f"Website Team:\n"
        f"    Normal: {role_count(WEBSITE_ROLE_ID)}/{WEBSITE_MAX_SLOTS}\n"
        f"    Junior: {role_count(JR_WEBSITE_ROLE_ID)}/{JR_WEBSITE_MAX_SLOTS}\n\n"
        f"Media Team:\n"
        f"    Normal: {role_count(MEDIA_ROLE_ID)}/{MEDIA_MAX_SLOTS}\n"
        f"    Junior: {role_count(JR_MEDIA_ROLE_ID)}/{JR_MEDIA_MAX_SLOTS}\n\n"
    )


async def refresh_application_slots():
    try:
        guild = client.get_guild(GUILD_ID.id)
        if guild is None:
            print("Could not resolve guild for slot refresh.")
            return

        updated_slots_text = get_application_slots_text(guild)

        channel = client.get_channel(application_channel_id)
        if channel is None:
            print("Application channel not found. Skipping embed update.")
            return

        message = await find_message_by_embed_title(channel, "Application Slots")
        if message is None:
            print("Slots embed message not found by title. Skipping embed update.")
            return

        embed = discord.Embed(
            title="Application Slots",
            description=updated_slots_text,
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        await message.edit(embed=embed)
        print("Application slots refreshed.")
    except Exception as e:
        print(f"Error refreshing application slots: {e}")

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application slots updating every 5 minutes
async def application_slots_refresh_loop():
    while True:
        await asyncio.sleep(300)
        await refresh_application_slots()


async def find_message_by_embed_title(channel: discord.abc.Messageable, title: str, limit: int = 200):
    async for message in channel.history(limit=limit):
        if not message.embeds:
            continue
        first_embed = message.embeds[0]
        if first_embed.title == title:
            return message
    return None


# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application slots showing and refreshing every 5 minutes
@client.tree.command(name="setup_application_slots", description="Sets up the application slots and autoupdates", guild=GUILD_ID)
async def setup_application(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        global application_slots_refresh_task
        global slots_message_id
        channel = interaction.channel # get current channel
        updated_slots_text = get_application_slots_text(interaction.guild)
        embed = discord.Embed(
            title="Application Slots",
            description=updated_slots_text,
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")

        slots_message = await find_message_by_embed_title(channel, "Application Slots")
        if slots_message is None:
            slots_message = await channel.send(embed=embed)
        else:
            await slots_message.edit(embed=embed)

        slots_message_id = slots_message.id

        if application_slots_refresh_task is None or application_slots_refresh_task.done():
            application_slots_refresh_task = asyncio.create_task(application_slots_refresh_loop())

        await interaction.response.send_message("Application setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application accept button class
class ApproveApplicationButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Approve Application", style=discord.ButtonStyle.green, custom_id="approve_application_button")
    async def approve_application_button_callback(self, interaction, button):
        # checks if its not the applicant trying to approve the application and if the user has the staff role
        if interaction.user.guild_permissions.administrator or any(role.id in APPLICATION_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None) or any(role.id in APPLICATION_CHANNEL_ROLES_HEAD for role in interaction.user.roles if role.id is not None):
            # Find the applicant from the channel's permission overwrites
            applicant = None
            for target, overwrite in interaction.channel.overwrites.items():
                if isinstance(target, discord.Member) and target != interaction.guild.me:
                    applicant = target
                    break

            # Determine which junior role to assign based on the channel name
            channel_name = interaction.channel.name
            role_to_add = None
            if channel_name.startswith("application-discord-mod-"):
                role_to_add = interaction.guild.get_role(JR_DISCORD_MOD_ROLE_ID)
            elif channel_name.startswith("application-event-team-"):
                role_to_add = interaction.guild.get_role(JR_EVENT_TEAM_ROLE_ID)
            elif channel_name.startswith("application-drive-mod-"):
                role_to_add = interaction.guild.get_role(JR_DRIVE_MOD_ROLE_ID)
            elif channel_name.startswith("application-tracker-manager-"):
                role_to_add = interaction.guild.get_role(JR_TRACKERS_MANAGER_ROLE_ID)
            elif channel_name.startswith("application-recruiter-"):
                role_to_add = interaction.guild.get_role(JR_RECRUITER_ROLE_ID)
            elif channel_name.startswith("application-website-team-"):
                role_to_add = interaction.guild.get_role(JR_WEBSITE_ROLE_ID)
            elif channel_name.startswith("application-media-team-"):
                role_to_add = interaction.guild.get_role(JR_MEDIA_ROLE_ID)

            if applicant is not None and role_to_add is not None:
                try:
                    await applicant.add_roles(role_to_add)
                    await applicant.add_roles(interaction.guild.get_role(STAFF_ROLE_ID))
                except discord.errors.Forbidden:
                    await interaction.response.send_message("Could not assign role: missing permissions.", ephemeral=True)
                    return

            embed = discord.Embed(
                title="Application Approved",
                description="Your application has been approved by the staff. This applicaton will be colosed soon. If you have any questions, please contact the staff.",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message("You do not have permission to use this.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application deny button class
class DenyApplicationButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Deny Application", style=discord.ButtonStyle.red, custom_id="deny_application_button")
    async def deny_application_button_callback(self, interaction, button):
        # checks if its not the applicant trying to deny the application and if the user has the staff role
        if interaction.user.guild_permissions.administrator or any(role.id in APPLICATION_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None) or any(role.id in APPLICATION_CHANNEL_ROLES_HEAD for role in interaction.user.roles if role.id is not None):
            embed = discord.Embed(
                title="Application Denied",
                description="Your application has been denied by the staff. This applicaton will be colosed soon. If you have any questions, please contact the staff.",
                color=discord.Color.red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message("You do not have permission to use this.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Close Application command for staff to close the application channel after approving or denying the application
@client.tree.command(name="close_application", description="Closes this application channel", guild=GUILD_ID)
async def close_application(interaction: discord.Interaction):
    channel = interaction.channel # get current channel
    if channel.name.startswith("application-"):
        if interaction.user.guild_permissions.administrator or any(role.id in APPLICATION_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None) or any(role.id in APPLICATION_CHANNEL_ROLES_HEAD for role in interaction.user.roles if role.id is not None):
            await channel.edit(name=f"closed-{channel.name}", reason="Application closed", category=discord.utils.get(interaction.guild.categories, id=closed_applications_group_id))
            await channel.set_permissions(interaction.guild.default_role, view_channel=False, read_messages=False)
            applicant = None
            for target, overwrite in interaction.channel.overwrites.items():
                if isinstance(target, discord.Member) and target != interaction.guild.me:
                    applicant = target
                    break
            await channel.set_permissions(applicant, view_channel=False, read_messages=False, send_messages=False)
            
            await interaction.response.send_message("Application channel closed.", ephemeral=True)
        else:
            await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
            return
    else:
        await interaction.response.send_message("This command can only be used in application channels.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application create chanel class
class AplicationCreateChanel():
    def __init__(self, interaction: discord.Interaction, application_name: str):
        self.interaction = interaction
        self.application_name = application_name

    async def _send_ephemeral(self, content: str):
        if self.interaction.response.is_done():
            await self.interaction.followup.send(content, ephemeral=True)
        else:
            await self.interaction.response.send_message(content, ephemeral=True)

    async def create_channel(self):
        application_slug = re.sub(r"[^a-z0-9-]", "", self.application_name.lower().replace(" ", "-"))
        user_slug = re.sub(r"[^a-z0-9-]", "", self.interaction.user.name.lower().replace(" ", "-"))
        if not user_slug:
            user_slug = str(self.interaction.user.id)

        channel_name = f"application-{application_slug}-{user_slug}"[:100]

# --------------------------------------------------------------------------------------------
# region ckecking if sloot fulled and if the user already has an open application channel
# # --------------------------------------------------------------------------------------------
        if self.application_name.lower() == "discord mod":
            role_id = DISCORD_MOD_ROLE_ID
            max_slots = DISCORD_MOD_MAX_SLOTS
            role_id_jr = JR_DISCORD_MOD_ROLE_ID
            max_slots_jr = JR_DISCORD_MOD_MAX_SLOTS
        elif self.application_name.lower() == "event team":
            role_id = EVENT_TEAM_ROLE_ID
            max_slots = EVENT_TEAM_MAX_SLOTS
            role_id_jr = JR_EVENT_TEAM_ROLE_ID
            max_slots_jr = JR_EVENT_TEAM_MAX_SLOTS
        elif self.application_name.lower() == "drive mod":
            role_id = DRIVE_MOD_ROLE_ID
            max_slots = DRIVE_MOD_MAX_SLOTS
            role_id_jr = JR_DRIVE_MOD_ROLE_ID
            max_slots_jr = JR_DRIVE_MOD_MAX_SLOTS
        elif self.application_name.lower() == "tracker manager":
            role_id = TRACKERS_MANAGER_ROLE_ID
            max_slots = TRACKERS_MANAGER_MAX_SLOTS
            role_id_jr = JR_TRACKERS_MANAGER_ROLE_ID
            max_slots_jr = JR_TRACKERS_MANAGER_MAX_SLOTS
        elif self.application_name.lower() == "recruiter":
            role_id = RECRUITER_ROLE_ID
            max_slots = RECRUITER_MAX_SLOTS
            role_id_jr = JR_RECRUITER_ROLE_ID
            max_slots_jr = JR_RECRUITER_MAX_SLOTS
        elif self.application_name.lower() == "website team":
            role_id = WEBSITE_ROLE_ID
            max_slots = WEBSITE_MAX_SLOTS
            role_id_jr = JR_WEBSITE_ROLE_ID
            max_slots_jr = JR_WEBSITE_MAX_SLOTS
        elif self.application_name.lower() == "media team":
            role_id = MEDIA_ROLE_ID
            max_slots = MEDIA_MAX_SLOTS
            role_id_jr = JR_MEDIA_ROLE_ID
            max_slots_jr = JR_MEDIA_MAX_SLOTS
        else:
            await self._send_ephemeral("Invalid application type selected.")
            return

        role = self.interaction.guild.get_role(role_id)
        if role is None:
            await self._send_ephemeral("Role for this application not found. Please contact an administrator.")
            return
        
        jr_role = self.interaction.guild.get_role(role_id_jr)
        if jr_role is None:
            await self._send_ephemeral("Role for this application not found. Please contact an administrator.")
            return
        
        if (len(role.members) >= max_slots) or (len(jr_role.members) >= max_slots_jr):
            await self._send_ephemeral("Sorry, the slots for this application are currently full. Please try again later.")
            return

        existing_channel = discord.utils.get(
            self.interaction.guild.text_channels,
            name=channel_name
        )
        if existing_channel:
            await self._send_ephemeral("You already have an open application channel for this position. Please use that channel for your application.")
            return
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
        overwrites = {
            self.interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False),
            self.interaction.user: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True),
            self.interaction.guild.me: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        }
        for role_id in APPLICATION_CHANNEL_ROLES_DEFAULT:
            role = self.interaction.guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
# --------------------------------------------------------------------------------------------
# region Diffrent head roles for diffrent application channels
# --------------------------------------------------------------------------------------------
        if self.application_name.lower() == "discord mod" and HEAD_DISCORD_MOD_ROLE_ID is not None:
            role = self.interaction.guild.get_role(HEAD_DISCORD_MOD_ROLE_ID)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        elif self.application_name.lower() == "event team" and HEAD_EVENT_TEAM_ROLE_ID is not None:
            role = self.interaction.guild.get_role(HEAD_EVENT_TEAM_ROLE_ID)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        elif self.application_name.lower() == "drive mod" and HEAD_DRIVE_MOD_ROLE_ID is not None:
            role = self.interaction.guild.get_role(HEAD_DRIVE_MOD_ROLE_ID)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        elif self.application_name.lower() == "tracker manager" and HEAD_TRACKERS_MANAGER_ROLE_ID is not None:
            role = self.interaction.guild.get_role(HEAD_TRACKERS_MANAGER_ROLE_ID)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        elif self.application_name.lower() == "recruiter" and HEAD_RECRUITER_ROLE_ID is not None:
            role = self.interaction.guild.get_role(HEAD_RECRUITER_ROLE_ID)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        elif self.application_name.lower() == "website team" and HEAD_WEBSITE_ROLE_ID is not None:
            role = self.interaction.guild.get_role(HEAD_WEBSITE_ROLE_ID)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        elif self.application_name.lower() == "media team" and HEAD_MEDIA_ROLE_ID is not None:
            role = self.interaction.guild.get_role(HEAD_MEDIA_ROLE_ID)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
        channel = await self.interaction.guild.create_text_channel(
            name=channel_name,
            overwrites=overwrites,
            reason=f"New application channel for {self.application_name} created by {self.interaction.user.name}",
            category=discord.utils.get(self.interaction.guild.categories, id=application_group_id)
        )
        embed = discord.Embed(
            title=f"{self.application_name} Application", 
            description=application_text.format(member=self.interaction.user), 
            color=discord.Color.green()
            )
        embed.set_thumbnail(url=f"{thumbnail}")
        combined_view = discord.ui.View(timeout=None)
        for item in ApproveApplicationButton().children:
            combined_view.add_item(item)
        for item in DenyApplicationButton().children:
            combined_view.add_item(item)
        mentions = [
            f"<@&{role_id}>"
            for role_id in APPLICATION_CHANNEL_ROLES_DEFAULT
            if role_id is not None
        ]

        # Ping the matching head role for this application type.
        selected_head_role_id = None
        if self.application_name.lower() == "discord mod":
            selected_head_role_id = HEAD_DISCORD_MOD_ROLE_ID
        elif self.application_name.lower() == "event team":
            selected_head_role_id = HEAD_EVENT_TEAM_ROLE_ID
        elif self.application_name.lower() == "drive mod":
            selected_head_role_id = HEAD_DRIVE_MOD_ROLE_ID
        elif self.application_name.lower() == "tracker manager":
            selected_head_role_id = HEAD_TRACKERS_MANAGER_ROLE_ID
        elif self.application_name.lower() == "recruiter":
            selected_head_role_id = HEAD_RECRUITER_ROLE_ID
        elif self.application_name.lower() == "website team":
            selected_head_role_id = HEAD_WEBSITE_ROLE_ID
        elif self.application_name.lower() == "media team":
            selected_head_role_id = HEAD_MEDIA_ROLE_ID

        if selected_head_role_id is not None:
            mentions.append(f"<@&{selected_head_role_id}>")

        # Deduplicate mentions in case a role appears in multiple config lists.
        mention_content = " ".join(dict.fromkeys(mentions))
        await channel.send(content=mention_content, embed=embed, view=combined_view)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application menu class for application creation
class AplicationMenu(discord.ui.Select):
    def __init__(self): # Define the options for the dropdown menu
        options = [
            discord.SelectOption(
                label="Discord Mod",
                description="Start application process",
                value="Discord Mod"),

            discord.SelectOption(
                label="Event Team",
                description="Start application process",
                value="Event Team"),

            discord.SelectOption(
                label="Drive Mod",
                description="Start application process",
                value="Drive Mod"),

            discord.SelectOption(
                label="Tracker Manager",
                description="Start application process",
                value="Tracker Manager"),

            discord.SelectOption(
                label="Recruiter",
                description="Start application process",
                value="Recruiter"),

            discord.SelectOption(
                label="Website Team",
                description="Start application process",
                value="Website Team"),

            discord.SelectOption(
                label="Media Team",
                description="Start application process",
                value="Media Team")
        ]
        super().__init__(placeholder="Select an application to start...", options=options, min_values=1, max_values=1, custom_id="application_menu") # Allow selecting up to 1 options

    async def callback(self, interaction: discord.Interaction):
        selected_value = self.values[0]
        await interaction.response.send_message(f"You selected {selected_value}. Application process will start soon!", ephemeral=True)
        await AplicationCreateChanel(interaction, selected_value).create_channel()
        
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region ApplicationDropdown class for application creation
class ApplicationDropdown(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)  # No timeout for the view
        self.add_item(AplicationMenu())
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Refresh application dropdown on restart
async def refresh_application_dropdown():
    """Edit the existing Application embed message with a fresh view after restart."""
    try:
        channel = client.get_channel(application_channel_id)
        message = None
        if channel is not None and hasattr(channel, "history"):
            message = await find_message_by_embed_title(channel, "Application")

        # Fallback: scan guild text channels in case setup was posted elsewhere.
        if message is None:
            guild = client.get_guild(GUILD_ID.id)
            if guild is not None:
                for text_channel in guild.text_channels:
                    if not hasattr(text_channel, "history"):
                        continue
                    message = await find_message_by_embed_title(text_channel, "Application")
                    if message is not None:
                        break

        if message is None:
            return
        await message.edit(view=ApplicationDropdown())
        print("Application dropdown refreshed.")
    except Exception as e:
        print(f"Error refreshing application dropdown: {e}")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application setup command
@client.tree.command(name="setup_application", description="Sets up the application process", guild=GUILD_ID)
async def setup_application(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        channel = interaction.channel # get current channel
        embed = discord.Embed(
            title="Application",
            description="Please Select your application from the dropdown menu below to start the application process.",
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        view = ApplicationDropdown()
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message("Application setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Drive request system & Drive request commands
# --------------------------------------------------------------------------------------------
# region setup event calender command
@client.tree.command(name="setup_drive_request_calender", description="Sets up the drive request calender", guild=GUILD_ID)
async def setup_drive_request_calender(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        channel = interaction.channel # get current channel
        calendar_title = globals().get("drive_request_calender_title") or globals().get("drive_calender_title") or "Drive Calendar"
        calendar_header = globals().get("drive_request_calender_description") or globals().get("drive_calender_description") or []
        
        # Build the calendar description as a list
        calendar_lines = []
        
        # Add any header text from config
        if isinstance(calendar_header, list):
            calendar_lines.extend(calendar_header)
        elif isinstance(calendar_header, str):
            calendar_lines.append(calendar_header)
        
        # getting curen month to set the months in right order with the curent month first
        curent_month = time.localtime().tm_mon
        start_month = curent_month
        # sething the months in right order (curent first)
        months = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
            ]
        months = months[start_month - 1:] + months[:start_month - 1]
        for month in range(1, 13):
            month_name = months[month-1]
            calendar_lines.append(f"{month_name}: 0/{MAX_DRIVES_PER_MONTH} drives")
        
        # Join the list into a string for the embed
        calendar_description = "\n".join(calendar_lines)
        
        embed = discord.Embed(
            title=calendar_title,
            description=calendar_description,
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        await channel.send(embed=embed)
        await interaction.response.send_message("Drive request calender setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region changes the curent month to the top at the start of a new month by editing the calendar message

# updating the curent description so the curent month gets put at top (while resetting the old month's drive count to 0 when moved to the bottom)
def update_drive_request_calendar_month(description: str) -> str:
    month_pattern = re.compile(
        r"(?i)^\s*(January|February|March|April|May|June|July|August|September|October|November|December)\s*:\s*\d+\s*/\s*\d+\s*drives?\s*$"
    )
    lines = description.splitlines()

    first_month_index = None
    for index, line in enumerate(lines):
        if month_pattern.match(line):
            first_month_index = index
            break

    if first_month_index is None:
        return description

    first_month_line = lines.pop(first_month_index)
    # Reset the drive count to 0 when moving the old month to the bottom
    first_month_line = re.sub(r"(\d+)(\s*/\s*\d+\s*drives?)", r"0\2", first_month_line, count=1)
    lines.append(first_month_line)
    return "\n".join(lines)

# this function can be called every day at a specific time (e.g., midnight) to ensure the calendar is updated at the start of each month
async def refresh_drive_request_calendar():
    try:
        guild = client.get_guild(GUILD_ID.id)
        if guild is None:
            print("Could not resolve guild for drive request calendar refresh.")
            return

        channel = client.get_channel(drive_request_channel_id)
        if channel is None:
            print("Drive request channel not found. Skipping calendar refresh.")
            return

        calendar_title = globals().get("drive_request_calender_title") or globals().get("drive_calender_title")
        if not calendar_title:
            print("Calendar title not set in config. Skipping calendar refresh.")
            return

        message = await find_message_by_embed_title(channel, calendar_title)
        if message is None or not message.embeds:
            print("Calendar embed message not found by title. Skipping calendar refresh.")
            return

        description = message.embeds[0].description or ""
        current_month = time.localtime().tm_mon
        updated_description = update_drive_request_calendar_month(description)

        embed = discord.Embed(
            title=calendar_title,
            description=updated_description,
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        await message.edit(embed=embed)
        print("Drive request calendar refreshed.")
    except Exception as e:
        print(f"Error refreshing drive request calendar: {e}")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region grabbing the curent number of drives in the provided month
async def get_drive_request_slots_text(guild: discord.Guild, month: int | None = None) -> int:
    month_names = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]
    # sorting the months with curent month first
    if month is None:
        month = time.localtime().tm_mon

    if month < 1 or month > 12:
        return 0

    channel = guild.get_channel(drive_request_channel_id) or client.get_channel(drive_request_channel_id)
    if channel is None or not hasattr(channel, "history"):
        return 0

    calendar_title = globals().get("drive_request_calender_title") or globals().get("drive_calender_title")
    if not calendar_title:
        return 0

    message = await find_message_by_embed_title(channel, calendar_title)
    if message is None or not message.embeds:
        return 0

    description = message.embeds[0].description or ""
    month_name = month_names[month - 1]

    match = re.search(rf"(?im)^\s*{re.escape(month_name)}\s*:\s*(\d+)\s*/\s*\d+\s*drives?\s*$", description)
    if not match:
        return 0

    return int(match.group(1))

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region ! Command to read and send the drive request message in the drive request channel via embed
@client.command(name="send_request_message", help="Sends the drive request message in the drive request channel")
async def send_request_message(ctx):
    # checking if its and drive request channel
    if not ctx.channel.name.startswith("drive-request-"):
        await ctx.send(f"This command can only be used in drive request channels. {ctx.author.mention}")
        await ctx.message.delete()
        return

    content_parts = ctx.message.content.split("\n", 1)
    if len(content_parts) < 2 or not content_parts[1].strip():
        await ctx.send("Please put your announcement text on the next line after `!send_request_message`.")
        return
    VTC_name = content_parts[0][len("!send_request_message"):].strip()
    request_text = content_parts[1].strip()
    month_name = ctx.channel.name.split("-")[2].capitalize()
    try:
        embed = discord.Embed(
            title=f"{VTC_name} Drive Invitation for {month_name}",
            description=request_text,
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        event_notifications_role = ctx.guild.get_role(event_notifications_role_id)
        await ctx.send(content=event_notifications_role.mention if event_notifications_role else "@Event Notifications", embed=embed)
        await ctx.message.delete()
    except Exception as e:
        await ctx.send("An error occurred while sending the drive request message. Please contact an administrator.")
        print(f"Error in send_request_message command: {e}")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Drive request close button
class CloseDriveRequestButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Close Drive Request", style=discord.ButtonStyle.gray, custom_id="close_drive_request_button")
    async def close_drive_request_button_callback(self, interaction, button):
        if not (interaction.user.guild_permissions.administrator or any(role.id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None)):
            await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)

        try:
            guild = interaction.guild
            if guild is None:
                await interaction.followup.send("This action can only be used in a server.", ephemeral=True)
                return

            channel = interaction.channel
            me = guild.me
            if me is None:
                await interaction.followup.send("Bot member context is unavailable. Please try again.", ephemeral=True)
                return

            bot_permissions = channel.permissions_for(me)
            if not bot_permissions.manage_channels:
                await interaction.followup.send("I need the Manage Channels permission to close this channel.", ephemeral=True)
                return

            # Discord channel names are limited to 100 chars. Some drive-request channels
            # are already near that limit, so prefixing with "closed-" can fail.
            if channel.name.startswith("closed-"):
                closed_name = channel.name[:100]
            else:
                closed_name = f"closed-{channel.name}"
                if len(closed_name) > 100:
                    closed_name = closed_name[:100]

            closed_drive_category_base_name = "「 ✦ 𝐂𝐥𝐨𝐬𝐞𝐝 𝐃𝐫𝐢𝐯𝐞 𝐫𝐞𝐪𝐮𝐞𝐬𝐭𝐬✦ 」"
            category_warning = None

            def parse_closed_drive_category_index(category_name: str) -> int | None:
                if category_name == closed_drive_category_base_name:
                    return 1
                prefix = f"{closed_drive_category_base_name} "
                if category_name.startswith(prefix):
                    suffix = category_name[len(prefix):].strip()
                    if suffix.isdigit():
                        return int(suffix)
                return None

            matching_closed_categories: list[tuple[int, discord.CategoryChannel]] = []
            for category in guild.categories:
                index = parse_closed_drive_category_index(category.name)
                if index is not None:
                    matching_closed_categories.append((index, category))
            matching_closed_categories.sort(key=lambda item: item[0])

            target_category = None
            for _, category in matching_closed_categories:
                if len(category.channels) < 50:
                    target_category = category
                    break

            if target_category is None:
                next_index = (max((index for index, _ in matching_closed_categories), default=0) + 1)
                new_category_name = (
                    closed_drive_category_base_name
                    if next_index == 1
                    else f"{closed_drive_category_base_name} {next_index}"
                )

                template_category = None
                configured_category = (
                    discord.utils.get(guild.categories, id=closed_drive_requests_group_id)
                    if closed_drive_requests_group_id is not None
                    else None
                )
                if configured_category is not None:
                    template_category = configured_category
                elif matching_closed_categories:
                    template_category = matching_closed_categories[-1][1]

                create_kwargs = {
                    "name": new_category_name,
                    "reason": "Auto-create next closed drive request category because existing ones are full",
                }
                if template_category is not None:
                    create_kwargs["overwrites"] = template_category.overwrites
                    create_kwargs["position"] = template_category.position + 1

                target_category = await guild.create_category(**create_kwargs)
                category_warning = f"Created new category {target_category.name} because previous closed-drive categories were full."

            overwrites = dict(channel.overwrites)
            for target in list(overwrites.keys()):
                if getattr(target, "id", None) == me.id:
                    continue
                overwrites[target].view_channel = False
                overwrites[target].read_messages = False
                overwrites[target].send_messages = False

            # Keep bot access so it can still moderate/log/manage the closed channel.
            overwrites[me] = discord.PermissionOverwrite(
                view_channel=True,
                read_messages=True,
                send_messages=True,
                read_message_history=True,
                manage_channels=True,
            )

            await channel.edit(
                name=closed_name,
                reason="Drive request closed",
                category=target_category if target_category is not None else channel.category,
                overwrites=overwrites,
            )

            if category_warning:
                await interaction.followup.send(f"Drive request channel closed. {category_warning}", ephemeral=True)
            else:
                await interaction.followup.send("Drive request channel closed.", ephemeral=True)
        except discord.errors.Forbidden:
            await interaction.followup.send("I don't have permission to close this channel.", ephemeral=True)
        except discord.errors.HTTPException as e:
            error_text = getattr(e, "text", None) or str(e)
            print(f"HTTP error closing drive request channel: status={getattr(e, 'status', None)} text={error_text}")
            await interaction.followup.send(
                f"Discord rejected the channel update (HTTP {getattr(e, 'status', 'unknown')}): {error_text}",
                ephemeral=True,
            )
        except Exception as e:
            print(f"Error closing drive request channel: {e}")
            await interaction.followup.send("An error occurred while closing this drive request channel.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Drive request deny button class for staff to deny the drive request and close the channel
class DenyDriveRequestButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Deny Drive Request", style=discord.ButtonStyle.red, custom_id="deny_drive_request_button")
    async def deny_drive_request_button_callback(self, interaction, button):
        if interaction.user.guild_permissions.administrator or any(role.id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None):
            embed = discord.Embed(
                title="Drive Request Denied",
                description="Your drive request has been denied by the staff. This channel will be deleted soon. If you have any questions, please contact the staff.",
                color=discord.Color.red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            combined_view = discord.ui.View()
            for item in CloseDriveRequestButton().children:
                combined_view.add_item(item)
            await interaction.response.send_message(embed=embed, view=combined_view)
        else:
            await interaction.response.send_message("You do not have permission to use this.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Drive request aprove approve button class for staff to aprove the drive request / also logic to update the calendar by adding 1 to the curent month and updating the message if the limmet is not full else sending a message that the slots are full, + denying other drive requests for this month by sending a message in the channel but not closing the channel so the user can ask for more info if needed
# region update_drive_request_calendar
def update_drive_request_calendar(description: str, month: int) -> str:
    month_names = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]

    if month < 1 or month > 12:
        return description

    month_name = month_names[month - 1]
    # adding 1 to the curent month drives if the limmet is not full else sending a message that the slots are full, + denying other drive requests for this month by sending a message in the channel but not closing the channel so the user can ask for more info if needed
    def replace_match(match):
        current_drives = int(match.group(1))
        if current_drives >= MAX_DRIVES_PER_MONTH:
            return match.group(0)
        new_drives = current_drives + 1
        return f"{month_name}: {new_drives}/{MAX_DRIVES_PER_MONTH} drives"
    # using regex to find the line with the month name and update the number of drives for that month
    updated_description = re.sub(rf"(?im)^\s*{re.escape(month_name)}\s*:\s*(\d+)\s*/\s*\d+\s*drives?\s*$", replace_match, description)
    return updated_description
# endregion
# region close_other_drive_requests
def close_other_drive_requests(guild: discord.Guild, month: int, curent_channel_id: int):
    month_names = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]

    month_name = month_names[month - 1]

    for channel in guild.text_channels:
        if channel.id == curent_channel_id:
            continue
        if channel.name.startswith(f"drive-request-{month_name.lower()}-"):
            embed = discord.Embed(
                title="Drive Request Denied",
                description="Sorry, the slots for this month drive requests are currently full. This drive request has been denied by the staff. If you have any questions, please contact the staff.",
                color=discord.Color.red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            combined_view = discord.ui.View()
            for item in CloseDriveRequestButton().children:
                combined_view.add_item(item)
            asyncio.create_task(channel.send(embed=embed, view=combined_view))
# endregion
# region Drive request aprove button class for staff to aprove the drive request and update the calendar
class ApproveDriveRequestButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Approve Drive Request", style=discord.ButtonStyle.green, custom_id="approve_drive_request_button")
    async def approve_drive_request_button_callback(self, interaction, button):
        if interaction.user.guild_permissions.administrator or any(role.id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None):
            channel = interaction.channel
            guild = interaction.guild
            if guild is None:
                await interaction.response.send_message("This action can only be used in a server.", ephemeral=True)
                return

            # Acknowledge quickly to avoid component interaction timeout while processing.
            await interaction.response.defer(ephemeral=True)

            month_name = channel.name.split("-")[2]
            month_number = time.strptime(month_name, "%B").tm_mon
            drive_request_channel = guild.get_channel(drive_request_channel_id) or client.get_channel(drive_request_channel_id)
            if drive_request_channel is None or not hasattr(drive_request_channel, "history"):
                await interaction.followup.send("Drive request channel not found. Please contact an administrator.", ephemeral=True)
                return

            calendar_title = globals().get("drive_request_calender_title") or globals().get("drive_calender_title")
            if not calendar_title:
                await interaction.followup.send("Calendar title not found in config. Please contact an administrator.", ephemeral=True)
                return

            message = await find_message_by_embed_title(drive_request_channel, calendar_title)
            if message is None or not message.embeds:
                await interaction.followup.send("Calendar message not found. Please contact an administrator.", ephemeral=True)
                return

            description = message.embeds[0].description or ""
            updated_description = update_drive_request_calendar(description, month_number)

            if description == updated_description:
                await interaction.followup.send("Sorry, the slots for this month drive requests are currently full. Prefer to deny it", ephemeral=True)
                return
            
            # searching for the drive request message in the channel and if found sending it in event chanel and if not spiting out an error that the need to send the drive request message via !send_request_message command
            drive_request_message = None
            # search if the embed contains "Drive Invitation for"
            async for msg in channel.history(limit=100):
                if msg.embeds and msg.embeds[0].title and "Drive Invitation for" in msg.embeds[0].title:
                    drive_request_message = msg
                    break

            if drive_request_message is None:
                await interaction.followup.send("Drive request message not found in the channel. Please make sure to send the drive request message using the `!send_request_message` command.", ephemeral=True)
                return
            else:
                event_notifications_role = guild.get_role(event_notifications_role_id)
                event_channel = guild.get_channel(event_channel_id)
                if event_channel is None:
                    await interaction.followup.send("Event channel not found. Please check the event channel ID in the config.", ephemeral=True)
                    return
                sent_message = await event_channel.send(content=event_notifications_role.mention if event_notifications_role else "@Event Notifications", embed=drive_request_message.embeds[0])
                await sent_message.add_reaction("📢")

            embed = discord.Embed(
                title="Drive Request Approved",
                description="Your drive request has been approved by the staff. This drive request will be announced in the events channel soon. If you have any questions, please contact the staff.",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            combined_view = discord.ui.View()
            for item in CloseDriveRequestButton().children:
                combined_view.add_item(item)
            await channel.send(embed=embed, view=combined_view)
            await interaction.followup.send("Drive request approved and posted in this request channel.", ephemeral=True)
            updated_embed = discord.Embed(
                title=message.embeds[0].title,
                description=updated_description,
                color=message.embeds[0].color,
            )
            updated_embed.set_thumbnail(url=f"{thumbnail}")
            await message.edit(embed=updated_embed)
            # checking if the slots are now full and if they are, sending a message in the channel and denying other drive requests for this month by sending a message in the channel but not closing the channel so the user can ask for more info if needed
            current_drives = int(re.search(rf"(?im)^\s*{re.escape(month_name)}\s*:\s*(\d+)\s*/\s*\d+\s*drives?\s*$", updated_description).group(1))
            if current_drives >= MAX_DRIVES_PER_MONTH:
                close_other_drive_requests(guild, month_number, channel.id)
                await interaction.followup.send("The slots for this month drive requests are now full. Other drive requests for this month got denied.", ephemeral=True)
        else:
            await interaction.response.send_message("You do not have permission to use this.", ephemeral=True)
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Drive request create chanel class only if slots are not full for this month
class DriveRequestCreateChanel():
    def __init__(self, interaction: discord.Interaction, month: str):
        self.interaction = interaction
        self.month = month

    async def _send_ephemeral(self, content: str):
        if self.interaction.response.is_done():
            await self.interaction.followup.send(content, ephemeral=True)
        else:
            await self.interaction.response.send_message(content, ephemeral=True)

    async def create_channel(self):
        try:
            month_number = int(self.month)
        except ValueError:
            await self._send_ephemeral("Invalid month selected.")
            return

        # ordering months with current month first
        month_names = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ]

        if month_number < 1 or month_number > 12:
            await self._send_ephemeral("Invalid month selected.")
            return

        month_name = month_names[month_number-1]
        current_drives = await get_drive_request_slots_text(self.interaction.guild, month_number)
        slot_limit = globals().get("DRIVE_REQUEST_MAX_SLOTS") or globals().get("MAX_DRIVES_PER_MONTH") or 0
        if slot_limit and current_drives >= slot_limit:
            await self._send_ephemeral(f"Sorry, the slots for {month_name} drive requests are currently full. Please try again later.")
            return

        user_slug = re.sub(r"[^a-z0-9-]", "", self.interaction.user.name.lower().replace(" ", "-"))
        if not user_slug:
            user_slug = str(self.interaction.user.id)
        channel_name = f"drive-request-{month_names[month_number-1].lower()}-{user_slug}"[:100]
        existing_channel = discord.utils.get(
            self.interaction.guild.text_channels,
            name=channel_name
        )
        if existing_channel:
            await self._send_ephemeral("You already have an open drive request channel for this month. Please use that channel for your drive request.")
            return

        overwrites = {
            self.interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False),
            self.interaction.user: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True),
            self.interaction.guild.me: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        }

        for role_id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT:
            role = self.interaction.guild.get_role(role_id)
            if role is not None:
                overwrites[role] = discord.PermissionOverwrite(
                    view_channel=True,
                    read_messages=True,
                    send_messages=True,
                    read_message_history=True,
                )

        channel = await self.interaction.guild.create_text_channel(
            name=channel_name,
            overwrites=overwrites,
            reason=f"New drive request channel for {self.month} created by {self.interaction.user.name}",
            category=discord.utils.get(self.interaction.guild.categories, id=drive_request_group_id)
        )
        embed = discord.Embed(
            title=f"{month_name} Drive Request",
            description=drive_request_description.format(member=self.interaction.user),
            color=discord.Color.green()
            )
        embed.set_thumbnail(url=f"{thumbnail}")
        mentions = [f"<@&{role_id}>" for role_id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT if role_id is not None]
        combined_view = discord.ui.View()
        for item in ApproveDriveRequestButton().children:
            combined_view.add_item(item)
        for item in DenyDriveRequestButton().children:
            combined_view.add_item(item)
        await channel.send(content=", ".join(mentions), embed=embed, view=combined_view)
        await self._send_ephemeral("Drive request channel created successfully.")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Drive request Dropdown class for drive request creation
class DriveMonthSelect(discord.ui.Select):
    def __init__(self):
        options = []
        # gets curent month
        curent_month = time.localtime().tm_mon
        start_month = curent_month
        # creates options for the next 12 months starting from the curent month
        months = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
            ]
        month_numbers = list(range(1, 13))
        month_numbers = month_numbers[start_month - 1:] + month_numbers[:start_month - 1]
        months = months[start_month - 1:] + months[:start_month - 1]
        for month in range(1, 13):
            options.append(discord.SelectOption(label=months[month - 1], description=f"Start drive request process for {months[month - 1]}", value=f"{month_numbers[month - 1]}"))
        super().__init__(placeholder="Select the month of your drive request...", options=options, min_values=1, max_values=1, custom_id="drive_request_month_select")

    async def callback(self, interaction: discord.Interaction):
        selected_value = self.values[0]
        await DriveRequestCreateChanel(interaction, selected_value).create_channel()


class DriveDropdown(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)  # No timeout for the view
        self.add_item(DriveMonthSelect())
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Refresh drive request dropdown on restart
async def refresh_drive_request_dropdown():
    """Edit the existing Drive Request embed message with a fresh view to update dropdown options."""
    try:
        channel = client.get_channel(drive_request_channel_id)
        if channel is None or not hasattr(channel, "history"):
            return
        message = await find_message_by_embed_title(channel, "Drive Request")
        if message is None:
            return
        await message.edit(view=DriveDropdown())
        print("Drive request dropdown refreshed.")
    except Exception as e:
        print(f"Error refreshing drive request dropdown: {e}")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region setting the refresh loop every month to update the calendar at the start of each month
async def drive_request_calendar_and_selection_refresh_loop():
    while True:
        now = time.localtime()
        next_month = (now.tm_mon % 12) + 1
        next_year = now.tm_year + (now.tm_mon // 12)
        next_refresh_time = time.mktime((next_year, next_month, 1, 0, 0, 0, 0, 0, -1))
        sleep_duration = max(0, next_refresh_time - time.mktime(now))
        await asyncio.sleep(sleep_duration)
        await refresh_drive_request_calendar()
        await refresh_drive_request_dropdown()
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Drive request setup command
@client.tree.command(name="setup_drive_request", description="Sets up the drive request process", guild=GUILD_ID)
async def setup_drive_request(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        channel = interaction.channel # get current channel
        embed = discord.Embed(
            title="Drive Request",
            description="Please Select the month of your drive request from the dropdown menu below to start the drive request process.",
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        view = DriveDropdown()
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message("Drive request setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Edit drive count command
@client.tree.command(name="edit_drive_count", description="Manually set the drive count for any month in the drive calendar", guild=GUILD_ID)
@app_commands.describe(
    month="The month to edit (e.g. January)",
    count="The new drive count to set for that month"
)
@app_commands.choices(month=[
    app_commands.Choice(name="January", value="January"),
    app_commands.Choice(name="February", value="February"),
    app_commands.Choice(name="March", value="March"),
    app_commands.Choice(name="April", value="April"),
    app_commands.Choice(name="May", value="May"),
    app_commands.Choice(name="June", value="June"),
    app_commands.Choice(name="July", value="July"),
    app_commands.Choice(name="August", value="August"),
    app_commands.Choice(name="September", value="September"),
    app_commands.Choice(name="October", value="October"),
    app_commands.Choice(name="November", value="November"),
    app_commands.Choice(name="December", value="December"),
])
async def edit_drive_count(interaction: discord.Interaction, month: str, count: int):
    if not interaction.user.guild_permissions.administrator or not any(role.id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None):
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

    if count < 0:
        await interaction.response.send_message("Drive count cannot be negative.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    calendar_title = globals().get("drive_request_calender_title") or globals().get("drive_calender_title")
    if not calendar_title:
        await interaction.followup.send("Calendar title not set in config.", ephemeral=True)
        return

    channel = interaction.guild.get_channel(drive_request_channel_id) or client.get_channel(drive_request_channel_id)
    if channel is None or not hasattr(channel, "history"):
        await interaction.followup.send("Drive request channel not found.", ephemeral=True)
        return

    message = await find_message_by_embed_title(channel, calendar_title)
    if message is None or not message.embeds:
        await interaction.followup.send("Calendar embed not found. Run `/setup_drive_request_calender` first.", ephemeral=True)
        return

    description = message.embeds[0].description or ""

    month_pattern = re.compile(
        rf"(?im)^\s*({re.escape(month)})\s*:\s*(\d+)\s*/\s*(\d+)\s*drives?\s*$"
    )
    month_match = month_pattern.search(description)
    if not month_match:
        await interaction.followup.send(f"Could not find **{month}** in the calendar.", ephemeral=True)
        return

    current_count = int(month_match.group(2))
    month_limit = month_match.group(3)
    if current_count == count:
        await interaction.followup.send(
            f"**{month}** is already set to **{count}/{month_limit}** drives.",
            ephemeral=True,
        )
        return

    updated_description = month_pattern.sub(
        lambda m: f"{m.group(1)}: {count}/{m.group(3)} drives",
        description,
        count=1,
    )

    embed = discord.Embed(
        title=calendar_title,
        description=updated_description,
        color=discord.Color.green()
    )
    embed.set_thumbnail(url=f"{thumbnail}")
    await message.edit(embed=embed)

    log_channel = interaction.guild.get_channel(random_log_channel_id) or client.get_channel(random_log_channel_id)
    if log_channel and hasattr(log_channel, "send"):
        log_embed = discord.Embed(
            title="Drive Count Edited",
            description=(
                f"Edited by: {interaction.user.mention}\n"
                f"Month: **{month}**\n"
                f"New count: **{count}/{MAX_DRIVES_PER_MONTH}**"
            ),
            color=discord.Color.blue(),
        )
        log_embed.set_thumbnail(url=f"{thumbnail}")
        await log_channel.send(embed=log_embed)

    await interaction.followup.send(f"Updated **{month}** to **{count}/{MAX_DRIVES_PER_MONTH}** drives.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Ticket system & Ticket commands
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Ticket button class
class TicketButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Create Ticket", style=discord.ButtonStyle.red, custom_id="ticket_button")
    async def apply_button_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Remove special characters from username for channel name
        import re
        clean_username = re.sub(r'[^a-z0-9_-]', '', interaction.user.name.lower())
        
        # Find the highest number for this user's applications
        counter = 1
        for channel in interaction.guild.text_channels:
            if channel.name.startswith(f"ticket-{clean_username}-") or channel.name.startswith(f"closed-ticket-{clean_username}-"):
                try:
                    num = int(channel.name.split('-')[-1])
                    counter = max(counter, num + 1)
                except ValueError:
                    pass
        
        channel_name = f"ticket-{clean_username}-{counter}"
        
        # Build overwrites dictionary with base permissions
        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True),
            interaction.guild.me: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        }
        
        # Add configured roles if they exist
        for role_id in TICKET_CHANNEL_ROLES_DEFAULT:
            role = interaction.guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)

        channel = await interaction.guild.create_text_channel(
            name=channel_name,
            overwrites=overwrites,
            reason=f"New ticket channel for {interaction.user.name}",
            category=discord.utils.get(interaction.guild.categories, id=ticket_group_id)
        )
        embed = discord.Embed(
            title="Ticket", 
            description=ticket_text.format(member=interaction.user), 
            color=discord.Color.red()
            )
        embed.set_thumbnail(url=f"{thumbnail}")
        view = CloseTicketButton()
        await channel.send(content=', '.join([f"<@&{role_id}>" for role_id in TICKET_CHANNEL_ROLES_DEFAULT if role_id is not None]),embed=embed, view=view)
        await interaction.response.send_message("Ticket process started!", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ticket close button class
class CloseTicketButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red, custom_id="close_ticket_approved")
    async def approve_application_button_callback(self, interaction, button):
        embed = discord.Embed(
            title="are you sure you want to close this ticket?",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed, view=ConfirmCloseTicketButton(), ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Confirm close ticket button class
class ConfirmCloseTicketButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Confirm Close", style=discord.ButtonStyle.danger, custom_id="confirm_close_ticket")
    async def confirm_close_ticket_button_callback(self, interaction, button):
        # Respond to the interaction first
        await interaction.response.send_message("Ticket closed.")
        overwrites={
                interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False)
            }
        await interaction.channel.edit(
            name=f"closed-{interaction.channel.name}",
            reason="Ticket closed",
            overwrites=overwrites,
            category=discord.utils.get(interaction.guild.categories, id=closed_tickets_group_id)
            )
        
        # Delete the confirmation message safely
        try:
            await interaction.message.delete()
        except discord.errors.NotFound:
            pass  # Message was already deleted

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Approve ticket command
@client.tree.command(name="approve_ticket", description="Approves this ticket", guild=GUILD_ID)
async def approve_ticket(interaction: discord.Interaction):
    channel = interaction.channel # get current channel
    if interaction.channel.name.startswith("ticket-"):
        if interaction.user.guild_permissions.administrator or any(role.id in TICKET_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles):
            embed = discord.Embed(
                title="Ticket Approved",
                description="Your ticket has been approved by the staff.",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await interaction.channel.send(embed=embed)
            view = ConfirmCloseTicketButton()
            await interaction.response.send_message("Ticket approved.", view=view, ephemeral=True)
        else:
            await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
            return
    else:
        await interaction.response.send_message("This command can only be used in ticket channels.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Deny ticket command
@client.tree.command(name="deny_ticket", description="Denies this ticket", guild=GUILD_ID)
async def deny_ticket(interaction: discord.Interaction):
    channel = interaction.channel # get current channel
    if interaction.channel.name.startswith("ticket-"):
        if interaction.user.guild_permissions.administrator or any(role.id in TICKET_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles):
            embed = discord.Embed(
                title="Ticket Denied",
                description="Your ticket has been denied by the staff.",
                color=discord.Color.red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await interaction.channel.send(embed=embed)
            view = ConfirmCloseTicketButton()
            await interaction.response.send_message("Ticket denied.", view=view, ephemeral=True)
        else:
            await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
            return
    else:
        await interaction.response.send_message("This command can only be used in ticket channels.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ticket system setup command
@client.tree.command(name="setup_ticket", description="Sets up the ticket system", guild=GUILD_ID)
async def setup_ticket(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        channel = interaction.channel # get current channel
        embed = discord.Embed(
            title="Tickets",
            description="Please click the button below to contact our staff and create a support ticket.",
            color=discord.Color.red()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        view = TicketButton()
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message("Ticket system setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region self role system & self role commands (WORKING)
# --------------------------------------------------------------------------------------------
# region Add role button class
class SelfRoleButton(discord.ui.Button):
    def __init__(self, role_id: int, unique_key: str, style: discord.ButtonStyle, role_label: str | None = None) -> None:
        label = role_label.replace("_", " ").title() if role_label else f"Role {role_id}"
        super().__init__(
            label=label,
            style=style,
            custom_id=f"self_role_button_{unique_key}"
        )
        self.role_id = role_id

    async def callback(self, interaction: discord.Interaction):
        role = interaction.guild.get_role(self.role_id)
        if role is None:
            await interaction.response.send_message("Role not found. Please contact an administrator.", ephemeral=True)
            return
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"Role {role.name} has been removed.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"Role {role.name} has been added.", ephemeral=True)


def get_self_role_button_style(message_index: int) -> discord.ButtonStyle:
    if message_index < len(self_role_button_style):
        style = self_role_button_style[message_index]
        if isinstance(style, discord.ButtonStyle):
            return style
        if isinstance(style, int):
            try:
                return discord.ButtonStyle(style)
            except ValueError:
                pass
    return discord.ButtonStyle.primary


class SelfRoleView(discord.ui.View):
    def __init__(self, role_entries: list, message_index: int, button_style: discord.ButtonStyle):
        super().__init__(timeout=None)  # No timeout for persistent self-role views
        for button_index, role_entry in enumerate(role_entries):
            role_id = role_entry[0]
            role_label = role_entry[1] if len(role_entry) > 1 else None
            if role_id is not None:
                unique_key = f"{message_index}_{button_index}_{role_id}"
                self.add_item(SelfRoleButton(role_id=role_id, unique_key=unique_key, style=button_style, role_label=role_label))
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Self role command
@client.tree.command(name="setup_selfroles", description="Sends Selfroles", guild=GUILD_ID)
async def setup_selfroles(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.defer(ephemeral=True)
        channel = interaction.channel # get current channel
        for message_nr in range(self_role_numbers):
            embed = discord.Embed(
                title=self_role_title[message_nr], 
                description=self_role_description[message_nr], 
                color=self_role_color[message_nr]
            )
            role_entries = self_role_number_layout[message_nr]
            style = get_self_role_button_style(message_nr)
            view = SelfRoleView(role_entries, message_index=message_nr, button_style=style)
            embed.set_thumbnail(url=f"{thumbnail}")
            await channel.send(embed=embed, view=view)
        await interaction.followup.send("Self-role setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Comands
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Moderation commands
# --------------------------------------------------------------------------------------------
# region Timeout
# region timeout user command
@client.tree.command(name="timeout_user", description="Timeouts a user for a specified duration", guild=GUILD_ID)
async def timeout_user(interaction: discord.Interaction, user: discord.Member, duration: str, reason: str = "No reason provided"): # duration as str so we can use s for seconds, m for minutes, h for hours, d for days
    if interaction.user.guild_permissions.administrator or any(role.id in TIMEOUT_PERMISSION for role in interaction.user.roles if role.id is not None):
        try:
            # Convert duration to seconds
            time_multiplier = {"s": 1, "m": 60, "h": 3600, "d": 86400}
            unit = duration[-1]
            if unit not in time_multiplier:
                await interaction.response.send_message("Invalid duration format. Use s, m, h, or d.", ephemeral=True)
                return
            duration_seconds = int(duration[:-1]) * time_multiplier[unit]
            await user.timeout(timedelta(seconds=duration_seconds), reason=reason)
            embed = discord.Embed(
                title="User Timed Out",
                description=f"{user.mention} has been timed out for {duration}. Reason: {reason}",
                color=discord.Color.orange()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(timeout_log_channel_id) or client.get_channel(timeout_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                await chanel.send(embed=embed)
            await interaction.response.send_message(f"{user.mention} has been timed out for {duration}. Reason: {reason}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Failed to timeout {user.mention}. Error: {str(e)}")
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region remove timeout user command
@client.tree.command(name="remove_timeout", description="Removes timeout from a user", guild=GUILD_ID)
async def remove_timeout(interaction: discord.Interaction, user: discord.Member, reason: str = "No reason provided"):
    if interaction.user.guild_permissions.administrator or any(role.id in REMOVE_TIMEOUT_PERMISSION for role in interaction.user.roles if role.id is not None):
        try:
            await user.timeout(None, reason=reason)
            embed = discord.Embed(
                title="User Timeout Removed",
                description=f"Timeout for {user.mention} has been removed. Reason: {reason}",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(timeout_log_channel_id) or client.get_channel(timeout_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                await chanel.send(embed=embed)
            await interaction.response.send_message(f"Timeout for {user.mention} has been removed. Reason: {reason}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Failed to remove timeout from {user.mention}. Error: {str(e)}")
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Warn
# region warn user command
@client.tree.command(name="warn_user", description="Warns a user with a specified reason", guild=GUILD_ID)
async def warn_user(interaction: discord.Interaction, user: discord.Member, reason: str):
    if interaction.user.guild_permissions.administrator or any(role.id in WARN_PERMISSION for role in interaction.user.roles if role.id is not None):
        # getting curent warns of user by looking at the warn log
        curentwarn_nr = 0
        warn_log_channel = interaction.guild.get_channel(warn_log_channel_id) or client.get_channel(warn_log_channel_id)
        if warn_log_channel and hasattr(warn_log_channel, "history"):
            async for message in warn_log_channel.history(limit=100):
               # searching by description with user mention and grapping the last warn number out of title and adding one
                if message.embeds and message.embeds[0].description and user.mention in message.embeds[0].description:
                    title = message.embeds[0].title
                    match = re.search(r'User warn (\d+)', title)
                    if match:
                        warn_number = int(match.group(1))
                        if warn_number > curentwarn_nr:
                            curentwarn_nr = warn_number
        embed = discord.Embed(
            title=f" User warn {curentwarn_nr + 1}",
            description=f"{user.mention} has been warned. Reason: {reason}",
            color=discord.Color.yellow()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        chanel = interaction.guild.get_channel(warn_log_channel_id) or client.get_channel(warn_log_channel_id)
        if chanel and hasattr(chanel, "send"):
            await chanel.send(embed=embed)
        await interaction.response.send_message(f"{user.mention} has been warned. Reason: {reason}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region remove warn user command (finding the warn number of the user and adding removed to the title if found)
@client.tree.command(name="remove_warn", description="Removes a warn from a user", guild=GUILD_ID)
async def remove_warn(interaction: discord.Interaction, user: discord.Member, warn_number: int):
    if interaction.user.guild_permissions.administrator or any(role.id in REMOVE_WARN_PERMISSION for role in interaction.user.roles if role.id is not None):
        warn_log_channel = interaction.guild.get_channel(warn_log_channel_id) or client.get_channel(warn_log_channel_id)
        if warn_log_channel and hasattr(warn_log_channel, "history"):
            async for message in warn_log_channel.history(limit=100):
                if message.embeds and message.embeds[0].description and user.mention in message.embeds[0].description:
                    title = message.embeds[0].title
                    match = re.search(r'User warn (\d+)', title)
                    if match and int(match.group(1)) == warn_number:
                        try:
                            new_title = f"{title} (Removed)"
                            embed = message.embeds[0]
                            embed.title = new_title
                            await message.edit(embed=embed)
                            await interaction.response.send_message(f"Warn {warn_number} for {user.mention} has been removed.", ephemeral=True)
                            return
                        except Exception as e:
                            await interaction.response.send_message(f"Failed to remove warn {warn_number} from {user.mention}. Error: {str(e)}", ephemeral=True)
                            return
        await interaction.response.send_message(f"Warn {warn_number} for {user.mention} not found.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Kick user command
@client.tree.command(name="kick_user", description="Kicks a user from the server", guild=GUILD_ID)
async def kick_user(interaction: discord.Interaction, user: discord.Member, reason: str = "No reason provided"):
    if interaction.user.guild_permissions.administrator or any(role.id in KICK_PERMISSION for role in interaction.user.roles if role.id is not None):
        try:
            await user.kick(reason=reason)
            embed = discord.Embed(
                title="User Kicked",
                description=f"{user.mention} has been kicked from the server. Reason: {reason}",
                color=discord.Color.orange()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(kick_log_channel_id) or client.get_channel(kick_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                await chanel.send(embed=embed)
            await interaction.response.send_message(f"{user.mention} has been kicked from the server. Reason: {reason}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Failed to kick {user.mention}. Error: {str(e)}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Bans
# region Unban button
class UnbanButton(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label="Unban User", style=discord.ButtonStyle.green, custom_id="unban_user_button")
    # grapping user id from the description of the embed and unbanning the user when the button is clicked
    async def unban_user_button_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.message is None or not interaction.message.embeds:
            await interaction.response.send_message("No embed found on this message.", ephemeral=True)
            return
        description = interaction.message.embeds[0].description or ""
        user_id_match = re.search(r'<@!?(\d+)>', description)
        if user_id_match:
            user_id = int(user_id_match.group(1))
            # catching if he is already unbanned
            try:
                await interaction.guild.fetch_ban(discord.Object(id=user_id))
            except discord.NotFound:
                await interaction.response.send_message(f"User <@{user_id}> is not currently banned.", ephemeral=True)
                if interaction.message.embeds:
                    embed = interaction.message.embeds[0]
                    if "Unbanned" not in embed.title:
                        embed.title += " - Unbanned"
                        embed.color = discord.Color.green()
                        await interaction.message.edit(embed=embed)
                return
            try:
                await interaction.guild.unban(discord.Object(id=user_id), reason=f"Unbanned by {interaction.user.name} via unban button")
                # editing the embed to add unbanned at the end of the title and changing the color to green
                embed = interaction.message.embeds[0]
                embed.title += " - Unbanned"
                embed.color = discord.Color.green()
                await interaction.message.edit(embed=embed)
                await interaction.response.send_message(f"User <@{user_id}> has been unbanned.", ephemeral=True)
            except Exception as e:
                await interaction.response.send_message(f"Failed to unban user <@{user_id}>. Error: {str(e)}", ephemeral=True)
        else:
            await interaction.response.send_message("Could not find user ID in the embed description.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ban command
@client.tree.command(name="ban_user", description="Bans a user from the server", guild=GUILD_ID)
async def ban_user(interaction: discord.Interaction, user: discord.Member, reason: str = "No reason provided"):
    if interaction.user.guild_permissions.administrator or any(role.id in BAN_PERMISSION for role in interaction.user.roles if role.id is not None):
        try:
            await user.ban(reason=reason, delete_message_days=0)
            embed = discord.Embed(
                title="User Banned",
                description=f"{user.mention} has been banned from the server.\nUser ID: {user.id}\nReason: {reason}",
                color=discord.Color.dark_red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(ban_log_channel_id) or client.get_channel(ban_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                view=UnbanButton()
                await chanel.send(embed=embed, view=view)
            await interaction.response.send_message(f"{user.mention} has been banned from the server. Reason: {reason}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Failed to ban {user.mention}. Error: {str(e)}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region tempban command (max 2 weeks because of safety)
@client.tree.command(name="temp_ban_user", description="Temporarily bans a user from the server for a specified duration", guild=GUILD_ID)
async def temp_ban_user(interaction: discord.Interaction, user: discord.Member, duration: str, reason: str = "No reason provided"):
    if interaction.user.guild_permissions.administrator or any(role.id in TEMP_BAN_UPTO_2_WEEKS_PERMISSION for role in interaction.user.roles if role.id is not None):
        try:
            # Convert duration to seconds
            time_multiplier = {"s": 1, "m": 60, "h": 3600, "d": 86400}
            unit = duration[-1]
            if unit not in time_multiplier:
                await interaction.response.send_message("Invalid duration format. Use s, m, h, or d.", ephemeral=True)
                return
            duration_seconds = int(duration[:-1]) * time_multiplier[unit]
            if duration_seconds > 1209600:  # 2 weeks in seconds
                await interaction.response.send_message("Duration exceeds maximum of 2 weeks.", ephemeral=True)
                return
            await user.ban(reason=reason)
            unban_unix = int(time.time() + duration_seconds)
            embed = discord.Embed(
                title="User Temporarily Banned",
                description=(
                    f"{user.mention} has been temporarily banned from the server for {duration}.\n"
                    f"User ID: {user.id}\n"
                    f"Reason: {reason}\n"
                    f"(till <t:{unban_unix}:R>)"
                ),
                color=discord.Color.dark_red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(ban_log_channel_id) or client.get_channel(ban_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                view=UnbanButton()
                await chanel.send(embed=embed, view=view)
            await interaction.response.send_message(
                f"{user.mention} has been temporarily banned from the server for {duration}.\n"
                f"Reason: {reason}\n"
                f"(till <t:{unban_unix}:R>)",
                ephemeral=True
            )
            # Schedule unban after the specified duration
            async def unban_after_duration():
                await asyncio.sleep(duration_seconds)
                try:
                    await interaction.guild.unban(discord.Object(id=user.id), reason=f"Temporary ban expired for {user.name}")
                    # Optionally log the unban action here
                except Exception as e:
                    print(f"Failed to unban user {user.name} after temporary ban. Error: {str(e)}")

            asyncio.create_task(unban_after_duration())
        except Exception as e:
            await interaction.response.send_message(f"Failed to temporarily ban {user.mention}. Error: {str(e)}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region set tempunbans on startup (in case the bot goes offline while there are tempbans active)
def set_temp_unbans_on_startup():
    if TEMP_BAN_UPTO_2_WEEKS_PERMISSION is None:
        return
    guild_id = GUILD_ID.id if hasattr(GUILD_ID, "id") else GUILD_ID
    guild = client.get_guild(guild_id)
    if guild is None:
        print("Guild not found. Cannot set temp unbans on startup.")
        return
    ban_log_channel = guild.get_channel(ban_log_channel_id) or client.get_channel(ban_log_channel_id)
    if ban_log_channel and hasattr(ban_log_channel, "history"):
        async def process_ban_logs():
            async for message in ban_log_channel.history(limit=300):
                if not message.embeds:
                    continue

                title = (message.embeds[0].title or "").strip()
                if title != "User Temporarily Banned":
                    continue

                description = message.embeds[0].description or ""
                user_id_match = re.search(r'User ID: (\d+)', description)
                if not user_id_match:
                    user_id_match = re.search(r'<@!?(\d+)>', description)
                if user_id_match:
                    user_id = int(user_id_match.group(1))
                    time_match = re.search(r'till <t:(\d+):R>', description)
                    if time_match:
                        unban_time = int(time_match.group(1))
                        current_time = int(time.time())
                        async def perform_unban(target_user_id: int, source_message: discord.Message):
                            # catching if he is already unbanned
                            try:
                                await guild.fetch_ban(discord.Object(id=target_user_id))
                            except discord.NotFound:
                                print(f"User ID {target_user_id} is not currently banned. Skipping unban.")
                                return
                            try:
                                await guild.unban(discord.Object(id=target_user_id), reason=f"Temporary ban expired for user ID {target_user_id}")
                                if source_message.embeds:
                                    embed = source_message.embeds[0]
                                    if embed.title and "Unbanned" not in embed.title:
                                        embed.title += " - Unbanned"
                                        embed.color = discord.Color.green()
                                        await source_message.edit(embed=embed)
                            except Exception as e:
                                print(f"Failed to unban user ID {target_user_id} after temporary ban. Error: {str(e)}")

                        if unban_time <= current_time:
                            await perform_unban(user_id, message)
                        else:
                            duration_seconds = unban_time - current_time
                            async def unban_after_duration(target_user_id: int, wait_seconds: int, source_message: discord.Message):
                                await asyncio.sleep(wait_seconds)
                                await perform_unban(target_user_id, source_message)
                            asyncio.create_task(unban_after_duration(user_id, duration_seconds, message))
        asyncio.create_task(process_ban_logs())
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region purges
# main purge command
@client.tree.command(name="purge_messages", description="Purges messages after a message ID with optional filters", guild=GUILD_ID)
@app_commands.describe(
    message_id="Message ID or message link to purge after",
    channel="Channel to purge in. Defaults to the current channel",
    only_user="Only purge messages from this user",
    include_bot_messages="Also delete this bot's own messages",
    cancel_filter="Admin only: include messages from roles normally ignored by purge",
)
async def purge_messages(
    interaction: discord.Interaction,
    message_id: str,
    channel: discord.TextChannel | None = None,
    only_user: discord.Member | None = None,
    include_bot_messages: bool = False,
    cancel_filter: bool = False,
):
    is_unrestricted = interaction.user.guild_permissions.administrator or any(
        role.id in MESSAGE_PURGE_NO_RESTRICTIONS_PERMISSIONS
        for role in interaction.user.roles
        if role.id is not None
    )
    is_restricted = any(
        role.id in MESSAGE_PURGE_RESTRICTED_PERMISSIONS
        for role in interaction.user.roles
        if role.id is not None
    )

    if not is_unrestricted and not is_restricted:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

    if cancel_filter and not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "Only administrators can use cancel_filter.",
            ephemeral=True,
        )
        return

    await interaction.response.defer(ephemeral=True)
    target_channel = channel if channel is not None else interaction.channel

    if not isinstance(target_channel, discord.TextChannel):
        await interaction.followup.send("Please provide a text channel, or run this command in a text channel.", ephemeral=True)
        return

    message_id_text = message_id.strip()
    if "/" in message_id_text:
        message_id_text = message_id_text.rstrip("/").split("/")[-1]

    if not message_id_text.isdigit():
        await interaction.followup.send("Please provide a valid message ID or message link.", ephemeral=True)
        return

    target_message_id = int(message_id_text)

    try:
        target_message = await target_channel.fetch_message(target_message_id)
    except discord.NotFound:
        await interaction.followup.send(f"Message ID {target_message_id} was not found in {target_channel.mention}.", ephemeral=True)
        return
    except Exception as e:
        await interaction.followup.send(f"Failed to fetch message ID {target_message_id}. Error: {str(e)}", ephemeral=True)
        return

    ignored_role_ids = {
        role_id for role_id in MESSAGE_PURGE_ROLES_TO_IGNORE_WHEN_PURGING if role_id is not None
    }
    restricted_cutoff = discord.utils.utcnow() - timedelta(days=1)
    messages_to_delete: list[discord.Message] = []

    async for message in target_channel.history(limit=None, after=target_message):
        if client.user is not None and message.author.id == client.user.id and not include_bot_messages:
            continue

        if only_user is not None and message.author.id != only_user.id:
            continue

        author_roles = getattr(message.author, "roles", [])
        if not cancel_filter and any(role.id in ignored_role_ids for role in author_roles if role.id is not None):
            continue

        messages_to_delete.append(message)

    if not messages_to_delete:
        await interaction.followup.send("No messages matched the selected purge filters.", ephemeral=True)
        return

    if not is_unrestricted:
        has_old_message = any(message.created_at < restricted_cutoff for message in messages_to_delete)
        if has_old_message:
            await interaction.followup.send(
                "You cannot purge this selection because at least one matching message is older than 1 day.",
                ephemeral=True,
            )
            return

    deleted_count = 0
    for message in messages_to_delete:
        try:
            await message.delete()
            deleted_count += 1
        except discord.NotFound:
            continue
        except Exception as e:
            await interaction.followup.send(
                f"Stopped after deleting {deleted_count} messages. Failed on message {message.id}: {str(e)}",
                ephemeral=True,
            )
            return

    scope_text = f" from {only_user.mention}" if only_user is not None else ""
    bot_text = " including bot messages" if include_bot_messages else ""
    cancel_filter_text = " with ignored-role filter canceled" if cancel_filter else ""

    purge_log_channel = interaction.guild.get_channel(purge_log_channel_id) or client.get_channel(purge_log_channel_id)
    if purge_log_channel and hasattr(purge_log_channel, "send"):
        permission_scope = "No restrictions" if is_unrestricted else "Restricted to 1 day"
        filter_user_text = only_user.mention if only_user is not None else "All users"
        log_embed = discord.Embed(
            title="Messages Purged",
            description=(
                f"Moderator: {interaction.user.mention}\n"
                f"Channel: {target_channel.mention}\n"
                f"After message ID: `{target_message_id}`\n"
                f"Deleted messages: {deleted_count}\n"
                f"User filter: {filter_user_text}\n"
                f"Include bot messages: {'Yes' if include_bot_messages else 'No'}\n"
                f"Cancel ignored-role filter: {'Yes' if cancel_filter else 'No'}\n"
                f"Permission scope: {permission_scope}"
            ),
            color=discord.Color.orange(),
        )
        log_embed.set_thumbnail(url=f"{thumbnail}")
        await purge_log_channel.send(embed=log_embed)

    await interaction.followup.send(
        f"Purged {deleted_count} messages in {target_channel.mention} after message ID {target_message_id}{scope_text}{bot_text}{cancel_filter_text}.",
        ephemeral=True,
    )
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Admin commands for bot reload or restart
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Reload config command
@client.tree.command(name="reload_config", description="Reloads the configuration file", guild=GUILD_ID)
async def reload_configuration(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.defer(ephemeral=True)
        reload_config()
        await interaction.followup.send("Configuration reloaded.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Restart bot command
@client.tree.command(name="restart_bot", description="Restarts the bot", guild=GUILD_ID)
async def restart_bot_command(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Restarting bot...", ephemeral=True)
        await restart_bot()
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region custom messag send with color and title selection command via ! comand
"""
First line comand + title
second line color in hex code
third line the chanel it should post in (optional, if not provided it will post in the same chanel) (chanel as id or mention)
fourth line roles to ping outside of the embed (optional)
fifth line thumbnail selection (optional(options: Default, Default-text, Bot, Event-Team, Media-Team))
sixth line message content
attachments = attachments in embed (optional) (if multiple attachments new embed for each one)
"""
head_roles_pluss = [role_id for role_id in HEAD_ROLES_PLUSS_IDS if role_id is not None]


def format_embed_edit_preview(embed: discord.Embed) -> str:
    color_value = f"#{embed.color.value:06X}" if embed.color is not None else "#000000"
    title_text = embed.title or "(empty)"
    description_text = embed.description or "(empty)"
    footer_text = embed.footer.text if getattr(embed.footer, "text", None) else "(empty)"
    thumbnail_url = getattr(embed.thumbnail, "url", None) or "(none)"
    image_url = getattr(embed.image, "url", None) or "(none)"

    if len(description_text) > 800:
        description_text = description_text[:800] + "..."

    return (
        "Current embed values:\n"
        f"Title: {title_text}\n"
        f"Description: {description_text}\n"
        f"Color: {color_value}\n"
        f"Thumbnail: {thumbnail_url}\n"
        f"Image: {image_url}\n"
        f"Footer: {footer_text}"
    )


@client.command(name="edit_embed")
async def edit_embed(ctx, message_ref: str = None, channel_ref: str = None):
    # Permissions: administrator or configured head roles.
    if not ctx.author.guild_permissions.administrator:
        if not any(role.id in head_roles_pluss for role in ctx.author.roles):
            await ctx.send("You do not have permission to use this command.")
            return

    if message_ref is None:
        await ctx.send(
            "Usage: `!edit_embed <message-id or message-link> [channel-id or #channel]`\n"
            "Then reply with edit commands, one per message:\n"
            "`title <text|none>`\n"
            "`description <text|none>`\n"
            "`color <#RRGGBB>`\n"
            "`thumbnail <url|none>`\n"
            "`image <url|none>`\n"
            "`footer <text|none>`\n"
            "`done` to save, `cancel` to stop.\n\n"
            "Examples:\n"
            "`!edit_embed 123456789012345678`\n"
            "`!edit_embed 123456789012345678 #announcements`\n"
            "`title Updated Announcement`\n"
            "`description New details here`\n"
            "`color #00AEEF`\n"
            "`done`"
        )
        return

    target_channel = ctx.channel
    target_message_id = None
    ref_text = message_ref.strip()

    if "/" in ref_text:
        parts = ref_text.rstrip("/").split("/")
        if len(parts) < 2 or not parts[-1].isdigit() or not parts[-2].isdigit():
            await ctx.send("Invalid message link. Please provide a valid Discord message link.")
            return
        target_channel_id = int(parts[-2])
        target_message_id = int(parts[-1])
        target_channel = ctx.guild.get_channel(target_channel_id) or client.get_channel(target_channel_id)
    else:
        if not ref_text.isdigit():
            await ctx.send("Invalid message ID. Please provide a numeric message ID.")
            return
        target_message_id = int(ref_text)

        if channel_ref is not None:
            channel_text = channel_ref.strip()
            channel_match = re.match(r"^<#(\d+)>$", channel_text) or re.match(r"^(\d{17,20})$", channel_text)
            if not channel_match:
                await ctx.send("Invalid channel. Please provide a channel mention like `#announcements` or a numeric channel ID.")
                return
            target_channel_id = int(channel_match.group(1))
            target_channel = ctx.guild.get_channel(target_channel_id) or client.get_channel(target_channel_id)

    if target_channel is None or not hasattr(target_channel, "fetch_message"):
        await ctx.send("Could not resolve the channel for that message.")
        return

    try:
        target_message = await target_channel.fetch_message(target_message_id)
    except discord.NotFound:
        await ctx.send("Message not found. Please check the ID/link and try again.")
        return
    except Exception as e:
        await ctx.send(f"Failed to fetch message. Error: {str(e)}")
        return

    if client.user is not None and target_message.author.id != client.user.id:
        await ctx.send("I can only edit embeds on messages sent by this bot.")
        return

    if not target_message.embeds:
        await ctx.send("That message has no embeds to edit.")
        return

    working_embed = discord.Embed.from_dict(target_message.embeds[0].to_dict())
    await ctx.send(
        f"Loaded embed from message `{target_message.id}` in {target_channel.mention}.\n"
        f"{format_embed_edit_preview(working_embed)}\n\n"
        "Send an edit command now (`done` to save, `cancel` to stop)."
    )

    def check(message: discord.Message) -> bool:
        return message.author.id == ctx.author.id and message.channel.id == ctx.channel.id

    while True:
        try:
            reply = await client.wait_for("message", timeout=300, check=check)
        except asyncio.TimeoutError:
            await ctx.send("Edit session timed out. Run `!edit_embed` again if needed.")
            return

        content = reply.content.strip()
        if not content:
            continue

        if content.lower() == "cancel":
            await ctx.send("Edit session canceled.")
            return

        if content.lower() == "done":
            try:
                updated_embeds = list(target_message.embeds)
                updated_embeds[0] = working_embed
                await target_message.edit(embeds=updated_embeds)
                await ctx.send("Embed updated successfully.")
            except Exception as e:
                await ctx.send(f"Failed to update embed. Error: {str(e)}")
            return

        command, _, value = content.partition(" ")
        command = command.lower()
        value = value.strip()

        if command in {"title", "description", "color", "thumbnail", "image", "footer"} and not value:
            await ctx.send(f"Please provide a value for `{command}`.")
            continue

        try:
            if command == "title":
                working_embed.title = None if value.lower() == "none" else value[:256]
            elif command == "description":
                working_embed.description = None if value.lower() == "none" else value[:4096]
            elif command == "color":
                if not re.match(r"^#?[0-9A-Fa-f]{6}$", value):
                    await ctx.send("Invalid color format. Use `#RRGGBB`.")
                    continue
                working_embed.color = discord.Color(int(value.lstrip("#"), 16))
            elif command == "thumbnail":
                if value.lower() == "none":
                    working_embed.set_thumbnail(url=None)
                else:
                    working_embed.set_thumbnail(url=value)
            elif command == "image":
                if value.lower() == "none":
                    working_embed.set_image(url=None)
                else:
                    working_embed.set_image(url=value)
            elif command == "footer":
                if value.lower() == "none":
                    working_embed.remove_footer()
                else:
                    working_embed.set_footer(text=value[:2048])
            else:
                await ctx.send(
                    "Unknown command. Use one of: `title`, `description`, `color`, `thumbnail`, `image`, `footer`, `done`, `cancel`."
                )
                continue
        except Exception as e:
            await ctx.send(f"Failed to apply edit. Error: {str(e)}")
            continue

        await ctx.send(format_embed_edit_preview(working_embed))


@client.command(name="send_message")
async def send_custom_message(ctx, *, message_content: str = None):
    # Check permissions: administrator or a head role
    if not ctx.author.guild_permissions.administrator:
        if not any(role.id in head_roles_pluss for role in ctx.author.roles):
            await ctx.send("You do not have permission to use this command.")
            return
    if message_content is None:
        await ctx.send(
            "**Usage:**\n"
            "`!send_message <title>\n"
            "<#hexcolor>\n"
            "[#channel or channel-id] (optional)\n"
            "[@Role1 @Role2] (optional)\n"
            "[thumbnail-name] (optional: default, default-text, bot, event-team, media-team) [IMPORTANT: leave an empty line if not needed]\n"
            "<message content>`\n\n"
            "**Example:**\n"
            "`!send_message Announcement\n#FF5733\n<#1234567890>\n@Role1 @Role2\ndefault\nThis is an important announcement!`",
        )
        return
    lines = message_content.split("\n")
    if len(lines) < 2:
        await ctx.send("Invalid message format. Please provide at least a title and color.")
        return
    title = lines[0].strip()
    color_line = lines[1].strip()
    # Validate title
    if not title:
        await ctx.send("Please provide a title on the first line.")
        return
    if re.match(r'^#?[0-9A-Fa-f]{6}$', title):
        await ctx.send("It looks like you put a color where the title should be. Please provide a title on the first line.")
        return
    # Validate color
    if not re.match(r'^#?[0-9A-Fa-f]{6}$', color_line):
        await ctx.send("Invalid color format. Please provide a hex color code like `#FF5733`.")
        return
    color = int(color_line.lstrip('#'), 16)

    idx = 2

    # Detect optional channel on line idx (channel mention <#ID> or raw snowflake ID)
    target_channel = ctx.channel
    if idx < len(lines):
        ch_line = lines[idx].strip()
        ch_match = re.match(r'^<#(\d+)>$', ch_line) or re.match(r'^(\d{17,20})$', ch_line)
        if ch_match:
            channel_id = int(ch_match.group(1))
            resolved = ctx.guild.get_channel(channel_id) or client.get_channel(channel_id)
            if resolved is not None and hasattr(resolved, "send"):
                target_channel = resolved
            idx += 1  # Always advance when a channel ID pattern is detected

    # Detect optional roles on line idx (lines containing role mentions or deliberately empty)
    role_content = ""
    if idx < len(lines):
        role_line = lines[idx].strip()
        # Check if this line contains @ (role mention) or is empty
        if '@' in role_line or role_line == "":
            role_content = role_line
            idx += 1

    # Detect optional thumbnail on line idx
    thumbnail_url = thumbnail  # Default thumbnail
    if idx < len(lines):
        thumb_line = lines[idx].strip().lower()
        if thumb_line == "default":
            thumbnail_url = thumbnail
            idx += 1
        elif thumb_line == "default-text":
            thumbnail_url = thumbnail_text
            idx += 1
        elif thumb_line == "bot":
            thumbnail_url = thumbnail_Bot
            idx += 1
        elif thumb_line == "event-team":
            thumbnail_url = thumbnail_Event_Team
            idx += 1
        elif thumb_line == "media-team":
            thumbnail_url = thumbnail_Media_Team
            idx += 1
        elif thumb_line == "":
            # Empty line - skip to next
            idx += 1
        else:
            await ctx.send("Invalid thumbnail selection. Valid options are: Default, Default-text, Bot, Event-Team, Media-Team.")
            return

    # Remaining lines are the message content
    message_content_line = "\n".join(lines[idx:]).strip()

    # Prepare all attachments BEFORE deleting the message, so CDN URLs are still valid
    prepared_files = []
    for attachment in ctx.message.attachments:
        try:
            file_obj = await attachment.to_file()
            is_image_type = attachment.content_type is not None and attachment.content_type.startswith("image/")
            is_image_name = attachment.filename.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"))
            prepared_files.append((file_obj, is_image_type or is_image_name))
        except Exception as e:
            print(f"Failed to prepare attachment {attachment.filename}. Error: {e}")

    if target_channel.id == ctx.channel.id:
        await ctx.message.delete()

    if not prepared_files:
        embed = discord.Embed(title=title, description=message_content_line, color=color)
        embed.set_thumbnail(url=f"{thumbnail_url}")
        await target_channel.send(content=role_content, embed=embed)
    else:
        # One embed per attachment; only the first gets title, description, and thumbnail
        for i, (file_obj, is_image) in enumerate(prepared_files):
            if i == 0:
                embed = discord.Embed(title=title, description=message_content_line, color=color)
                embed.set_thumbnail(url=f"{thumbnail_url}")
            else:
                embed = discord.Embed(color=color)
            if is_image:
                embed.set_image(url=f"attachment://{file_obj.filename}")
            send_content = role_content if i == 0 else ""
            await target_channel.send(content=send_content, embed=embed, file=file_obj)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Events and other event related logic
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region join event
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Join message
@client.event
async def on_member_join(member):
    print(f'{member} has joined the server.')
    channel = client.get_channel(welcome_channel_id)
    embed = discord.Embed(
        title="Welcome", 
        description=welcome_message.format(member=member),
        color=discord.Color.green()
        )
    embed.add_field(
        name= "Information for you",
        value=extra_info_welcome,
        inline=False
          )
    embed.set_thumbnail(url=f"{thumbnail}")
    if channel and hasattr(channel, "send"):
        await channel.send(embed=embed)

    if driver_role_id is not None:
        role = member.guild.get_role(driver_role_id)
        if role is None:
            print(f"Default driver role {driver_role_id} not found.")
            return

        # Retry transient API failures (e.g. 503) a few times on join.
        for attempt in range(1, 4):
            try:
                await member.add_roles(role, reason="Auto-assign default driver role on join")
                break
            except discord.errors.Forbidden:
                print("Missing permissions to assign default driver role.")
                break
            except discord.errors.HTTPException as e:
                if getattr(e, "status", None) in {500, 502, 503, 504} and attempt < 3:
                    await asyncio.sleep(attempt * 2)
                    continue
                print(f"Failed to assign default driver role to {member}. Error: {e}")
                break
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region unban log
@client.event
async def on_unban():
    embed = discord.Embed(
        title="User Unbanned",
        description=f"A user has been unbanned from the server.",
        color=discord.Color.green()
    )
    embed.set_thumbnail(url=f"{thumbnail}")
    chanel = client.get_channel(ban_log_channel_id) or client.get_channel(ban_log_channel_id)
    if chanel and hasattr(chanel, "send"):
        await chanel.send(embed=embed)
# --------------------------------------------------------------------------------------------
# endregion 
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Pic of the month system
# region auto add emojy on message send in 
@client.event
async def on_message(message):
    if message.author == client.user:
        return  # Ignore messages from the bot itself
    
    # cheing if pic of the month chanel
    if message.channel.id == pic_of_the_month_channel_id:
        # cheing if message hase an attachment
        if message.attachments:
            # adding reaction to the message
            try:
                await message.add_reaction("👍")
                await message.add_reaction("👎")
            except Exception as e:
                print(f"Failed to add reactions to message {message.id} in pic of the month channel. Error: {str(e)}")
    
    # Process text commands (like !send_message)
    await client.process_commands(message)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region getting the top pics of the month and posting them in the chanel with the crown reaction for the winner
@client.tree.command(name="get_potm", description=f"Gets picture of the month based on tiers max {max_pic_of_the_month} pics", guild=GUILD_ID)
async def get_top_pics(interaction: discord.Interaction):
    async def send_ephemeral(content: str):
        if interaction.response.is_done():
            await interaction.followup.send(content, ephemeral=True)
        else:
            await interaction.response.send_message(content, ephemeral=True)

    try:
        if not (interaction.user.guild_permissions.administrator or any(role.id in HEAD_ROLES_PLUSS_IDS for role in interaction.user.roles if role.id is not None)):
            await send_ephemeral("You do not have permission to use this command.")
            return

        # Defer immediately so long processing does not expire the interaction token.
        await interaction.response.defer(ephemeral=True)

        channel = client.get_channel(pic_of_the_month_channel_id)
        if channel and hasattr(channel, "history"):
            messages = []
            curent_month = time.localtime().tm_mon
            # setting limit for only curent month
            async for message in channel.history(limit=100):
                if message.created_at.month != curent_month:
                    continue
                if message.attachments:
                    # Remove any previous bot crown reaction before recalculating winners.
                    crown_removed = False
                    for reaction in message.reactions:
                        if str(reaction.emoji) == "👑" and reaction.me and client.user is not None:
                            try:
                                await reaction.remove(client.user)
                                crown_removed = True
                            except Exception as e:
                                print(f"Failed to remove crown reaction from message {message.id}. Error: {str(e)}")
                            break

                    if crown_removed:
                        # Refresh reaction cache after crown removal so score reads are up to date.
                        try:
                            message = await channel.fetch_message(message.id)
                        except Exception:
                            pass

                    thumbs_up = 0
                    thumbs_down = 0
                    for reaction in message.reactions:
                        if str(reaction.emoji) == "👍":
                            thumbs_up = reaction.count - 1 if reaction.me else reaction.count
                        elif str(reaction.emoji) == "👎":
                            thumbs_down = reaction.count - 1 if reaction.me else reaction.count
                    messages.append((message, thumbs_up, thumbs_down))

            if not messages:
                await interaction.followup.send("No pictures found in the configured channel.", ephemeral=True)
                return

            chanel = interaction.channel
            # sorting by the most thumbs up and least thumbs down
            messages.sort(key=lambda x: (x[1], -x[2]), reverse=True)

            # Tier 1 always included in full (all entries sharing the best score)
            best_score = (messages[0][1], -messages[0][2])
            top_messages = [m for m in messages if (m[1], -m[2]) == best_score]

            # Add tier 2 only if it won't push the total over max_pic_of_the_month
            tier2_candidates = [m for m in messages if (m[1], -m[2]) != best_score]
            if tier2_candidates:
                tier2_score = (tier2_candidates[0][1], -tier2_candidates[0][2])
                tier2 = [m for m in tier2_candidates if (m[1], -m[2]) == tier2_score]
                if len(top_messages) + len(tier2) <= max_pic_of_the_month:
                    top_messages.extend(tier2)

                    # Add tier 3 only if it won't push the total over max_pic_of_the_month
                    tier3_candidates = [m for m in tier2_candidates if (m[1], -m[2]) != tier2_score]
                    if tier3_candidates:
                        tier3_score = (tier3_candidates[0][1], -tier3_candidates[0][2])
                        tier3 = [m for m in tier3_candidates if (m[1], -m[2]) == tier3_score]
                        if len(top_messages) + len(tier3) <= max_pic_of_the_month:
                            top_messages.extend(tier3)

                        else:
                            print(f"Tier 3 was not included because it would exceed the max of {max_pic_of_the_month} pics by {len(top_messages) + len(tier3) - max_pic_of_the_month}")

                else:
                    print(f"Tier 2 was not included because it would exceed the max of {max_pic_of_the_month} pics by {len(top_messages) + len(tier2) - max_pic_of_the_month}")

            embed = discord.Embed(
                title="Top Pics of the Month",
                description="Here are the top pics of the month based on reactions:",
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await chanel.send(embed=embed)
            # add the ranked pictures as embeds
            previous_score = None
            current_rank = 0
            score_counts = {}
            for _, up_votes, down_votes in top_messages:
                score_key = (up_votes, -down_votes)
                score_counts[score_key] = score_counts.get(score_key, 0) + 1
            for i, (message, thumbs_up, thumbs_down) in enumerate(top_messages, start=1):
                score = (thumbs_up, -thumbs_down)
                if score != previous_score:
                    current_rank += 1
                    previous_score = score

                rank_title = f"Rank {current_rank}"
                if score_counts.get(score, 0) > 1:
                    rank_title = f"Rank {current_rank} (Tie)"

                if score == best_score and len(message.attachments) > 1:
                    attachment_url = random.choice(message.attachments).url
                else:
                    attachment_url = message.attachments[0].url
                embed = discord.Embed(
                    title=rank_title,
                    description=(
                        f"Submitted by: {message.author.mention}\n"
                        f"👍 {thumbs_up} | 👎 {thumbs_down}\n"
                        f"[View Original Message]({message.jump_url})"
                    )
                )
                embed.set_image(url=attachment_url)
                embed.set_thumbnail(url=f"{thumbnail}")
                await chanel.send(embed=embed)
                if score == best_score:
                    try:
                        await message.add_reaction("👑")
                    except Exception as e:
                        print(f"Failed to add crown reaction to message {message.id}. Error: {str(e)}")

            await interaction.followup.send("Top pics posted.", ephemeral=True)
        else:
            await interaction.followup.send("Pic of the month channel was not found.", ephemeral=True)
    except Exception as e:
        await send_ephemeral(f"An error occurred while fetching top pics: {str(e)}")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region update every thumbnail to default (in case of error or change)
@client.tree.command(name="reset_thumbnails", description="Resets bot embed thumbnails (optionally in one channel)", guild=GUILD_ID)
@app_commands.describe(channel="Optional: only reset in this channel")
async def reset_thumbnails(interaction: discord.Interaction, channel: discord.TextChannel | None = None):
    start_time = time.perf_counter()

    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    if interaction.guild is None:
        await interaction.followup.send("This command can only be used in a server.", ephemeral=True)
        return

    if not thumbnail:
        await interaction.followup.send("Default thumbnail is not configured.", ephemeral=True)
        return

    scope_hint = f"in #{channel.name}" if channel is not None else "across all text channels"
    progress_message = await interaction.followup.send(
        f"Scanning {scope_hint}... this may take a while.",
        ephemeral=True,
        wait=True,
    )

    updated_messages = 0
    updated_embeds = 0
    scanned_bot_messages = 0
    skipped_channels = 0
    edit_errors = 0
    channel_stats: dict[int, dict[str, int | str]] = {}
    error_details: list[str] = []

    target_channels = [channel] if channel is not None else interaction.guild.text_channels

    for target_channel in target_channels:
        if not isinstance(target_channel, discord.TextChannel):
            skipped_channels += 1
            continue
        if not hasattr(target_channel, "history"):
            continue

        channel_stats[target_channel.id] = {
            "name": target_channel.name,
            "updated_messages": 0,
            "updated_embeds": 0,
        }

        try:
            async for message in target_channel.history(limit=None):
                if client.user is None or message.author.id != client.user.id:
                    continue
                if not message.embeds:
                    continue

                scanned_bot_messages += 1
                new_embeds = []
                message_changed = False

                for existing_embed in message.embeds:
                    embed_dict = existing_embed.to_dict()
                    existing_thumbnail = embed_dict.get("thumbnail", {})
                    existing_url = existing_thumbnail.get("url") if isinstance(existing_thumbnail, dict) else None

                    if existing_url != thumbnail:
                        embed_dict["thumbnail"] = {"url": thumbnail}
                        message_changed = True

                    new_embeds.append(discord.Embed.from_dict(embed_dict))

                if message_changed:
                    try:
                        await message.edit(embeds=new_embeds)
                        updated_messages += 1
                        updated_embeds += len(new_embeds)
                        channel_stats[target_channel.id]["updated_messages"] += 1
                        channel_stats[target_channel.id]["updated_embeds"] += len(new_embeds)
                    except Exception as e:
                        edit_errors += 1
                        error_details.append(f"Edit failed in #{target_channel.name} on message {message.id}: {e}")
                        print(f"Failed to edit message {message.id} in #{target_channel.name}. Error: {e}")
        except discord.Forbidden:
            skipped_channels += 1
            error_details.append(f"Missing permissions to read #{target_channel.name}.")
        except Exception as e:
            skipped_channels += 1
            error_details.append(f"History read failed in #{target_channel.name}: {e}")
            print(f"Failed to read history for #{target_channel.name}. Error: {e}")

    scope_text = f"in {channel.mention}" if channel is not None else "across all text channels"
    elapsed_seconds = time.perf_counter() - start_time
    elapsed_text = f"{elapsed_seconds:.2f}s"

    # Send summary to the random log channel.
    log_channel = interaction.guild.get_channel(random_log_channel_id) or client.get_channel(random_log_channel_id)
    if log_channel and hasattr(log_channel, "send"):
        log_embed = discord.Embed(
            title="Thumbnails Reset",
            description=(
                f"Triggered by: {interaction.user.mention}\n"
                f"Scope: {scope_text}\n"
                f"Updated embeds: {updated_embeds}\n"
                f"Updated messages: {updated_messages}\n"
                f"Scanned bot embed messages: {scanned_bot_messages}\n"
                f"Skipped channels: {skipped_channels}\n"
                f"Edit errors: {edit_errors}\n"
                f"Duration: {elapsed_text}"
            ),
            color=discord.Color.blue(),
        )
        log_embed.set_thumbnail(url=f"{thumbnail}")

        updated_channel_lines = []
        for stats in channel_stats.values():
            if stats["updated_messages"] == 0:
                continue
            updated_channel_lines.append(
                f"#{stats['name']}: {stats['updated_embeds']} embeds in {stats['updated_messages']} messages"
            )

        if updated_channel_lines:
            if len(updated_channel_lines) > 20:
                extra_count = len(updated_channel_lines) - 20
                updated_channel_lines = updated_channel_lines[:20]
                updated_channel_lines.append(f"... and {extra_count} more channels")
            log_embed.add_field(
                name="Updated Channels",
                value="\n".join(updated_channel_lines)[:1024],
                inline=False,
            )
        else:
            log_embed.add_field(name="Updated Channels", value="No channel updates were needed.", inline=False)

        if error_details:
            error_lines = error_details[:10]
            if len(error_details) > 10:
                error_lines.append(f"... and {len(error_details) - 10} more errors")
            log_embed.add_field(
                name="Errors",
                value="\n".join(error_lines)[:1024],
                inline=False,
            )

        await log_channel.send(embed=log_embed)
    else:
        print("Bot log channel not found. Could not log thumbnail reset summary.")

    await progress_message.edit(
        content=(
            f"Thumbnail reset complete {scope_text}. Updated {updated_embeds} embeds across {updated_messages} messages.\n"
            f"Scanned {scanned_bot_messages} bot messages with embeds.\n"
            f"Skipped channels: {skipped_channels}. Edit errors: {edit_errors}.\n"
            f"Duration: {elapsed_text}."
        ),
    )
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
def run() -> None:
    client.run(TOKEN)