# region Imports
# import the discord library and commands extension
import os
import importlib
import sys
import asyncio
from contextlib import suppress
import discord
import re
import types
import time
import random
from pathlib import Path
from datetime import timedelta
from discord.ext import commands
from discord import app_commands, utils
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import Bot.config as config
from Bot.config import *
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Bot Token Loading
# --------------------------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BASE_DIR / ".env")

TOKEN: str = os.getenv("DISCORD_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError(
        "DISCORD_BOT_TOKEN is not set. Create a .env file at the repository root or in Bot/ with "
        "DISCORD_BOT_TOKEN=your_token, or export DISCORD_BOT_TOKEN in the environment."
    )
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Config Reload Function
# --------------------------------------------------------------------------------------------
def reload_config():
    """
    Reload config.py and inject all its variables into the global namespace.
    After calling this, you can use all variables without 'texts.' prefix.
    """
    global config
    config = importlib.reload(config)
    for name, value in vars(config).items():
        if not name.startswith("__"):
            globals()[name] = value


def can_moderate_member(actor: discord.Member, member: discord.Member) -> bool:
    if actor.guild.id != member.guild.id or actor.id == member.id:
        return False
    if member.id == member.guild.owner_id:
        return False
    if actor.id == actor.guild.owner_id:
        return True
    ranks = {role_id: index for index, role_id in enumerate(config.ROLE_HIERARCHY) if role_id is not None}
    unranked = len(config.ROLE_HIERARCHY)
    actor_rank = min((ranks[role.id] for role in actor.roles if role.id in ranks), default=unranked)
    member_rank = min((ranks[role.id] for role in member.roles if role.id in ranks), default=unranked)
    return member_rank == unranked or actor_rank < member_rank


async def get_or_create_overflow_category(
    guild: discord.Guild,
    category_group_id: int | None,
    fallback_base_name: str,
    reason: str,
) -> discord.CategoryChannel | None:
    """Return a category that has room for the next active channel, creating a new overflow category if needed."""
    configured_category = discord.utils.get(guild.categories, id=category_group_id) if category_group_id is not None else None
    base_name = configured_category.name if configured_category is not None else fallback_base_name

    matching_categories: list[tuple[int, discord.CategoryChannel]] = []
    for category in guild.categories:
        if category.name == base_name:
            matching_categories.append((1, category))
        elif category.name.startswith(f"{base_name} "):
            suffix = category.name[len(f"{base_name} "):].strip()
            if suffix.isdigit():
                matching_categories.append((int(suffix), category))

    matching_categories.sort(key=lambda item: item[0])

    if configured_category is not None and len(configured_category.channels) < 50:
        return configured_category

    for _, category in matching_categories:
        if len(category.channels) < 50:
            return category

    template_category = configured_category if configured_category is not None else (matching_categories[-1][1] if matching_categories else None)
    newest_matching_category = matching_categories[-1][1] if matching_categories else template_category
    next_index = max((index for index, _ in matching_categories), default=1) + 1
    new_category_name = base_name if next_index == 1 else f"{base_name} {next_index}"

    create_kwargs = {
        "name": new_category_name,
        "reason": reason,
    }
    if newest_matching_category is not None:
        create_kwargs["overwrites"] = newest_matching_category.overwrites
        create_kwargs["position"] = newest_matching_category.position + 1
    elif template_category is not None:
        create_kwargs["overwrites"] = template_category.overwrites
        create_kwargs["position"] = template_category.position + 1

    return await guild.create_category(**create_kwargs)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Intents Setup
# --------------------------------------------------------------------------------------------
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
intents.reactions = True
intents.bans = True
intents.messages = True
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Bot Client Class
# --------------------------------------------------------------------------------------------
class Client(commands.Bot):
    def __init__(self):
        super().__init__(intents=intents, command_prefix='!')
        self.synced = False
        self.added = False
        self.staff_roster_synced = False
        self.website_publish_task = None

    async def close(self):
        if self.website_publish_task is not None:
            self.website_publish_task.cancel()
            with suppress(asyncio.CancelledError):
                await self.website_publish_task
        await super().close()

    def set_temp_unbans_on_startup(self):
        set_temp_unbans_on_startup()

    async def on_ready(self):
        await self.wait_until_ready()
        global application_slots_refresh_task
        global daily_event_archive_task
        await self.change_presence(status=discord.Status.idle, activity=discord.Game(name="Starting up... Please wait!"))
        try:
            if not self.synced:
                try:
                    synced = await self.tree.sync(guild=GUILD_ID)
                    self.synced = True
                    print(f'Synced {len(synced)} command(s) to the guild.')
                except Exception as e:
                    print(f'Error syncing commands: {e}')

            staff_service = getattr(self, "staff_management_service", None)
            staff_guild = self.get_guild(config.GUILD_ID.id)
            if staff_service is not None and staff_guild is not None and not self.staff_roster_synced:
                try:
                    await staff_service.sync_roster(staff_guild)
                    self.staff_roster_synced = True
                    print("Staff roster synchronized.")
                except Exception as e:
                    print(f"Error synchronizing the staff roster: {e}")

            if self.staff_roster_synced and (
                self.website_publish_task is None or self.website_publish_task.done()
            ):
                website_token = os.getenv("WEBSITE_GITHUB_TOKEN", "").strip()
                if website_token:
                    publisher = WebsiteStaffPublisher(staff_service.website.path, website_token)
                    self.website_publish_task = asyncio.create_task(publisher.run())
                    print("Automatic GitHub staff publishing started.")
                else:
                    print("Automatic GitHub staff publishing is disabled: WEBSITE_GITHUB_TOKEN is not set.")

            if not self.added:
                try:
                    self.set_temp_unbans_on_startup()
                    await refresh_application_dropdown()
                    self.add_view(RuleButton())
                    self.add_view(ApplicationDropdown())
                    self.add_view(ContactUsView())
                    self.add_view(TicketButton())
                    self.add_view(CloseTicketButton())
                    self.add_view(ConfirmCloseTicketButton())
                    await start_ticket_auto_close()
                    self.add_view(ApplicationDecisionView())
                    self.add_view(ApplicationCloseView())
                    self.add_view(WebsiteAcknowledgmentView(staff_service))
                    self.add_view(DriveRequestReviewView())
                    self.add_view(DriveRequestCloseView())
                    self.add_view(RequestDecisionCloseView())
                    self.add_view(RequestAutoCloseView())
                    self.add_view(EventChangeReviewView())
                    await start_request_auto_close()
                    self.add_view(UnbanButton())
                    for message_index, role_entries in enumerate(self_role_number_layout):
                        style = get_self_role_button_style(message_index)
                        self.add_view(SelfRoleView(role_entries, message_index=message_index, button_style=style))
                    self.added = True
                    if staff_service is not None and staff_guild is not None:
                        self.website_acknowledgment_task = asyncio.create_task(staff_service.prompt_unacknowledged(staff_guild))
                    print('Commands added to the bot.')
                except Exception as e:
                    print(f'Error adding commands: {e}')

            if application_slots_refresh_task is None or application_slots_refresh_task.done():
                application_slots_refresh_task = asyncio.create_task(application_slots_refresh_loop())
                print('Application slots refresh loop started.')
            if daily_event_archive_task is None or daily_event_archive_task.done():
                daily_event_archive_task = asyncio.create_task(event_archive_loop())
                print('Daily event archive loop started.')

            channel = self.get_channel(startup_log_channel_id)
            if channel:
                embed = discord.Embed(
                    title="Bot Started",
                    description=f"The bot has started and is ready to use. Logged in as {self.user}.",
                    color=discord.Color.green()
                )
                embed.set_thumbnail(url=f"{thumbnail}")
                embed.set_footer(text=f"Bot started at {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())} MET Thanks to Veraxi")
                await channel.send(embed=embed)
            else:
                print("Bot log channel not found. Cannot send startup message.")

            await self.change_presence(status=discord.Status.online, activity=discord.Game(name="Ets2 and ATS"))
            print(f'Bot is ready. Logged in as {self.user}.')
        except Exception as e:
            print(f'Error in on_ready: {e}')


client = Client()
application_slots_refresh_task = None
daily_event_archive_task = None
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Restarting the bot
# --------------------------------------------------------------------------------------------
async def restart_bot():
    """Restarts the bot by terminating the current process."""
    print("Restarting bot...")
    await client.close()
    os.execv(sys.executable, ['python'] + sys.argv)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------

def _load_feature(relative_path: str) -> None:
    feature_path = BASE_DIR / relative_path
    source = feature_path.read_text(encoding="utf-8")
    code = compile(source, str(feature_path), "exec")
    exec(code, globals(), globals())


# Load migrated feature logic in dependency order.
# region Feature Loading
_LOAD_ORDER = [
    "verify/verify.py",
    "comands/ping/ping.py",
    "Application/application.py",
    "Driverequest/Requste/request.py",
    "tickets/tickets.py",
    "selfrole/selfrole.py",
    "comands/moderation/timeout/timeout_removetimeout.py",
    "comands/moderation/warn/warn_removewarn.py",
    "comands/moderation/kick/kick.py",
    "comands/moderation/ban/ban_unban_tempban.py",
    "comands/moderation/purge/purge.py",
    "comands/Admin/reloads/reloads.py",
    "comands/Admin/restart/restart.py",
    "events/joinmessage/joinmessage.py",
    "logs/error_dm.py",
    "logs/logs.py",
    "comands/potm/potm.py",
]

for _feature in _LOAD_ORDER:
    _load_feature(_feature)
# endregion

# region Staff Feature Registration
from Bot.Staff.management.commands import register as register_staff_commands
from Bot.Staff.management.website_acknowledgment import WebsiteAcknowledgmentView
from Bot.Staff.management.website_publisher import WebsiteStaffPublisher
from Bot.Staff.activity.commands import register as register_activity_commands
from Bot.comands.custom_message.temp_webhook import register as register_temp_webhook

staff_management_service = register_staff_commands(client)
register_activity_commands(client)
client.temporary_webhooks = register_temp_webhook(client)
client.staff_management_service = staff_management_service
# endregion

# region Bot Startup
def run() -> None:
    client.run(TOKEN)

run()
# endregion