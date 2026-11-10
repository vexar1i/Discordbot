import asyncio
import json
import logging
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import tasks

from Bot import config


logger = logging.getLogger(__name__)


class TemporaryWebhooks:
    def __init__(self, client, path=None):
        self.client = client
        self.path = Path(path) if path is not None else Path(__file__).resolve().parents[2] / "infosaves" / "temp_webhooks.json"
        self.lock = asyncio.Lock()

    def read(self):
        records = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        if not isinstance(records, dict):
            raise ValueError("Invalid temporary webhook records.")
        for webhook_id, record in records.items():
            if not webhook_id.isdigit() or not isinstance(record, dict):
                raise ValueError("Invalid temporary webhook record.")
            for key in ("guild_id", "channel_id", "creator_id"):
                if type(record.get(key)) is not int:
                    raise ValueError("Invalid temporary webhook IDs.")
            if datetime.fromisoformat(record["expires_at"]).tzinfo is None:
                raise ValueError("Temporary webhook expiry needs a timezone.")
        return records

    def write(self, records):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as temporary:
                temporary_path = Path(temporary.name)
                json.dump(records, temporary, indent=2)
            temporary_path.replace(self.path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    async def log_channel(self, guild):
        channel = guild.get_channel(config.random_log_channel_id)
        if channel is None:
            channel = await guild.fetch_channel(config.random_log_channel_id)
        permissions = channel.permissions_for(guild.me)
        if not permissions.view_channel or not permissions.send_messages or not permissions.embed_links:
            raise ValueError("The bot needs View Channel, Send Messages, and Embed Links in Random Logs.")
        return channel

    async def audit(self, channel, webhook_id, record, title):
        expiry = datetime.fromisoformat(record["expires_at"])
        embed = discord.Embed(title=title, color=discord.Color.teal(), timestamp=discord.utils.utcnow())
        embed.add_field(name="Staff member", value=f"<@{record['creator_id']}> (`{record['creator_id']}`)", inline=False)
        embed.add_field(name="Channel", value=f"<#{record['channel_id']}>")
        embed.add_field(name="Webhook ID", value=str(webhook_id))
        embed.add_field(name="Expires", value=discord.utils.format_dt(expiry), inline=False)
        await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())

    async def create(self, interaction, channel):
        guild = interaction.guild
        staff_roles = {config.STAFF_ROLE_ID, *config.ROLE_HIERARCHY}
        if guild is None or not isinstance(interaction.user, discord.Member) or not any(role.id in staff_roles for role in interaction.user.roles):
            await interaction.response.send_message("Only members with a configured staff role can create temporary webhooks.", ephemeral=True)
            return
        if channel.guild.id != guild.id:
            await interaction.response.send_message("Choose a channel in this server.", ephemeral=True)
            return
        member_permissions = channel.permissions_for(interaction.user)
        if not member_permissions.view_channel or not member_permissions.send_messages:
            await interaction.response.send_message("You must be able to view and send messages in that channel.", ephemeral=True)
            return
        if not channel.permissions_for(guild.me).manage_webhooks:
            await interaction.response.send_message("The bot needs Manage Webhooks in the selected channel.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        try:
            log_channel = await self.log_channel(guild)
            async with self.lock:
                records = self.read()
                now = discord.utils.utcnow()
                if any(record["creator_id"] == interaction.user.id and record["channel_id"] == channel.id for record in records.values()):
                    await interaction.followup.send("You already have a tracked temporary webhook in that channel. Wait for its expiry and cleanup before creating another.", ephemeral=True)
                    return
                webhook = await channel.create_webhook(name="Message Studio (temporary)", reason=f"One-hour editor webhook requested by staff member {interaction.user.id}")
                record = {"guild_id": guild.id, "channel_id": channel.id, "creator_id": interaction.user.id, "expires_at": (now + timedelta(hours=1)).isoformat()}
                records[str(webhook.id)] = record
                try:
                    self.write(records)
                    await self.audit(log_channel, webhook.id, record, "Temporary Webhook Created")
                except (OSError, discord.HTTPException):
                    try:
                        await webhook.delete(reason="Temporary webhook creation could not be persisted or logged")
                    except discord.NotFound:
                        pass
                    except discord.HTTPException:
                        logger.error("Could not revoke undisclosed temporary webhook %s; check the channel's integrations.", webhook.id)
                        raise
                    records.pop(str(webhook.id))
                    self.write(records)
                    raise
            expiry = datetime.fromisoformat(record["expires_at"])
            await interaction.followup.send(
                f"Temporary webhook for {channel.mention}; expires {discord.utils.format_dt(expiry, 'R')} ({discord.utils.format_dt(expiry)}).\n"
                f"`{webhook.url}`\n"
                "Paste this into Message Studio. Keep it private: anyone with this URL can use it until the webhook is deleted. Posted messages remain after expiry.",
                ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
            )
        except (OSError, ValueError, KeyError, TypeError, discord.HTTPException):
            await interaction.followup.send("Could not create or deliver the temporary webhook. Check the bot's permissions, Random Logs, and expiry-record storage. No webhook URL has been posted publicly.", ephemeral=True)

    async def expire_due(self):
        async with self.lock:
            records = self.read()
            for webhook_id, record in list(records.items()):
                if datetime.fromisoformat(record["expires_at"]) > discord.utils.utcnow():
                    continue
                try:
                    webhook = await self.client.fetch_webhook(int(webhook_id))
                    if webhook.guild_id != record["guild_id"]:
                        logger.error("Temporary webhook %s no longer matches its recorded server; cleanup requires attention.", webhook_id)
                        continue
                    await webhook.delete(reason="Temporary Message Studio webhook expired after one hour")
                except discord.NotFound:
                    pass
                except discord.HTTPException:
                    logger.warning("Could not delete expired temporary webhook %s; retrying on the next cleanup.", webhook_id)
                    continue
                records.pop(webhook_id)
                self.write(records)
                guild = self.client.get_guild(record["guild_id"])
                if guild is not None:
                    try:
                        await self.audit(await self.log_channel(guild), webhook_id, record, "Temporary Webhook Expired")
                    except (ValueError, discord.HTTPException):
                        logger.warning("Could not log expiry of temporary webhook %s.", webhook_id)

    @tasks.loop(seconds=15)
    async def cleanup(self):
        try:
            await self.expire_due()
        except (OSError, ValueError, KeyError, TypeError):
            logger.error("Could not read or update temporary webhook expiry records; cleanup will retry.")

    async def start(self):
        if not self.cleanup.is_running():
            self.cleanup.start()


def register(client):
    service = TemporaryWebhooks(client)

    @client.tree.command(name="creat_temp_webhook", description="Create a private webhook for a channel that expires after one hour", guild=config.GUILD_ID)
    @app_commands.guild_only()
    @app_commands.describe(channel="Channel where the temporary webhook can post")
    @app_commands.checks.cooldown(1, 60, key=lambda interaction: (interaction.guild_id, interaction.user.id))
    async def creat_temp_webhook(interaction: discord.Interaction, channel: discord.TextChannel):
        await service.create(interaction, channel)

    @creat_temp_webhook.error
    async def temporary_webhook_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
        message = "Wait one minute between temporary webhook requests." if isinstance(error, app_commands.CommandOnCooldown) else "The temporary webhook command failed. Contact an administrator."
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)

    client.add_listener(service.start, "on_ready")
    return service