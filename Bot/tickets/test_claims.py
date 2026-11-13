import asyncio
import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

from Bot import config
from Bot.tickets.claims import CLAIM_LOCKS, ClaimButton, claim_owner, update_claim_topic, with_claim


# region Ticket and drive-request claim tests
class ClaimPanel(discord.ui.View):
    def __init__(self, claimed_by=None):
        super().__init__(timeout=None)
        self.add_item(ClaimButton("ticket", claimed_by))


class ClaimTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        CLAIM_LOCKS.clear()
        self.addCleanup(CLAIM_LOCKS.clear)
        self.roles_patch = patch.object(config, "TICKET_CHANNEL_ROLES_DEFAULT", [10])
        self.roles_patch.start()
        self.addCleanup(self.roles_patch.stop)
        self.guild = SimpleNamespace(id=1)
        self.message = SimpleNamespace(id=99, embeds=[discord.Embed(title="Support")], edit=AsyncMock())
        self.channel = SimpleNamespace(id=2, guild=self.guild, name="ticket-member-support-1", mention="<#2>", topic="Original topic", fetch_message=AsyncMock(return_value=self.message))

        async def edit_channel(**kwargs):
            for key, value in kwargs.items():
                if key != "reason":
                    setattr(self.channel, key, value)
            return self.channel

        self.channel.edit = AsyncMock(side_effect=edit_channel)
        self.guild.fetch_channel = AsyncMock(return_value=self.channel)
        self.panel = ClaimPanel()

    def interaction(self, user_id=55, role_id=10):
        member = MagicMock(spec=discord.Member)
        member.id = user_id
        member.roles = [SimpleNamespace(id=role_id)]
        member.guild_permissions.administrator = False
        return SimpleNamespace(
            guild=self.guild, channel=self.channel, user=member, message=self.message,
            response=SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )

    async def test_staff_claim_persists_owner_and_updates_panel(self):
        interaction = self.interaction()
        await self.panel.children[0].callback(interaction)
        self.assertEqual(claim_owner(self.channel.topic), 55)
        self.assertIn("Original topic", self.channel.topic)
        values = self.message.edit.await_args.kwargs
        self.assertEqual(values["embeds"][0].fields[-1].value, "<@55>")
        self.assertEqual(values["view"].children[0].label, "Release claim")
        self.assertTrue(interaction.followup.send.await_args.kwargs["ephemeral"])

    async def test_requester_without_staff_role_is_denied(self):
        interaction = self.interaction(role_id=20)
        await self.panel.children[0].callback(interaction)
        self.channel.edit.assert_not_awaited()
        self.assertTrue(interaction.response.send_message.await_args.kwargs["ephemeral"])

    async def test_owner_can_release(self):
        self.channel.topic = with_claim(self.channel.topic, 55)
        await self.panel.children[0].callback(self.interaction())
        self.assertIsNone(claim_owner(self.channel.topic))
        self.assertEqual(self.channel.topic, "Original topic")

    async def test_other_staff_cannot_take_or_release_claim(self):
        self.channel.topic = with_claim(self.channel.topic, 66)
        interaction = self.interaction()
        await self.panel.children[0].callback(interaction)
        self.channel.edit.assert_not_awaited()
        self.assertIn("<@66>", interaction.followup.send.await_args.args[0])

    async def test_concurrent_claims_only_one_wins(self):
        first, second = self.interaction(55), self.interaction(66)
        await asyncio.gather(self.panel.children[0].callback(first), self.panel.children[0].callback(second))
        self.channel.edit.assert_awaited_once()
        self.assertIn(claim_owner(self.channel.topic), (55, 66))

    async def test_restarted_view_reads_saved_owner(self):
        self.channel.topic = with_claim(self.channel.topic, 66)
        await ClaimPanel().children[0].callback(self.interaction())
        self.channel.edit.assert_not_awaited()

    async def test_closed_request_cannot_be_claimed(self):
        self.channel.name = "closed-ticket-member-1"
        await self.panel.children[0].callback(self.interaction())
        self.channel.edit.assert_not_awaited()

    async def test_drive_status_update_preserves_claim(self):
        self.channel.topic = "[drive-date=2026-12-01;status=pending] [claimed-by=55]"
        await update_claim_topic(self.channel, "[drive-date=2026-12-01;status=accepted]", "Accepted")
        self.assertEqual(claim_owner(self.channel.topic), 55)
        self.assertIn("status=accepted", self.channel.topic)

    async def test_full_topic_is_not_truncated(self):
        self.channel.topic = "x" * 1024
        await self.panel.children[0].callback(self.interaction())
        self.channel.edit.assert_not_awaited()

    async def test_failed_panel_refresh_does_not_lose_claim(self):
        self.message.edit.side_effect = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "No access")
        interaction = self.interaction()
        await self.panel.children[0].callback(interaction)
        self.assertEqual(claim_owner(self.channel.topic), 55)
        self.assertIn("claim was saved", interaction.followup.send.await_args.args[0])

    def feature_scope(self):
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        self.addAsyncCleanup(bot.close)
        scope = {name: value for name, value in vars(config).items() if not name.startswith("__")}
        scope.update(client=bot, discord=discord, app_commands=discord.app_commands)
        root = Path(__file__).resolve().parents[1]
        for path in (root / "Driverequest" / "Requste" / "request.py", root / "tickets" / "tickets.py"):
            exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), scope)
        return scope

    async def test_real_request_panels_have_persistent_claim_controls(self):
        scope = self.feature_scope()
        for name, custom_id in (("CloseTicketButton", "ticket_claim"), ("DriveRequestReviewView", "drive_request_claim_review"), ("DriveRequestCloseView", "drive_request_claim")):
            with self.subTest(view=name):
                view = scope[name]()
                self.assertTrue(view.is_persistent())
                self.assertIn(custom_id, [item.custom_id for item in view.children])
                claimed = scope[name](claimed_by=55)
                button = next(item for item in claimed.children if item.custom_id == custom_id)
                self.assertEqual(button.label, "Release claim")

    async def test_support_other_and_drive_creation_include_claim(self):
        scope = self.feature_scope()
        self.guild.default_role = MagicMock(spec=discord.Role)
        self.guild.me = MagicMock(spec=discord.Member)
        self.guild.get_role = lambda role_id: None
        self.guild.text_channels = []
        self.guild.create_text_channel = AsyncMock(return_value=self.channel)
        self.channel.send = AsyncMock()
        scope["get_or_create_overflow_category"] = AsyncMock(return_value=SimpleNamespace(id=3))
        interaction = self.interaction()
        interaction.user.name = "requester"
        for request_type in ("Support", "Other"):
            await scope["_create_contact_ticket"](interaction, request_type)
            values = self.channel.send.await_args.kwargs
            self.assertEqual(values["embed"].title, request_type)
            self.assertIn("ticket_claim", [item.custom_id for item in values["view"].children])
            self.assertEqual(values["embed"].fields[-1].value, "Unclaimed")
        await scope["_create_drive_request_ticket"](interaction, "Sample VTC", date.today() + timedelta(days=30), "19:00", "Invite")
        values = self.channel.send.await_args.kwargs
        self.assertIn("drive_request_claim_review", [item.custom_id for item in values["view"].children])
        self.assertEqual(values["embed"].fields[-1].value, "Unclaimed")

    async def test_drive_review_keeps_owner_and_release_control(self):
        scope = self.feature_scope()
        scope["DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT"] = [10]
        scope["get_or_create_overflow_category"] = AsyncMock(return_value=SimpleNamespace(id=4))
        event_date = date.today() + timedelta(days=30)
        self.channel.name = "drive-request-sample"
        self.channel.overwrites = {}
        self.channel.category = SimpleNamespace(id=3)
        self.channel.send = AsyncMock()
        self.guild.me = SimpleNamespace(id=99)
        self.guild.default_role = SimpleNamespace(id=1)
        self.message.embeds = [discord.Embed(title=f"Drive Request | Sample | {event_date}", description="Invite")]
        self.message.embeds[0].add_field(name="Time", value="19:00")

        async def history(**kwargs):
            yield self.message

        self.channel.history = history
        scope["_date_is_booked"] = AsyncMock(return_value=False)
        scope["_create_event_post"] = AsyncMock(return_value=SimpleNamespace(mention="<#999>"))
        for method, status in (("accept_request", "accepted"), ("deny_request", "denied")):
            self.channel.topic = f"[drive-date={event_date};status=pending] [claimed-by=55]"
            self.channel.name = "drive-request-sample"
            self.channel.edit.reset_mock()
            self.message.edit.reset_mock()
            view = scope["DriveRequestReviewView"]()
            interaction = self.interaction()
            if method == "deny_request":
                self.channel.overwrites = {
                    interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True)
                }
            await getattr(view, method).callback(interaction)
            self.assertEqual(claim_owner(self.channel.topic), 55)
            self.assertIn(f"status={status}", self.channel.topic)
            if method == "accept_request":
                self.assertEqual(self.channel.edit.await_count, 1)
                updated = self.message.edit.await_args.kwargs["view"]
                button = next(item for item in updated.children if item.custom_id == "drive_request_claim")
                self.assertEqual(button.label, "Release claim")
            else:
                self.assertEqual(self.channel.edit.await_count, 1)
                self.assertTrue(self.channel.name.startswith("closed-"))
                kwargs = self.channel.edit.await_args.kwargs
                self.assertIn("topic", kwargs)
                self.assertIn("category", kwargs)
                self.assertIn("overwrites", kwargs)
                self.assertFalse(self.channel.overwrites[interaction.user].send_messages)
                self.assertIsNone(self.message.edit.await_args.kwargs["view"])

    async def test_drive_claim_restores_pending_decision_controls(self):
        scope = self.feature_scope()
        self.channel.name = "drive-request-sample"
        self.channel.topic = "[drive-date=2026-12-01;status=pending]"
        with patch.object(config, "DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT", [10]):
            view = scope["DriveRequestReviewView"]()
            button = next(item for item in view.children if item.custom_id == "drive_request_claim_review")
            await button.callback(self.interaction())
        restored = self.message.edit.await_args.kwargs["view"]
        custom_ids = [item.custom_id for item in restored.children]
        self.assertIn("drive_request_accept", custom_ids)
        self.assertIn("drive_request_deny", custom_ids)
        self.assertIn("drive_request_claim_review", custom_ids)
        self.assertNotIn("drive_request_claim", custom_ids)

    async def test_concurrent_drive_close_clicks_edit_channel_once(self):
        scope = self.feature_scope()
        self.channel.name = "drive-request-sample"
        self.channel.overwrites = {}
        self.guild.default_role = SimpleNamespace(id=1)
        self.guild.me = SimpleNamespace(id=99)
        self.channel.category = SimpleNamespace(id=3)
        scope["get_or_create_overflow_category"] = AsyncMock(return_value=SimpleNamespace(id=4))
        staff_role = config.DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT[0]
        first, second = self.interaction(55, staff_role), self.interaction(66, staff_role)

        async def edit_channel(**kwargs):
            self.channel.name = kwargs["name"]
            self.channel.category = kwargs["category"]
            self.channel.overwrites = kwargs["overwrites"]
            return self.channel

        self.channel.edit = AsyncMock(side_effect=edit_channel)
        view = scope["DriveRequestCloseView"]()
        close_button = next(item for item in view.children if item.custom_id == "drive_request_close")
        await asyncio.gather(close_button.callback(first), close_button.callback(second))
        self.channel.edit.assert_awaited_once()
        self.assertTrue(any("already closed" in call.args[0] for call in second.followup.send.await_args_list + first.followup.send.await_args_list))


if __name__ == "__main__":
    unittest.main()
# endregion