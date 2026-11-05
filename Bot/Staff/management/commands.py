import discord
from discord import app_commands

from Bot import config
from .panel import StaffPanel
from .service import StaffService


def register(client):
    service = StaffService(client)

    @app_commands.guild_only()
    async def staff_command(interaction: discord.Interaction, member: discord.Member):
        await interaction.response.defer(ephemeral=True, thinking=True)
        if interaction.user.id == member.id:
            await interaction.followup.send("You cannot manage yourself. Ask another authorized staff manager.", ephemeral=True)
            return
        if interaction.guild is None or interaction.guild_id != config.GUILD_ID.id:
            await interaction.followup.send("Use staff management in the configured production server.", ephemeral=True)
            return
        panel = StaffPanel(service, interaction.guild, interaction.user.id, member.id)
        try:
            await panel.load()
            panel.message = await interaction.followup.send(embed=panel.embed(), view=panel, ephemeral=True, wait=True)
        except Exception as error:
            panel.stop()
            await interaction.followup.send(f"Could not open staff panel: {error}"[:1800], ephemeral=True)

    command = app_commands.Command(name="staff", description="Open your private staff management panel.", callback=staff_command)
    client.tree.add_command(command, guild=config.GUILD_ID)
    return service