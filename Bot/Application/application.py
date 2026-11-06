# region Application system & Application commands
# --------------------------------------------------------------------------------------------
# region refreshing the curent slots by checking the how many members have the role and updating the curent value and message
from Bot.Staff.management.records import StaffRecords


def get_application_slots_text(guild: discord.Guild) -> str:
    roster = StaffRecords().read().get("staff_members", {}).get(str(guild.id), {})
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
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        await message.edit(embed=embed)
        print("Application slots refreshed.")
    except Exception as e:
        print(f"Error refreshing application slots: {e}")

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application slots updating every 5 minutes
async def application_slots_refresh_loop():
    while True:
        await asyncio.sleep(300)
        await refresh_application_slots()


async def find_message_by_embed_title(channel: discord.abc.Messageable, title: str, limit: int = 200):
    async for message in channel.history(limit=limit):
        if not message.embeds:
            continue
        first_embed = message.embeds[0]
        if first_embed.title == title:
            return message
    return None


# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application slots showing and refreshing every 5 minutes
@client.tree.command(name="setup_application_slots", description="Sets up the application slots and autoupdates", guild=GUILD_ID)
async def setup_application(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        global application_slots_refresh_task
        global slots_message_id
        channel = interaction.channel # get current channel
        updated_slots_text = get_application_slots_text(interaction.guild)
        embed = discord.Embed(
            title="Application Slots",
            description=updated_slots_text,
            color=discord.Color.green()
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

        await interaction.response.send_message("Application setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application accept button class
class ApproveApplicationButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Approve Application", style=discord.ButtonStyle.green, custom_id="approve_application_button")
    async def approve_application_button_callback(self, interaction, button):
        # checks if its not the applicant trying to approve the application and if the user has the staff role
        if interaction.user.guild_permissions.administrator or any(role.id in APPLICATION_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None) or any(role.id in APPLICATION_CHANNEL_ROLES_HEAD for role in interaction.user.roles if role.id is not None):
            # Find the applicant from the channel's permission overwrites
            applicant = None
            for target, overwrite in interaction.channel.overwrites.items():
                if isinstance(target, discord.Member) and target != interaction.guild.me:
                    applicant = target
                    break

            # Determine which junior role to assign based on the channel name
            channel_name = interaction.channel.name
            role_to_add = None
            if channel_name.startswith("application-discord-mod-"):
                role_to_add = interaction.guild.get_role(JR_DISCORD_MOD_ROLE_ID)
            elif channel_name.startswith("application-event-team-"):
                role_to_add = interaction.guild.get_role(JR_EVENT_TEAM_ROLE_ID)
            elif channel_name.startswith("application-drive-mod-"):
                role_to_add = interaction.guild.get_role(JR_DRIVE_MOD_ROLE_ID)
            elif channel_name.startswith("application-tracker-manager-"):
                role_to_add = interaction.guild.get_role(JR_TRACKERS_MANAGER_ROLE_ID)
            elif channel_name.startswith("application-recruiter-"):
                role_to_add = interaction.guild.get_role(JR_RECRUITER_ROLE_ID)
            elif channel_name.startswith("application-website-team-"):
                role_to_add = interaction.guild.get_role(JR_WEBSITE_ROLE_ID)
            elif channel_name.startswith("application-media-team-"):
                role_to_add = interaction.guild.get_role(JR_MEDIA_ROLE_ID)

            if applicant is not None and role_to_add is not None:
                try:
                    await applicant.add_roles(role_to_add)
                    await applicant.add_roles(interaction.guild.get_role(STAFF_ROLE_ID))
                except discord.errors.Forbidden:
                    await interaction.response.send_message("Could not assign role: missing permissions.", ephemeral=True)
                    return

            embed = discord.Embed(
                title="Application Approved",
                description="Your application has been approved by the staff. This applicaton will be colosed soon. If you have any questions, please contact the staff.",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message("You do not have permission to use this.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application deny button class
class DenyApplicationButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Deny Application", style=discord.ButtonStyle.red, custom_id="deny_application_button")
    async def deny_application_button_callback(self, interaction, button):
        # checks if its not the applicant trying to deny the application and if the user has the staff role
        if interaction.user.guild_permissions.administrator or any(role.id in APPLICATION_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None) or any(role.id in APPLICATION_CHANNEL_ROLES_HEAD for role in interaction.user.roles if role.id is not None):
            embed = discord.Embed(
                title="Application Denied",
                description="Your application has been denied by the staff. This applicaton will be colosed soon. If you have any questions, please contact the staff.",
                color=discord.Color.red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message("You do not have permission to use this.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Close Application command for staff to close the application channel after approving or denying the application
@client.tree.command(name="close_application", description="Closes this application channel", guild=GUILD_ID)
async def close_application(interaction: discord.Interaction):
    channel = interaction.channel # get current channel
    if channel.name.startswith("application-"):
        if interaction.user.guild_permissions.administrator or any(role.id in APPLICATION_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles if role.id is not None) or any(role.id in APPLICATION_CHANNEL_ROLES_HEAD for role in interaction.user.roles if role.id is not None):
            target_category = await get_or_create_overflow_category(
                interaction.guild,
                closed_applications_group_id,
                "Closed Applications",
                "Auto-create next closed application category because existing ones are full",
            )
            if target_category is None:
                target_category = channel.category
            for role_id in dict.fromkeys(HEAD_ROLES_PLUSS_IDS):
                if role_id is None:
                    continue
                role = interaction.guild.get_role(role_id)
                if role:
                    await channel.set_permissions(role, view_channel=True, read_messages=True, send_messages=False, read_message_history=True)
            await channel.edit(name=f"closed-{channel.name}", reason="Application closed", category=target_category)
            await channel.set_permissions(interaction.guild.default_role, view_channel=False, read_messages=False)
            applicant = None
            for target, overwrite in interaction.channel.overwrites.items():
                if isinstance(target, discord.Member) and target != interaction.guild.me:
                    applicant = target
                    break
            await channel.set_permissions(applicant, view_channel=False, read_messages=False, send_messages=False)
            
            await interaction.response.send_message("Application channel closed.", ephemeral=True)
        else:
            await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
            return
    else:
        await interaction.response.send_message("This command can only be used in application channels.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application create chanel class
class AplicationCreateChanel():
    def __init__(self, interaction: discord.Interaction, application_name: str):
        self.interaction = interaction
        self.application_name = application_name

    async def _send_ephemeral(self, content: str):
        if self.interaction.response.is_done():
            await self.interaction.followup.send(content, ephemeral=True)
        else:
            await self.interaction.response.send_message(content, ephemeral=True)

    async def create_channel(self):
        application_slug = re.sub(r"[^a-z0-9-]", "", self.application_name.lower().replace(" ", "-"))
        user_slug = re.sub(r"[^a-z0-9-]", "", self.interaction.user.name.lower().replace(" ", "-"))
        if not user_slug:
            user_slug = str(self.interaction.user.id)

        channel_name = f"application-{application_slug}-{user_slug}"[:100]

# --------------------------------------------------------------------------------------------
# region ckecking if sloot fulled and if the user already has an open application channel
# # --------------------------------------------------------------------------------------------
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
        else:
            await self._send_ephemeral("Invalid application type selected.")
            return

        role = self.interaction.guild.get_role(role_id)
        if role is None:
            await self._send_ephemeral("Role for this application not found. Please contact an administrator.")
            return
        
        jr_role = self.interaction.guild.get_role(role_id_jr)
        if jr_role is None:
            await self._send_ephemeral("Role for this application not found. Please contact an administrator.")
            return
        
        if (len(role.members) >= max_slots) or (len(jr_role.members) >= max_slots_jr):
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
            overwrites=overwrites,
            reason=f"New application channel for {self.application_name} created by {self.interaction.user.name}",
            category=category
        )
        embed = discord.Embed(
            title=f"{self.application_name} Application", 
            description=application_text.format(member=self.interaction.user), 
            color=discord.Color.green()
            )
        embed.set_thumbnail(url=f"{thumbnail}")
        combined_view = discord.ui.View(timeout=None)
        for item in ApproveApplicationButton().children:
            combined_view.add_item(item)
        for item in DenyApplicationButton().children:
            combined_view.add_item(item)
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
                value="Media Team")
        ]
        super().__init__(placeholder="Select an application to start...", options=options, min_values=1, max_values=1, custom_id="application_menu") # Allow selecting up to 1 options

    async def callback(self, interaction: discord.Interaction):
        selected_value = self.values[0]
        await interaction.response.send_message(f"You selected {selected_value}. Application process will start soon!", ephemeral=True)
        await AplicationCreateChanel(interaction, selected_value).create_channel()
        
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
        channel = interaction.channel # get current channel
        embed = discord.Embed(
            title="Application",
            description="Please Select your application from the dropdown menu below to start the application process.",
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        view = ApplicationDropdown()
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message("Application setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
