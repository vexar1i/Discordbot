import asyncio
import re
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

from Bot import config
from Bot.tickets.claims import (
    CLAIM_LOCKS,
    ClaimButton,
    claim_owner,
    claim_owner_from_message,
    update_claim_topic,
    with_claim,
)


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

        async def history(limit=100):
            yield self.message

        self.channel.history = history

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
        self.assertEqual(claim_owner_from_message(self.message, self.channel.topic), 55)
        self.channel.edit.assert_not_awaited()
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
        self.assertIsNone(claim_owner_from_message(self.message, self.channel.topic))
        self.channel.edit.assert_not_awaited()

    async def test_other_staff_cannot_take_or_release_claim(self):
        self.channel.topic = with_claim(self.channel.topic, 66)
        interaction = self.interaction()
        await self.panel.children[0].callback(interaction)
        self.channel.edit.assert_not_awaited()
        self.assertIn("<@66>", interaction.followup.send.await_args.args[0])

    async def test_concurrent_claims_only_one_wins(self):
        first, second = self.interaction(55), self.interaction(66)
        await asyncio.gather(self.panel.children[0].callback(first), self.panel.children[0].callback(second))
        self.channel.edit.assert_not_awaited()
        self.assertIn(claim_owner_from_message(self.message, self.channel.topic), (55, 66))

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
        self.assertEqual(claim_owner_from_message(self.message, self.channel.topic), 55)

    def test_panel_claim_state_takes_precedence_over_legacy_topic_marker(self):
        self.message.embeds[0].add_field(name="Claimed by", value="Unclaimed")
        self.channel.topic = with_claim("Original topic", 55)
        self.assertIsNone(claim_owner_from_message(self.message, self.channel.topic))
        self.message.embeds[0].set_field_at(0, name="Claimed by", value="<@66>", inline=False)
        self.assertEqual(claim_owner_from_message(self.message, self.channel.topic), 66)

    async def test_startup_recovery_schedules_from_latest_message(self):
        scope = self.feature_scope()
        timestamp = datetime.now(timezone.utc) - timedelta(hours=4)
        status_message = SimpleNamespace(
            created_at=timestamp,
            embeds=[discord.Embed(title="Ticket auto-close active")],
            components=[SimpleNamespace(children=[
                SimpleNamespace(custom_id="confirm_close_ticket"),
                SimpleNamespace(custom_id="stop_ticket_autoclose"),
            ])],
            edit=AsyncMock(),
        )
        panel_message = SimpleNamespace(
            created_at=timestamp - timedelta(minutes=5),
            components=[SimpleNamespace(children=[
                SimpleNamespace(custom_id="close_ticket_approved"),
                SimpleNamespace(custom_id="ticket_autoclose_toggle"),
            ])],
            edit=AsyncMock(),
        )

        async def history(limit):
            yield status_message
            yield panel_message

        channel = SimpleNamespace(
            id=3,
            name="ticket-member-1",
            topic=None,
            created_at=timestamp - timedelta(days=2),
            history=history,
            send=AsyncMock(return_value=SimpleNamespace(created_at=timestamp)),
        )
        guild = SimpleNamespace(text_channels=[channel])
        scope["client"]._connection._guilds[1] = guild
        schedule = MagicMock()
        scope["_schedule_ticket_auto_close"] = schedule

        await scope["start_ticket_auto_close"]()

        schedule.assert_called_once_with(channel, timestamp)
        restored_view = panel_message.edit.await_args.kwargs["view"]
        self.assertNotIn("ticket_autoclose_toggle", [item.custom_id for item in restored_view.children])
        self.assertIn("Scheduled close:", status_message.edit.await_args.kwargs["embed"].description)
        channel.name = "application-discord-mod-example"
        status_message.embeds = [discord.Embed(title="Application auto-close active")]
        schedule.reset_mock()

        await scope["start_ticket_auto_close"]()

        schedule.assert_called_once_with(channel, timestamp)
        self.assertEqual(status_message.edit.await_args.kwargs["embed"].title, "Application auto-close active")

    async def test_close_ticket_starts_timer_and_posts_controls(self):
        scope = self.feature_scope()
        now = datetime.now(timezone.utc)
        channel = SimpleNamespace(id=4, name="ticket-member-3", topic=None)

        async def history(limit):
            if False:
                yield None

        channel.history = history
        channel.edit = AsyncMock()
        channel.send = AsyncMock(return_value=SimpleNamespace(created_at=now))
        scope["client"].fetch_channel = AsyncMock(return_value=channel)
        interaction = SimpleNamespace(
            channel=channel,
            response=SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        scope["_schedule_ticket_auto_close"] = MagicMock()
        view = scope["CloseTicketButton"]()
        close_button = next(item for item in view.children if item.custom_id == "close_ticket_approved")

        await close_button.callback(interaction)

        channel.edit.assert_not_awaited()
        confirmation = channel.send.await_args.kwargs["view"]
        self.assertEqual(
            {item.label for item in confirmation.children},
            {"Close now", "Stop auto-close"},
        )
        status_embed = channel.send.await_args.kwargs["embed"]
        self.assertIn("Scheduled close:", status_embed.description)
        self.assertTrue(interaction.response.defer.await_args.kwargs["ephemeral"])

        self.assertEqual(status_embed.title, "Ticket auto-close active")

    async def test_close_now_invokes_close_operation(self):
        scope = self.feature_scope()
        scope["_close_ticket_channel"] = AsyncMock()
        interaction = SimpleNamespace(
            channel=SimpleNamespace(name="ticket-member-5"),
            response=SimpleNamespace(defer=AsyncMock()),
            edit_original_response=AsyncMock(),
        )
        view = scope["ConfirmCloseTicketButton"]()
        close_button = next(item for item in view.children if item.custom_id == "confirm_close_ticket")

        await close_button.callback(interaction)

        scope["_close_ticket_channel"].assert_awaited_once_with(interaction.channel, "Ticket closed")
        interaction.response.defer.assert_awaited_once()
        interaction.edit_original_response.assert_not_awaited()

    async def test_ticket_close_deletes_channel_without_creating_archive_category(self):
        scope = self.feature_scope()
        scope["client"].fetch_channel = AsyncMock(return_value=self.channel)
        scope["get_or_create_overflow_category"] = AsyncMock()
        self.channel.delete = AsyncMock()
        pending_task = MagicMock()
        scope["_ticket_auto_close_tasks"][self.channel.id] = pending_task

        await scope["_close_ticket_channel"](self.channel, "Ticket closed")

        self.channel.delete.assert_awaited_once_with(reason="Ticket closed")
        self.channel.edit.assert_not_awaited()
        scope["get_or_create_overflow_category"].assert_not_awaited()
        pending_task.cancel.assert_called_once()
        self.assertNotIn(self.channel.id, scope["_ticket_auto_close_tasks"])

    async def test_drive_close_now_deletes_channel_without_editing_deleted_message(self):
        scope = self.feature_scope()
        self.channel.name = "drive-request-example"
        self.channel.overwrites = {}
        self.channel.delete = AsyncMock()
        scope["_staff_can_review"] = lambda _user: True
        scope["get_or_create_overflow_category"] = AsyncMock()
        interaction = self.interaction()
        interaction.edit_original_response = AsyncMock()

        await scope["_close_request_now"](interaction)

        self.channel.delete.assert_awaited_once_with(reason="Request closed manually")
        self.channel.edit.assert_not_awaited()
        interaction.edit_original_response.assert_not_awaited()
        scope["get_or_create_overflow_category"].assert_not_awaited()

    async def test_startup_deletes_only_closed_tickets_requests_and_applications(self):
        scope = self.feature_scope()
        async def history(limit):
            if False:
                yield None

        channels = [
            SimpleNamespace(
                id=index, name=name, delete=AsyncMock(), topic=None,
                history=history, created_at=datetime.now(timezone.utc),
            )
            for index, name in enumerate((
                "closed-ticket-member-support-1",
                "closed-ticket-member-other-1",
                "closed-drive-request-example",
                "closed-drive-request-event-change-example",
                "closed-application-example",
                "application-example",
                "general",
            ), start=10)
        ]
        guild = SimpleNamespace(text_channels=channels)
        for channel in channels:
            channel.guild = guild
        scope["client"]._connection._guilds[1] = guild
        scope["dm_error_report"] = AsyncMock()

        await scope["start_ticket_auto_close"]()
        await scope["start_request_auto_close"]()

        for channel in channels[:5]:
            channel.delete.assert_awaited_once()
        for channel in channels[5:]:
            channel.delete.assert_not_awaited()

    async def test_delete_helpers_refuse_unrelated_channels(self):
        scope = self.feature_scope()
        self.channel.name = "general"
        self.channel.delete = AsyncMock()

        with self.assertRaises(ValueError):
            await scope["_close_ticket_channel_locked"](self.channel, "Ticket closed")
        with self.assertRaises(ValueError):
            await scope["_close_drive_request_channel"](self.guild, self.channel, None, "Request closed")

        self.channel.delete.assert_not_awaited()

    async def test_inactivity_timers_delete_ticket_and_drive_request_channels(self):
        scope = self.feature_scope()
        old_activity = datetime.now(timezone.utc) - timedelta(days=2)
        self.channel.delete = AsyncMock()
        scope["client"].fetch_channel = AsyncMock(return_value=self.channel)
        scope["_find_active_ticket_auto_close_message"] = AsyncMock(return_value=object())
        scope["_ticket_latest_activity_at"] = AsyncMock(return_value=old_activity)

        for name in ("ticket-member-support-1", "ticket-member-other-1", "application-discord-mod-example"):
            with self.subTest(channel=name):
                self.channel.name = name
                self.channel.delete.reset_mock()
                await scope["_ticket_auto_close_after_inactivity"](self.channel.id, old_activity)
                self.channel.delete.assert_awaited_once()
        scope["_find_active_request_auto_close_message"] = AsyncMock(return_value=object())
        scope["_request_latest_activity_at"] = AsyncMock(return_value=old_activity)

        for name, topic in (
            ("drive-request-example", scope["_request_topic"](old_activity.date(), "accepted")),
            ("drive-request-event-change-example", scope["_event_change_topic"](100, "applied", 55)),
        ):
            with self.subTest(channel=name):
                self.channel.name = name
                self.channel.topic = topic
                self.channel.delete.reset_mock()
                await scope["_request_auto_close_after_inactivity"](
                    self.channel.id, scope["_request_deadline_after"](old_activity)
                )
                self.channel.delete.assert_awaited_once()
        self.message.edit.assert_not_awaited()

    async def test_application_close_starts_timer_and_staff_can_stop_or_delete(self):
        scope = self.feature_scope()
        self.channel.name = "application-discord-mod-example"
        self.channel.topic = "[application-status=denied]"
        self.channel.delete = AsyncMock()
        now = datetime.now(timezone.utc)
        status_messages = []

        async def history(limit):
            for message in status_messages:
                yield message

        async def send_status(**kwargs):
            message = SimpleNamespace(
                created_at=now, embeds=[kwargs["embed"]],
                components=[SimpleNamespace(children=kwargs["view"].children)],
                edit=AsyncMock(),
            )
            status_messages.append(message)
            return message

        self.channel.history = history
        self.channel.send = AsyncMock(side_effect=send_status)
        scope["client"].fetch_channel = AsyncMock(return_value=self.channel)
        scope["_can_review_applications"] = lambda _user: True
        scope["_schedule_ticket_auto_close"] = MagicMock()
        scope["_cancel_ticket_auto_close"] = MagicMock()
        interaction = self.interaction()

        await scope["_close_application_channel"](interaction)

        self.channel.delete.assert_not_awaited()
        self.channel.edit.assert_not_awaited()
        self.assertEqual(status_messages[0].embeds[0].title, "Application auto-close active")
        self.assertTrue(scope["_is_active_ticket_auto_close_message"](status_messages[0]))
        scope["_schedule_ticket_auto_close"].assert_called_once()
        scheduled_channel, activity_at = scope["_schedule_ticket_auto_close"].call_args.args
        self.assertIs(scheduled_channel, self.channel)
        self.assertIn(
            f"<t:{int((activity_at + timedelta(hours=24)).timestamp())}:F>",
            status_messages[0].embeds[0].description,
        )
        active_view = self.channel.send.await_args.kwargs["view"]
        stop_button = next(item for item in active_view.children if item.custom_id == "stop_ticket_autoclose")
        await stop_button.callback(interaction)
        self.channel.delete.assert_not_awaited()
        scope["_cancel_ticket_auto_close"].assert_called_once_with(self.channel.id)
        self.assertEqual(status_messages[0].edit.await_args.kwargs["embed"].title, "Application auto-close")

        close_button = next(item for item in active_view.children if item.custom_id == "confirm_close_ticket")
        await close_button.callback(interaction)
        self.channel.delete.assert_awaited_once_with(reason="Application closed")

    async def test_application_auto_close_controls_deny_non_staff(self):
        scope = self.feature_scope()
        self.channel.name = "application-discord-mod-example"
        self.channel.delete = AsyncMock()
        scope["_can_review_applications"] = lambda _user: False
        scope["_close_ticket_channel"] = AsyncMock()
        scope["_cancel_ticket_auto_close"] = MagicMock()
        interaction = self.interaction()
        view = scope["ConfirmCloseTicketButton"]()

        await scope["_close_application_channel"](interaction)
        for item in view.children:
            await item.callback(interaction)

        self.assertEqual(interaction.response.send_message.await_count, 3)
        interaction.response.defer.assert_not_awaited()
        scope["_close_ticket_channel"].assert_not_awaited()
        scope["_cancel_ticket_auto_close"].assert_not_called()

    async def test_failed_ticket_deletion_reports_error_and_preserves_channel(self):
        scope = self.feature_scope()
        scope["client"].fetch_channel = AsyncMock(return_value=self.channel)
        scope["dm_error_report"] = AsyncMock()
        error = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "Missing Permissions")
        self.channel.delete = AsyncMock(side_effect=error)
        pending_task = MagicMock()
        scope["_ticket_auto_close_tasks"][self.channel.id] = pending_task
        interaction = self.interaction()
        close_button = next(
            item for item in scope["ConfirmCloseTicketButton"]().children
            if item.custom_id == "confirm_close_ticket"
        )

        await close_button.callback(interaction)

        scope["dm_error_report"].assert_awaited_once_with(error, f"ticket close channel:{self.channel.id}")
        self.assertIn("Could not delete", interaction.followup.send.await_args.args[0])
        self.channel.edit.assert_not_awaited()
        pending_task.cancel.assert_not_called()

    async def test_deleted_request_notices_include_current_claimant_and_reason(self):
        scope = self.feature_scope()
        recipient = scope["client"].fetch_user.return_value
        self.channel.delete = AsyncMock()
        self.channel.topic = with_claim("Original topic", 55)
        self.message.embeds[0].add_field(name="Claimed by", value="<@66>")
        for name in (
            "ticket-member-support-1",
            "closed-application-example",
            "drive-request-example",
            "closed-drive-request-event-change-example",
        ):
            with self.subTest(channel=name):
                self.channel.name = name
                recipient.send.reset_mock()
                self.channel.delete.reset_mock()
                if "drive-request-" in name:
                    await scope["_close_drive_request_channel"](self.guild, self.channel, self.channel.topic, "Test closure")
                else:
                    await scope["_close_ticket_channel_locked"](self.channel, "Test closure")

                self.channel.delete.assert_awaited_once_with(reason="Test closure")
                recipient.send.assert_awaited_once()
                message = recipient.send.await_args.args[0]
                self.assertIn(name, message)
                self.assertIn("Claimed by: <@66>", message)
                self.assertNotIn("<@55>", message)
                self.assertIn("Test closure", message)
                self.assertEqual(scope["client"].fetch_user.await_args.args[0], scope["TARGET_ERROR_DM_USER_ID"])

    async def test_deleted_unclaimed_request_notice_overrides_old_topic_claim(self):
        scope = self.feature_scope()
        self.channel.delete = AsyncMock()
        self.channel.topic = with_claim("Original topic", 55)
        self.message.embeds[0].add_field(name="Claimed by", value="Unclaimed")

        await scope["_close_ticket_channel_locked"](self.channel, "Test closure")

        message = scope["client"].fetch_user.return_value.send.await_args.args[0]
        self.assertIn("Claimed by: Unclaimed", message)
        self.assertNotIn("<@55>", message)

    async def test_failed_deletion_does_not_send_deleted_channel_notice(self):
        scope = self.feature_scope()
        error = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "Missing Permissions")
        self.channel.delete = AsyncMock(side_effect=error)

        with self.assertRaises(discord.Forbidden):
            await scope["_close_ticket_channel_locked"](self.channel, "Test closure")

        scope["client"].fetch_user.return_value.send.assert_not_awaited()

    async def test_ticket_message_resets_visible_deadline_embed(self):
        scope = self.feature_scope()
        activity_at = datetime.now(timezone.utc)
        status_message = SimpleNamespace(
            embeds=[scope["_ticket_auto_close_embed"](activity_at)],
            created_at=activity_at,
            components=[SimpleNamespace(children=[
                SimpleNamespace(custom_id="confirm_close_ticket"),
                SimpleNamespace(custom_id="stop_ticket_autoclose"),
            ])],
            edit=AsyncMock(),
        )

        async def history(limit):
            yield status_message

        self.channel.name = "ticket-member-support-1"
        self.channel.history = history
        message = SimpleNamespace(
            guild=self.guild,
            channel=self.channel,
            created_at=activity_at,
            embeds=[],
        )
        scope["_schedule_ticket_auto_close"] = MagicMock()
        scope["_ticket_auto_close_tasks"][self.channel.id] = MagicMock()

        await scope["ticket_auto_close_on_message"](message)

        updated_embed = status_message.edit.await_args.kwargs["embed"]
        expected_close_at = activity_at + timedelta(hours=24)
        self.assertIn(f"<t:{int(expected_close_at.timestamp())}:F>", updated_embed.description)
        scope["_schedule_ticket_auto_close"].assert_called_once_with(self.channel, activity_at)
        self.channel.name = "application-discord-mod-example"
        scope["_schedule_ticket_auto_close"].reset_mock()

        await scope["ticket_auto_close_on_message"](message)

        self.assertEqual(status_message.edit.await_args.kwargs["embed"].title, "Application auto-close active")
        scope["_schedule_ticket_auto_close"].assert_called_once_with(self.channel, activity_at)

    async def test_stop_auto_close_confirmation_leaves_ticket_open(self):
        scope = self.feature_scope()
        status_message = SimpleNamespace(
            embeds=[discord.Embed(title="Ticket auto-close active")],
            components=[SimpleNamespace(children=[
                SimpleNamespace(custom_id="confirm_close_ticket"),
                SimpleNamespace(custom_id="stop_ticket_autoclose"),
            ])],
            edit=AsyncMock(),
        )
        channel = SimpleNamespace(id=5, name="ticket-member-4", topic=None)

        async def history(limit):
            yield status_message

        channel.history = history
        channel.send = AsyncMock(return_value=SimpleNamespace(created_at=datetime.now(timezone.utc)))
        scope["client"].fetch_channel = AsyncMock(return_value=channel)
        interaction = SimpleNamespace(
            channel=channel,
            response=SimpleNamespace(defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        scope["_schedule_ticket_auto_close"] = MagicMock()
        scope["_ticket_auto_close_tasks"][channel.id] = MagicMock()
        view = scope["ConfirmCloseTicketButton"]()
        stop_button = next(item for item in view.children if item.custom_id == "stop_ticket_autoclose")

        await stop_button.callback(interaction)

        self.assertEqual(channel.name, "ticket-member-4")
        self.assertEqual(status_message.edit.await_args.kwargs["embed"].description, "Auto-close is stopped for this ticket.")
        self.assertEqual(status_message.edit.await_args.kwargs["view"], None)
        self.assertTrue(interaction.followup.send.await_args.kwargs["ephemeral"])

    async def test_failed_panel_refresh_does_not_lose_claim(self):
        self.message.edit.side_effect = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "No access")
        interaction = self.interaction()
        await self.panel.children[0].callback(interaction)
        self.assertIsNone(claim_owner_from_message(self.message, self.channel.topic))
        self.channel.edit.assert_not_awaited()
        self.assertIn("claim panel could not be refreshed", interaction.followup.send.await_args.args[0])

    def feature_scope(self):
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        self.addAsyncCleanup(bot.close)
        scope = {name: value for name, value in vars(config).items() if not name.startswith("__")}
        scope.update(client=bot, discord=discord, app_commands=discord.app_commands, asyncio=asyncio, re=re)
        root = Path(__file__).resolve().parents[1]
        for path in (root / "Application" / "application.py", root / "Driverequest" / "Requste" / "request.py", root / "tickets" / "tickets.py", root / "logs" / "error_dm.py"):
            exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), scope)
        bot.fetch_user = AsyncMock(return_value=SimpleNamespace(send=AsyncMock()))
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
        self.channel.send = AsyncMock(return_value=SimpleNamespace(created_at=datetime.now(timezone.utc)))
        scope["get_or_create_overflow_category"] = AsyncMock(return_value=SimpleNamespace(id=3))
        interaction = self.interaction()
        interaction.user.name = "requester"
        for request_type in ("Support", "Other"):
            await scope["_create_contact_ticket"](interaction, request_type)
            panel_call = next(
                call for call in reversed(self.channel.send.await_args_list)
                if call.kwargs.get("view")
                and "close_ticket_approved" in [item.custom_id for item in call.kwargs["view"].children]
            )
            values = panel_call.kwargs
            self.assertEqual(values["embed"].title, request_type)
            self.assertIn("ticket_claim", [item.custom_id for item in values["view"].children])
            self.assertEqual(values["embed"].fields[-1].value, "Unclaimed")
            self.assertFalse(any(
                call.kwargs.get("embed") and call.kwargs["embed"].title == "Ticket auto-close"
                for call in self.channel.send.await_args_list
            ))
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
            self.channel.topic = f"[drive-date={event_date};status=pending]"
            self.message.embeds = [discord.Embed(title=f"Drive Request | Sample | {event_date}", description="Invite")]
            self.message.embeds[0].add_field(name="Claimed by", value="<@55>", inline=False)
            self.channel.name = "drive-request-sample"
            self.channel.edit.reset_mock()
            self.message.edit.reset_mock()
            self.channel.send.reset_mock()
            view = scope["DriveRequestReviewView"]()
            interaction = self.interaction()
            if method == "deny_request":
                self.channel.overwrites = {
                    interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True)
                }
            await getattr(view, method).callback(interaction)
            self.assertEqual(claim_owner_from_message(self.message, self.channel.topic), 55)
            self.assertIn(f"status={status}", self.channel.topic)
            if method == "accept_request":
                self.assertEqual(self.channel.edit.await_count, 1)
                self.assertIsNone(self.message.edit.await_args.kwargs["view"])
            else:
                self.assertEqual(self.channel.edit.await_count, 1)
                self.assertFalse(self.channel.name.startswith("closed-"))
            decision_view = self.channel.send.await_args.kwargs["view"]
            self.assertIn("request_autoclose_start", [item.custom_id for item in decision_view.children])
            expected_title = "approved" if method == "accept_request" else "denied"
            self.assertIn(expected_title, self.channel.send.await_args.kwargs["embed"].title.casefold())
            self.assertIsNone(self.message.edit.await_args.kwargs["view"])

    async def test_accepting_one_of_two_requests_only_blocks_after_calendar_event_exists(self):
        scope = self.feature_scope()
        event_date = date.today() + timedelta(days=30)
        self.channel.name = "drive-request-first"
        self.channel.topic = scope["_request_topic"](event_date, "pending")
        self.channel.send = AsyncMock()
        self.message.embeds = [scope["_event_embed"]("Sample", event_date, "19:00", "Invite")]
        self.message.embeds[0].title = f"Drive Request | Sample | {event_date}"
        other = SimpleNamespace(id=3, name="drive-request-second", topic=self.channel.topic)
        self.guild.text_channels = [self.channel, other]
        scope["_staff_can_review"] = lambda _user: True
        forum = SimpleNamespace(threads=[])
        scope["_events_forum"] = AsyncMock(return_value=forum)

        async def forum_threads(_forum):
            for thread in forum.threads:
                yield thread

        async def create_post(*args, **kwargs):
            post = SimpleNamespace(id=999, name=f"{event_date} - Sample", mention="<#999>")
            forum.threads.append(post)
            return post

        scope["_forum_threads"] = forum_threads
        scope["_create_event_post"] = AsyncMock(side_effect=create_post)
        view = scope["DriveRequestReviewView"]()
        await view.accept_request.callback(self.interaction())

        scope["_create_event_post"].assert_awaited_once()
        self.assertIn("status=accepted", self.channel.topic)
        self.assertIn("status=pending", other.topic)
        second_interaction = self.interaction()
        second_interaction.channel = other
        await view.accept_request.callback(second_interaction)

        scope["_create_event_post"].assert_awaited_once()
        self.assertIn("already booked", second_interaction.followup.send.await_args.args[0])
        self.assertIn("status=pending", other.topic)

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

    async def test_drive_close_button_starts_auto_close_without_closing_channel(self):
        scope = self.feature_scope()
        self.channel.name = "drive-request-sample"
        self.channel.topic = "[drive-date=2026-12-01;status=accepted]"
        self.channel.overwrites = {}
        staff_role = config.DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT[0]
        scope["DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT"] = [staff_role]
        interaction = self.interaction(55, staff_role)
        interaction.edit_original_response = AsyncMock()
        timestamp = datetime.now(timezone.utc)
        self.channel.send = AsyncMock(return_value=SimpleNamespace(created_at=timestamp))

        async def history(limit):
            yield SimpleNamespace(created_at=timestamp)

        self.channel.history = history

        async def edit_channel(**kwargs):
            for key, value in kwargs.items():
                if key != "reason":
                    setattr(self.channel, key, value)
            return self.channel

        self.channel.edit = AsyncMock(side_effect=edit_channel)
        scope["_schedule_request_auto_close"] = MagicMock()
        view = scope["DriveRequestCloseView"]()
        close_button = next(item for item in view.children if item.custom_id == "drive_request_close")
        await close_button.callback(interaction)

        self.channel.edit.assert_not_awaited()
        self.assertFalse(self.channel.name.startswith("closed-"))
        self.assertIsNone(interaction.edit_original_response.await_args.kwargs["view"])
        updated_view = self.channel.send.await_args.kwargs["view"]
        self.assertEqual(
            {item.custom_id for item in updated_view.children},
            {"request_close_now", "request_reopen"},
        )


if __name__ == "__main__":
    unittest.main()
# endregion