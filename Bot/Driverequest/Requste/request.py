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

                configured_category = (
                    discord.utils.get(guild.categories, id=closed_drive_requests_group_id)
                    if closed_drive_requests_group_id is not None
                    else None
                )
                newest_matching_category = matching_closed_categories[-1][1] if matching_closed_categories else configured_category
                template_category = configured_category if configured_category is not None else newest_matching_category

                create_kwargs = {
                    "name": new_category_name,
                    "reason": "Auto-create next closed drive request category because existing ones are full",
                }
                if newest_matching_category is not None:
                    create_kwargs["overwrites"] = newest_matching_category.overwrites
                    create_kwargs["position"] = newest_matching_category.position + 1
                elif template_category is not None:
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

            drive_request_visible_role_ids = [
                HEAD_EVENT_TEAM_ROLE_ID,
                EVENT_TEAM_ROLE_ID,
                JR_EVENT_TEAM_ROLE_ID,
            ]
            for role_id in dict.fromkeys(drive_request_visible_role_ids):
                if role_id is None:
                    continue
                role = guild.get_role(role_id)
                if role is not None:
                    overwrites[role] = discord.PermissionOverwrite(
                        view_channel=True,
                        read_messages=True,
                        send_messages=False,
                        read_message_history=True,
                    )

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

        category = await get_or_create_overflow_category(
            self.interaction.guild,
            drive_request_group_id,
            "Drive Requests",
            "Auto-create next drive request category because existing ones are full",
        )
        if category is None:
            await self._send_ephemeral("I couldn't create a drive request category because the server category config is invalid.")
            return

        channel = await self.interaction.guild.create_text_channel(
            name=channel_name,
            overwrites=overwrites,
            reason=f"New drive request channel for {self.month} created by {self.interaction.user.name}",
            category=category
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
