import asyncio
import json
import mimetypes
import os
import re
import tempfile
from datetime import date, datetime, timedelta, timezone

import discord

from Bot.tickets.claims import ClaimButton, claim_lock, claim_owner, update_claim_topic, with_claim


# region Drive request data and validation
DRIVE_DATE_MARKER = re.compile(r"\[drive-date=(\d{4}-\d{2}-\d{2});status=(pending|accepted|denied|cancelled)\]")
EVENT_CHANGE_MARKER = re.compile(r"\[event-change=(\d{1,20});status=(pending|applied|rejected|cancelled);requester=(\d{1,20})\]")
DRIVE_DATE_LOCKS = {}
EVENT_CHANGE_LOCKS = {}
REQUEST_AUTO_CLOSE_TASKS = {}
REQUEST_AUTO_CLOSE_AFTER = timedelta(hours=24)
DRIVE_RECORDS_LOCK = asyncio.Lock()
EVENT_INDEX_POST_NAME = "Upcoming Events"
EVENT_DATE_PATTERNS = (
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}\.\d{1,2}\.\d{4}\b"),
    re.compile(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b", re.IGNORECASE),
    re.compile(r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b", re.IGNORECASE),
)


async def _report_drive_error(interaction, error, retry=False, ours=False):
    label = "event" if ours else "drive request"
    print(f"Drive {label} interaction failed: {type(error).__name__}: {error}")
    message = str(error) if isinstance(error, ValueError) else f"Something went wrong while processing this {label}. Please try again or contact staff."
    send_options = {"ephemeral": True}
    if retry:
        send_options["view"] = DriveRequestRetryView(ours=ours)
    try:
        if interaction.response.is_done():
            await interaction.followup.send(message, **send_options)
        else:
            await interaction.response.send_message(message, **send_options)
    except Exception as report_error:
        print(f"Could not report drive request error: {type(report_error).__name__}: {report_error}")


def _parse_event_date(value):
    try:
        event_date = date.fromisoformat(value.strip())
    except (AttributeError, ValueError):
        raise ValueError("Enter the event date as YYYY-MM-DD.") from None
    if event_date < date.today():
        raise ValueError("The event date must be today or later.")
    return event_date


def _parse_event_time(value):
    value = value.strip()
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
        raise ValueError("Enter the event time as HH:MM using 24-hour time.")
    return value


def _read_drive_records():
    try:
        raw_data = DRIVES_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        raw_data = ""
    if not raw_data.strip():
        data = {}
    else:
        try:
            data = json.loads(raw_data)
        except json.JSONDecodeError as error:
            raise ValueError("The drives.json file contains invalid JSON.") from error
    if not isinstance(data, dict):
        raise ValueError("The drives.json file must contain a JSON object.")
    data.setdefault("comming_up_drives", [])
    data.setdefault("past_drives", [])
    if not isinstance(data["comming_up_drives"], list) or not isinstance(data["past_drives"], list):
        raise ValueError("The upcoming and past drive records must be JSON lists.")
    return data


def _write_drive_records(data):
    DRIVES_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=DRIVES_PATH.parent,
            suffix=".tmp",
            delete=False,
        ) as records_file:
            temporary_path = records_file.name
            json.dump(data, records_file, ensure_ascii=False, indent=2)
            records_file.write("\n")
            records_file.flush()
            os.fsync(records_file.fileno())
        os.replace(temporary_path, DRIVES_PATH)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


async def _save_drive_events(records):
    if not records:
        return
    async with DRIVE_RECORDS_LOCK:
        data = _read_drive_records()
        for record, is_past in records:
            post_id = record["post_id"]
            data["comming_up_drives"] = [
                existing for existing in data["comming_up_drives"]
                if str(existing.get("post_id")) != post_id
            ]
            data["past_drives"] = [
                existing for existing in data["past_drives"]
                if str(existing.get("post_id")) != post_id
            ]
            (data["past_drives"] if is_past else data["comming_up_drives"]).append(record)
        _write_drive_records(data)


async def _save_drive_event(event_date, event_time, message, thread, is_past=False):
    record = {
        "date": event_date.isoformat(),
        "time": event_time,
        "message": message,
        "post_id": str(thread.id),
        "tags": [tag.name for tag in thread.applied_tags],
    }
    await _save_drive_events([(record, is_past)])


async def _archive_past_drive_records(today):
    async with DRIVE_RECORDS_LOCK:
        data = _read_drive_records()
        upcoming = []
        past = data["past_drives"]
        for record in data["comming_up_drives"]:
            try:
                is_past = date.fromisoformat(record["date"]) < today
            except (KeyError, TypeError, ValueError):
                is_past = False
            (past if is_past else upcoming).append(record)
        data["comming_up_drives"] = upcoming
        data["past_drives"] = past
        _write_drive_records(data)


def _date_lock(event_date):
    return DRIVE_DATE_LOCKS.setdefault(event_date.isoformat(), asyncio.Lock())


def _text_has_event_date(text, event_date):
    for pattern in EVENT_DATE_PATTERNS:
        for match in pattern.finditer(text or ""):
            value = match.group(0)
            formats = ("%Y-%m-%d", "%d.%m.%Y", "%B %d, %Y", "%B %d %Y", "%d %B %Y")
            for date_format in formats:
                try:
                    if datetime.strptime(value, date_format).date() == event_date:
                        return True
                except ValueError:
                    continue
    return False


def _event_date_in_text(text):
    formats = ("%Y-%m-%d", "%d.%m.%Y", "%B %d, %Y", "%B %d %Y", "%d %B %Y")
    for pattern in EVENT_DATE_PATTERNS:
        for match in pattern.finditer(text or ""):
            for date_format in formats:
                try:
                    return datetime.strptime(match.group(0), date_format).date()
                except ValueError:
                    continue
    return None


def _staff_can_review(member):
    return member.guild_permissions.administrator or any(
        role.id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT for role in member.roles
    )
# endregion


# region Event calendar synchronization
async def _events_forum(guild):
    forum = guild.get_channel(events_calender)
    if forum is None:
        forum = await client.fetch_channel(events_calender)
    if not isinstance(forum, discord.ForumChannel) or forum.guild.id != guild.id:
        raise ValueError("The configured events calendar must be a forum in this server.")
    return forum


async def _forum_threads(forum):
    seen = set()
    for thread in forum.threads:
        if thread.id not in seen:
            seen.add(thread.id)
            yield thread
    async for thread in forum.archived_threads(limit=None):
        if thread.id not in seen:
            seen.add(thread.id)
            yield thread


async def _event_date_for_thread(thread):
    for text in (thread.name, getattr(thread, "topic", None) or ""):
        event_date = _event_date_in_text(text)
        if event_date is not None:
            return event_date
    try:
        message = await thread.fetch_message(thread.id)
    except discord.NotFound:
        return None
    for embed in message.embeds:
        event_date = _event_date_in_text(embed.title)
        if event_date is not None:
            return event_date
    for embed in message.embeds:
        for field in embed.fields:
            event_date = _event_date_in_text(f"{field.name} {field.value}")
            if event_date is not None:
                return event_date
    for text in [message.content or "", *(embed.description or "" for embed in message.embeds)]:
        event_date = _event_date_in_text(text)
        if event_date is not None:
            return event_date
    return None


async def _date_is_booked(guild, event_date, exclude_channel_id=None, exclude_event_id=None):
    expected = event_date.isoformat()
    for channel in guild.text_channels:
        if channel.id == exclude_channel_id:
            continue
        marker = DRIVE_DATE_MARKER.search(channel.topic or "")
        if marker and marker.group(1) == expected and marker.group(2) == "pending":
            return True

    forum = await _events_forum(guild)
    async for thread in _forum_threads(forum):
        if thread.name == EVENT_INDEX_POST_NAME or thread.id == exclude_event_id:
            continue
        if await _event_date_for_thread(thread) == event_date:
            return True
    return False


async def archive_past_events():
    guild = client.get_guild(GUILD_ID.id)
    if guild is None:
        print("Could not resolve guild for daily event archive.")
        return
    try:
        forum = await _events_forum(guild)
        today = date.today()
        records = []
        async for thread in _forum_threads(forum):
            if thread.name == EVENT_INDEX_POST_NAME:
                continue
            try:
                event_date = await _event_date_for_thread(thread)
                if event_date is None:
                    continue
                event_time, message = await _event_details_for_thread(thread)
                records.append(({
                    "date": event_date.isoformat(),
                    "time": event_time,
                    "message": message,
                    "post_id": str(thread.id),
                    "tags": [tag.name for tag in thread.applied_tags],
                }, event_date < today))
                if event_date < today and not thread.archived:
                    await thread.edit(archived=True, reason="Automatically archive past event")
                    print(f"Archived past event: {thread.name}")
            except Exception as error:
                print(f"Could not archive event {thread.id}: {type(error).__name__}: {error}")
        await _save_drive_events(records)
        await _archive_past_drive_records(today)
        await _update_event_index(forum)
    except Exception as error:
        print(f"Daily event archive failed: {type(error).__name__}: {error}")


async def event_archive_loop():
    while True:
        await archive_past_events()
        await asyncio.sleep(86400)


def _request_topic(event_date, status):
    return f"[drive-date={event_date.isoformat()};status={status}]"


def _request_deadline_after(activity_at):
    timestamp = int((activity_at + REQUEST_AUTO_CLOSE_AFTER).timestamp())
    return datetime.fromtimestamp(timestamp, timezone.utc)


def _request_is_decided(topic):
    drive_match = DRIVE_DATE_MARKER.search(topic or "")
    if drive_match and drive_match.group(2) in {"accepted", "denied"}:
        return True
    event_match = EVENT_CHANGE_MARKER.search(topic or "")
    return bool(event_match and event_match.group(2) in {"applied", "rejected", "cancelled"})


async def _request_latest_activity_at(channel):
    async for message in channel.history(limit=100):
        if _is_request_auto_close_message(message):
            continue
        return message.created_at
    return channel.created_at


def _is_request_auto_close_message(message):
    custom_ids = {
        getattr(component, "custom_id", None)
        for row in getattr(message, "components", ())
        for component in getattr(row, "children", ())
    }
    return {"request_close_now", "request_reopen"}.issubset(custom_ids)


async def _find_active_request_auto_close_message(channel):
    async for message in channel.history(limit=100):
        if _is_request_auto_close_message(message):
            return message
    return None


def _cancel_request_auto_close(channel_id):
    task = REQUEST_AUTO_CLOSE_TASKS.pop(channel_id, None)
    if task is not None and task is not asyncio.current_task():
        task.cancel()


def _schedule_request_auto_close(channel, last_activity_at):
    _cancel_request_auto_close(channel.id)
    if channel.name.startswith("closed-"):
        return
    REQUEST_AUTO_CLOSE_TASKS[channel.id] = asyncio.create_task(
        _request_auto_close_after_inactivity(channel.id, last_activity_at)
    )


def _request_auto_close_embed(close_at, title="Request auto-close scheduled", detail=None):
    timestamp = int(close_at.timestamp())
    return discord.Embed(
        title=title,
        description=(
            f"{detail or 'This request will close after 24 hours without a message.'}\n"
            f"Scheduled close: <t:{timestamp}:F> (<t:{timestamp}:R>).\n"
            "A new message resets the timer."
        ),
        color=discord.Color.orange(),
    )


async def _update_request_auto_close_embed(channel, close_at):
    async for message in channel.history(limit=100):
        custom_ids = {
            getattr(component, "custom_id", None)
            for row in message.components
            for component in getattr(row, "children", ())
        }
        if "request_close_now" in custom_ids and "request_reopen" in custom_ids:
            await message.edit(
                embed=_request_auto_close_embed(close_at, _request_auto_close_title(channel.topic)),
                view=RequestAutoCloseView(),
            )
            return


async def _remove_request_auto_close_controls(channel):
    try:
        async for message in channel.history(limit=100):
            custom_ids = {
                getattr(component, "custom_id", None)
                for row in message.components
                for component in getattr(row, "children", ())
            }
            if custom_ids.intersection({"request_autoclose_start", "request_close_now", "request_reopen"}):
                await message.edit(view=None)
                return
    except (discord.Forbidden, discord.HTTPException) as error:
        print(f"Could not remove request auto-close controls: {type(error).__name__}: {error}")


async def _request_auto_close_after_inactivity(channel_id, close_at):
    task = asyncio.current_task()
    try:
        remaining = (close_at - datetime.now(timezone.utc)).total_seconds()
        if remaining > 0:
            await asyncio.sleep(remaining)

        async with claim_lock(channel_id):
            channel = await client.fetch_channel(channel_id)
            if channel.name.startswith("closed-") or await _find_active_request_auto_close_message(channel) is None:
                return
            latest_close_at = _request_deadline_after(await _request_latest_activity_at(channel))
            if latest_close_at > close_at:
                await _update_request_auto_close_embed(channel, latest_close_at)
                _schedule_request_auto_close(channel, latest_close_at)
                return
            await _close_drive_request_channel(
                channel.guild,
                channel,
                channel.topic,
                "Request auto-closed after 24 hours without a message",
            )
            await _remove_request_auto_close_controls(channel)
    except (discord.NotFound, discord.Forbidden, discord.HTTPException) as error:
        print(f"Could not auto-close request {channel_id}: {type(error).__name__}: {error}")
    finally:
        if REQUEST_AUTO_CLOSE_TASKS.get(channel_id) is task:
            REQUEST_AUTO_CLOSE_TASKS.pop(channel_id, None)


async def request_auto_close_on_message(message):
    channel = message.channel
    if message.guild is None or channel.id not in REQUEST_AUTO_CLOSE_TASKS:
        return
    if _is_request_auto_close_message(message):
        return
    async with claim_lock(channel.id):
        if channel.id not in REQUEST_AUTO_CLOSE_TASKS or channel.name.startswith("closed-"):
            return
        if _request_is_decided(channel.topic):
            close_at = _request_deadline_after(message.created_at)
            try:
                await _update_request_auto_close_embed(channel, close_at)
                _schedule_request_auto_close(channel, close_at)
            except discord.HTTPException as error:
                print(f"Could not reset request auto-close for {channel.id}: {type(error).__name__}: {error}")


async def start_request_auto_close():
    for guild in client.guilds:
        for channel in guild.text_channels:
            if not _request_is_decided(channel.topic):
                continue
            try:
                status_message = await _find_active_request_auto_close_message(channel)
                if status_message is None:
                    continue
                latest_activity_at = await _request_latest_activity_at(channel)
                latest_activity_at = max(latest_activity_at, status_message.created_at)
                close_at = _request_deadline_after(latest_activity_at)
                await _update_request_auto_close_embed(channel, close_at)
                _schedule_request_auto_close(channel, close_at)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException) as error:
                print(f"Could not restore request auto-close for {channel.id}: {type(error).__name__}: {error}")


client.add_listener(request_auto_close_on_message, "on_message")


def _request_close_permission(interaction):
    return _staff_can_review(interaction.user) or any(
        getattr(target, "id", None) == interaction.user.id
        for target in interaction.channel.overwrites
    )


async def _start_request_auto_close(interaction):
    if not _request_close_permission(interaction):
        await interaction.response.send_message("Only the requester or drive staff can close this request.", ephemeral=True)
        return
    if not _request_is_decided(interaction.channel.topic) or interaction.channel.name.startswith("closed-"):
        await interaction.response.send_message("This request has not been accepted or denied, or is already closed.", ephemeral=True)
        return

    await interaction.response.defer()
    try:
        async with claim_lock(interaction.channel.id):
            if await _find_active_request_auto_close_message(interaction.channel) is not None:
                await interaction.followup.send("Request auto-close is already active.", ephemeral=True)
                return
            title = _request_auto_close_title(interaction.channel.topic)
            await _activate_request_auto_close(interaction.channel, title)
            await interaction.edit_original_response(content="Auto-close started.", view=None)
    except (discord.HTTPException, ValueError) as error:
        await interaction.followup.send(str(error), ephemeral=True)


def _request_auto_close_title(topic):
    event_match = EVENT_CHANGE_MARKER.search(topic or "")
    if event_match and event_match.group(2) == "cancelled":
        return "Event change request cancelled"
    if event_match:
        return "Event change request auto-close scheduled"
    return "Drive request auto-close scheduled"


async def _activate_request_auto_close(channel, title=None, detail=None):
    started_at = datetime.fromtimestamp(int(datetime.now(timezone.utc).timestamp()), timezone.utc)
    close_at = started_at + REQUEST_AUTO_CLOSE_AFTER
    status_message = await channel.send(
        embed=_request_auto_close_embed(close_at, title or _request_auto_close_title(channel.topic), detail),
        view=RequestAutoCloseView(),
    )
    activity_at = max(started_at, status_message.created_at)
    close_at = _request_deadline_after(activity_at)
    if close_at != started_at + REQUEST_AUTO_CLOSE_AFTER:
        await status_message.edit(
            embed=_request_auto_close_embed(close_at, title or _request_auto_close_title(channel.topic), detail),
            view=RequestAutoCloseView(),
        )
    _schedule_request_auto_close(channel, close_at)
    return channel, status_message


async def _close_request_now(interaction):
    if not _request_close_permission(interaction):
        await interaction.response.send_message("Only the requester or drive staff can close this request.", ephemeral=True)
        return
    await interaction.response.defer()
    try:
        async with claim_lock(interaction.channel.id):
            channel = await interaction.guild.fetch_channel(interaction.channel.id)
            if not channel.name.startswith("closed-"):
                _cancel_request_auto_close(channel.id)
                channel = await _close_drive_request_channel(
                    interaction.guild,
                    channel,
                    channel.topic,
                    "Request closed manually",
                )
        await interaction.edit_original_response(
            content=None,
            embed=discord.Embed(title="Request closed", color=discord.Color.dark_grey()),
            view=None,
        )
    except (discord.HTTPException, ValueError) as error:
        await interaction.followup.send(str(error), ephemeral=True)


async def _reopen_request(interaction):
    if not _request_close_permission(interaction):
        await interaction.response.send_message("Only the requester or drive staff can reopen this request.", ephemeral=True)
        return
    await interaction.response.defer()
    try:
        async with claim_lock(interaction.channel.id):
            if await _find_active_request_auto_close_message(interaction.channel) is None:
                await interaction.followup.send("Request auto-close is already stopped.", ephemeral=True)
                return
            _cancel_request_auto_close(interaction.channel.id)
            await interaction.edit_original_response(
                content=None,
                embed=discord.Embed(
                    title="Auto-close stopped",
                    description="This request remains open.",
                    color=discord.Color.dark_grey(),
                ),
                view=RequestDecisionCloseView(),
            )
    except (discord.HTTPException, ValueError) as error:
        await interaction.followup.send(str(error), ephemeral=True)


class RequestDecisionCloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close", style=discord.ButtonStyle.secondary, custom_id="request_autoclose_start")
    async def start_auto_close(self, interaction, button):
        await _start_request_auto_close(interaction)


class RequestAutoCloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close now", style=discord.ButtonStyle.danger, custom_id="request_close_now")
    async def close_now(self, interaction, button):
        await _close_request_now(interaction)

    @discord.ui.button(label="Reopen (stop auto-close)", style=discord.ButtonStyle.success, custom_id="request_reopen")
    async def reopen(self, interaction, button):
        await _reopen_request(interaction)


async def _close_drive_request_channel(guild, channel, topic, reason):
    category = await get_or_create_overflow_category(
        guild,
        closed_drive_requests_group_id,
        "Closed Drive Requests",
        "Auto-create next closed drive request category because existing ones are full",
    )
    if category is None:
        raise ValueError("I couldn't find or create a closed drive request category.")

    overwrites = dict(channel.overwrites)
    for target, overwrite in list(overwrites.items()):
        if isinstance(target, discord.Member) and target.id != guild.me.id:
            locked = discord.PermissionOverwrite.from_pair(*overwrite.pair())
            locked.send_messages = False
            overwrites[target] = locked
    closed_name = channel.name if channel.name.startswith("closed-") else f"closed-{channel.name}"
    closed_topic = with_claim(topic, claim_owner(channel.topic))
    return await channel.edit(
        name=closed_name[:100],
        topic=closed_topic,
        category=category,
        overwrites=overwrites,
        reason=reason,
    )


def _event_embed(host_name, event_date, event_time, invite_message):
    embed = discord.Embed(
        title=f"{host_name} Drive Event | {event_date.isoformat()}",
        description=invite_message,
        color=discord.Color.green(),
    )
    embed.add_field(name="Time", value=event_time, inline=True)
    embed.set_thumbnail(url=f"{thumbnail}")
    return embed


async def _event_details_for_thread(thread):
    try:
        message = await thread.fetch_message(thread.id)
    except discord.NotFound as error:
        raise ValueError("The event's original post could not be found.") from error

    if not message.embeds:
        return "00:00", message.content or ""

    embed = message.embeds[0]
    event_time = next(
        (field.value.strip() for field in embed.fields if field.name.casefold() == "time"),
        "00:00",
    )
    return event_time, embed.description or message.content or ""


async def _event_time_for_thread(thread):
    event_time, _ = await _event_details_for_thread(thread)
    return event_time


async def _create_event_post(guild, host_name, event_date, event_time, invite_message, ours=False):
    forum = await _events_forum(guild)
    tags = []
    if ours:
        tag = discord.utils.get(forum.available_tags, id=ours_tag_id)
        if tag is None:
            raise ValueError("The configured ours_tag_id was not found in the events calendar forum.")
        tags.append(tag)

    post = await forum.create_thread(
        name=f"{event_date.isoformat()} - {host_name}"[:100],
        embed=_event_embed(host_name, event_date, event_time, invite_message),
        applied_tags=tags,
        reason="Add VTC drive event to the events calendar",
    )
    thread = post.thread
    await _save_drive_event(event_date, event_time, invite_message, thread)
    await _update_event_index(forum)
    return thread


def _event_index_descriptions(entries, max_length=3900):
    lines = [
        f"- {event_date.isoformat()} {event_time} | {'**Our event** | ' if not is_other else ''}[{host_name}]({jump_url})"
        for is_other, event_date, event_time, host_name, jump_url in entries
    ]
    if not lines:
        return ["No upcoming events."]

    pages = []
    page_lines = []
    page_length = 0
    for line in lines:
        if page_lines and page_length + len(line) + 1 > max_length:
            pages.append("\n".join(page_lines))
            page_lines = []
            page_length = 0
        page_lines.append(line)
        page_length += len(line) + (1 if len(page_lines) > 1 else 0)
    if page_lines:
        pages.append("\n".join(page_lines))
    return pages


async def _update_event_index(forum):
    today = date.today()
    entries = []
    pinned_threads = []
    async for thread in _forum_threads(forum):
        if thread.name == EVENT_INDEX_POST_NAME:
            continue
        try:
            if getattr(getattr(thread, "flags", None), "pinned", False):
                pinned_threads.append(thread)
            if thread.archived:
                continue
            event_date = await _event_date_for_thread(thread)
            if event_date is None or event_date < today:
                continue
            event_time = await _event_time_for_thread(thread)
            ours = any(tag.id == ours_tag_id for tag in thread.applied_tags)
            host_name = thread.name.split(" - ", 1)[-1]
            entries.append((not ours, event_date, event_time, host_name, thread.jump_url))
        except Exception as error:
            print(f"Could not add event {thread.id} to index: {type(error).__name__}: {error}")

    entries.sort(key=lambda entry: (entry[0], entry[1], entry[2]))
    descriptions = _event_index_descriptions(entries)
    embeds = []
    for page_number, description in enumerate(descriptions, start=1):
        embed = discord.Embed(
            title="Upcoming Events" if page_number == 1 else f"Upcoming Events ({page_number})",
            description=description,
            color=discord.Color.green(),
        )
        embed.set_footer(text=f"Event index page {page_number}")
        embeds.append(embed)

    index_thread = next((thread for thread in forum.threads if thread.name == EVENT_INDEX_POST_NAME), None)
    if index_thread is None:
        async for thread in forum.archived_threads(limit=None):
            if thread.name == EVENT_INDEX_POST_NAME:
                index_thread = thread
                break
    if index_thread is None:
        created = await forum.create_thread(
            name=EVENT_INDEX_POST_NAME,
            embed=embeds[0],
            reason="Create pinned upcoming events index",
        )
        index_thread = created.thread
        starter = created.message
    else:
        if index_thread.archived:
            index_thread = await index_thread.edit(archived=False)
        starter = await index_thread.fetch_message(index_thread.id)
        await starter.edit(embed=embeds[0])

    existing_pages = []
    async for message in index_thread.history(limit=None, oldest_first=True):
        if message.id == starter.id:
            continue
        if any(
            embed.footer and embed.footer.text.startswith("Event index page ")
            for embed in message.embeds
        ):
            existing_pages.append(message)

    for page_offset, embed in enumerate(embeds[1:]):
        if page_offset < len(existing_pages):
            await existing_pages[page_offset].edit(embed=embed)
        else:
            await index_thread.send(embed=embed)
    for stale_page in existing_pages[len(embeds) - 1:]:
        await stale_page.delete()

    for thread in pinned_threads:
        if thread.id == index_thread.id:
            continue
        was_archived = thread.archived
        if was_archived:
            thread = await thread.edit(archived=False)
        await thread.edit(pinned=False, reason="Reserve the forum's single pin for the upcoming events index")
        if was_archived:
            await thread.edit(archived=True, reason="Restore archived event after updating forum pins")
    if not getattr(getattr(index_thread, "flags", None), "pinned", False):
        await index_thread.edit(pinned=True, reason="Keep upcoming events index at the top")
# endregion


# region Drive request interactions and commands
async def _create_drive_request_ticket(interaction, host_name, event_date, event_time, invite_message):
    user_slug = re.sub(r"[^a-z0-9-]", "", interaction.user.name.lower().replace(" ", "-")) or str(interaction.user.id)
    channel_name = f"drive-request-{event_date:%Y%m%d}-{user_slug}"[:100]
    overwrites = {
        interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False),
        interaction.user: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True),
        interaction.guild.me: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True),
    }
    for role_id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT:
        role = interaction.guild.get_role(role_id)
        if role is not None:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)

    category = await get_or_create_overflow_category(
        interaction.guild,
        drive_request_group_id,
        "Drive Requests",
        "Auto-create next drive request category because existing ones are full",
    )
    if category is None:
        raise ValueError("I couldn't create a drive request category because the server category config is invalid.")

    channel = await interaction.guild.create_text_channel(
        name=channel_name,
        topic=_request_topic(event_date, "pending"),
        overwrites=overwrites,
        reason=f"Drive request for {event_date.isoformat()} submitted by {interaction.user}",
        category=category,
    )
    embed = _event_embed(host_name, event_date, event_time, invite_message)
    embed.title = f"Drive Request | {host_name} | {event_date.isoformat()}"
    embed.add_field(name="Claimed by", value="Unclaimed", inline=False)
    mentions = ", ".join(f"<@&{role_id}>" for role_id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT if role_id is not None)
    await channel.send(content=f"{mentions}\nRequest from {interaction.user.mention}", embed=embed, view=DriveRequestReviewView())
    await interaction.followup.send(f"Your drive request ticket is ready: {channel.mention}", ephemeral=True)


def _event_change_topic(event_id, status, requester_id):
    return f"[event-change={event_id};status={status};requester={requester_id}]"


def _event_change_lock(event_id):
    return EVENT_CHANGE_LOCKS.setdefault(event_id, asyncio.Lock())


async def _send_event_change_selection(interaction):
    forum = await _events_forum(interaction.guild)
    events = []
    async for thread in _forum_threads(forum):
        if thread.name == EVENT_INDEX_POST_NAME:
            continue
        try:
            event_date = await _event_date_for_thread(thread)
        except Exception as error:
            print(f"Could not inspect event {thread.id} for change requests: {type(error).__name__}: {error}")
            continue
        if event_date is not None and event_date >= date.today():
            events.append((event_date, thread))

    events.sort(key=lambda item: (item[0], item[1].name.casefold()))
    if not events:
        await interaction.followup.send("There are no upcoming events to suggest a change for.", ephemeral=True)
        return
    await interaction.followup.send(
        "Select the event you want to suggest a change for.",
        view=EventChangeSelectionView(events),
        ephemeral=True,
    )


async def _create_event_change_ticket(interaction, thread, changes):
    user_slug = re.sub(r"[^a-z0-9-]", "", interaction.user.name.lower().replace(" ", "-")) or str(interaction.user.id)
    channel_prefix = f"drive-request-event-change-{thread.id}-{user_slug}"
    counter = 1
    for channel in interaction.guild.text_channels:
        if channel.name.startswith(f"{channel_prefix}-"):
            try:
                counter = max(counter, int(channel.name.rsplit("-", 1)[-1]) + 1)
            except ValueError:
                pass

    channel_name = f"{channel_prefix}-{counter}"[:100]
    overwrites = {
        interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False),
        interaction.user: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True, attach_files=True),
        interaction.guild.me: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True),
    }
    for role_id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT:
        role = interaction.guild.get_role(role_id)
        if role is not None:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)

    category = await get_or_create_overflow_category(
        interaction.guild,
        drive_request_group_id,
        "Drive Requests",
        "Auto-create next drive request category because existing ones are full",
    )
    if category is None:
        raise ValueError("I couldn't create an event change request category because the server category config is invalid.")

    channel = await interaction.guild.create_text_channel(
        name=channel_name,
        topic=_event_change_topic(thread.id, "pending", interaction.user.id),
        overwrites=overwrites,
        reason=f"Event change request for {thread.name} submitted by {interaction.user}",
        category=category,
    )

    event_date = await _event_date_for_thread(thread)
    proposed_invite = changes.get("invite_message")
    embed = discord.Embed(
        title=f"Event Change Request | {thread.name}"[:256],
        description=proposed_invite or "No invite message change was requested.",
        color=discord.Color.gold(),
    )
    embed.add_field(name="Event", value=f"[{thread.name}]({thread.jump_url})", inline=False)
    embed.add_field(name="Current date", value=event_date.isoformat() if event_date else "Unknown", inline=True)
    embed.add_field(name="New date", value=changes.get("date") or "No change", inline=True)
    embed.add_field(name="New time", value=changes.get("time") or "No change", inline=True)
    embed.add_field(name="New host", value=changes.get("host_name") or "No change", inline=False)
    embed.add_field(name="Invite message", value="Change requested" if proposed_invite else "No change", inline=False)
    embed.add_field(
        name="Slot image",
        value="Upload an image here to add it alongside any existing event images after approval. For an image-only request, submit the form with all fields blank.",
        inline=False,
    )
    embed.add_field(name="Claimed by", value="Unclaimed", inline=False)
    mentions = ", ".join(f"<@&{role_id}>" for role_id in DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT if role_id is not None)
    await channel.send(
        content=f"{mentions}\nEvent change request from {interaction.user.mention}",
        embed=embed,
        view=EventChangeReviewView(),
    )
    await interaction.followup.send(f"Your event change request is ready: {channel.mention}", ephemeral=True)


class EventChangeSelect(discord.ui.Select):
    def __init__(self, events):
        start = events.page * 25
        page_events = events.events[start:start + 25]
        options = []
        for event_date, thread in page_events:
            event_name = thread.name
            date_prefix = f"{event_date.isoformat()} - "
            if event_name.startswith(date_prefix):
                event_name = event_name[len(date_prefix):]
            options.append(
                discord.SelectOption(
                    label=f"{event_date.isoformat()} - {event_name}"[:100],
                    value=str(thread.id),
                    description="Choose this event",
                )
            )
        super().__init__(
            placeholder="Choose an upcoming event",
            min_values=1,
            max_values=1,
            options=options,
            row=0,
        )

    async def callback(self, interaction):
        await interaction.response.send_modal(EventChangeModal(int(self.values[0])))


class EventChangePageButton(discord.ui.Button):
    def __init__(self, direction):
        self.direction = direction
        super().__init__(
            label="Previous" if direction < 0 else "Next",
            style=discord.ButtonStyle.secondary,
            row=1,
        )

    async def callback(self, interaction):
        view = self.view
        view.page += self.direction
        view.refresh()
        await interaction.response.edit_message(view=view)


class EventChangeSelectionView(discord.ui.View):
    def __init__(self, events, page=0):
        super().__init__(timeout=600)
        self.events = events
        self.page = page
        self.refresh()

    def refresh(self):
        self.clear_items()
        self.add_item(EventChangeSelect(self))
        if self.page > 0:
            self.add_item(EventChangePageButton(-1))
        if (self.page + 1) * 25 < len(self.events):
            self.add_item(EventChangePageButton(1))


class EventChangeModal(discord.ui.Modal, title="Suggest Event Changes"):
    event_date = discord.ui.TextInput(
        label="New date (YYYY-MM-DD, optional)",
        placeholder="Leave blank to keep the current date",
        required=False,
        max_length=10,
    )
    event_time = discord.ui.TextInput(
        label="New time (HH:MM, optional)",
        placeholder="Leave blank to keep the current time",
        required=False,
        max_length=5,
    )
    host_name = discord.ui.TextInput(
        label="New host / VTC (optional)",
        placeholder="Leave blank to keep the current host",
        required=False,
        max_length=100,
    )
    invite_message = discord.ui.TextInput(
        label="New invite message (optional)",
        placeholder="Leave blank to keep; for image-only, upload after submitting",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=4000,
    )

    def __init__(self, event_id):
        super().__init__()
        self.event_id = event_id

    async def on_submit(self, interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            changes = {
                "date": self.event_date.value.strip(),
                "time": self.event_time.value.strip(),
                "host_name": self.host_name.value.strip(),
                "invite_message": self.invite_message.value.strip(),
            }
            if changes["date"]:
                changes["date"] = _parse_event_date(changes["date"]).isoformat()
            if changes["time"]:
                changes["time"] = _parse_event_time(changes["time"])

            forum = await _events_forum(interaction.guild)
            thread = await client.fetch_channel(self.event_id)
            if not isinstance(thread, discord.Thread) or thread.parent_id != forum.id:
                raise ValueError("That event is no longer available in the events calendar.")
            await _create_event_change_ticket(interaction, thread, changes)
        except Exception as error:
            await _report_event_change_error(interaction, error)

    async def on_error(self, interaction, error):
        await _report_event_change_error(interaction, error)


async def _report_event_change_error(interaction, error):
    print(f"Event change request failed: {type(error).__name__}: {error}")
    message = str(error) if isinstance(error, ValueError) else "Something went wrong while creating this event change request. Please try again or contact event staff."
    try:
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
    except Exception as report_error:
        print(f"Could not report event change request error: {type(report_error).__name__}: {report_error}")


class DriveRequestModal(discord.ui.Modal, title="Drive Request"):
    event_date = discord.ui.TextInput(
        label="Event date (YYYY-MM-DD)",
        placeholder="2026-12-31",
        min_length=10,
        max_length=10,
    )
    event_time = discord.ui.TextInput(
        label="Event time (HH:MM, 24-hour)",
        placeholder="19:30",
        min_length=5,
        max_length=5,
    )
    host_name = discord.ui.TextInput(
        label="VTC / host name",
        max_length=100,
    )
    invite_message = discord.ui.TextInput(
        label="Invite message",
        style=discord.TextStyle.paragraph,
        max_length=4000,
    )

    def __init__(self, ours=False):
        super().__init__()
        self.ours = ours

    async def on_submit(self, interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            event_date = _parse_event_date(self.event_date.value)
            event_time = _parse_event_time(self.event_time.value)
            host_name = self.host_name.value.strip()
            invite_message = self.invite_message.value.strip()
            if not host_name or not invite_message:
                raise ValueError("Enter both the VTC/host name and invite message.")
            async with _date_lock(event_date):
                if await _date_is_booked(interaction.guild, event_date):
                    await interaction.followup.send(
                        "That day is already booked. Choose another date to try again.",
                        view=DriveRequestRetryView(ours=self.ours),
                        ephemeral=True,
                    )
                    return
                if self.ours:
                    post = await _create_event_post(interaction.guild, host_name, event_date, event_time, invite_message, ours=True)
                    await interaction.followup.send(f"Event added to the calendar: {post.mention}", ephemeral=True)
                else:
                    await _create_drive_request_ticket(interaction, host_name, event_date, event_time, invite_message)
        except Exception as error:
            await _report_drive_error(interaction, error, retry=True, ours=self.ours)

    async def on_error(self, interaction, error):
        await _report_drive_error(interaction, error, retry=True, ours=self.ours)


class DriveRequestRetryView(discord.ui.View):
    def __init__(self, ours=False):
        super().__init__(timeout=600)
        self.ours = ours

    @discord.ui.button(label="Try again", style=discord.ButtonStyle.primary, custom_id="drive_request_try_again")
    async def try_again(self, interaction, button):
        await interaction.response.send_modal(DriveRequestModal(ours=self.ours))

    async def on_error(self, interaction, error, item):
        await _report_drive_error(interaction, error)


class DriveRequestCloseView(discord.ui.View):
    def __init__(self, claimed_by=None):
        super().__init__(timeout=None)
        self.add_item(ClaimButton("drive_request", claimed_by))

    @discord.ui.button(label="Close", style=discord.ButtonStyle.secondary, custom_id="drive_request_close")
    async def close_request(self, interaction, button):
        await _start_request_auto_close(interaction)

    async def on_error(self, interaction, error, item):
        await _report_drive_error(interaction, error)


def _event_change_field(embed, name):
    field = next((field for field in embed.fields if field.name == name), None)
    return field.value if field is not None else "No change"


async def _find_event_change_request(channel):
    marker = EVENT_CHANGE_MARKER.search(channel.topic or "")
    if marker is None:
        raise ValueError("This is not an event change request.")
    messages = [message async for message in channel.history(limit=100)]
    request_message = next(
        (
            message for message in messages
            if message.embeds and message.embeds[0].title.startswith("Event Change Request | ")
        ),
        None,
    )
    if request_message is None:
        raise ValueError("The event change details could not be found in this channel.")
    return marker, request_message


async def _latest_request_image(channel, requester_id):
    async for message in channel.history(limit=100):
        if message.author.id != requester_id:
            continue
        for attachment in reversed(message.attachments):
            content_type = attachment.content_type or mimetypes.guess_type(attachment.filename)[0]
            if content_type and content_type.startswith("image/"):
                return attachment
    return None


def _event_host_for_thread(thread, embed):
    if " - " in thread.name:
        return thread.name.split(" - ", 1)[1].strip()
    title = embed.title or ""
    suffix = " Drive Event |"
    if suffix in title:
        return title.split(suffix, 1)[0].strip()
    return thread.name.strip()


async def _apply_event_change(forum, event, request_message, requester_id):
    if event.archived:
        event = await event.edit(archived=False, reason="Review an event change request")
    starter = await event.fetch_message(event.id)
    request_embed = request_message.embeds[0]
    current_date = await _event_date_for_thread(event)
    if current_date is None:
        raise ValueError("The selected event no longer has a readable date.")
    current_time, current_invite = await _event_details_for_thread(event)
    current_embed = starter.embeds[0] if starter.embeds else _event_embed(
        _event_host_for_thread(event, discord.Embed()),
        current_date,
        current_time,
        current_invite,
    )
    current_host = _event_host_for_thread(event, current_embed)

    date_value = _event_change_field(request_embed, "New date")
    new_date = _parse_event_date(date_value) if date_value != "No change" else current_date
    time_value = _event_change_field(request_embed, "New time")
    new_time = _parse_event_time(time_value) if time_value != "No change" else current_time
    host_value = _event_change_field(request_embed, "New host")
    new_host = host_value.strip() if host_value != "No change" else current_host
    if not new_host:
        raise ValueError("The event host could not be determined.")
    invite_changed = _event_change_field(request_embed, "Invite message") == "Change requested"
    new_invite = request_embed.description if invite_changed else current_invite

    updated_embed = current_embed.copy()
    updated_embed.title = f"{new_host} Drive Event | {new_date.isoformat()}"
    updated_embed.description = new_invite
    time_index = next(
        (index for index, field in enumerate(updated_embed.fields) if field.name.casefold() == "time"),
        None,
    )
    if time_index is None:
        updated_embed.add_field(name="Time", value=new_time, inline=True)
    else:
        updated_embed.set_field_at(time_index, name="Time", value=new_time, inline=True)

    image_attachment = await _latest_request_image(
        request_message.channel,
        requester_id,
    )
    if not any((
        date_value != "No change",
        time_value != "No change",
        host_value != "No change",
        invite_changed,
        image_attachment is not None,
    )):
        raise ValueError("No event changes or slot image were provided in this request.")

    updated_embeds = [updated_embed, *starter.embeds[1:]]
    if image_attachment is not None:
        # Discord renders and refreshes attachment CDN URLs supplied without their expiring signature.
        image_url = image_attachment.url.split("?", 1)[0]
        if not any((embed.image.url or "").split("?", 1)[0] == image_url for embed in updated_embeds):
            if len(updated_embeds) >= 10:
                raise ValueError("This event post already has the maximum number of embeds. Remove an embed before applying the image.")
            updated_embeds.append(discord.Embed().set_image(url=image_url))

    await event.edit(
        name=f"{new_date.isoformat()} - {new_host}"[:100],
        reason="Apply approved event change request",
    )
    await starter.edit(embeds=updated_embeds)

    try:
        await _update_event_index(forum)
    except Exception as error:
        print(f"Event change applied, but the upcoming-events index could not be refreshed: {type(error).__name__}: {error}")
        return "The event was updated, but the upcoming-events index could not be refreshed. Please notify an administrator."
    return None


async def _review_event_change(interaction, apply_changes):
    if not _staff_can_review(interaction.user):
        await interaction.response.send_message("You do not have permission to review event changes.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        marker, _ = await _find_event_change_request(interaction.channel)
        event_id = int(marker.group(1))
        async with _event_change_lock(event_id):
            channel = await interaction.guild.fetch_channel(interaction.channel.id)
            marker, request_message = await _find_event_change_request(channel)
            if channel.name.startswith("closed-") or marker.group(2) != "pending":
                await interaction.followup.send("This event change request has already been reviewed.", ephemeral=True)
                return

            forum = await _events_forum(interaction.guild)
            event = await client.fetch_channel(event_id)
            if not isinstance(event, discord.Thread) or event.parent_id != forum.id:
                raise ValueError("The selected event is no longer available in the events calendar.")

            index_warning = None
            if apply_changes:
                current_date = await _event_date_for_thread(event)
                if current_date is None:
                    raise ValueError("The selected event no longer has a readable date.")
                proposed_date = _event_change_field(request_message.embeds[0], "New date")
                if proposed_date != "No change":
                    new_date = _parse_event_date(proposed_date)
                    if new_date != current_date:
                        async with _date_lock(new_date):
                            if await _date_is_booked(
                                interaction.guild,
                                new_date,
                                exclude_event_id=event.id,
                            ):
                                raise ValueError("That date is already booked. The event change was not applied.")
                            requester_id = int(marker.group(3))
                            index_warning = await _apply_event_change(
                                forum,
                                event,
                                request_message,
                                requester_id,
                            )
                    else:
                        requester_id = int(marker.group(3))
                        index_warning = await _apply_event_change(
                            forum,
                            event,
                            request_message,
                            requester_id,
                        )
                else:
                    requester_id = int(marker.group(3))
                    index_warning = await _apply_event_change(
                        forum,
                        event,
                        request_message,
                        requester_id,
                    )

            status = "applied" if apply_changes else "rejected"
            channel = await update_claim_topic(
                channel,
                _event_change_topic(event_id, status, int(marker.group(3))),
                f"Event change request {status}",
            )
            await interaction.message.edit(view=None)
            message = (
                "The suggested changes were applied to the event."
                if apply_changes
                else "The event change request was rejected."
            )
            if index_warning:
                message = f"{message} {index_warning}"
            decision_embed = discord.Embed(
                title="Event change request applied" if apply_changes else "Event change request rejected",
                description=message,
                color=discord.Color.green() if apply_changes else discord.Color.red(),
            )
            await channel.send(embed=decision_embed, view=RequestDecisionCloseView())
            await interaction.followup.send(message, ephemeral=True)
    except Exception as error:
        await _report_event_change_error(interaction, error)


class EventChangeReviewView(discord.ui.View):
    def __init__(self, claimed_by=None):
        super().__init__(timeout=None)
        self.add_item(ClaimButton("drive_request", claimed_by))

    @discord.ui.button(label="Apply Event Changes", style=discord.ButtonStyle.success, custom_id="event_change_apply")
    async def apply_changes(self, interaction, button):
        await _review_event_change(interaction, apply_changes=True)

    @discord.ui.button(label="Reject Event Change", style=discord.ButtonStyle.danger, custom_id="event_change_reject")
    async def reject_change(self, interaction, button):
        await _review_event_change(interaction, apply_changes=False)

class DriveRequestReviewView(discord.ui.View):
    def __init__(self, claimed_by=None):
        super().__init__(timeout=None)
        self.add_item(ClaimButton("drive_request", claimed_by, panel="review"))

    @discord.ui.button(label="Accept Drive Request", style=discord.ButtonStyle.success, custom_id="drive_request_accept")
    async def accept_request(self, interaction, button):
        if not _staff_can_review(interaction.user):
            await interaction.response.send_message("You do not have permission to review drive requests.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        marker = DRIVE_DATE_MARKER.search(interaction.channel.topic or "")
        if marker is None:
            await interaction.followup.send("This is not a date-based drive request ticket.", ephemeral=True)
            return
        event_date = date.fromisoformat(marker.group(1))
        async with _date_lock(event_date):
            marker = DRIVE_DATE_MARKER.search(interaction.channel.topic or "")
            if marker is None or marker.group(2) != "pending":
                await interaction.followup.send("This drive request has already been reviewed.", ephemeral=True)
                return
            try:
                if await _date_is_booked(interaction.guild, event_date, exclude_channel_id=interaction.channel.id):
                    await interaction.followup.send("That day is already booked; this request was not accepted.", ephemeral=True)
                    return
                messages = [message async for message in interaction.channel.history(limit=20)]
                request_message = next((
                    message for message in messages
                    if message.embeds and message.embeds[0].title.startswith("Drive Request | ")
                ), None)
                if request_message is None:
                    raise ValueError("The drive request details could not be found in this ticket.")
                embed = request_message.embeds[0]
                host_name = embed.title[len("Drive Request | "):].rsplit(" | ", 1)[0].strip()
                invite_message = embed.description
                event_time = next((
                    field.value for field in embed.fields
                    if field.name.casefold() == "time"
                ), "00:00")
                event_time = _parse_event_time(event_time)
                if not host_name or not invite_message:
                    raise ValueError("The VTC/host name or invite message is missing from this ticket.")
                post = await _create_event_post(interaction.guild, host_name, event_date, event_time, invite_message)
                updated_channel = await update_claim_topic(interaction.channel, _request_topic(event_date, "accepted"), "Drive request accepted")
                await request_message.edit(view=None)
                decision_embed = discord.Embed(
                    title="Drive request approved",
                    description=f"The event was added to the calendar: {post.mention}",
                    color=discord.Color.green(),
                )
                await updated_channel.send(
                    embed=decision_embed,
                    view=RequestDecisionCloseView(),
                )
                await interaction.followup.send("Drive request accepted and posted in the events calendar.", ephemeral=True)
            except Exception as error:
                await _report_drive_error(interaction, error)

    @discord.ui.button(label="Deny Drive Request", style=discord.ButtonStyle.danger, custom_id="drive_request_deny")
    async def deny_request(self, interaction, button):
        if not _staff_can_review(interaction.user):
            await interaction.response.send_message("You do not have permission to review drive requests.", ephemeral=True)
            return
        marker = DRIVE_DATE_MARKER.search(interaction.channel.topic or "")
        if marker is None or marker.group(2) != "pending":
            await interaction.response.send_message("This drive request is not pending review.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        event_date = date.fromisoformat(marker.group(1))
        async with _date_lock(event_date):
            marker = DRIVE_DATE_MARKER.search(interaction.channel.topic or "")
            if marker is None or marker.group(2) != "pending":
                await interaction.followup.send("This drive request has already been reviewed.", ephemeral=True)
                return
            try:
                async with claim_lock(interaction.channel.id):
                    channel = await interaction.guild.fetch_channel(interaction.channel.id)
                    current_marker = DRIVE_DATE_MARKER.search(channel.topic or "")
                    if channel.name.startswith("closed-") or current_marker is None or current_marker.group(2) != "pending":
                        await interaction.followup.send("This drive request has already been reviewed or closed.", ephemeral=True)
                        return
                    channel = await channel.edit(
                        topic=with_claim(_request_topic(event_date, "denied"), claim_owner(channel.topic)),
                        reason="Drive request denied",
                    )
                await interaction.message.edit(view=None)
                decision_embed = discord.Embed(
                    title="Drive request denied",
                    description="This drive request was denied. Please contact staff if you have questions.",
                    color=discord.Color.red(),
                )
                await channel.send(
                    embed=decision_embed,
                    view=RequestDecisionCloseView(),
                )
                await interaction.followup.send("Drive request denied.", ephemeral=True)
            except Exception as error:
                await _report_drive_error(interaction, error)

    async def on_error(self, interaction, error, item):
        await _report_drive_error(interaction, error)


@client.tree.command(name="add_our_event", description="Add and pin a VTC-hosted event in the events calendar", guild=GUILD_ID)
async def add_our_event(interaction: discord.Interaction):
    if not _staff_can_review(interaction.user):
        await interaction.response.send_message("You do not have permission to add events.", ephemeral=True)
        return
    await interaction.response.send_modal(DriveRequestModal(ours=True))
# endregion