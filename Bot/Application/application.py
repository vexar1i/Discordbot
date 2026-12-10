# region Application system & Application commands
# --------------------------------------------------------------------------------------------
# region refreshing the curent slots by checking the how many members have the role and updating the curent value and message
from Bot.config import TEAM_MAPPING
from Bot import config
from Bot.Staff.management.records import StaffRecords, WebsiteAcknowledgments


def get_application_slots_text(guild: discord.Guild) -> str:
    roster = StaffRecords().read().get("staff_members", {}).get(str(guild.id), {})
    # Keep this display consistent with staff-management capacity checks.
    veteran_ids = {
        int(member_id) for member_id, record in roster.items()
        if isinstance(record, dict) and record.get("status") == "Veteran"
    }

    def role_count(role_id: int | None) -> int:
        if role_id is None:
            return 0
        role = guild.get_role(role_id)
        return sum(member.id not in veteran_ids for member in role.members) if role else 0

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
            color=discord.Color.green(),
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        await message.edit(embed=embed)
        print("Application slots refreshed.")
    except Exception as error:
        print(f"Error refreshing application slots: {error}")


async def application_slots_refresh_loop():
    while True:
        await asyncio.sleep(300)
        await refresh_application_slots()


async def find_message_by_embed_title(channel: discord.abc.Messageable, title: str, limit: int = 200):
    async for message in channel.history(limit=limit):
        if message.embeds and message.embeds[0].title == title:
            return message
    return None


async def _setup_application_slots(channel, guild):
    global application_slots_refresh_task
    global slots_message_id
    embed = discord.Embed(
        title="Application Slots",
        description=get_application_slots_text(guild),
        color=discord.Color.green(),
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


# Keep the application decision in the channel topic so old buttons stay one-shot after restarts.
APPLICATION_ROLE_BY_SLUG = {
    "discord-mod": JR_DISCORD_MOD_ROLE_ID,
    "event-team": JR_EVENT_TEAM_ROLE_ID,
    "drive-mod": JR_DRIVE_MOD_ROLE_ID,
    "tracker-manager": JR_TRACKERS_MANAGER_ROLE_ID,
    "recruiter": JR_RECRUITER_ROLE_ID,
    "website-team": JR_WEBSITE_ROLE_ID,
    "media-team": JR_MEDIA_ROLE_ID,
}
APPLICATION_STATUS_PATTERN = re.compile(r"\[application-status=(pending|accepted|denied)\]")
APPLICATION_DECISION_LOCKS = {}


def _application_status(channel):
    match = APPLICATION_STATUS_PATTERN.search(channel.topic or "")
    return match.group(1) if match else "pending"


def _application_topic(channel, status):
    existing_topic = APPLICATION_STATUS_PATTERN.sub("", channel.topic or "").strip()
    marker = f"[application-status={status}]"
    updated_topic = f"{existing_topic}\n{marker}" if existing_topic else marker
    if len(updated_topic) > 1024:
        raise ValueError("The application channel topic is too long to store its decision state.")
    return updated_topic


def _application_role_id(channel):
    for slug, role_id in APPLICATION_ROLE_BY_SLUG.items():
        if channel.name.startswith(f"application-{slug}-"):
            return role_id
    return None


def _application_applicant(interaction):
    bot_member = interaction.guild.me
    return next(
        (
            target for target in interaction.channel.overwrites
            if isinstance(target, discord.Member) and (bot_member is None or target.id != bot_member.id)
        ),
        None,
    )


def _can_review_applications(member):
    allowed_role_ids = set(APPLICATION_CHANNEL_ROLES_DEFAULT) | set(APPLICATION_CHANNEL_ROLES_HEAD)
    return bool(allowed_role_ids.intersection(role.id for role in member.roles))


def _can_close_applications(member):
    return member.guild_permissions.administrator or _can_review_applications(member)


def _is_special_application(channel):
    return channel.name.startswith("application-special-")


async def _decide_application(interaction, decision, reason=""):
    channel = interaction.channel
    if not channel.name.startswith("application-"):
        await interaction.response.send_message("This action is only available in open application channels.", ephemeral=True)
        return
    if not _can_review_applications(interaction.user):
        await interaction.response.send_message("You do not have permission to review applications.", ephemeral=True)
        return
    reason = reason.strip()
    special = _is_special_application(channel)
    if (decision == "denied" or special) and not reason:
        await interaction.response.send_message("A reason is required.", ephemeral=True)
        return

    # Serialize review clicks per channel to prevent accept/deny races.
    lock = APPLICATION_DECISION_LOCKS.setdefault(channel.id, asyncio.Lock())
    async with lock:
        if _application_status(channel) != "pending":
            await interaction.response.send_message("This application has already been decided.", ephemeral=True)
            return

        applicant = None
        role_id = _application_role_id(channel)
        if role_id is None and not special:
            await interaction.response.send_message("Could not identify the application team.", ephemeral=True)
            return
        if decision == "accepted" and not special:
            applicant = _application_applicant(interaction)
            if applicant is None or role_id is None:
                await interaction.response.send_message("Could not identify the applicant or application team.", ephemeral=True)
                return

        await interaction.response.defer()
        if decision == "accepted" and not special:
            recruit_service = globals().get("staff_management_service")
            if recruit_service is None:
                await interaction.followup.send("Staff recruitment is unavailable right now.", ephemeral=True)
                return
            try:
                # Reuse staff recruitment validation, capacity checks, forum audit, and roster updates.
                await recruit_service.execute(
                    "Recruit", interaction.guild, interaction.user.id, applicant.id,
                    targets={str(role_id)},
                )
            except Exception as error:
                await interaction.followup.send(f"Could not accept this application: {error}"[:1800], ephemeral=True)
                return

        try:
            await channel.edit(
                topic=_application_topic(channel, decision),
                reason=f"Application {decision} by {interaction.user}",
            )
        except discord.HTTPException as error:
            await interaction.followup.send(
                f"The application decision was processed, but its state could not be saved: {error}"[:1800],
                ephemeral=True,
            )
            return

        title = "Application Approved" if decision == "accepted" else "Application Denied"
        color = discord.Color.green() if decision == "accepted" else discord.Color.red()
        description = (
            f"Your special application has been {'approved' if decision == 'accepted' else 'denied'}.\n\n"
            f"Reason:\n{reason}"
            + ("\n\nA staff member will recruit you manually." if decision == "accepted" else "")
            if special
            else approve_text.format(
                applican=applicant,
                role=types.SimpleNamespace(mention=f"<@&{role_id}>"),
                member=interaction.user,
            )
            if decision == "accepted"
            else deny_text.format(
                role=types.SimpleNamespace(mention=f"<@&{role_id}>"),
                reason=reason,
            )
        )
        embed = discord.Embed(title=title, description=description, color=color)
        embed.set_thumbnail(url=f"{thumbnail}")
        # Preserve the submitted application and publish the decision as a new channel message.
        await interaction.edit_original_response(view=ApplicationCloseView())
        await interaction.followup.send(embed=embed)


class ApplicationDenyModal(discord.ui.Modal, title="Application Decision"):
    reason = discord.ui.TextInput(
        label="Reason", style=discord.TextStyle.paragraph, max_length=1000,
    )

    def __init__(self, reviewer_id, decision="denied"):
        super().__init__()
        self.reviewer_id = reviewer_id
        self.decision = decision

    async def on_submit(self, interaction):
        if interaction.user.id != self.reviewer_id:
            await interaction.response.send_message("This form belongs to another reviewer.", ephemeral=True)
            return
        # Recheck the decision under the channel lock; another reviewer may have acted while this form was open.
        await _decide_application(interaction, self.decision, reason=self.reason.value)


class ApplicationDecisionView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Approve Application", style=discord.ButtonStyle.green, custom_id="approve_application_button")
    async def approve_application(self, interaction, button):
        if _is_special_application(interaction.channel):
            await _open_special_reason_modal(interaction, "accepted")
            return
        await _decide_application(interaction, "accepted")

    @discord.ui.button(label="Deny Application", style=discord.ButtonStyle.red, custom_id="deny_application_button")
    async def deny_application(self, interaction, button):
        await _open_special_reason_modal(interaction, "denied")


async def _open_special_reason_modal(interaction, decision):
    if not _can_review_applications(interaction.user):
        await interaction.response.send_message("You do not have permission to review applications.", ephemeral=True)
        return
    if _application_status(interaction.channel) != "pending":
        await interaction.response.send_message("This application has already been decided.", ephemeral=True)
        return
    await interaction.response.send_modal(ApplicationDenyModal(interaction.user.id, decision))


class ApplicationCloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Application", style=discord.ButtonStyle.secondary, custom_id="close_application_button")
    async def close_application_button(self, interaction, button):
        await _close_application_channel(interaction)


async def _close_application_channel(interaction):
    channel = interaction.channel
    if channel.name.startswith("closed-application-"):
        await interaction.response.send_message("This application is already closed.", ephemeral=True)
        try:
            await interaction.message.edit(view=None)
        except discord.HTTPException:
            pass
        return
    if not channel.name.startswith("application-"):
        await interaction.response.send_message("This command can only be used in open application channels.", ephemeral=True)
        return
    if not _can_close_applications(interaction.user):
        await interaction.response.send_message("You do not have permission to close applications.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        async with claim_lock(channel.id):
            channel = await client.fetch_channel(channel.id)
            if not channel.name.startswith("application-"):
                await interaction.followup.send("This application is already closed or is no longer an application channel.", ephemeral=True)
                return
            if await _find_active_ticket_auto_close_message(channel) is not None:
                await interaction.followup.send("Application auto-close is already active.", ephemeral=True)
                return
            await _refresh_ticket_auto_close(channel, datetime.now(timezone.utc))
        await interaction.followup.send("Application auto-close started. The channel will be deleted after 24 hours without a message.", ephemeral=True)
    except discord.HTTPException as error:
        print(f"Could not start application auto-close for {channel.id}: {type(error).__name__}: {error}")
        await dm_error_report(error, f"application auto-close channel:{channel.id}")
        await interaction.followup.send("Could not start application auto-close. The error was reported to staff.", ephemeral=True)


# region Application create chanel class
class ApplicationAcknowledgmentModal(discord.ui.Modal, title="Staff application acknowledgment"):
    def __init__(self, application_name):
        super().__init__(timeout=300)
        self.application_name = application_name
        self.notice = config.WEBSITE_ACKNOWLEDGMENT
        self.acknowledgment = discord.ui.Checkbox(default=False)
        self.add_item(discord.ui.TextDisplay(self.notice))
        self.add_item(discord.ui.Label(text="I understand and acknowledge", component=self.acknowledgment))

    async def on_submit(self, interaction):
        if not self.acknowledgment.value:
            await interaction.response.send_message(
                "You must check the acknowledgment to start a staff application.", ephemeral=True
            )
            return
        if self.notice != config.WEBSITE_ACKNOWLEDGMENT:
            await interaction.response.send_message("The notice has changed. Please start the application again.", ephemeral=True)
            return
        acknowledged_at = discord.utils.utcnow()
        await interaction.response.defer(ephemeral=True, thinking=True)
        await AplicationCreateChanel(interaction, self.application_name).create_channel(
            acknowledged_at=acknowledged_at, acknowledgment_notice=self.notice
        )


class AplicationCreateChanel():
    def __init__(self, interaction: discord.Interaction, application_name: str):
        self.interaction = interaction
        self.application_name = application_name

    async def _send_ephemeral(self, content: str):
        if self.interaction.response.is_done():
            await self.interaction.followup.send(content, ephemeral=True)
        else:
            await self.interaction.response.send_message(content, ephemeral=True)

    async def create_channel(self, *, acknowledged_at, acknowledgment_notice):
        application_slug = re.sub(r"[^a-z0-9-]", "", self.application_name.lower().replace(" ", "-"))
        user_slug = re.sub(r"[^a-z0-9-]", "", self.interaction.user.name.lower().replace(" ", "-"))
        if not user_slug:
            user_slug = str(self.interaction.user.id)

        channel_name = f"application-{application_slug}-{user_slug}"[:100]

# --------------------------------------------------------------------------------------------
# region ckecking if sloot fulled and if the user already has an open application channel
# --------------------------------------------------------------------------------------------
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
        elif self.application_name.lower() == "special":
            role_id = None
        else:
            await self._send_ephemeral("Invalid application type selected.")
            return

        is_special = role_id is None
        if not is_special:
            team_role_ids = next(team for team in TEAM_MAPPING if role_id_jr in team)
            member = await self.interaction.guild.fetch_member(self.interaction.user.id)
            if any(role.id in team_role_ids for role in member.roles):
                await self._send_ephemeral("You are already in that team.")
                return

            role = self.interaction.guild.get_role(role_id)
            if role is None:
                await self._send_ephemeral("Role for this application not found. Please contact an administrator.")
                return

            jr_role = self.interaction.guild.get_role(role_id_jr)
            if jr_role is None:
                await self._send_ephemeral("Role for this application not found. Please contact an administrator.")
                return

            roster = StaffRecords().read().get("staff_members", {}).get(str(self.interaction.guild.id), {})
            veteran_ids = {
                int(member_id) for member_id, record in roster.items()
                if isinstance(record, dict) and record.get("status") == "Veteran"
            }
            normal_members = sum(member.id not in veteran_ids for member in role.members)
            junior_members = sum(member.id not in veteran_ids for member in jr_role.members)
            if normal_members >= max_slots or junior_members >= max_slots_jr:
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
        category = await get_or_create_overflow_category(
            self.interaction.guild,
            application_group_id,
            "Applications",
            "Auto-create next application category because existing ones are full",
        )
        if category is None:
            await self._send_ephemeral("I couldn't create an application category because the server category config is invalid.")
            return

        channel = await self.interaction.guild.create_text_channel(
            name=channel_name,
            topic="[application-status=pending]",
            overwrites=overwrites,
            reason=f"New application channel for {self.application_name} created by {self.interaction.user.name}",
            category=category
        )
        embed = discord.Embed(
            title=f"{self.application_name} Application", 
            description=application_text.format(member=self.interaction.user), 
            color=discord.Color.green()
            )
        embed.add_field(
            name="Website publication acknowledgment",
            value=f"{acknowledgment_notice}\n\n"
                  f"Accepted by {self.interaction.user.mention} at {acknowledged_at.isoformat()}.",
            inline=False,
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        combined_view = ApplicationDecisionView()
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
        WebsiteAcknowledgments().acknowledge_website(
            self.interaction.user, acknowledgment_notice, acknowledged_at.isoformat()
        )
        await self._send_ephemeral(f"Your application channel is ready: {channel.mention}")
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
                value="Media Team"),

            discord.SelectOption(
                label="Special",
                description="Special application (manual recruitment)",
                value="Special")
        ]
        super().__init__(placeholder="Select an application to start...", options=options, min_values=1, max_values=1, custom_id="application_menu") # Allow selecting up to 1 options

    async def callback(self, interaction: discord.Interaction):
        selected_value = self.values[0]
        await interaction.response.send_modal(ApplicationAcknowledgmentModal(selected_value))
        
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
        await interaction.response.defer(ephemeral=True, thinking=True)
        channel = interaction.channel # get current channel
        await _setup_application_slots(channel, interaction.guild)
        embed = discord.Embed(
            title="Application",
            description="Please Select your application from the dropdown menu below to start the application process.",
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        view = ApplicationDropdown()
        await channel.send(embed=embed, view=view)
        await interaction.followup.send("Application setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------