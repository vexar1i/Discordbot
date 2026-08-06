# region Rules system & Rules command
# --------------------------------------------------------------------------------------------
# region Rule button class
class RuleButton(discord.ui.View):
    def __init__(self)-> None:
        super().__init__(timeout=None)  # No timeout for the view

    @discord.ui.button(label="Verify", style=discord.ButtonStyle.success, custom_id="verify_button")
    async def verify_button_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        if veryfied_role_id is not None:
            try:
                role = interaction.guild.get_role(veryfied_role_id)
                if role is None:
                    await interaction.response.send_message("Verification role not found. Please contact an administrator.", ephemeral=True)
                    return
                await interaction.user.add_roles(role)
                await interaction.response.send_message("You have been verified!", ephemeral=True)
            except discord.errors.Forbidden:
                await interaction.response.send_message("I don't have permission to assign roles. Please contact an administrator.", ephemeral=True)
            except Exception as e:
                await interaction.response.send_message(f"An error occurred: {str(e)}", ephemeral=True)
                print(f"Verify button error: {e}")
        else:
            await interaction.response.send_message("Verification role is not set up yet.", ephemeral=True)

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Rules command with button
@client.tree.command(name="setup_rules", description="Sends Rules", guild=GUILD_ID)
async def setup_rules(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.defer(ephemeral=True)
        channel = interaction.channel # get current channel
        for index, (title, description) in enumerate(zip(rules_titles, rules_descriptions)):
            embed = discord.Embed(
                title=title,
                description=description,
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=f"{thumbnail}")

            is_last = index == (len(rules_titles) - 1)
            if is_last:
                await channel.send(embed=embed, view=RuleButton())
            else:
                await channel.send(embed=embed)

        await interaction.followup.send("Rules setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Refresh rules command to delet old rules messages and resend them with the updated rules from config
@client.tree.command(name="refresh_rules", description="Refreshes the rules message", guild=GUILD_ID)
async def refresh_rules(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.defer(ephemeral=True)
        channel = interaction.channel # get current channel
        async for message in channel.history(limit=200):
            if message.author == client.user and message.embeds and message.embeds[0].title in rules_titles:
                await message.delete()

        for index, (title, description) in enumerate(zip(rules_titles, rules_descriptions)):
            embed = discord.Embed(
                title=title,
                description=description,
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=f"{thumbnail}")

            is_last = index == (len(rules_titles) - 1)
            if is_last:
                await channel.send(embed=embed, view=RuleButton())
            else:
                await channel.send(embed=embed)

        await interaction.followup.send("Rules refreshed successfully.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
