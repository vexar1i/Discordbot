import asyncio
from datetime import datetime, timedelta, timezone

from Bot.tickets.claims import (
    ClaimButton,
    claim_lock,
    claim_owner,
)


TICKET_AUTO_CLOSE_AFTER = timedelta(hours=24)
_ticket_auto_close_tasks = {}


def _auto_close_label(channel):
    return "Application" if channel.name.startswith(("application-", "closed-application-")) else "Ticket"


async def _ticket_latest_activity_at(channel):
    async for message in channel.history(limit=100):
        if _is_ticket_auto_close_message(message):
            continue
        return message.created_at
    return channel.created_at


def _is_ticket_auto_close_message(message):
    return any(embed.title.startswith(("Ticket auto-close", "Application auto-close")) for embed in getattr(message, "embeds", ()))


def _is_active_ticket_auto_close_message(message):
    custom_ids = {
        getattr(component, "custom_id", None)
        for row in getattr(message, "components", ())
        for component in getattr(row, "children", ())
    }
    return any(embed.title in ("Ticket auto-close active", "Application auto-close active") for embed in getattr(message, "embeds", ())) and {
        "confirm_close_ticket",
        "stop_ticket_autoclose",
    }.issubset(custom_ids)


async def _find_active_ticket_auto_close_message(channel):
    async for message in channel.history(limit=100):
        if _is_active_ticket_auto_close_message(message):
            return message
    return None


def _ticket_auto_close_embed(last_activity_at=None, state="active", label="Ticket"):
    if state == "closed":
        return discord.Embed(
            title=f"{label} auto-close",
            description=f"This {label.lower()} is closed.",
            color=discord.Color.dark_grey(),
        )
    if state == "stopped":
        return discord.Embed(
            title=f"{label} auto-close",
            description=f"Auto-close is stopped for this {label.lower()}.",
            color=discord.Color.dark_grey(),
        )
    close_at = last_activity_at + TICKET_AUTO_CLOSE_AFTER
    timestamp = int(close_at.timestamp())
    return discord.Embed(
        title=f"{label} auto-close active",
        description=(
            f"This {label.lower()} will be permanently deleted after 24 hours without a message.\n"
            f"Scheduled close: <t:{timestamp}:F> (<t:{timestamp}:R>).\n"
            "A new message resets the timer."
        ),
        color=discord.Color.orange(),
    )


async def _upsert_ticket_auto_close_embed(channel, last_activity_at=None, state="active"):
    embed = _ticket_auto_close_embed(last_activity_at, state, _auto_close_label(channel))
    view = ConfirmCloseTicketButton() if state == "active" else None
    async for message in channel.history(limit=100):
        if _is_ticket_auto_close_message(message):
            await message.edit(embed=embed, view=view)
            return message
    return await channel.send(embed=embed, view=view)


async def _update_existing_ticket_auto_close_embed(channel, state):
    embed = _ticket_auto_close_embed(state=state, label=_auto_close_label(channel))
    async for message in channel.history(limit=100):
        if _is_ticket_auto_close_message(message):
            await message.edit(embed=embed, view=None)
            return True
    return False


async def _refresh_ticket_auto_close(channel, last_activity_at):
    if channel.name.startswith("closed-"):
        _schedule_ticket_auto_close(channel, last_activity_at)
        return
    status_message = await _upsert_ticket_auto_close_embed(channel, last_activity_at)
    effective_activity_at = max(last_activity_at, status_message.created_at)
    if effective_activity_at > last_activity_at:
        await status_message.edit(
            embed=_ticket_auto_close_embed(effective_activity_at, label=_auto_close_label(channel)),
            view=ConfirmCloseTicketButton(),
        )
    _schedule_ticket_auto_close(channel, effective_activity_at)


async def _restore_ticket_close_panel(channel):
    async for message in channel.history(limit=100):
        custom_ids = {
            getattr(component, "custom_id", None)
            for row in getattr(message, "components", ())
            for component in getattr(row, "children", ())
        }
        if "close_ticket_approved" in custom_ids and "ticket_autoclose_toggle" in custom_ids:
            await message.edit(view=CloseTicketButton(claimed_by=claim_owner(channel.topic)))
            return


def _schedule_ticket_auto_close(channel, last_activity_at):
    existing_task = _ticket_auto_close_tasks.get(channel.id)
    if existing_task is not None and existing_task is not asyncio.current_task():
        existing_task.cancel()
    if channel.name.startswith("closed-"):
        _ticket_auto_close_tasks.pop(channel.id, None)
        return
    _ticket_auto_close_tasks[channel.id] = asyncio.create_task(
        _ticket_auto_close_after_inactivity(channel.id, last_activity_at)
    )


def _cancel_ticket_auto_close(channel_id):
    task = _ticket_auto_close_tasks.pop(channel_id, None)
    if task is not None and task is not asyncio.current_task():
        task.cancel()


async def _ticket_auto_close_after_inactivity(channel_id, last_activity_at):
    task = asyncio.current_task()
    try:
        now = datetime.now(timezone.utc)
        remaining = TICKET_AUTO_CLOSE_AFTER - (now - last_activity_at)
        if remaining.total_seconds() > 0:
            await asyncio.sleep(remaining.total_seconds())

        async with claim_lock(channel_id):
            channel = await client.fetch_channel(channel_id)
            if channel.name.startswith("closed-") or await _find_active_ticket_auto_close_message(channel) is None:
                return
            latest_activity_at = await _ticket_latest_activity_at(channel)
            if latest_activity_at > last_activity_at:
                await _refresh_ticket_auto_close(channel, latest_activity_at)
                return
        await _close_ticket_channel(
            channel,
            f"{_auto_close_label(channel)} auto-closed after 24 hours without a message",
            only_if_auto_close=True,
            last_activity_at=last_activity_at,
        )
    except (discord.NotFound, discord.Forbidden, discord.HTTPException) as error:
        print(f"Could not auto-close ticket {channel_id}: {type(error).__name__}: {error}")
        await dm_error_report(error, f"ticket auto-close channel:{channel_id}")
    finally:
        if _ticket_auto_close_tasks.get(channel_id) is task:
            _ticket_auto_close_tasks.pop(channel_id, None)


async def start_ticket_auto_close():
    for guild in client.guilds:
        for channel in guild.text_channels:
            if channel.name.startswith(("closed-ticket-", "closed-application-")):
                try:
                    await _close_ticket_channel_locked(channel, f"Delete previously closed {_auto_close_label(channel).lower()}")
                except discord.NotFound:
                    continue
                except discord.HTTPException as error:
                    print(f"Could not delete closed {_auto_close_label(channel).lower()} {channel.id}: {type(error).__name__}: {error}")
                    await dm_error_report(error, f"closed {_auto_close_label(channel).lower()} cleanup channel:{channel.id}")
                continue
            if not channel.name.startswith(("ticket-", "application-")):
                continue
            try:
                last_activity_at = await _ticket_latest_activity_at(channel)
                await _restore_ticket_close_panel(channel)
                status_message = await _find_active_ticket_auto_close_message(channel)
                if status_message is not None:
                    last_activity_at = max(last_activity_at, status_message.created_at)
                    await _refresh_ticket_auto_close(channel, last_activity_at)
                else:
                    await _update_existing_ticket_auto_close_embed(channel, "stopped")
            except (discord.NotFound, discord.Forbidden, discord.HTTPException) as error:
                print(f"Could not restore auto-close for ticket {channel.id}: {type(error).__name__}: {error}")


async def ticket_auto_close_on_message(message):
    channel = message.channel
    if message.guild is None or not channel.name.startswith(("ticket-", "application-")):
        return
    if _is_ticket_auto_close_message(message):
        return
    async with claim_lock(channel.id):
        if channel.id not in _ticket_auto_close_tasks or channel.name.startswith("closed-"):
            return
        if await _find_active_ticket_auto_close_message(channel) is None:
            return
        await _refresh_ticket_auto_close(channel, message.created_at)


client.add_listener(ticket_auto_close_on_message, "on_message")


async def _close_ticket_channel(channel, reason, only_if_auto_close=False, last_activity_at=None):
    async with claim_lock(channel.id):
        channel = await client.fetch_channel(channel.id)
        if channel.name.startswith("closed-"):
            return channel
        if only_if_auto_close and await _find_active_ticket_auto_close_message(channel) is None:
            return channel
        if only_if_auto_close and last_activity_at is not None:
            latest_activity_at = await _ticket_latest_activity_at(channel)
            if latest_activity_at > last_activity_at:
                await _refresh_ticket_auto_close(channel, latest_activity_at)
                return channel
        return await _close_ticket_channel_locked(channel, reason)


async def _close_ticket_channel_locked(channel, reason):
    if not channel.name.startswith(("ticket-", "closed-ticket-", "application-", "closed-application-")):
        raise ValueError("Only ticket or application channels can be deleted by this close action.")
    await channel.delete(reason=reason)
    pending_task = _ticket_auto_close_tasks.pop(channel.id, None)
    if pending_task is not None and pending_task is not asyncio.current_task():
        pending_task.cancel()


# region Ticket system & Ticket commands
# --------------------------------------------------------------------------------------------
async def _report_contact_error(interaction, error):
    print(f"Contact Us interaction failed: {type(error).__name__}: {error}")
    message = "Something went wrong while creating your contact channel. Please try again or contact staff."
    try:
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
    except Exception as report_error:
        print(f"Could not report Contact Us error: {type(report_error).__name__}: {report_error}")


# --------------------------------------------------------------------------------------------
# region Ticket button class
async def _create_contact_ticket(interaction: discord.Interaction, request_type: str):
    import re

    clean_username = re.sub(r'[^a-z0-9_-]', '', interaction.user.name.lower()) or str(interaction.user.id)
    counter = 1
    for channel in interaction.guild.text_channels:
        if channel.name.startswith((f"ticket-{clean_username}-", f"closed-ticket-{clean_username}-")):
            try:
                counter = max(counter, int(channel.name.split('-')[-1]) + 1)
            except ValueError:
                pass

    channel_name = f"ticket-{clean_username}-{request_type.lower().replace(' ', '-')}-{counter}"[:100]
    overwrites = {
        interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False),
        interaction.user: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True),
        interaction.guild.me: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True),
    }
    for role_id in TICKET_CHANNEL_ROLES_DEFAULT:
        role = interaction.guild.get_role(role_id)
        if role:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)

    category = await get_or_create_overflow_category(
        interaction.guild,
        ticket_group_id,
        "Tickets",
        "Auto-create next ticket category because existing ones are full",
    )
    if category is None:
        await interaction.followup.send("I couldn't create a ticket category because the server category config is invalid.", ephemeral=True)
        return

    channel = await interaction.guild.create_text_channel(
        name=channel_name,
        overwrites=overwrites,
        reason=f"New {request_type.lower()} ticket for {interaction.user.name}",
        category=category,
    )
    embed = discord.Embed(
        title=request_type,
        description=ticket_text.format(member=interaction.user),
        color=discord.Color.red(),
    )
    embed.set_thumbnail(url=f"{thumbnail}")
    embed.add_field(name="Claimed by", value="Unclaimed", inline=False)
    ticket_message = await channel.send(
        content=', '.join(f"<@&{role_id}>" for role_id in TICKET_CHANNEL_ROLES_DEFAULT if role_id is not None),
        embed=embed,
        view=CloseTicketButton(),
    )
    await interaction.followup.send(f"Your {request_type.lower()} channel is ready: {channel.mention}", ephemeral=True)


class ContactUsView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Contact support", style=discord.ButtonStyle.primary, custom_id="contact_us_support")
    async def contact_support(self, interaction, button):
        await interaction.response.defer(ephemeral=True, thinking=True)
        await _create_contact_ticket(interaction, "Support")

    @discord.ui.button(label="Drive request", style=discord.ButtonStyle.success, custom_id="contact_us_drive")
    async def drive_request(self, interaction, button):
        await interaction.response.send_modal(DriveRequestModal())

    @discord.ui.button(label="Suggest event change", style=discord.ButtonStyle.primary, custom_id="contact_us_event_change")
    async def suggest_event_change(self, interaction, button):
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await _send_event_change_selection(interaction)
        except Exception as error:
            await _report_event_change_error(interaction, error)

    @discord.ui.button(label="Something else", style=discord.ButtonStyle.secondary, custom_id="contact_us_other")
    async def something_else(self, interaction, button):
        await interaction.response.defer(ephemeral=True, thinking=True)
        await _create_contact_ticket(interaction, "Other")

    async def on_error(self, interaction, error, item):
        await _report_contact_error(interaction, error)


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

        category = await get_or_create_overflow_category(
            interaction.guild,
            ticket_group_id,
            "Tickets",
            "Auto-create next ticket category because existing ones are full",
        )
        if category is None:
            await interaction.response.send_message("I couldn't create a ticket category because the server category config is invalid.", ephemeral=True)
            return

        channel = await interaction.guild.create_text_channel(
            name=channel_name,
            overwrites=overwrites,
            reason=f"New ticket channel for {interaction.user.name}",
            category=category
        )
        embed = discord.Embed(
            title="Ticket", 
            description=ticket_text.format(member=interaction.user), 
            color=discord.Color.red()
            )
        embed.set_thumbnail(url=f"{thumbnail}")
        embed.add_field(name="Claimed by", value="Unclaimed", inline=False)
        view = CloseTicketButton()
        await channel.send(content=', '.join([f"<@&{role_id}>" for role_id in TICKET_CHANNEL_ROLES_DEFAULT if role_id is not None]),embed=embed, view=view)
        await interaction.response.send_message("Ticket process started!", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ticket close button class
class CloseTicketButton(discord.ui.View):
    def __init__(self, claimed_by=None)-> None:
        super().__init__(timeout=None)  # No timeout for the view
        self.add_item(ClaimButton("ticket", claimed_by))

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red, custom_id="close_ticket_approved")
    async def approve_application_button_callback(self, interaction, button):
        if interaction.channel.name.startswith("closed-"):
            await interaction.response.send_message("This ticket is already closed.", ephemeral=True)
            try:
                await interaction.message.edit(view=None)
            except discord.HTTPException:
                pass
            return
        await interaction.response.defer(ephemeral=True)
        async with claim_lock(interaction.channel.id):
            channel = await client.fetch_channel(interaction.channel.id)
            if channel.name.startswith("closed-"):
                await interaction.followup.send("This ticket is already closed.", ephemeral=True)
                return
            if await _find_active_ticket_auto_close_message(channel) is not None:
                await interaction.followup.send("Ticket auto-close is already active.", ephemeral=True)
                return
            await _refresh_ticket_auto_close(channel, datetime.now(timezone.utc))
        await interaction.followup.send("Ticket auto-close started.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Confirm close ticket button class
class ConfirmCloseTicketButton(discord.ui.View):
    def __init__(self, auto_close_disabled=False)-> None:
        super().__init__(timeout=None)  # No timeout for the view
        auto_close_button = next(item for item in self.children if item.custom_id == "stop_ticket_autoclose")
        auto_close_button.label = "Enable auto-close" if auto_close_disabled else "Stop auto-close"

    @discord.ui.button(label="Close now", style=discord.ButtonStyle.danger, custom_id="confirm_close_ticket")
    async def confirm_close_ticket_button_callback(self, interaction, button):
        label = _auto_close_label(interaction.channel)
        if label == "Application" and not _can_close_applications(interaction.user):
            await interaction.response.send_message("You do not have permission to close applications.", ephemeral=True)
            return
        await interaction.response.defer()
        try:
            await _close_ticket_channel(interaction.channel, f"{label} closed")
        except (discord.HTTPException, ValueError) as error:
            print(f"Could not delete {label.lower()} {interaction.channel.id}: {type(error).__name__}: {error}")
            await dm_error_report(error, f"{label.lower()} close channel:{interaction.channel.id}")
            await interaction.followup.send(f"Could not delete this {label.lower()}. The error was reported to staff.", ephemeral=True)

    @discord.ui.button(label="Stop auto-close", style=discord.ButtonStyle.secondary, custom_id="stop_ticket_autoclose")
    async def stop_auto_close_button_callback(self, interaction, button):
        label = _auto_close_label(interaction.channel)
        if label == "Application" and not _can_close_applications(interaction.user):
            await interaction.response.send_message("You do not have permission to close applications.", ephemeral=True)
            return
        await interaction.response.defer()
        async with claim_lock(interaction.channel.id):
            channel = await client.fetch_channel(interaction.channel.id)
            if channel.name.startswith("closed-"):
                await interaction.followup.send(f"This {label.lower()} is already closed.", ephemeral=True)
                return
            _cancel_ticket_auto_close(channel.id)
            await _upsert_ticket_auto_close_embed(channel, state="stopped")
        await interaction.followup.send(f"Auto-close stopped. This {label.lower()} remains open.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Approve ticket command
# region Ticket system setup command
@client.tree.command(name="setup_contact_us", description="Sets up the Contact Us menu", guild=GUILD_ID)
async def setup_contact_us(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        channel = interaction.channel # get current channel
        embed = discord.Embed(
            title="Contact Us",
            description="Choose an option below to contact our team.",
            color=discord.Color.red()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        view = ContactUsView()
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message("Contact Us menu setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
