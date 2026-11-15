import asyncio
import json
import logging
import math
import tempfile
from pathlib import Path

import discord
from discord import app_commands

from Bot import config


logger = logging.getLogger(__name__)
WEBHOOK_NAME = "Furry Services"
WEBHOOK_AVATAR_PATH = Path(__file__).with_name("furry-services-logo.png")


# region Permanent webhook lifecycle
# Keep the historical class name for compatibility with existing imports.
class TemporaryWebhooks:
    def __init__(self, client, path=None):
        self.client = client
        self.path = Path(path) if path is not None else Path(__file__).resolve().parents[2] / "infosaves" / "temp_webhooks.json"
        self.lock = asyncio.Lock()

    def read(self):
        records = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        if not isinstance(records, dict):
            raise ValueError("Invalid webhook records.")
        for webhook_id, record in records.items():
            if not webhook_id.isdigit() or not isinstance(record, dict):
                raise ValueError("Invalid webhook record.")
            for key in ("guild_id", "channel_id", "creator_id"):
                if type(record.get(key)) is not int:
                    raise ValueError("Invalid webhook IDs.")
            record.pop("expires_at", None)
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
        embed = discord.Embed(title=title, color=discord.Color.teal(), timestamp=discord.utils.utcnow())
        embed.add_field(name="Staff member", value=f"<@{record['creator_id']}> (`{record['creator_id']}`)", inline=False)
        embed.add_field(name="Channel", value=f"<#{record['channel_id']}>")
        embed.add_field(name="Webhook ID", value=str(webhook_id))
        embed.add_field(name="Expires", value="Never (manual deletion only)", inline=False)
        await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())

    async def create(self, interaction, channel):
        guild = interaction.guild
        allowed_roles = {role_id for role_id in config.WEBHOOK_PERMISSIONS if role_id is not None}
        allowed_users = {user_id for user_id in getattr(config, "WEBHOOK_PERMISSIONS_USER_ID", []) if user_id is not None}
        if guild is None or not isinstance(interaction.user, discord.Member) or (interaction.user.id not in allowed_users and not any(role.id in allowed_roles for role in interaction.user.roles)):
            await interaction.response.send_message("You need a role listed in WEBHOOK_PERMISSIONS or your user ID listed in WEBHOOK_PERMISSIONS_USER_ID to get or create webhooks.", ephemeral=True)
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
                for webhook_id, existing_record in list(records.items()):
                    if existing_record["guild_id"] != guild.id or existing_record["creator_id"] != interaction.user.id or existing_record["channel_id"] != channel.id:
                        continue
                    try:
                        existing = await self.client.fetch_webhook(int(webhook_id))
                    except discord.NotFound:
                        records.pop(webhook_id)
                        self.write(records)
                        continue
                    except discord.HTTPException:
                        await interaction.followup.send("Could not verify the previously tracked webhook with Discord. Check Manage Webhooks permission and try again. No duplicate was created.", ephemeral=True)
                        return
                    if existing.guild_id != guild.id or type(existing.channel_id) is not int:
                        await interaction.followup.send("Could not verify that the tracked webhook belongs to this server. Contact an administrator; no duplicate was created.", ephemeral=True)
                        return
                    if existing.channel_id != channel.id:
                        existing_record["channel_id"] = existing.channel_id
                        self.write(records)
                        continue
                    if getattr(existing, "token", None):
                        self.write(records)
                        await self.audit(log_channel, webhook_id, existing_record, "Webhook URL Retrieved")
                        await interaction.followup.send(
                            f"Your Furry Services webhook for {channel.mention} does not expire.\n"
                            f"`{existing.url}`\nKeep this URL private.",
                            ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
                        )
                        return
                    self.write(records)
                    await interaction.followup.send(
                        f"Discord confirmed webhook `{webhook_id}` is still active in {channel.mention} and does not expire. "
                        "Its URL could not be recovered. Copy its URL from channel Integrations. It was not deleted or replaced, so its existing messages remain editable with the same webhook.",
                        ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
                    )
                    return
                now = discord.utils.utcnow()
                avatar = WEBHOOK_AVATAR_PATH.read_bytes()
                webhook = await channel.create_webhook(name=WEBHOOK_NAME, avatar=avatar, reason=f"Permanent editor webhook requested by staff member {interaction.user.id}")
                record = {"guild_id": guild.id, "channel_id": channel.id, "creator_id": interaction.user.id, "created_at": now.isoformat()}
                records[str(webhook.id)] = record
                try:
                    self.write(records)
                    await self.audit(log_channel, webhook.id, record, "Webhook Created")
                except (OSError, discord.HTTPException):
                    try:
                        await webhook.delete(reason="Webhook creation could not be persisted or logged")
                    except discord.NotFound:
                        pass
                    except discord.HTTPException:
                        logger.error("Could not revoke undisclosed webhook %s; check the channel's integrations.", webhook.id)
                        raise
                    records.pop(str(webhook.id))
                    self.write(records)
                    raise
            await interaction.followup.send(
                f"Furry Services webhook for {channel.mention}. This webhook does not expire.\n"
                f"`{webhook.url}`\n"
                "Paste this into Message Studio. Keep it private: anyone with this URL can use it. Keep the same webhook to edit its older messages; deleting it removes that access.",
                ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
            )
        except (OSError, ValueError, KeyError, TypeError, discord.HTTPException):
            await interaction.followup.send("Could not create or deliver the webhook. Check the bot's permissions, Random Logs, the Furry Services logo file, and webhook-record storage. No webhook URL has been posted publicly.", ephemeral=True)

    async def start(self):
        try:
            async with self.lock:
                if self.path.exists():
                    self.write(self.read())
        except (OSError, ValueError, KeyError, TypeError):
            logger.error("Could not migrate webhook records to non-expiring storage. No webhooks were deleted.")
# endregion


# region Webhook slash-command registration
def register(client):
    service = TemporaryWebhooks(client)

    @app_commands.guild_only()
    @app_commands.describe(channel="Channel where the permanent webhook can post")
    @app_commands.checks.cooldown(1, 60, key=lambda interaction: (interaction.guild_id, interaction.user.id))
    async def get_webhook(interaction: discord.Interaction, channel: discord.TextChannel):
        await service.create(interaction, channel)

    async def temporary_webhook_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
        message = f"Please wait {max(1, math.ceil(error.retry_after))} seconds before requesting a webhook again." if isinstance(error, app_commands.CommandOnCooldown) else "The webhook command failed. Contact an administrator."
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)

    for name in ("get_webhook", "creat_temp_webhook"):
        command = client.tree.command(name=name, description="Get or create a permanent Furry Services webhook for a channel", guild=config.GUILD_ID)(get_webhook)
        command.error(temporary_webhook_error)

    client.add_listener(service.start, "on_ready")
    return service
# endregion