import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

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

    async def test_apply_updates_event_details_and_uploaded_image(self):
        scope = self.feature_scope()
        current_date = date.today() + timedelta(days=10)
        new_date = current_date + timedelta(days=2)
        attachment = SimpleNamespace(
            id=123,
            filename="slot image.png",
            content_type="image/png",
            read=AsyncMock(return_value=b"png data"),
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
        forum = SimpleNamespace()
        scope["_update_event_index"] = AsyncMock()

        warning = await scope["_apply_event_change"](forum, event, request_message, 55)

        self.assertIsNone(warning)
        event.edit.assert_awaited_once_with(
            name=f"{new_date.isoformat()} - New Host",
            reason="Apply approved event change request",
        )
        starter.edit.assert_awaited_once()
        updated_embed = starter.edit.await_args.kwargs["embed"]
        self.assertEqual(updated_embed.title, f"New Host Drive Event | {new_date.isoformat()}")
        self.assertEqual(updated_embed.description, "Updated invite")
        self.assertEqual(next(field.value for field in updated_embed.fields if field.name == "Time"), "20:30")
        self.assertTrue(updated_embed.image.url.startswith("attachment://slot-123-slot_image.png"))
        self.assertEqual(len(starter.edit.await_args.kwargs["attachments"]), 1)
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
