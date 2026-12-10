import discord
from discord import app_commands

from Bot.config import *


def _get_roles_for_closed_drive_requests() -> list[int]:
    return [
        HEAD_EVENT_TEAM_ROLE_ID,
        EVENT_TEAM_ROLE_ID,
        JR_EVENT_TEAM_ROLE_ID,
    ]


def _get_roles_for_closed_tickets() -> list[int]:
    return [
        HEAD_DISCORD_MOD_ROLE_ID,
        HEAD_EVENT_TEAM_ROLE_ID,
        HEAD_DRIVE_MOD_ROLE_ID,
        HEAD_TRACKERS_MANAGER_ROLE_ID,
        HEAD_RECRUITER_ROLE_ID,
        HEAD_WEBSITE_ROLE_ID,
        HEAD_MEDIA_ROLE_ID,
        DISCORD_MOD_ROLE_ID,
        JR_DISCORD_MOD_ROLE_ID,
    ]


def _get_roles_for_closed_applications() -> list[int]:
    return [
        HEAD_DISCORD_MOD_ROLE_ID,
        HEAD_EVENT_TEAM_ROLE_ID,
        HEAD_DRIVE_MOD_ROLE_ID,
        HEAD_TRACKERS_MANAGER_ROLE_ID,
        HEAD_RECRUITER_ROLE_ID,
        HEAD_WEBSITE_ROLE_ID,
        HEAD_MEDIA_ROLE_ID,
    ]


async def _refresh_closed_channel_permissions(channel: discord.TextChannel, allowed_role_ids: list[int]) -> None:
    guild = channel.guild
    overwrites = dict(channel.overwrites)

    for target in list(overwrites.keys()):
        if isinstance(target, discord.Role):
            if target.id in allowed_role_ids:
                continue
            if target.id == guild.default_role.id:
                overwrites[target] = discord.PermissionOverwrite(view_channel=False, read_messages=False)
            else:
                overwrites.pop(target, None)
        elif target == guild.me:
            overwrites[target] = discord.PermissionOverwrite(
                view_channel=True,
                read_messages=True,
                send_messages=True,
                read_message_history=True,
                manage_channels=True,
            )

    overwrites[guild.default_role] = discord.PermissionOverwrite(view_channel=False, read_messages=False)

    for role_id in allowed_role_ids:
        role = guild.get_role(role_id)
        if role is not None:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True,
                read_messages=True,
                send_messages=False,
                read_message_history=True,
            )

    me = guild.me
    if me is not None:
        overwrites[me] = discord.PermissionOverwrite(
            view_channel=True,
            read_messages=True,
            send_messages=True,
            read_message_history=True,
            manage_channels=True,
        )

    await channel.edit(overwrites=overwrites)


@client.tree.command(
    name="update_current_closed_channels",
    description="Refreshes permissions for all current closed ticket, application, and drive-request channels.",
    guild=GUILD_ID,
)
@app_commands.checks.has_permissions(administrator=True)
async def update_current_closed_channels(interaction: discord.Interaction):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
        return

    updated = 0
    channels_to_scan = list(guild.text_channels)

    for channel in channels_to_scan:
        if not channel.name.startswith("closed-"):
            continue

        category_name = channel.category.name.lower() if channel.category else ""
        channel_name = channel.name.lower()

        if "drive" in category_name or "drive" in channel_name:
            role_ids = _get_roles_for_closed_drive_requests()
        elif "ticket" in category_name or channel_name.startswith("closed-ticket-"):
            role_ids = _get_roles_for_closed_tickets()
        elif "application" in category_name or channel_name.startswith("closed-application-"):
            role_ids = _get_roles_for_closed_applications()
        else:
            continue

        await _refresh_closed_channel_permissions(channel, role_ids)
        updated += 1

    await interaction.response.send_message(
        f"Updated permissions for {updated} closed channel(s).",
        ephemeral=True,
    )
