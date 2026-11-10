# region Bans
# region Unban button
class UnbanButton(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label="Unban User", style=discord.ButtonStyle.green, custom_id="unban_user_button")
    # grapping user id from the description of the embed and unbanning the user when the button is clicked
    async def unban_user_button_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.message is None or not interaction.message.embeds:
            await interaction.response.send_message("No embed found on this message.", ephemeral=True)
            return
        description = interaction.message.embeds[0].description or ""
        user_id_match = re.search(r'<@!?(\d+)>', description)
        if user_id_match:
            user_id = int(user_id_match.group(1))
            # catching if he is already unbanned
            try:
                await interaction.guild.fetch_ban(discord.Object(id=user_id))
            except discord.NotFound:
                await interaction.response.send_message(f"User <@{user_id}> is not currently banned.", ephemeral=True)
                if interaction.message.embeds:
                    embed = interaction.message.embeds[0]
                    if "Unbanned" not in embed.title:
                        embed.title += " - Unbanned"
                        embed.color = discord.Color.green()
                    await interaction.message.edit(embed=embed, view=None)
                return
            try:
                await interaction.guild.unban(discord.Object(id=user_id), reason=f"Unbanned by {interaction.user.name} via unban button")
                # editing the embed to add unbanned at the end of the title and changing the color to green
                embed = interaction.message.embeds[0]
                if "Unbanned" not in embed.title:
                    embed.title += " - Unbanned"
                embed.color = discord.Color.green()
                await interaction.message.edit(embed=embed, view=None)
                await interaction.response.send_message(f"User <@{user_id}> has been unbanned.", ephemeral=True)
            except Exception as e:
                await interaction.response.send_message(f"Failed to unban user <@{user_id}>. Error: {str(e)}", ephemeral=True)
        else:
            await interaction.response.send_message("Could not find user ID in the embed description.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Ban command
@client.tree.command(name="ban_user", description="Bans a user from the server", guild=GUILD_ID)
async def ban_user(interaction: discord.Interaction, user: discord.Member, reason: str = "No reason provided"):
    if interaction.user.guild_permissions.administrator or any(role.id in BAN_PERMISSION for role in interaction.user.roles if role.id is not None):
        if interaction.user.id == user.id:
            await interaction.response.send_message("You cannot ban yourself.", ephemeral=True)
            return
        if not can_moderate_member(interaction.user, user):
            await interaction.response.send_message("You cannot ban the server owner or a staff member with an equal or higher rank than yours.", ephemeral=True)
            return
        try:
            await user.ban(reason=reason, delete_message_days=0)
            embed = discord.Embed(
                title="User Banned",
                description=f"{user.mention} has been banned from the server.\nUser ID: {user.id}\nReason: {reason}",
                color=discord.Color.dark_red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(ban_log_channel_id) or client.get_channel(ban_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                view=UnbanButton()
                await chanel.send(embed=embed, view=view)
            await interaction.response.send_message(f"{user.mention} has been banned from the server. Reason: {reason}", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Failed to ban {user.mention}. Error: {str(e)}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region tempban command (max 2 weeks because of safety)
@client.tree.command(name="temp_ban_user", description="Temporarily bans a user from the server for a specified duration", guild=GUILD_ID)
async def temp_ban_user(interaction: discord.Interaction, user: discord.Member, duration: str, reason: str = "No reason provided"):
    if interaction.user.guild_permissions.administrator or any(role.id in TEMP_BAN_UPTO_2_WEEKS_PERMISSION for role in interaction.user.roles if role.id is not None):
        if interaction.user.id == user.id:
            await interaction.response.send_message("You cannot temporarily ban yourself.", ephemeral=True)
            return
        if not can_moderate_member(interaction.user, user):
            await interaction.response.send_message("You cannot temporarily ban the server owner or a staff member with an equal or higher rank than yours.", ephemeral=True)
            return
        try:
            # Convert duration to seconds
            time_multiplier = {"s": 1, "m": 60, "h": 3600, "d": 86400}
            unit = duration[-1]
            if unit not in time_multiplier:
                await interaction.response.send_message("Invalid duration format. Use s, m, h, or d.", ephemeral=True)
                return
            duration_seconds = int(duration[:-1]) * time_multiplier[unit]
            if duration_seconds > 1209600:  # 2 weeks in seconds
                await interaction.response.send_message("Duration exceeds maximum of 2 weeks.", ephemeral=True)
                return
            await user.ban(reason=reason)
            unban_unix = int(time.time() + duration_seconds)
            embed = discord.Embed(
                title="User Temporarily Banned",
                description=(
                    f"{user.mention} has been temporarily banned from the server for {duration}.\n"
                    f"User ID: {user.id}\n"
                    f"Reason: {reason}\n"
                    f"(till <t:{unban_unix}:R>)"
                ),
                color=discord.Color.dark_red()
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            chanel = interaction.guild.get_channel(ban_log_channel_id) or client.get_channel(ban_log_channel_id)
            if chanel and hasattr(chanel, "send"):
                view=UnbanButton()
                await chanel.send(embed=embed, view=view)
            await interaction.response.send_message(
                f"{user.mention} has been temporarily banned from the server for {duration}.\n"
                f"Reason: {reason}\n"
                f"(till <t:{unban_unix}:R>)",
                ephemeral=True
            )
            # Schedule unban after the specified duration
            async def unban_after_duration():
                await asyncio.sleep(duration_seconds)
                try:
                    await interaction.guild.unban(discord.Object(id=user.id), reason=f"Temporary ban expired for {user.name}")
                    # Optionally log the unban action here
                except Exception as e:
                    print(f"Failed to unban user {user.name} after temporary ban. Error: {str(e)}")

            asyncio.create_task(unban_after_duration())
        except Exception as e:
            await interaction.response.send_message(f"Failed to temporarily ban {user.mention}. Error: {str(e)}", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region set tempunbans on startup (in case the bot goes offline while there are tempbans active)
def set_temp_unbans_on_startup():
    if TEMP_BAN_UPTO_2_WEEKS_PERMISSION is None:
        return
    guild_id = GUILD_ID.id if hasattr(GUILD_ID, "id") else GUILD_ID
    guild = client.get_guild(guild_id)
    if guild is None:
        print("Guild not found. Cannot set temp unbans on startup.")
        return
    ban_log_channel = guild.get_channel(ban_log_channel_id) or client.get_channel(ban_log_channel_id)
    if ban_log_channel and hasattr(ban_log_channel, "history"):
        async def process_ban_logs():
            async for message in ban_log_channel.history(limit=300):
                if not message.embeds:
                    continue

                title = (message.embeds[0].title or "").strip()
                if title != "User Temporarily Banned":
                    continue

                description = message.embeds[0].description or ""
                user_id_match = re.search(r'User ID: (\d+)', description)
                if not user_id_match:
                    user_id_match = re.search(r'<@!?(\d+)>', description)
                if user_id_match:
                    user_id = int(user_id_match.group(1))
                    time_match = re.search(r'till <t:(\d+):R>', description)
                    if time_match:
                        unban_time = int(time_match.group(1))
                        current_time = int(time.time())
                        async def perform_unban(target_user_id: int, source_message: discord.Message):
                            # catching if he is already unbanned
                            try:
                                await guild.fetch_ban(discord.Object(id=target_user_id))
                            except discord.NotFound:
                                print(f"User ID {target_user_id} is not currently banned. Skipping unban.")
                                return
                            try:
                                await guild.unban(discord.Object(id=target_user_id), reason=f"Temporary ban expired for user ID {target_user_id}")
                                if source_message.embeds:
                                    embed = source_message.embeds[0]
                                    if embed.title and "Unbanned" not in embed.title:
                                        embed.title += " - Unbanned"
                                        embed.color = discord.Color.green()
                                        await source_message.edit(embed=embed)
                            except Exception as e:
                                print(f"Failed to unban user ID {target_user_id} after temporary ban. Error: {str(e)}")

                        if unban_time <= current_time:
                            await perform_unban(user_id, message)
                        else:
                            duration_seconds = unban_time - current_time
                            async def unban_after_duration(target_user_id: int, wait_seconds: int, source_message: discord.Message):
                                await asyncio.sleep(wait_seconds)
                                await perform_unban(target_user_id, source_message)
                            asyncio.create_task(unban_after_duration(user_id, duration_seconds, message))
        asyncio.create_task(process_ban_logs())
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
