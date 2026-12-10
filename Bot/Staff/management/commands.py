import discord
from discord import app_commands

from Bot import config
from .panel import StaffPanel
from .service import StaffService
from .website_acknowledgment import WebsiteAcknowledgmentModal


# region Staff slash-command registration
def register(client):
    service = StaffService(client)

    async def on_member_join(member):
        await service.member_changed(member)

    async def on_member_update(before, after):
        await service.member_changed(after, before)

    async def on_member_remove(member):
        await service.member_removed(member)

    async def on_user_update(before, after):
        guild = client.get_guild(config.GUILD_ID.id)
        member = guild.get_member(after.id) if guild is not None else None
        if member is not None:
            await service.member_changed(member)

    async def on_guild_role_update(before, after):
        if after.guild.id == config.GUILD_ID.id and after.id in config.ROLE_HIERARCHY and before.name != after.name:
            await service.sync_roster(after.guild)

    for listener in (on_member_join, on_member_update, on_member_remove, on_user_update, on_guild_role_update):
        client.add_listener(listener)

    @app_commands.guild_only()
    async def staff_command(interaction: discord.Interaction, member: discord.Member):
        await interaction.response.defer(ephemeral=True, thinking=True)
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

    @app_commands.guild_only()
    async def website_acknowledgment(interaction: discord.Interaction):
        await interaction.response.send_modal(WebsiteAcknowledgmentModal(service))

    client.tree.add_command(app_commands.Command(
        name="website_acknowledgment", description="Review the staff website publication notice.",
        callback=website_acknowledgment,
    ), guild=config.GUILD_ID)
    return service
# endregion