#import the discord library and commands extension
import os
import discord
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv

import texts
# --------------------------------------------------------------------------------------------
# Load environment variables from .env file
load_dotenv(".env")
# --------------------------------------------------------------------------------------------

# Define the bot token and guild ID
TOKEN: str = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = discord.Object(id=texts.GUILD_ID)  # Replace with your guild ID
welcome_channel_id = texts.welcome_channel_id # Load welcome channel ID from external file
rules_channel_id = texts.rules_channel_id # Load rules channel ID from external file
self_roles_channel_id = texts.self_roles_channel_id # Load self roles channel ID from external file
veryfied_role_id = texts.veryfied_role_id # Load verified role ID from external file
driver_role_id = texts.driver_role_id # Load driver role ID from external file
rules_text = texts.rules # Load rules text from external file
welcome_message = texts.welcome_message # Load welcome message from external file
extra_info_welcome = texts.extra_info_welcome # Load extra info welcome from external file

# --------------------------------------------------------------------------------------------
# Importing Roles
CEO_ROLE_ID = texts.CEO_ROLE_ID
MANAGER_ROLE_ID = texts.MANAGER_ROLE_ID
JUNIOR_MANAGER_ROLE_ID = texts.JUNIOR_MANAGER_ROLE_ID
TRACKERS_MANAGER_ROLE_ID = texts.TRACKERS_MANAGER_ROLE_ID
HEAD_RECRUITER_ROLE_ID = texts.HEAD_RECRUITER_ROLE_ID
WEBSITE_ROLE_ID = texts.WEBSITE_ROLE_ID
EVENT_TEAM_ROLE_ID = texts.EVENT_TEAM_ROLE_ID
RECRUTER_ROLE_ID = texts.RECRUTER_ROLE_ID
DISCORD_MODERATOR_ROLE_ID = texts.DISCORD_MODERATOR_ROLE_ID
DRIVE_MODERATOR_ROLE_ID = texts.DRIVE_MODERATOR_ROLE_ID
JUNIOR_DISCORD_MODERATOR_ROLE_ID = texts.JUNIOR_DISCORD_MODERATOR_ROLE_ID
JUNIOR_DRIVE_MODERATOR_ROLE_ID = texts.JUNIOR_DRIVE_MODERATOR_ROLE_ID

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# Set up the bot client with intents
intents = discord.Intents.all() # Enable all intents
intents.message_content = True  # Enable message content intent

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
## Classes ##
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# The Bot
class Client(commands.Bot):
    def __init__(self,):
        super().__init__(intents=intents, command_prefix='.')
        self.synced = False  # We use this to check if the bot has synced the commands
        self.added = False  # We use this to check if the bot has added the commands
        
    async def on_ready(self):
        await self.wait_until_ready()
        if not self.synced:  # Check if the commands have been synced
            try:
                synced = await self.tree.sync(guild=GUILD_ID) # Sync commands to the specified guild
                print(f'Synced {len(synced)} command(s) to the guild.')
            except Exception as e:
                print(f'Error syncing commands: {e}')
        if not self.added:
            try:
                self.add_view(RuleButton())  # Add the view to the bot
                self.added = True
                print('Commands added to the bot.')
            except Exception as e:
                print(f'Error adding commands: {e}')
        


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
    view = RuleButton()
    await interaction.response.send_message(embed=embed, view=view)

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# Application class


# --------------------------------------------------------------------------------------------

# Application setup command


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