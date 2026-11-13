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
