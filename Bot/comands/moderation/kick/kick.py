# region Kick user command
@client.tree.command(name="kick_user", description="Kicks a user from the server", guild=GUILD_ID)
async def kick_user(interaction: discord.Interaction, user: discord.Member, reason: str = "No reason provided"):
    if interaction.user.guild_permissions.administrator or any(role.id in KICK_PERMISSION for role in interaction.user.roles if role.id is not None):
        if not can_moderate_member(interaction.user, user):
            await interaction.response.send_message("You cannot moderate a staff member with a higher rank than yours.", ephemeral=True)
            return
        try:
            await user.kick(reason=reason)
            embed = discord.Embed(
                title="User Kicked",
                description=f"{user.mention} has been kicked from the server. Reason: {reason}",
                color=discord.Color.orange()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(kick_log_channel_id) or client.get_channel(kick_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                await chanel.send(embed=embed)
            await interaction.response.send_message(f"{user.mention} has been kicked from the server. Reason: {reason}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Failed to kick {user.mention}. Error: {str(e)}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
