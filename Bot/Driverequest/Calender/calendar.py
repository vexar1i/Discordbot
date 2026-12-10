# region Drive request system & Drive request commands
# --------------------------------------------------------------------------------------------
# region setup event calender command
@client.tree.command(name="setup_drive_request_calender", description="Sets up the drive request calender", guild=GUILD_ID)
async def setup_drive_request_calender(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        channel = interaction.channel # get current channel
        calendar_title = globals().get("drive_request_calender_title") or globals().get("drive_calender_title") or "Drive Calendar"
        calendar_header = globals().get("drive_request_calender_description") or globals().get("drive_calender_description") or []
        
        # Build the calendar description as a list
        calendar_lines = []
        
        # Add any header text from config
        if isinstance(calendar_header, list):
            calendar_lines.extend(calendar_header)
        elif isinstance(calendar_header, str):
            calendar_lines.append(calendar_header)
        
        # getting curen month to set the months in right order with the curent month first
        curent_month = time.localtime().tm_mon
        start_month = curent_month
        # sething the months in right order (curent first)
        months = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
            ]
        months = months[start_month - 1:] + months[:start_month - 1]
        for month in range(1, 13):
            month_name = months[month-1]
            calendar_lines.append(f"{month_name}: 0/{MAX_DRIVES_PER_MONTH} drives")
        
        # Join the list into a string for the embed
        calendar_description = "\n".join(calendar_lines)
        
        embed = discord.Embed(
            title=calendar_title,
            description=calendar_description,
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        await channel.send(embed=embed)
        await interaction.response.send_message("Drive request calender setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region changes the curent month to the top at the start of a new month by editing the calendar message

# updating the curent description so the curent month gets put at top (while resetting the old month's drive count to 0 when moved to the bottom)
def update_drive_request_calendar_month(description: str) -> str:
    month_pattern = re.compile(
        r"(?i)^\s*(January|February|March|April|May|June|July|August|September|October|November|December)\s*:\s*\d+\s*/\s*\d+\s*drives?\s*$"
    )
    lines = description.splitlines()

    first_month_index = None
    for index, line in enumerate(lines):
        if month_pattern.match(line):
            first_month_index = index
            break

    if first_month_index is None:
        return description

    first_month_line = lines.pop(first_month_index)
    # Reset the drive count to 0 when moving the old month to the bottom
    first_month_line = re.sub(r"(\d+)(\s*/\s*\d+\s*drives?)", r"0\2", first_month_line, count=1)
    lines.append(first_month_line)
    return "\n".join(lines)

# this function can be called every day at a specific time (e.g., midnight) to ensure the calendar is updated at the start of each month
async def refresh_drive_request_calendar():
    try:
        guild = client.get_guild(GUILD_ID.id)
        if guild is None:
            print("Could not resolve guild for drive request calendar refresh.")
            return

        channel = client.get_channel(drive_request_channel_id)
        if channel is None:
            print("Drive request channel not found. Skipping calendar refresh.")
            return

        calendar_title = globals().get("drive_request_calender_title") or globals().get("drive_calender_title")
        if not calendar_title:
            print("Calendar title not set in config. Skipping calendar refresh.")
            return

        message = await find_message_by_embed_title(channel, calendar_title)
        if message is None or not message.embeds:
            print("Calendar embed message not found by title. Skipping calendar refresh.")
            return

        description = message.embeds[0].description or ""
        current_month = time.localtime().tm_mon
        updated_description = update_drive_request_calendar_month(description)

        embed = discord.Embed(
            title=calendar_title,
            description=updated_description,
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        await message.edit(embed=embed)
        print("Drive request calendar refreshed.")
    except Exception as e:
        print(f"Error refreshing drive request calendar: {e}")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region grabbing the curent number of drives in the provided month
async def get_drive_request_slots_text(guild: discord.Guild, month: int | None = None) -> int:
    month_names = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]
    # sorting the months with curent month first
    if month is None:
        month = time.localtime().tm_mon

    if month < 1 or month > 12:
        return 0

    channel = guild.get_channel(drive_request_channel_id) or client.get_channel(drive_request_channel_id)
    if channel is None or not hasattr(channel, "history"):
        return 0

    calendar_title = globals().get("drive_request_calender_title") or globals().get("drive_calender_title")
    if not calendar_title:
        return 0

    message = await find_message_by_embed_title(channel, calendar_title)
    if message is None or not message.embeds:
        return 0

    description = message.embeds[0].description or ""
    month_name = month_names[month - 1]

    match = re.search(rf"(?im)^\s*{re.escape(month_name)}\s*:\s*(\d+)\s*/\s*\d+\s*drives?\s*$", description)
    if not match:
        return 0

    return int(match.group(1))

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region ! Command to read and send the drive request message in the drive request channel via embed
@client.command(name="send_request_message", help="Sends the drive request message in the drive request channel")
async def send_request_message(ctx):
    # checking if its and drive request channel
    if not ctx.channel.name.startswith("drive-request-"):
        await ctx.send(f"This command can only be used in drive request channels. {ctx.author.mention}")
        await ctx.message.delete()
        return

    content_parts = ctx.message.content.split("\n", 1)
    if len(content_parts) < 2 or not content_parts[1].strip():
        await ctx.send("Please put your announcement text on the next line after `!send_request_message`.")
        return
    VTC_name = content_parts[0][len("!send_request_message"):].strip()
    request_text = content_parts[1].strip()
    month_name = ctx.channel.name.split("-")[2].capitalize()
    try:
        embed = discord.Embed(
            title=f"{VTC_name} Drive Invitation for {month_name}",
            description=request_text,
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        event_notifications_role = ctx.guild.get_role(event_notifications_role_id)
        await ctx.send(content=event_notifications_role.mention if event_notifications_role else "@Event Notifications", embed=embed)
        await ctx.message.delete()
    except Exception as e:
        await ctx.send("An error occurred while sending the drive request message. Please contact an administrator.")
        print(f"Error in send_request_message command: {e}")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
