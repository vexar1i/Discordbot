import asyncio
import re

import discord

from Bot import config


# region Persistent request claims
CLAIM_MARKER = re.compile(r"\[claimed-by=(\d{1,20})\]")
CLAIM_EMBED_MENTION = re.compile(r"<@!?(\d{1,20})>")
CLAIM_LOCKS = {}


def claim_lock(channel_id):
    return CLAIM_LOCKS.setdefault(channel_id, asyncio.Lock())


def claim_owner(topic):
    marker = CLAIM_MARKER.search(topic or "")
    return int(marker.group(1)) if marker else None


def claim_owner_from_message(message, fallback_topic=None):
    for embed in getattr(message, "embeds", ()):
        field = next((field for field in embed.fields if field.name == "Claimed by"), None)
        if field is not None:
            marker = CLAIM_EMBED_MENTION.search(field.value)
            return int(marker.group(1)) if marker else None
    return claim_owner(fallback_topic)


def with_claim(topic, owner_id):
    topic = CLAIM_MARKER.sub("", topic or "").rstrip()
    result = f"{topic} [claimed-by={owner_id}]".strip() if owner_id is not None else topic
    if len(result) > 1024:
        raise ValueError("The channel topic is too long to save a claim. Ask an administrator to shorten it.")
    return result


async def update_claim_topic(channel, topic, reason):
    async with claim_lock(channel.id):
        current = await channel.guild.fetch_channel(channel.id)
        return await current.edit(topic=with_claim(topic, claim_owner(current.topic)), reason=reason)


class ClaimButton(discord.ui.Button):
    def __init__(self, workflow, claimed_by=None, panel=None):
        super().__init__(
            label="Release claim" if claimed_by is not None else "Claim",
            style=discord.ButtonStyle.secondary if claimed_by is not None else discord.ButtonStyle.primary,
            custom_id=f"{workflow}_claim_{panel}" if panel else f"{workflow}_claim",
        )
        self.workflow = workflow

    async def callback(self, interaction):
        guild = interaction.guild
        role_ids = config.DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT if self.workflow == "drive_request" else config.TICKET_CHANNEL_ROLES_DEFAULT
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member) or not (
            member.guild_permissions.administrator or any(role.id in role_ids for role in member.roles)
        ):
            await interaction.response.send_message("Only the configured staff for this request can claim it.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        try:
            async with claim_lock(interaction.channel.id):
                channel = await guild.fetch_channel(interaction.channel.id)
                if channel.name.startswith("closed-"):
                    await interaction.followup.send("This request is closed and cannot be claimed.", ephemeral=True)
                    return
                prefix = "drive-request-" if self.workflow == "drive_request" else "ticket-"
                if channel.guild.id != guild.id or not channel.name.startswith(prefix):
                    await interaction.followup.send("This is not an open request channel.", ephemeral=True)
                    return
                message = await channel.fetch_message(interaction.message.id)
                owner_id = claim_owner_from_message(message, channel.topic)
                if owner_id is not None and owner_id != member.id:
                    await interaction.followup.send(f"This request is already claimed by <@{owner_id}>.", ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
                    return
                owner_id = None if owner_id == member.id else member.id
                embeds = [embed.copy() for embed in message.embeds]
                if not embeds:
                    embeds.append(discord.Embed(title="Request"))
                value = f"<@{owner_id}>" if owner_id is not None else "Unclaimed"
                field_index = next((index for index, field in enumerate(embeds[0].fields) if field.name == "Claimed by"), None)
                if field_index is None:
                    embeds[0].add_field(name="Claimed by", value=value, inline=False)
                else:
                    embeds[0].set_field_at(field_index, name="Claimed by", value=value, inline=False)
                view_kwargs = {"claimed_by": owner_id}
                view = type(self.view)(**view_kwargs)
                try:
                    await message.edit(embeds=embeds, view=view, allowed_mentions=discord.AllowedMentions.none())
                except discord.HTTPException:
                    await interaction.followup.send("The claim panel could not be refreshed. Check the message permissions and try again.", ephemeral=True)
                    return
                message.embeds = embeds
                await interaction.followup.send("You claimed this request." if owner_id is not None else "You released this request.", ephemeral=True)
        except (ValueError, discord.HTTPException) as error:
            message = str(error) if isinstance(error, ValueError) else "Could not update the claim. Check the bot's Manage Channels and message permissions, then try again."
            await interaction.followup.send(message, ephemeral=True)
# endregion