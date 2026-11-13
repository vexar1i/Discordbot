import asyncio
import json
import os
import tempfile
from datetime import datetime

import discord
from discord import app_commands

from Bot import config
from Bot.Staff.management import policy


# region Activity storage, reporting, and command registration
ACTIVITY_LOCK = asyncio.Lock()
MAX_ACTIVITY_CHANGE = 100000


def _read_activity():
    try:
        raw_data = config.ACTIVITY_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        raw_data = ""
    if not raw_data.strip():
        return {"active_month": None, "years": {}}

    data = json.loads(raw_data)
    if not isinstance(data, dict) or not isinstance(data.get("years", {}), dict):
        raise ValueError("activity.json must contain an object with a years object.")
    if data.get("active_month") is not None:
        try:
            datetime.strptime(data["active_month"], "%Y-%m")
        except (TypeError, ValueError):
            raise ValueError("activity.json has an invalid active_month value.") from None
    data.setdefault("active_month", None)
    data.setdefault("years", {})
    return data


def _write_activity(data):
    path = config.ACTIVITY_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            suffix=".tmp",
            delete=False,
        ) as activity_file:
            temporary_path = activity_file.name
            json.dump(data, activity_file, ensure_ascii=False, indent=2)
            activity_file.write("\n")
            activity_file.flush()
            os.fsync(activity_file.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def _current_month():
    return datetime.now().strftime("%Y-%m")


def _is_valid_month(period):
    try:
        return datetime.strptime(period, "%Y-%m").strftime("%Y-%m") == period
    except (TypeError, ValueError):
        return False


def _available_months(data):
    periods = {_current_month()}
    for year, months in data.get("years", {}).items():
        if not isinstance(months, dict):
            continue
        for month in months:
            period = f"{year}-{str(month).zfill(2)}"
            if _is_valid_month(period):
                periods.add(period)
    return sorted(periods, reverse=True)


def _month_table(data, period):
    year, month = period.split("-")
    years = data.setdefault("years", {})
    year_table = years.setdefault(year, {})
    month_table = year_table.setdefault(month, {"roles": {}})
    if not isinstance(month_table, dict):
        raise ValueError(f"Activity data for {period} must be an object.")
    roles = month_table.setdefault("roles", {})
    if not isinstance(roles, dict):
        raise ValueError(f"Activity roles for {period} must be an object.")
    return roles


def _require_activity_access(actor, role):
    if role.id not in config.ROLE_HIERARCHY:
        raise ValueError("Activity can only be recorded for configured staff ranks.")
    if role.id not in policy.allowed_ids(actor):
        raise ValueError("You can only add or remove activity for ranks you are allowed to promote.")


def _require_report_access(actor):
    if not set(policy.allowed_ids(actor)).intersection(config.ROLE_HIERARCHY):
        raise ValueError("You do not have permission to view staff activity.")


def _table_messages(period, rows, member_name=None):
    heading_name = f" - {member_name}" if member_name else ""
    heading = f"Activity for {period}{heading_name}\n```text\nMember | Staff role | Activity\n"
    footer = "```"
    if not rows:
        return [heading + "No activity recorded.\n" + footer]

    messages = []
    lines = []
    content_length = len(heading) + len(footer)
    for member_name, role_name, amount in rows:
        member_name = str(member_name).replace("`", "'").replace("|", "/").replace("\n", " ")[:50]
        role_name = str(role_name).replace("`", "'").replace("|", "/").replace("\n", " ")[:50]
        line = f"{member_name} | {role_name} | {amount}"
        if lines and content_length + len(line) + 1 > 1900:
            messages.append(heading + "\n".join(lines) + "\n" + footer)
            lines = []
            content_length = len(heading) + len(footer)
        lines.append(line)
        content_length += len(line) + 1
    if lines:
        messages.append(heading + "\n".join(lines) + "\n" + footer)
    return messages


def _activity_rows(data, period, member_id=None):
    year, month = period.split("-")
    month_data = data.get("years", {}).get(year, {}).get(month, {})
    roles = month_data.get("roles", {}) if isinstance(month_data, dict) else {}
    rows = []
    for role_data in roles.values():
        if not isinstance(role_data, dict):
            continue
        role_name = role_data.get("role_name", "Unknown role")
        members = role_data.get("members", {})
        if not isinstance(members, dict):
            continue
        for stored_member_id, member_data in members.items():
            if member_id is not None and str(stored_member_id) != str(member_id):
                continue
            if not isinstance(member_data, dict):
                continue
            activity = member_data.get("activity", 0)
            if isinstance(activity, int) and activity > 0:
                rows.append((member_data.get("member_name", "Unknown member"), role_name, activity))
    rows.sort(key=lambda row: (row[1].casefold(), row[0].casefold()))
    return rows


def _activity_totals(data, period):
    year, month = period.split("-")
    month_data = data.get("years", {}).get(year, {}).get(month, {})
    roles = month_data.get("roles", {}) if isinstance(month_data, dict) else {}
    totals = {}
    for role_id, role_data in roles.items():
        if not isinstance(role_data, dict) or not isinstance(role_data.get("members", {}), dict):
            continue
        for member_id, member_data in role_data.get("members", {}).items():
            if isinstance(member_data, dict):
                activity = member_data.get("activity", 0)
                if isinstance(activity, int) and activity > 0:
                    totals[(str(role_id), str(member_id))] = activity
    return totals


async def _team_activity_rows(guild, data, period, role_id=None):
    totals = _activity_totals(data, period)
    rows = []
    async for member in guild.fetch_members(limit=None):
        for role in member.roles:
            if role.id not in config.ROLE_HIERARCHY or (role_id is not None and role.id != role_id):
                continue
            rows.append((member.display_name, role.name, totals.get((str(role.id), str(member.id)), 0)))
    rows.sort(key=lambda row: (row[1].casefold(), row[0].casefold()))
    return rows


async def _change_activity(interaction, member, role, amount, delta):
    if interaction.guild_id != config.GUILD_ID.id:
        raise ValueError("Use staff activity tracking in the configured production server.")
    _require_activity_access(interaction.user, role)
    policy.authorize(interaction.user, member, {role.id})
    if role not in member.roles:
        raise ValueError("The selected member must currently hold the selected staff role.")
    if not 1 <= amount <= MAX_ACTIVITY_CHANGE:
        raise ValueError(f"Activity amount must be between 1 and {MAX_ACTIVITY_CHANGE}.")

    async with ACTIVITY_LOCK:
        data = _read_activity()
        period = _current_month()
        data["active_month"] = period
        roles = _month_table(data, period)
        role_key = str(role.id)
        role_data = roles.setdefault(role_key, {"role_name": role.name, "members": {}})
        members = role_data.setdefault("members", {})
        member_key = str(member.id)
        member_data = members.setdefault(member_key, {"member_name": member.display_name, "activity": 0})
        new_amount = member_data.get("activity", 0) + delta * amount
        if new_amount < 0:
            raise ValueError("The member does not have that much activity to remove.")
        member_data["member_name"] = member.display_name
        role_data["role_name"] = role.name
        if new_amount:
            member_data["activity"] = new_amount
        else:
            members.pop(member_key, None)
            if not members:
                roles.pop(role_key, None)
        _write_activity(data)
    return period, new_amount


def register(client):
    from .panel import ActivityPanel

    @app_commands.guild_only()
    async def activity_command(interaction: discord.Interaction, member: discord.Member | None = None):
        if interaction.guild is None or interaction.guild_id != config.GUILD_ID.id:
            await interaction.response.send_message(
                "Use staff activity tracking in the configured production server.",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        panel = ActivityPanel(interaction.guild, interaction.user, member or interaction.user)
        panel.message = await interaction.followup.send(
            embed=panel.embed(),
            view=panel,
            ephemeral=True,
            wait=True,
        )

    command = app_commands.Command(
        name="activity",
        description="Open the staff activity panel.",
        callback=activity_command,
    )
    client.tree.add_command(command, guild=config.GUILD_ID)
# endregion