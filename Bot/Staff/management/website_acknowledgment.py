import discord

from Bot import config


class WebsiteAcknowledgmentModal(discord.ui.Modal, title="Website staff listing"):
    def __init__(self, service):
        super().__init__(timeout=300)
        self.service = service
        self.notice = config.WEBSITE_ACKNOWLEDGMENT
        self.acknowledgment = discord.ui.Checkbox(default=False)
        self.add_item(discord.ui.TextDisplay(self.notice))
        self.add_item(discord.ui.Label(text="I understand and acknowledge", component=self.acknowledgment))

    async def on_submit(self, interaction):
        if not self.acknowledgment.value:
            await interaction.response.send_message("Please check the acknowledgment to continue.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        guild = self.service.client.get_guild(config.GUILD_ID.id)
        if guild is None:
            await interaction.followup.send("The staff server is unavailable. Please try again later.", ephemeral=True)
            return
        try:
            member = await guild.fetch_member(interaction.user.id)
        except discord.HTTPException:
            await interaction.followup.send("You must be a member of the staff server to acknowledge this notice.", ephemeral=True)
            return
        if not await self.service.acknowledge_website(member, notice=self.notice):
            await interaction.followup.send("The notice may have changed, or you may no longer be staff. Please try again.", ephemeral=True)
            return
        await interaction.followup.send("Your website acknowledgment has been recorded.", ephemeral=True)


class WebsiteAcknowledgmentView(discord.ui.View):
    def __init__(self, service):
        super().__init__(timeout=None)
        self.service = service

    @discord.ui.button(label="Review website notice", style=discord.ButtonStyle.primary,
                       custom_id="website_staff_acknowledgment")
    async def review(self, interaction, button):
        await interaction.response.send_modal(WebsiteAcknowledgmentModal(self.service))