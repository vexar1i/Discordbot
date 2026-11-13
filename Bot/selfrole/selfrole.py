# region self role system & self role commands (WORKING)
# --------------------------------------------------------------------------------------------
# region Add role button class
class SelfRoleButton(discord.ui.Button):
    def __init__(self, role_id: int, unique_key: str, style: discord.ButtonStyle, role_label: str | None = None) -> None:
        label = role_label.replace("_", " ").title() if role_label else f"Role {role_id}"
        super().__init__(
            label=label,
            style=style,
            custom_id=f"self_role_button_{unique_key}"
        )
        self.role_id = role_id

    async def callback(self, interaction: discord.Interaction):
        role = interaction.guild.get_role(self.role_id)
        if role is None:
            await interaction.response.send_message("Role not found. Please contact an administrator.", ephemeral=True)
            return
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"Role {role.name} has been removed.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"Role {role.name} has been added.", ephemeral=True)


def get_self_role_button_style(message_index: int) -> discord.ButtonStyle:
    if message_index < len(self_role_button_style):
        style = self_role_button_style[message_index]
        if isinstance(style, discord.ButtonStyle):
            return style
        if isinstance(style, int):
            try:
                return discord.ButtonStyle(style)
            except ValueError:
                pass
    return discord.ButtonStyle.primary


class SelfRoleView(discord.ui.View):
    def __init__(self, role_entries: list, message_index: int, button_style: discord.ButtonStyle):
        super().__init__(timeout=None)  # No timeout for persistent self-role views
        for button_index, role_entry in enumerate(role_entries):
            role_id = role_entry[0]
            role_label = role_entry[1] if len(role_entry) > 1 else None
            if role_id is not None:
                unique_key = f"{message_index}_{button_index}_{role_id}"
                self.add_item(SelfRoleButton(role_id=role_id, unique_key=unique_key, style=button_style, role_label=role_label))
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Self role command
@client.tree.command(name="setup_selfroles", description="Sends Selfroles", guild=GUILD_ID)
async def setup_selfroles(interaction: discord.Interaction):
    if interaction.user.guild_permissions.administrator:
        await interaction.response.defer(ephemeral=True)
        channel = interaction.channel # get current channel
        for message_nr in range(self_role_numbers):
            embed = discord.Embed(
                title=self_role_title[message_nr], 
                description=self_role_description[message_nr], 
                color=self_role_color[message_nr]
            )
            role_entries = self_role_number_layout[message_nr]
            style = get_self_role_button_style(message_nr)
            view = SelfRoleView(role_entries, message_index=message_nr, button_style=style)
            embed.set_thumbnail(url=f"{thumbnail}")
            await channel.send(embed=embed, view=view)
        await interaction.followup.send("Self-role setup complete.", ephemeral=True)
    else:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
