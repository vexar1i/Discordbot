# region Warn
# region warn user command
@client.tree.command(name="warn_user", description="Warns a user with a specified reason", guild=GUILD_ID)
async def warn_user(interaction: discord.Interaction, user: discord.Member, reason: str):
    if interaction.user.guild_permissions.administrator or any(role.id in WARN_PERMISSION for role in interaction.user.roles if role.id is not None):
        if interaction.user.id == user.id:
            await interaction.response.send_message("You cannot warn yourself.", ephemeral=True)
            return
        if not can_moderate_member(interaction.user, user):
            await interaction.response.send_message("You cannot warn the server owner or a staff member with an equal or higher rank than yours.", ephemeral=True)
            return
        # getting curent warns of user by looking at the warn log
        curentwarn_nr = 0
        warn_log_channel = interaction.guild.get_channel(warn_log_channel_id) or client.get_channel(warn_log_channel_id)
        if warn_log_channel and hasattr(warn_log_channel, "history"):
            async for message in warn_log_channel.history(limit=100):
               # searching by description with user mention and grapping the last warn number out of title and adding one
                if message.embeds and message.embeds[0].description and user.mention in message.embeds[0].description:
                    title = message.embeds[0].title
                    match = re.search(r'User warn (\d+)', title)
                    if match:
                        warn_number = int(match.group(1))
                        if warn_number > curentwarn_nr:
                            curentwarn_nr = warn_number
        embed = discord.Embed(
            title=f" User warn {curentwarn_nr + 1}",
            description=f"{user.mention} has been warned. Reason: {reason}",
            color=discord.Color.yellow()
        )
        embed.set_thumbnail(url=f"{thumbnail}")
        chanel = interaction.guild.get_channel(warn_log_channel_id) or client.get_channel(warn_log_channel_id)
        if chanel and hasattr(chanel, "send"):
            await chanel.send(embed=embed)
        await interaction.response.send_message(f"{user.mention} has been warned. Reason: {reason}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region remove warn user command (finding the warn number of the user and adding removed to the title if found)
@client.tree.command(name="remove_warn", description="Removes a warn from a user", guild=GUILD_ID)
async def remove_warn(interaction: discord.Interaction, user: discord.Member, warn_number: int):
    if interaction.user.guild_permissions.administrator or any(role.id in REMOVE_WARN_PERMISSION for role in interaction.user.roles if role.id is not None):
        if interaction.user.id == user.id:
            await interaction.response.send_message("You cannot remove your own warnings.", ephemeral=True)
            return
        if not can_moderate_member(interaction.user, user):
            await interaction.response.send_message("You cannot remove warnings from the server owner or a staff member with an equal or higher rank than yours.", ephemeral=True)
            return
        warn_log_channel = interaction.guild.get_channel(warn_log_channel_id) or client.get_channel(warn_log_channel_id)
        if warn_log_channel and hasattr(warn_log_channel, "history"):
            async for message in warn_log_channel.history(limit=100):
                if message.embeds and message.embeds[0].description and user.mention in message.embeds[0].description:
                    title = message.embeds[0].title
                    match = re.search(r'User warn (\d+)', title)
                    if match and int(match.group(1)) == warn_number:
                        try:
                            new_title = f"{title} (Removed)"
                            embed = message.embeds[0]
                            embed.title = new_title
                            await message.edit(embed=embed)
                            await interaction.response.send_message(f"Warn {warn_number} for {user.mention} has been removed.", ephemeral=True)
                            return
                        except Exception as e:
                            await interaction.response.send_message(f"Failed to remove warn {warn_number} from {user.mention}. Error: {str(e)}", ephemeral=True)
                            return
        await interaction.response.send_message(f"Warn {warn_number} for {user.mention} not found.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
