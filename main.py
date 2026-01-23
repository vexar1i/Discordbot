#import the discord library and commands extension
import os
import discord
from discord.ext import commands
from discord import app_commands, utils
from dotenv import load_dotenv

import texts
from texts import *

# --------------------------------------------------------------------------------------------
# Load environment variables from .env file
load_dotenv(".env")
# --------------------------------------------------------------------------------------------
# Define the bot token
TOKEN: str = os.getenv("DISCORD_BOT_TOKEN")
# --------------------------------------------------------------------------------------------

# Set up the bot client with intents
intents = discord.Intents.all() # Enable all intents
intents.message_content = True  # Enable message content intent

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
## Classes ##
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
# --------------------------------------------------------------------------------------------

client = Client()

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
## Commands & Functions ##
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# Rule button class
class RuleButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Verify", style=discord.ButtonStyle.primary, custom_id="verify_button")
    async def verify_button_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        if veryfied_role_id is not None: 
            await interaction.user.add_roles(discord.Object(veryfied_role_id))
            await interaction.response.send_message("You have been verified!", ephemeral=True)
        else:
            await interaction.response.send_message("Verification role is not set up yet.", ephemeral=True)

# --------------------------------------------------------------------------------------------

# Rules command with button
@client.tree.command(name="setup_rules", description="Sends Rules", guild=GUILD_ID)
async def setup_rules(interaction: discord.Interaction):
    embed = discord.Embed(
        title="Rules", 
        description=rules_text, 
        color=discord.Color.green()
        )
    embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
    view = RuleButton()
    await interaction.response.send_message(embed=embed, view=view)

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# Application class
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
            if channel.name.startswith(f"application-{clean_username}-"):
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
        await channel.send(embed=embed)
        await interaction.response.send_message("Application process started!", ephemeral=True)

# --------------------------------------------------------------------------------------------

# Application setup command
@client.tree.command(name="setup_application", description="Sets up the application process", guild=GUILD_ID)
async def setup_application(interaction: discord.Interaction):
    embed = discord.Embed(
        title="Application",
        description="Please press the button below to start your application.",
        color=discord.Color.green()
    )
    embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
    view = ApplicationButton()
    await interaction.response.send_message(embed=embed, view=view)
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

@client.event

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# Join message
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
# --------------------------------------------------------------------------------------------

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

client.run(TOKEN)