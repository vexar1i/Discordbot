#import the discord library and commands extension
import discord
import datetime
from discord.ext import commands
from discord import app_commands

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# Define the bot token and guild ID
BOT_TOKEN = 'MTQ2MzkyNjY4MDg4NzM2MTYwOQ.GJPHop.wBtkpxZwgdthJwH1937B3pq22GqS7Ff5T7p8nQ'
GUILD_ID = discord.Object(id=1218733288521465967)
welcome_channel_id = 1445194674506829894
driver_role = None # Placeholder for driver role, to be set later

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# Set up the bot client with intents
intents = discord.Intents.all() # Enable all intents
intents.message_content = True  # Enable message content intent


# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# The Bot
class Client(commands.Bot):
    async def on_ready(self):
        print(f'Logged in as {self.user}!') # Print when the bot is ready
        try:
            synced = await self.tree.sync(guild=GUILD_ID) # Sync commands to the specified guild
            print(f'Synced {len(synced)} command(s) to the guild.')
        except Exception as e:
            print(f'Error syncing commands: {e}')

    async def on_message(self, message):    
        if message.author == self.user:
            return  # Ignore messages from the bot itself

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

client = Client(command_prefix='.', intents=intents)

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

@client.tree.command(name="test_join", description="tests join message", guild=GUILD_ID)
async def hello(interaction: discord.Interaction):
    embed = discord.Embed(title="Welcome", description=f"Hello {interaction.user}, and welcome to /:\ Furry Services. \n Please enjoy your time here and have a nice stay! \n \n Remember to keep your hands on the wheel and your eyes on the road!", color=discord.Color.green())
    embed.add_field(name="Information for you", value=f'Go to \'self-roles\' and set up your roles. \n Then go to \'rules\' and accept them.', inline=False)
    embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
    await interaction.response.send_message(embed=embed)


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
        description=f'Hello {member}, and welcome to /:\ Furry Services. \n Please enjoy your time here and have a nice stay! \n \n Remember to keep your hands on the wheel and your eyes on the road!', 
        color=discord.Color.green()
        )
    embed.add_field(
        name="Information for you", value=f'Go to \'self-roles\' and set up your roles. \n Then go to \'rules\' and accept them.',
        inline=False
          )
    embed.set_thumbnail(url="https://cdn.discordapp.com/icons/1234503365480681574/84e16eb73c16f7227aa1e579ede584ce.webp")
    await channel.send(embed=embed)
    if driver_role:
        await member.add_roles(driver_role) # Assign a default role (replace 'driver role' with actual role)

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------

client.run(BOT_TOKEN)