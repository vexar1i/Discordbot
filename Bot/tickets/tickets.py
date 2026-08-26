# region Ticket system & Ticket commands
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Ticket button class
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
        view = CloseTicketButton()
        await channel.send(content=', '.join([f"<@&{role_id}>" for role_id in TICKET_CHANNEL_ROLES_DEFAULT if role_id is not None]),embed=embed, view=view)
        await interaction.response.send_message("Ticket process started!", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ticket close button class
class CloseTicketButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red, custom_id="close_ticket_approved")
    async def approve_application_button_callback(self, interaction, button):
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
        
        # Delete the confirmation message safely
        try:
            await interaction.message.delete()
        except discord.errors.NotFound:
            pass  # Message was already deleted

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Approve ticket command
@client.tree.command(name="approve_ticket", description="Approves this ticket", guild=GUILD_ID)
async def approve_ticket(interaction: discord.Interaction):
    channel = interaction.channel # get current channel
    if interaction.channel.name.startswith("ticket-"):
        if interaction.user.guild_permissions.administrator or any(role.id in TICKET_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles):
            embed = discord.Embed(
                title="Ticket Approved",
                description="Your ticket has been approved by the staff.",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await interaction.channel.send(embed=embed)
            view = ConfirmCloseTicketButton()
            await interaction.response.send_message("Ticket approved.", view=view, ephemeral=True)
        else:
            await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
            return
    else:
        await interaction.response.send_message("This command can only be used in ticket channels.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Deny ticket command
@client.tree.command(name="deny_ticket", description="Denies this ticket", guild=GUILD_ID)
async def deny_ticket(interaction: discord.Interaction):
    channel = interaction.channel # get current channel
    if interaction.channel.name.startswith("ticket-"):
        if interaction.user.guild_permissions.administrator or any(role.id in TICKET_CHANNEL_ROLES_DEFAULT for role in interaction.user.roles):
            embed = discord.Embed(
                title="Ticket Denied",
                description="Your ticket has been denied by the staff.",
                color=discord.Color.red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await interaction.channel.send(embed=embed)
            view = ConfirmCloseTicketButton()
            await interaction.response.send_message("Ticket denied.", view=view, ephemeral=True)
        else:
            await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
            return
    else:
        await interaction.response.send_message("This command can only be used in ticket channels.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ticket system setup command
@client.tree.command(name="setup_ticket", description="Sets up the ticket system", guild=GUILD_ID)
async def setup_ticket(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        channel = interaction.channel # get current channel
        embed = discord.Embed(
            title="Tickets",
            description="Please click the button below to contact our staff and create a support ticket.",
            color=discord.Color.red()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        view = TicketButton()
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message("Ticket system setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
