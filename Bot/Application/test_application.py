import re
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

from Bot import config


class ApplicationAcknowledgmentTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        self.addAsyncCleanup(self.bot.close)
        self.scope = {name: value for name, value in vars(config).items() if not name.startswith("__")}
        self.scope.update(client=self.bot, discord=discord, app_commands=discord.app_commands, re=re)
        path = Path(__file__).with_name("application.py")
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), self.scope)

    async def test_unchecked_acknowledgment_blocks_application(self):
        modal = self.scope["ApplicationAcknowledgmentModal"]("Discord Mod")
        self.assertFalse(modal.acknowledgment.default)
        self.assertIn(config.WEBSITE_ACKNOWLEDGMENT, str(modal.to_dict()))
        interaction = SimpleNamespace(response=SimpleNamespace(send_message=AsyncMock()))
        with patch.object(self.scope["AplicationCreateChanel"], "create_channel", new_callable=AsyncMock) as create:
            await modal.on_submit(interaction)
        create.assert_not_awaited()
        interaction.response.send_message.assert_awaited_once()
        self.assertTrue(interaction.response.send_message.await_args.kwargs["ephemeral"])

    async def test_checked_acknowledgment_continues_with_timestamp(self):
        modal = self.scope["ApplicationAcknowledgmentModal"]("Discord Mod")
        modal.acknowledgment._value = True
        interaction = SimpleNamespace(response=SimpleNamespace(defer=AsyncMock()))
        with patch.object(self.scope["AplicationCreateChanel"], "create_channel", new_callable=AsyncMock) as create:
            await modal.on_submit(interaction)
        create.assert_awaited_once()
        self.assertIsNotNone(create.await_args.kwargs["acknowledged_at"])

    async def test_changed_notice_requires_new_application_modal(self):
        modal = self.scope["ApplicationAcknowledgmentModal"]("Discord Mod")
        modal.acknowledgment._value = True
        interaction = SimpleNamespace(response=SimpleNamespace(send_message=AsyncMock()))
        with patch.object(config, "WEBSITE_ACKNOWLEDGMENT", "Updated notice"), \
             patch.object(self.scope["AplicationCreateChanel"], "create_channel", new_callable=AsyncMock) as create:
            await modal.on_submit(interaction)
        create.assert_not_awaited()
        interaction.response.send_message.assert_awaited_once()

    async def test_application_channel_stores_acknowledgment_and_timestamp(self):
        self.scope.update(
            DISCORD_MOD_ROLE_ID=1, JR_DISCORD_MOD_ROLE_ID=2,
            DISCORD_MOD_MAX_SLOTS=10, JR_DISCORD_MOD_MAX_SLOTS=10,
            TEAM_MAPPING=[{1, 2}], APPLICATION_CHANNEL_ROLES_DEFAULT=[], HEAD_DISCORD_MOD_ROLE_ID=None,
            get_or_create_overflow_category=AsyncMock(return_value=object()),
            StaffRecords=MagicMock(),
            WebsiteAcknowledgments=MagicMock(),
        )
        self.scope["StaffRecords"].return_value.read.return_value = {}
        role = SimpleNamespace(id=1, members=[])
        junior_role = SimpleNamespace(id=2, members=[])
        channel = SimpleNamespace(mention="<#123>", send=AsyncMock())
        guild = SimpleNamespace(
            id=10, default_role=MagicMock(), me=MagicMock(), text_channels=[],
            fetch_member=AsyncMock(return_value=SimpleNamespace(roles=[])),
            get_role=lambda role_id: {1: role, 2: junior_role}.get(role_id),
            create_text_channel=AsyncMock(return_value=channel),
        )
        user = MagicMock(id=42, mention="<@42>")
        user.name = "applicant"
        interaction = SimpleNamespace(
            user=user, guild=guild, response=SimpleNamespace(is_done=lambda: True),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        acknowledged_at = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
        await self.scope["AplicationCreateChanel"](interaction, "Discord Mod").create_channel(
            acknowledged_at=acknowledged_at, acknowledgment_notice=config.WEBSITE_ACKNOWLEDGMENT
        )
        embed = channel.send.await_args.kwargs["embed"]
        field = next(field for field in embed.fields if field.name == "Website publication acknowledgment")
        self.assertIn(config.WEBSITE_ACKNOWLEDGMENT, field.value)
        self.assertIn(acknowledged_at.isoformat(), field.value)
        self.assertIn("<@42>", field.value)
        self.scope["WebsiteAcknowledgments"].return_value.acknowledge_website.assert_called_once_with(
            user, config.WEBSITE_ACKNOWLEDGMENT, acknowledged_at.isoformat()
        )
        self.assertFalse(guild.create_text_channel.await_args.kwargs["overwrites"][guild.default_role].view_channel)
        interaction.followup.send.assert_awaited_once_with("Your application channel is ready: <#123>", ephemeral=True)