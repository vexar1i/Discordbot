from Bot.tickets.claims import ClaimButton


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
    await channel.send(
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
        embed = discord.Embed(
            title="are you sure you want to close this ticket?",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed, view=ConfirmCloseTicketButton(), ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Confirm close ticket button class
class ConfirmCloseTicketButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Confirm Close", style=discord.ButtonStyle.danger, custom_id="confirm_close_ticket")
    async def confirm_close_ticket_button_callback(self, interaction, button):
        # Respond to the interaction first
        await interaction.response.send_message("Ticket closed.")
        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False)
        }
        ticket_visible_role_ids = [
            *HEAD_ROLES_PLUSS_IDS,
            DISCORD_MOD_ROLE_ID,
            JR_DISCORD_MOD_ROLE_ID,
        ]
        for role_id in dict.fromkeys(ticket_visible_role_ids):
            if role_id is None:
                continue
            role = interaction.guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(
                    view_channel=True,
                    read_messages=True,
                    send_messages=False,
                    read_message_history=True,
                )
        target_category = await get_or_create_overflow_category(
            interaction.guild,
            closed_tickets_group_id,
            "Closed Tickets",
            "Auto-create next closed ticket category because existing ones are full",
        )
        if target_category is None:
            target_category = interaction.channel.category
        await interaction.channel.edit(
            name=f"closed-{interaction.channel.name}",
            reason="Ticket closed",
            overwrites=overwrites,
            category=target_category,
        )

        try:
            async for message in interaction.channel.history(limit=100):
                has_close_button = any(
                    getattr(component, "custom_id", None) == "close_ticket_approved"
                    for row in message.components
                    for component in getattr(row, "children", ())
                )
                if has_close_button:
                    await message.edit(view=None)
                    break
        except Exception as error:
            print(f"Could not remove close button from closed ticket: {type(error).__name__}: {error}")
        
        # Delete the confirmation message safely
        try:
            await interaction.message.delete()
        except discord.errors.NotFound:
            pass  # Message was already deleted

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
