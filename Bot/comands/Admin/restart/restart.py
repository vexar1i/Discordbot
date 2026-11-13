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
