import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
from discord.ext import commands

from Bot import config


class EventChangeTests(unittest.IsolatedAsyncioTestCase):
    def feature_scope(self):
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        self.addAsyncCleanup(bot.close)
        scope = {name: value for name, value in vars(config).items() if not name.startswith("__")}
        scope.update(client=bot, discord=discord, app_commands=discord.app_commands)
        feature_path = Path(__file__).with_name("request.py")
        exec(compile(feature_path.read_text(encoding="utf-8"), str(feature_path), "exec"), scope)
        tickets_path = feature_path.parents[2] / "tickets" / "tickets.py"
        exec(compile(tickets_path.read_text(encoding="utf-8"), str(tickets_path), "exec"), scope)
        return scope

    def event_request(self, scope, event_date, changes, attachments=()):
        embed = scope["_event_embed"]("Current Host", event_date, "19:00", "Current invite")
        starter = SimpleNamespace(
            id=100,
            embeds=[embed],
            attachments=[],
            edit=AsyncMock(),
        )
        event = SimpleNamespace(
            id=100,
            name=f"{event_date.isoformat()} - Current Host",
            archived=False,
            fetch_message=AsyncMock(return_value=starter),
            edit=AsyncMock(),
        )
        request_embed = discord.Embed(
            title="Event Change Request | Example",
            description=changes.get("invite_message") or "No invite message change was requested.",
        )
        request_embed.add_field(name="New date", value=changes.get("date") or "No change")
        request_embed.add_field(name="New time", value=changes.get("time") or "No change")
        request_embed.add_field(name="New host", value=changes.get("host_name") or "No change")
        request_embed.add_field(
            name="Invite message",
            value="Change requested" if changes.get("invite_message") else "No change",
        )

        async def history(limit=100):
            yield SimpleNamespace(
                author=SimpleNamespace(id=55),
                attachments=list(attachments),
            )

        request_channel = SimpleNamespace(history=history)
        request_message = SimpleNamespace(embeds=[request_embed], channel=request_channel)
        return event, starter, request_message

    async def test_event_change_review_controls_persist_across_restart(self):
        scope = self.feature_scope()
        view = scope["EventChangeReviewView"]()
        contact_view = scope["ContactUsView"]()

        self.assertTrue(view.is_persistent())
        self.assertEqual(
            {item.custom_id for item in view.children},
            {"drive_request_claim", "event_change_apply", "event_change_reject"},
        )
        self.assertIn("contact_us_event_change", {item.custom_id for item in contact_view.children})

        close_view = scope["RequestDecisionCloseView"]()
        active_view = scope["RequestAutoCloseView"]()
        self.assertTrue(close_view.is_persistent())
        self.assertTrue(active_view.is_persistent())
        self.assertEqual({item.custom_id for item in close_view.children}, {"request_autoclose_start"})
        self.assertEqual({item.custom_id for item in active_view.children}, {"request_close_now", "request_reopen"})

    async def test_rejected_event_change_stays_open_with_close_action(self):
        scope = self.feature_scope()
        topic = scope["_event_change_topic"](100, "pending", 55)
        channel = SimpleNamespace(id=10, name="drive-request-event-change-example", topic=topic, send=AsyncMock())

        async def edit_channel(**kwargs):
            channel.topic = kwargs["topic"]
            return channel

        channel.edit = AsyncMock(side_effect=edit_channel)
        guild = SimpleNamespace(fetch_channel=AsyncMock(return_value=channel))
        channel.guild = guild
        request_message = SimpleNamespace(embeds=[discord.Embed(title="Event Change Request | Example")], edit=AsyncMock())
        marker = scope["EVENT_CHANGE_MARKER"].search(topic)
        scope["_find_event_change_request"] = AsyncMock(return_value=(marker, request_message))
        forum = SimpleNamespace(id=200)
        scope["_events_forum"] = AsyncMock(return_value=forum)
        event = MagicMock(spec=discord.Thread)
        event.parent_id = forum.id
        scope["client"].fetch_channel = AsyncMock(return_value=event)
        scope["_staff_can_review"] = lambda _user: True
        interaction = SimpleNamespace(
            channel=channel,
            guild=guild,
            user=SimpleNamespace(id=99),
            message=request_message,
            response=SimpleNamespace(defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )

        await scope["_review_event_change"](interaction, apply_changes=False)

        self.assertIn("status=rejected", channel.topic)
        self.assertFalse(channel.name.startswith("closed-"))
        self.assertIsNone(request_message.edit.await_args.kwargs["view"])
        decision_view = channel.send.await_args.kwargs["view"]
        self.assertIn("request_autoclose_start", [item.custom_id for item in decision_view.children])
        self.assertEqual(channel.send.await_args.kwargs["embed"].title, "Event change request rejected")

    async def test_request_close_stage_can_start_and_stop_auto_close(self):
        scope = self.feature_scope()
        now = datetime.now(timezone.utc)
        channel = SimpleNamespace(
            id=11,
            name="drive-request-event-change-example",
            topic=scope["_event_change_topic"](100, "applied", 55),
            overwrites={},
            created_at=now,
            send=AsyncMock(return_value=SimpleNamespace(created_at=now)),
        )
        status_messages = []

        async def history(limit):
            for status_message in status_messages:
                yield status_message

        async def edit_channel(**kwargs):
            channel.topic = kwargs["topic"]
            return channel

        channel.history = history
        channel.edit = AsyncMock(side_effect=edit_channel)
        async def send_status(**kwargs):
            status_message = SimpleNamespace(
                created_at=now,
                embeds=[kwargs["embed"]],
                components=[SimpleNamespace(children=kwargs["view"].children)],
                edit=AsyncMock(),
            )
            status_messages.append(status_message)
            return status_message

        channel.send = AsyncMock(side_effect=send_status)
        interaction = SimpleNamespace(
            channel=channel,
            user=SimpleNamespace(id=99),
            response=SimpleNamespace(defer=AsyncMock()),
            edit_original_response=AsyncMock(),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        scope["_staff_can_review"] = lambda _user: True
        scope["_schedule_request_auto_close"] = MagicMock()
        scope["_cancel_request_auto_close"] = MagicMock()

        start_button = scope["RequestDecisionCloseView"]().children[0]
        await start_button.callback(interaction)
        self.assertFalse(channel.edit.await_args_list)
        close_at = scope["_request_deadline_after"](now)
        active_view = channel.send.await_args.kwargs["view"]
        status_embed = channel.send.await_args.kwargs["embed"]
        self.assertEqual({item.custom_id for item in active_view.children}, {"request_close_now", "request_reopen"})
        self.assertAlmostEqual(close_at.timestamp(), (now + timedelta(hours=24)).timestamp(), delta=2)
        self.assertIn(f"<t:{int(close_at.timestamp())}:F>", status_embed.description)
        self.assertIn(f"<t:{int(close_at.timestamp())}:R>", status_embed.description)
        scope["_schedule_request_auto_close"].assert_called_once_with(channel, close_at)

        reopen_button = scope["RequestAutoCloseView"]().children[1]
        await reopen_button.callback(interaction)
        self.assertFalse(channel.edit.await_args_list)
        decision_view = interaction.edit_original_response.await_args.kwargs["view"]
        self.assertEqual({item.custom_id for item in decision_view.children}, {"request_autoclose_start"})
        self.assertEqual(interaction.edit_original_response.await_args.kwargs["embed"].title, "Auto-close stopped")

    async def test_new_message_persists_and_displays_reset_deadline(self):
        scope = self.feature_scope()
        new_message_time = datetime.now(timezone.utc) + timedelta(minutes=2)
        status_message = SimpleNamespace(
            components=[SimpleNamespace(children=[
                SimpleNamespace(custom_id="request_close_now"),
                SimpleNamespace(custom_id="request_reopen"),
            ])],
            edit=AsyncMock(),
        )
        channel = SimpleNamespace(
            id=12,
            name="drive-request-event-change-example",
            topic=scope["_event_change_topic"](100, "applied", 55),
        )

        async def history(limit):
            yield status_message

        async def edit_channel(**kwargs):
            channel.topic = kwargs["topic"]
            return channel

        channel.history = history
        channel.edit = AsyncMock(side_effect=edit_channel)
        original_topic = channel.topic
        message = SimpleNamespace(
            guild=SimpleNamespace(id=1),
            channel=channel,
            created_at=new_message_time,
        )
        scope["_schedule_request_auto_close"] = MagicMock()
        scope["REQUEST_AUTO_CLOSE_TASKS"][channel.id] = MagicMock()

        await scope["request_auto_close_on_message"](message)

        expected_deadline = new_message_time + timedelta(hours=24)
        persisted_deadline = scope["_request_deadline_after"](new_message_time)
        self.assertEqual(channel.topic, original_topic)
        channel.edit.assert_not_awaited()
        updated_embed = status_message.edit.await_args.kwargs["embed"]
        self.assertIn(f"<t:{int(expected_deadline.timestamp())}:F>", updated_embed.description)
        scope["_schedule_request_auto_close"].assert_called_once_with(channel, persisted_deadline)

    async def test_apply_adds_large_uploaded_image_without_replacing_or_reuploading(self):
        scope = self.feature_scope()
        current_date = date.today() + timedelta(days=10)
        new_date = current_date + timedelta(days=2)
        attachment = SimpleNamespace(
            id=123,
            filename="slot image.png",
            content_type="image/png",
            size=45 * 1024 * 1024,
            url="https://cdn.discordapp.com/attachments/10/123/slot%20image.png?ex=123&is=456&hm=abc",
            read=AsyncMock(return_value=b"mock image"),
        )
        event, starter, request_message = self.event_request(
            scope,
            current_date,
            {
                "date": new_date.isoformat(),
                "time": "20:30",
                "host_name": "New Host",
                "invite_message": "Updated invite",
            },
            attachments=[attachment],
        )
        starter.embeds[0].set_image(url="https://example.com/current.png")
        starter.embeds.append(discord.Embed().set_image(url="https://example.com/previous.png"))
        starter.attachments.append(SimpleNamespace(id=222, filename="original.png"))
        forum = SimpleNamespace()
        scope["_update_event_index"] = AsyncMock()

        async def edit_starter(**kwargs):
            if kwargs.get("attachments"):
                raise discord.HTTPException(
                    SimpleNamespace(status=413, reason="Payload Too Large"),
                    {"code": 40005, "message": "Request entity too large"},
                )

        starter.edit.side_effect = edit_starter
        warning = await scope["_apply_event_change"](forum, event, request_message, 55)

        self.assertIsNone(warning)
        event.edit.assert_awaited_once_with(
            name=f"{new_date.isoformat()} - New Host",
            reason="Apply approved event change request",
        )
        starter.edit.assert_awaited_once()
        updated_embed, previous_image, added_image = starter.edit.await_args.kwargs["embeds"]
        self.assertEqual(updated_embed.title, f"New Host Drive Event | {new_date.isoformat()}")
        self.assertEqual(updated_embed.description, "Updated invite")
        self.assertEqual(next(field.value for field in updated_embed.fields if field.name == "Time"), "20:30")
        self.assertEqual(updated_embed.image.url, "https://example.com/current.png")
        self.assertEqual(previous_image.image.url, "https://example.com/previous.png")
        self.assertEqual(added_image.image.url, attachment.url.split("?")[0])
        self.assertNotIn("attachments", starter.edit.await_args.kwargs)
        attachment.read.assert_not_awaited()
        scope["_update_event_index"].assert_awaited_once_with(forum)

    async def test_apply_rejects_empty_request_without_changing_event(self):
        scope = self.feature_scope()
        current_date = date.today() + timedelta(days=10)
        event, starter, request_message = self.event_request(scope, current_date, {})

        with self.assertRaisesRegex(ValueError, "No event changes or slot image"):
            await scope["_apply_event_change"](SimpleNamespace(), event, request_message, 55)

        event.edit.assert_not_awaited()
        starter.edit.assert_not_awaited()

    async def test_event_picker_paginates_beyond_discord_select_limit(self):
        scope = self.feature_scope()
        event_date = date.today() + timedelta(days=10)
        events = [
            (event_date + timedelta(days=index), SimpleNamespace(id=index, name=f"Event {index}"))
            for index in range(26)
        ]

        view = scope["EventChangeSelectionView"](events)
        select = next(item for item in view.children if isinstance(item, discord.ui.Select))
        next_button = next(item for item in view.children if getattr(item, "label", None) == "Next")
        interaction = SimpleNamespace(response=SimpleNamespace(edit_message=AsyncMock()))

        self.assertEqual(len(select.options), 25)
        await next_button.callback(interaction)
        self.assertEqual(view.page, 1)
        self.assertEqual(len(next(item for item in view.children if isinstance(item, discord.ui.Select)).options), 1)
        interaction.response.edit_message.assert_awaited_once_with(view=view)

    async def test_booking_check_excludes_the_event_being_changed(self):
        scope = self.feature_scope()
        event_date = date.today() + timedelta(days=10)
        event = SimpleNamespace(id=100, name="Example event")
        forum = SimpleNamespace()
        scope["_events_forum"] = AsyncMock(return_value=forum)

        async def forum_threads(_forum):
            yield event

        scope["_forum_threads"] = forum_threads
        scope["_event_date_for_thread"] = AsyncMock(return_value=event_date)
        guild = SimpleNamespace(text_channels=[])

        is_booked = await scope["_date_is_booked"](
            guild,
            event_date,
            exclude_event_id=event.id,
        )

        self.assertFalse(is_booked)
        scope["_event_date_for_thread"].assert_not_awaited()

    async def test_new_request_ignores_pending_requests_but_not_calendar_events(self):
        scope = self.feature_scope()
        event_date = date.today() + timedelta(days=10)
        pending_request = SimpleNamespace(
            id=1,
            topic=scope["_request_topic"](event_date, "pending"),
        )
        forum = SimpleNamespace()
        scope["_events_forum"] = AsyncMock(return_value=forum)
        scope["_event_date_for_thread"] = AsyncMock(return_value=event_date)
        guild = SimpleNamespace(text_channels=[pending_request])

        async def forum_threads(_forum):
            if getattr(forum, "has_event", False):
                yield SimpleNamespace(id=2, name="Calendar event")

        scope["_forum_threads"] = forum_threads

        is_booked = await scope["_date_is_booked"](
            guild,
            event_date,
            include_pending_requests=False,
        )
        self.assertFalse(is_booked)

        forum.has_event = True
        is_booked = await scope["_date_is_booked"](
            guild,
            event_date,
            include_pending_requests=False,
        )
        self.assertTrue(is_booked)

    async def test_drive_request_errors_are_sent_to_the_error_log_recipient(self):
        scope = self.feature_scope()
        report_error = AsyncMock()
        scope["dm_error_report"] = report_error
        interaction = SimpleNamespace(
            user=SimpleNamespace(id=55),
            guild=SimpleNamespace(name="Test server"),
            channel=SimpleNamespace(name="requests"),
            response=SimpleNamespace(is_done=MagicMock(return_value=False), send_message=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        error = RuntimeError("Discord request failed")

        await scope["_report_drive_error"](interaction, error)

        report_error.assert_awaited_once_with(
            error,
            "drive request interaction user:55 guild:Test server channel:requests",
        )
        interaction.response.send_message.assert_awaited_once()
        self.assertIn("Something went wrong", interaction.response.send_message.await_args.args[0])

    async def test_user_input_errors_are_not_sent_to_the_error_log_recipient(self):
        scope = self.feature_scope()
        report_error = AsyncMock()
        scope["dm_error_report"] = report_error
        interaction = SimpleNamespace(
            user=SimpleNamespace(id=55),
            guild=SimpleNamespace(name="Test server"),
            channel=SimpleNamespace(name="requests"),
            response=SimpleNamespace(is_done=MagicMock(return_value=False), send_message=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        with self.assertRaises(scope["DriveRequestInputError"]) as raised:
            scope["_parse_event_date"]("not-a-date")

        await scope["_report_drive_error"](interaction, raised.exception)

        report_error.assert_not_awaited()
        self.assertIn("YYYY-MM-DD", interaction.response.send_message.await_args.args[0])
