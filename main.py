# region Imports
# import the discord library and commands extension
import os
import re
import discord
import importlib
import sys
import types
import time
from discord.ext import commands
from discord import app_commands, utils
from dotenv import load_dotenv

import config
from config import *
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Bot Token Loading
# --------------------------------------------------------------------------------------------
# Load environment variables from .env file
load_dotenv(".env")
# --------------------------------------------------------------------------------------------
# Define the bot token
TOKEN: str = os.getenv("DISCORD_BOT_TOKEN")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Config Reload Function
# --------------------------------------------------------------------------------------------
# Reloading of config file without restarting the bot
def reload_config():
    """
    Reload config.py and inject all its variables into the global namespace.
    After calling this, you can use all variables without 'texts.' prefix.
    """
    global config
    config = importlib.reload(config)  # reload module
    # Inject all variables into globals()
    for name, value in vars(config).items():
        if not name.startswith("__"):  # ignore built-in attributes
            globals()[name] = value
            
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Intents Setup
# --------------------------------------------------------------------------------------------
# Set up the bot client with intents
intents = discord.Intents.default() # Enable all intents
intents.message_content = True  # Enable message content intent
intents.members = True  # Enable members intent
intents.guilds = True  # Enable guilds intent
intents.reactions = True  # Enable reactions intent
intents.bans = True  # Enable bans intent
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Bot Client Class
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Main class for Bot & bot instance #
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# The main bot client class
class Client(commands.Bot):
    def __init__(self,):
        super().__init__(intents=intents, command_prefix='.')
        self.synced = False  # We use this to check if the bot has synced the commands
        self.added = False  # We use this to check if the bot has added the commands
        
    async def on_ready(self):
        await self.wait_until_ready()
        try:
            if not self.synced:  # Check if the commands have been synced
                try:
                    synced = await self.tree.sync(guild=GUILD_ID) # Sync commands to the specified guild
                    self.synced = True
                    print(f'Synced {len(synced)} command(s) to the guild.')
                except Exception as e: # Catch exceptions during syncing
                    print(f'Error syncing commands: {e}')
            if not self.added:
                try:
                    self.add_view(RuleButton())  # Add the view to the bot
                    self.add_view(ApplicationButton())  # Add the view to the bot
                    self.add_view(CloseApplicationButton())  # Add the view to the bot
                    self.add_view(ConfirmCloseApplicationButton())  # Add the view to the bot
                    self.add_view(TicketButton())  # Add the view to the bot
                    self.add_view(CloseTicketButton())  # Add the view to the bot
                    self.add_view(ConfirmCloseTicketButton())  # Add the view to the bot
                    for message_index, role_entries in enumerate(self_role_number_layout):
                        style = get_self_role_button_style(message_index)
                        self.add_view(SelfRoleView(role_entries, message_index=message_index, button_style=style))  # Register persistent self-role views
                    self.added = True
                    print('Commands added to the bot.')
                except Exception as e: # Catch exceptions during adding commands
                    print(f'Error adding commands: {e}')
            print(f'Bot is ready. Logged in as {self.user}.') # Print bot's username

        except Exception as e: # Catch any other exceptions
            print(f'Error in on_ready: {e}')

    async def on_message(self, message):    
        if message.author == self.user:
            return  # Ignore messages from the bot itself
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
client = Client()
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Restarting the bot
# --------------------------------------------------------------------------------------------
async def restart_bot():
    """Restarts the bot by terminating the current process."""
    print("Restarting bot...")
    await client.close()  # Gracefully close the bot connection
    os.execv(sys.executable, ['python'] + sys.argv)  # Restart the entire process
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Commands & Functions #
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Rules system & Rules command
# --------------------------------------------------------------------------------------------
# region Rule button class
class RuleButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Verify", style=discord.ButtonStyle.primary, custom_id="verify_button")
    async def verify_button_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        if veryfied_role_id is not None:
            try:
                role = interaction.guild.get_role(veryfied_role_id)
                if role is None:
                    await interaction.response.send_message("Verification role not found. Please contact an administrator.", ephemeral=True)
                    return
                await interaction.user.add_roles(role)
                await interaction.response.send_message("You have been verified!", ephemeral=True)
            except discord.errors.Forbidden:
                await interaction.response.send_message("I don't have permission to assign roles. Please contact an administrator.", ephemeral=True)
            except Exception as e:
                await interaction.response.send_message(f"An error occurred: {str(e)}", ephemeral=True)
                print(f"Verify button error: {e}")
        else:
            await interaction.response.send_message("Verification role is not set up yet.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Rules command with button
@client.tree.command(name="setup_rules", description="Sends Rules", guild=GUILD_ID)
async def setup_rules(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        channel = interaction.channel # get current channel
        embed = discord.Embed(
            title="Rules", 
            description=rules_text, 
            color=discord.Color.green()
        )
        embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
        view = RuleButton()
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message("Rules setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Application system & Application commands
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Application class for application creation
class ApplicationButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Apply", style=discord.ButtonStyle.primary, custom_id="apply_button")
    async def apply_button_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Remove special characters from username for channel name
        import re
        clean_username = re.sub(r'[^a-z0-9_-]', '', interaction.user.name.lower())
        
        # Find the highest number for this user's applications
        counter = 1
        for channel in interaction.guild.text_channels:
            if channel.name.startswith(f"application-{clean_username}-") or channel.name.startswith(f"closed-application-{clean_username}-"):
                try:
                    num = int(channel.name.split('-')[-1])
                    counter = max(counter, num + 1)
                except ValueError:
                    pass
        
        channel_name = f"application-{clean_username}-{counter}"
        
        # Build overwrites dictionary with base permissions
        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True),
            interaction.guild.me: discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        }
        
        # Add configured roles if they exist
        for role_id in APPLICATION_CHANNEL_ROLES_DEFAULT:
            role = interaction.guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_messages=True, send_messages=True, read_message_history=True)

        channel = await interaction.guild.create_text_channel(
            name=channel_name,
            overwrites=overwrites,
            reason=f"New application channel for {interaction.user.name}",
            category=discord.utils.get(interaction.guild.categories, id=applications_groop_id)
        )
        embed = discord.Embed(
            title="Application", 
            description=application_text.format(member=interaction.user), 
            color=discord.Color.green()
            )
        embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
        view = CloseApplicationButton()
        await channel.send(content=', '.join([f"<@&{role_id}>" for role_id in APPLICATION_CHANNEL_ROLES_DEFAULT if role_id is not None]),embed=embed, view=view)
        await interaction.response.send_message("Application process started!", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Application close button class
class CloseApplicationButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Close Application", style=discord.ButtonStyle.green, custom_id="close_application_approved")
    async def approve_application_button_callback(self, interaction, button):
        embed = discord.Embed(
            title="are you sure you want to close this application?",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed, view=ConfirmCloseApplicationButton(), ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Confirm close application button class
class ConfirmCloseApplicationButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Confirm Close", style=discord.ButtonStyle.danger, custom_id="confirm_close_application")
    async def confirm_close_application_button_callback(self, interaction, button):
        # Respond to the interaction first
        await interaction.response.send_message("Application closed.")
        overwrites={
                interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False)
            }
        await interaction.channel.edit(
            name=f"closed-{interaction.channel.name}",
            reason="Application closed",
            overwrites=overwrites,
            category=discord.utils.get(interaction.guild.categories, id=closed_applications_groop_id)
            )
        
        # Delete the confirmation message safely
        try:
            await interaction.message.delete()
        except discord.errors.NotFound:
            pass  # Message was already deleted

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region add role to channel command
@client.tree.command(name="add_role_to_application", description="Adds a role to the application channel", guild=GUILD_ID)
async def add_role(interaction: discord.Interaction, role: discord.Role):
    if interaction.channel.name.startswith("application-"):
        await interaction.channel.set_permissions(role, view_channel=True, read_messages=True, send_messages=True, read_message_history=True)
        await interaction.response.send_message(f"Role {role.name} has been added to this application channel.", ephemeral=True)
    else:
        await interaction.response.send_message("This command can only be used in application channels.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region approve command
@client.tree.command(name="approve_application", description="Approves this application", guild=GUILD_ID)
async def approve_application(interaction: discord.Interaction, role: discord.Role):
    channel = interaction.channel # get current channel
    has_permission = False
    user_roles = [r.id for r in interaction.user.roles] # gets user roles
    for role_id in APPLICATION_CHANNEL_ROLES_DEFAULT: # check if user has permission
        if role_id in user_roles:
            has_permission = True

    if has_permission is False:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return
    else:
        if interaction.channel.name.startswith("application-"):
            print({interaction.user})
            # Extract username from channel name (format: application-{username}-{number})
            parts = interaction.channel.name.split('-')
            # Everything except 'application' and the last part (number) is the username
            username = '-'.join(parts[1:-1])
            
            # Find the user by name using same regex sanitization as channel creation
            applican = None
            for member in interaction.guild.members:
                clean_member_name = re.sub(r'[^a-z0-9_-]', '', member.name.lower())
                if clean_member_name == username:
                    applican = interaction.guild.get_member(member.id)
                    print(f"Found applicant: {applican}")
            
            if applican is None:
                await interaction.response.send_message("Could not find the applicant.", ephemeral=True)
                return
            
            embed = discord.Embed(
                title="APPROVED",
                description=approve_text.format(applican=applican, role=role, member=interaction.user),
                color=discord.Color.green()
            )
            embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
            await applican.add_roles(role, reason="Application approved")
            await channel.send(embed=embed)
            await interaction.response.send_message("Application approved and role assigned.", ephemeral=True)
            await interaction.followup.send("Close?", view=ConfirmCloseApplicationButton(), ephemeral=True)
        else:
            await interaction.response.send_message("This command can only be used in application channels.", ephemeral=True)
            return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region deny command
@client.tree.command(name="deny_application", description="Denies this application", guild=GUILD_ID)
async def deny_application(interaction: discord.Interaction, role: discord.Role, reason: str):
    channel = interaction.channel # get current channel
    has_permission = False
    user_roles = [r.id for r in interaction.user.roles] # gets user roles
    for role_id in APPLICATION_CHANNEL_ROLES_DEFAULT: # check if user has permission
        if role_id in user_roles:
            has_permission = True

    if has_permission is False:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return
    else:
        if interaction.channel.name.startswith("application-"):
            embed = discord.Embed(
                title="DENIED",
                description=deny_text.format(role=role, reason=reason),
                color=discord.Color.red()
            )
            embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
            await channel.send(embed=embed)
            await interaction.response.send_message("Application denied.", ephemeral=True)
            await interaction.followup.send("Close?", view=ConfirmCloseApplicationButton(), ephemeral=True)
        else:
            await interaction.response.send_message("This command can only be used in application channels.", ephemeral=True)
            return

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
            description="Please press the button below to start your application.",
            color=discord.Color.green()
        )
        embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
        view = ApplicationButton()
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

        channel = await interaction.guild.create_text_channel(
            name=channel_name,
            overwrites=overwrites,
            reason=f"New ticket channel for {interaction.user.name}",
            category=discord.utils.get(interaction.guild.categories, id=ticket_groop_id)
        )
        embed = discord.Embed(
            title="Ticket", 
            description=ticket_text.format(member=interaction.user), 
            color=discord.Color.red()
            )
        embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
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
        overwrites={
                interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False)
            }
        await interaction.channel.edit(
            name=f"closed-{interaction.channel.name}",
            reason="Ticket closed",
            overwrites=overwrites,
            category=discord.utils.get(interaction.guild.categories, id=closed_applications_groop_id)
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
            embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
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
            embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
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
        embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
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
# region Moderation commands
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region unban command
@client.tree.command(name="unban_user", description="Unbans a user from the server", guild=GUILD_ID)
async def unban_user(interaction: discord.Interaction, user: discord.User, reason: str):
    if interaction.user.guild_permissions.ban_members or interaction.user.guild_permissions.administrator:
        bans = [ban_entry async for ban_entry in interaction.guild.bans()]
        if not any(ban_entry.user.id == user.id for ban_entry in bans):
            await interaction.response.send_message(f"User {user} is not banned.", ephemeral=True)
            return
        await interaction.guild.unban(user, reason=reason)
        if punishment_log_channel_id is not None:
            log_channel = client.get_channel(punishment_log_channel_id)
            embed = discord.Embed(
                title="User Unbanned",
                description=f"User {user} has been unbanned by {interaction.user} ({interaction.user.id}) for reason: \n {reason}",
                color=discord.Color.green()
            )
            embed.add_field(name="User ID", value=str(user.id), inline=True)
            embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
            await log_channel.send(embed=embed)
        else:
            print("Punishment log channel ID is not set.")
        await interaction.response.send_message(f"User {user} has been unbanned for reason: \n {reason}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ban command
@client.tree.command(name="ban_user", description="Bans a user from the server", guild=GUILD_ID)
async def ban_user(interaction: discord.Interaction, user: discord.User, reason: str):
    if interaction.user.guild_permissions.ban_members or interaction.user.guild_permissions.administrator:
        bans = [ban_entry async for ban_entry in interaction.guild.bans()]
        if any(ban_entry.user.id == user.id for ban_entry in bans):
            await interaction.response.send_message(f"User {user} is already banned.", ephemeral=True)
            return
        else:
            await interaction.guild.ban(user, reason=reason)
            if punishment_log_channel_id is not None:
                log_channel = client.get_channel(punishment_log_channel_id)
                embed = discord.Embed(
                    title="User Banned",
                    description=f"User {user} has been banned by {interaction.user} ({interaction.user.id}) for reason: \n {reason}",
                    color=discord.Color.red()
                )
                embed.add_field(name="User ID", value=str(user.id), inline=True)
                embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
                await log_channel.send(embed=embed)
            else:
                print("Punishment log channel ID is not set.")
            await interaction.response.send_message(f"User {user} has been banned for reason: \n {reason}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region self role system & self role commands (WORKING)
# --------------------------------------------------------------------------------------------
# region Add role button class
class SelfRoleButton(discord.ui.Button):
    def __init__(self, role_id: int, unique_key: str, style: discord.ButtonStyle, role_label: str | None = None) -> None:
        label = role_label.replace("_", " ").title() if role_label else f"Role {role_id}"
        super().__init__(
            label=label,
            style=style,
            custom_id=f"self_role_button_{unique_key}"
        )
        self.role_id = role_id

    async def callback(self, interaction: discord.Interaction):
        role = interaction.guild.get_role(self.role_id)
        if role is None:
            await interaction.response.send_message("Role not found. Please contact an administrator.", ephemeral=True)
            return
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"Role {role.name} has been removed.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"Role {role.name} has been added.", ephemeral=True)


def get_self_role_button_style(message_index: int) -> discord.ButtonStyle:
    if message_index < len(self_role_button_style):
        style = self_role_button_style[message_index]
        if isinstance(style, discord.ButtonStyle):
            return style
        if isinstance(style, int):
            try:
                return discord.ButtonStyle(style)
            except ValueError:
                pass
    return discord.ButtonStyle.primary


class SelfRoleView(discord.ui.View):
    def __init__(self, role_entries: list, message_index: int, button_style: discord.ButtonStyle):
        super().__init__(timeout=None)  # No timeout for persistent self-role views
        for button_index, role_entry in enumerate(role_entries):
            role_id = role_entry[0]
            role_label = role_entry[1] if len(role_entry) > 1 else None
            if role_id is not None:
                unique_key = f"{message_index}_{button_index}_{role_id}"
                self.add_item(SelfRoleButton(role_id=role_id, unique_key=unique_key, style=button_style, role_label=role_label))
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Self role command
@client.tree.command(name="setup_selfroles", description="Sends Selfroles", guild=GUILD_ID)
async def setup_selfroles(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.defer(ephemeral=True)
        channel = interaction.channel # get current channel
        for message_nr in range(self_role_numbers):
            embed = discord.Embed(
                title=self_role_title[message_nr], 
                description=self_role_description[message_nr], 
                color=self_role_color[message_nr]
            )
            role_entries = self_role_number_layout[message_nr]
            style = get_self_role_button_style(message_nr)
            view = SelfRoleView(role_entries, message_index=message_nr, button_style=style)
            embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
            await channel.send(embed=embed, view=view)
        await interaction.followup.send("Self-role setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Admin commands for bot reload or restart
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Reload config command
@client.tree.command(name="reload_config", description="Reloads the configuration file", guild=GUILD_ID)
async def reload_configuration(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.defer(ephemeral=True)
        reload_config()
        await interaction.followup.send("Configuration reloaded.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Restart bot command
@client.tree.command(name="restart_bot", description="Restarts the bot", guild=GUILD_ID)
async def restart_bot_command(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Restarting bot...", ephemeral=True)
        await restart_bot()
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Events #
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

@client.event

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region join event
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Join message
async def on_member_join(member):
    print(f'{member} has joined the server.')
    channel = client.get_channel(welcome_channel_id)
    embed = discord.Embed(
        title="Welcome", 
        description=welcome_message.format(member=member),
        color=discord.Color.green()
        )
    embed.add_field(
        name= "Information for you",
        value=extra_info_welcome,
        inline=False
          )
    embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
    await channel.send(embed=embed)
    if driver_role_id is not None: 
        await member.add_roles(discord.Object(driver_role_id)) # Assign a default role (replace 'driver role' with actual role)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
client.run(TOKEN)