# region Timeout
# region timeout user command
@client.tree.command(name="timeout_user", description="Timeouts a user for a specified duration", guild=GUILD_ID)
async def timeout_user(interaction: discord.Interaction, user: discord.Member, duration: str, reason: str = "No reason provided"): # duration as str so we can use s for seconds, m for minutes, h for hours, d for days
    if interaction.user.guild_permissions.administrator or any(role.id in TIMEOUT_PERMISSION for role in interaction.user.roles if role.id is not None):
        if interaction.user.id == user.id:
            await interaction.response.send_message("You cannot timeout yourself.", ephemeral=True)
            return
        if not can_moderate_member(interaction.user, user):
            await interaction.response.send_message("You cannot timeout the server owner or a staff member with an equal or higher rank than yours.", ephemeral=True)
            return
        try:
            # Convert duration to seconds
            time_multiplier = {"s": 1, "m": 60, "h": 3600, "d": 86400}
            unit = duration[-1]
            if unit not in time_multiplier:
                await interaction.response.send_message("Invalid duration format. Use s, m, h, or d.", ephemeral=True)
                return
            duration_seconds = int(duration[:-1]) * time_multiplier[unit]
            await user.timeout(timedelta(seconds=duration_seconds), reason=reason)
            embed = discord.Embed(
                title="User Timed Out",
                description=f"{user.mention} has been timed out for {duration}. Reason: {reason}",
                color=discord.Color.orange()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(timeout_log_channel_id) or client.get_channel(timeout_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                await chanel.send(embed=embed)
            await interaction.response.send_message(f"{user.mention} has been timed out for {duration}. Reason: {reason}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Failed to timeout {user.mention}. Error: {str(e)}")
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region remove timeout user command
@client.tree.command(name="remove_timeout", description="Removes timeout from a user", guild=GUILD_ID)
async def remove_timeout(interaction: discord.Interaction, user: discord.Member, reason: str = "No reason provided"):
    if interaction.user.guild_permissions.administrator or any(role.id in REMOVE_TIMEOUT_PERMISSION for role in interaction.user.roles if role.id is not None):
        if interaction.user.id == user.id:
            await interaction.response.send_message("You cannot remove your own timeout.", ephemeral=True)
            return
        if not can_moderate_member(interaction.user, user):
            await interaction.response.send_message("You cannot remove timeout from the server owner or a staff member with an equal or higher rank than yours.", ephemeral=True)
            return
        try:
            await user.timeout(None, reason=reason)
            embed = discord.Embed(
                title="User Timeout Removed",
                description=f"Timeout for {user.mention} has been removed. Reason: {reason}",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(timeout_log_channel_id) or client.get_channel(timeout_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                await chanel.send(embed=embed)
            await interaction.response.send_message(f"Timeout for {user.mention} has been removed. Reason: {reason}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Failed to remove timeout from {user.mention}. Error: {str(e)}")
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
