import discord


# region Ping commands
@client.tree.command(name="ping", description="Check if the bot is online and responsive.", guild=GUILD_ID)
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"Pong! Latency: {round(client.latency * 1000)}ms")


@client.command(name="ping")
async def ping_prefix(ctx):
    await ctx.send(f"Pong! Latency: {round(client.latency * 1000)}ms")
# endregion
