import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord

from Bot import config
from Bot.Staff.management.records import StaffRecords, WebsiteAcknowledgments, WebsiteStaff
from Bot.Staff.management.service import StaffService, StaffSnapshot
from Bot.Staff.management.website_acknowledgment import WebsiteAcknowledgmentModal, WebsiteAcknowledgmentView


class WebsiteStaffTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "website_staff.json"
        self.acknowledgments = WebsiteAcknowledgments(Path(self.directory.name) / "private.json")
        self.export = WebsiteStaff(self.path, records=self.acknowledgments)
        self.roles = [SimpleNamespace(id=1, name="CEO"), SimpleNamespace(id=2, name="Moderator"),
                      SimpleNamespace(id=3, name="Staff"), SimpleNamespace(id=4, name="Veteran")]
        self.guild = SimpleNamespace(id=10, roles=self.roles)
        self.member = SimpleNamespace(id=42, guild=self.guild, roles=self.roles[:3], display_name="Vexari",
                                      display_avatar=SimpleNamespace(url="https://example.com/avatar"))
        for name, value in (("ROLE_HIERARCHY", [1, 2]), ("STAFF_ROLE_ID", 3), ("veteran_role_id", 4)):
            change = patch.object(config, name, value)
            change.start()
            self.addCleanup(change.stop)
        self.acknowledgments.acknowledge_website(self.member, config.WEBSITE_ACKNOWLEDGMENT, "2026-12-10T12:00:00+00:00")
        self.public_id = self.acknowledgments.get(self.member)["public_id"]

    def read(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def test_sync_exports_staff_and_veterans(self):
        veteran = SimpleNamespace(id=43, guild=self.guild, roles=[self.roles[3]], display_name="Veteran",
                                  display_avatar=SimpleNamespace(url="https://example.com/veteran"))
        self.acknowledgments.acknowledge_website(veteran, config.WEBSITE_ACKNOWLEDGMENT, "2026-12-10T12:00:00+00:00")
        veteran_id = self.acknowledgments.get(veteran)["public_id"]
        self.export.sync([self.member, veteran], {})
        self.assertEqual(self.read(), {
            self.public_id: {"name": "Vexari", "picture": "https://cdn.discordapp.com/embed/avatars/0.png", "role": "CEO, Moderator", "veteran": "false"},
            veteran_id: {"name": "Veteran", "picture": "https://cdn.discordapp.com/embed/avatars/0.png", "role": "", "veteran": "true"},
        })

    def test_updates_and_removes_entries(self):
        self.export.sync([self.member], {})
        self.export.update(self.member, role_ids={4}, veteran=True)
        self.assertEqual(self.read()[self.public_id]["veteran"], "true")
        self.assertEqual(self.read()[self.public_id]["role"], "")
        self.export.update(self.member, role_ids=set())
        self.assertEqual(self.read(), {})
        self.export.update(self.member, role_ids={1})
        self.export.remove(self.member)
        self.assertEqual(self.read(), {})

    def test_only_acknowledged_staff_are_exported_with_private_ids(self):
        records = WebsiteAcknowledgments(Path(self.directory.name) / "private_staff.json")
        self.guild.id = 10
        self.export = WebsiteStaff(self.path, records=records)
        self.export.sync([self.member], {})
        self.assertEqual(self.read(), {})
        records.acknowledge_website(self.member, config.WEBSITE_ACKNOWLEDGMENT, "2026-12-10T12:00:00+00:00")
        self.export.sync([self.member], {})
        public_id = next(iter(self.read()))
        self.assertNotEqual(public_id, str(self.member.id))
        self.export.sync([self.member], {})
        self.assertEqual(list(self.read()), [public_id])
        self.assertNotIn(str(self.member.id), json.dumps(self.read()))

    def test_outdated_acknowledgment_is_not_published(self):
        self.acknowledgments.acknowledge_website(self.member, "old notice", "2026-12-10T12:00:00+00:00")
        self.export.sync([self.member], {})
        self.assertEqual(self.read(), {})

    def test_config_change_invalidates_previous_acknowledgment(self):
        with patch.object(config, "WEBSITE_ACKNOWLEDGMENT", "Updated notice"):
            self.assertFalse(self.acknowledgments.accepted(self.member))
            self.export.sync([self.member], {})
        self.assertEqual(self.read(), {})


class WebsiteStaffServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        directory = Path(self.directory.name)
        self.records = StaffRecords(directory / "staff.json")
        self.service = StaffService(MagicMock(), self.records)
        self.acknowledgments = WebsiteAcknowledgments(directory / "private.json")
        self.service.website = WebsiteStaff(directory / "website_staff.json", records=self.acknowledgments)
        self.service.forum.resolve = AsyncMock(return_value=(object(), None))
        self.service.forum.send = AsyncMock()
        self.roles = [SimpleNamespace(id=1, name="CEO", mention="<@&1>", is_default=lambda: False),
                  SimpleNamespace(id=3, name="Staff", mention="<@&3>", is_default=lambda: False),
                  SimpleNamespace(id=4, name="Veteran", mention="<@&4>", is_default=lambda: False)]
        self.guild = SimpleNamespace(id=10, roles=self.roles)
        self.member = SimpleNamespace(id=42, guild=self.guild, roles=self.roles[:2], display_name="Member",
                                      display_avatar=SimpleNamespace(url="https://example.com/avatar"), edit=AsyncMock())
        for name, value in (("GUILD_ID", SimpleNamespace(id=10)), ("ROLE_HIERARCHY", [1]),
                            ("STAFF_ROLE_ID", 3), ("veteran_role_id", 4)):
            change = patch.object(config, name, value)
            change.start()
            self.addCleanup(change.stop)
        self.acknowledgments.acknowledge_website(self.member, config.WEBSITE_ACKNOWLEDGMENT, "2026-12-10T12:00:00+00:00")
        self.public_id = self.acknowledgments.get(self.member)["public_id"]

    def read(self):
        return json.loads(self.service.website.path.read_text(encoding="utf-8"))

    async def test_veteran_action_exports_resulting_roles(self):
        actor = SimpleNamespace(id=99, roles=[], mention="<@99>")
        snapshot = StaffSnapshot(self.guild, actor, self.member, {role.id: role for role in self.roles}, {}, False)
        self.service.forum.resolve = AsyncMock(return_value=(object(), None))
        self.service.forum.status_tags = AsyncMock(return_value=[])
        self.service.forum.send = AsyncMock()
        with patch("Bot.Staff.management.service.policy.authorize"):
            await self.service._apply("Set veteran", snapshot, "Retired", set(), set(), set())
        self.assertEqual(self.read()[self.public_id]["role"], "")
        self.assertEqual(self.read()[self.public_id]["veteran"], "true")
        self.assertTrue(self.records.is_veteran(self.member))

    async def test_current_staff_can_acknowledge_and_be_exported(self):
        self.service.website.records = WebsiteAcknowledgments(Path(self.directory.name) / "new_private.json")
        self.service.website.sync([self.member], {})
        self.assertEqual(self.read(), {})
        self.assertTrue(await self.service.acknowledge_website(self.member))
        record = self.service.website.records.get(self.member)
        self.assertEqual(record["notice"], config.WEBSITE_ACKNOWLEDGMENT)
        self.assertTrue(record["accepted_at"])
        self.assertEqual(set(self.read()), {record["public_id"]})

    async def test_nonstaff_cannot_acknowledge_staff_listing(self):
        self.member.roles = []
        self.assertFalse(await self.service.acknowledge_website(self.member))

    async def test_prompt_targets_only_unacknowledged_staff(self):
        self.member.bot = False
        self.member.send = AsyncMock()
        self.service.website.records = WebsiteAcknowledgments(Path(self.directory.name) / "new_private.json")

        async def fetch_members(limit):
            yield self.member

        self.guild.fetch_members = fetch_members
        await self.service.prompt_unacknowledged(self.guild)
        self.member.send.assert_awaited_once()
        self.assertTrue(self.member.send.await_args.kwargs["view"].is_persistent())
        await self.service.acknowledge_website(self.member)
        await self.service.prompt_unacknowledged(self.guild)
        self.member.send.assert_awaited_once()

    async def test_prompt_is_not_resent_after_restart(self):
        self.member.bot = False
        self.member.send = AsyncMock()
        self.service.website.records = WebsiteAcknowledgments(Path(self.directory.name) / "new_private.json")

        async def fetch_members(limit):
            yield self.member

        self.guild.fetch_members = fetch_members
        await self.service.prompt_unacknowledged(self.guild)
        await self.service.prompt_unacknowledged(self.guild)
        self.member.send.assert_awaited_once()
        with patch.object(config, "WEBSITE_ACKNOWLEDGMENT", "Updated notice"):
            await self.service.prompt_unacknowledged(self.guild)
            self.assertEqual(self.member.send.await_count, 2)

    async def test_failed_prompt_is_retried_after_restart(self):
        self.member.bot = False
        error = discord.HTTPException(SimpleNamespace(status=403, reason="Forbidden"), "Cannot send messages to this user")
        self.member.send = AsyncMock(side_effect=[error, None])
        self.service.website.records = WebsiteAcknowledgments(Path(self.directory.name) / "new_private.json")

        async def fetch_members(limit):
            yield self.member

        self.guild.fetch_members = fetch_members
        with self.assertLogs("Bot.Staff.management.service", level="WARNING"):
            await self.service.prompt_unacknowledged(self.guild)
        await self.service.prompt_unacknowledged(self.guild)
        self.assertEqual(self.member.send.await_count, 2)
        await self.service.prompt_unacknowledged(self.guild)
        self.assertEqual(self.member.send.await_count, 2)

    async def test_existing_staff_modal_requires_checkbox(self):
        modal = WebsiteAcknowledgmentModal(self.service)
        interaction = SimpleNamespace(response=SimpleNamespace(send_message=AsyncMock()))
        self.assertFalse(modal.acknowledgment.default)
        await modal.on_submit(interaction)
        interaction.response.send_message.assert_awaited_once()
        self.assertTrue(WebsiteAcknowledgmentView(self.service).is_persistent())

    async def test_review_button_opens_modal(self):
        interaction = SimpleNamespace(response=SimpleNamespace(send_modal=AsyncMock()))
        view = WebsiteAcknowledgmentView(self.service)
        await view.review.callback(interaction)
        interaction.response.send_modal.assert_awaited_once()
        self.assertIsInstance(interaction.response.send_modal.await_args.args[0], WebsiteAcknowledgmentModal)

    async def test_expired_review_button_sends_retry_instructions(self):
        error = discord.NotFound(
            SimpleNamespace(status=404, reason="Not Found"),
            {"code": 10062, "message": "Unknown interaction"},
        )
        interaction = SimpleNamespace(
            id=123, created_at=discord.utils.utcnow(),
            user=SimpleNamespace(id=self.member.id, send=AsyncMock()),
            response=SimpleNamespace(send_modal=AsyncMock(side_effect=error)),
        )
        original_record = self.acknowledgments.get(self.member)
        view = WebsiteAcknowledgmentView(self.service)
        with self.assertLogs("Bot.Staff.management.website_acknowledgment", level="WARNING") as logs:
            await view.review.callback(interaction)
        self.assertIn("rejected as unknown", logs.output[0])
        interaction.user.send.assert_awaited_once()
        self.assertIn("/website_acknowledgment", interaction.user.send.await_args.args[0])
        self.assertEqual(self.acknowledgments.get(self.member), original_record)

    async def test_expired_review_button_logs_closed_dms(self):
        interaction = SimpleNamespace(
            id=123, created_at=discord.utils.utcnow(),
            user=SimpleNamespace(
                id=self.member.id,
                send=AsyncMock(side_effect=discord.Forbidden(
                    SimpleNamespace(status=403, reason="Forbidden"), "Cannot send messages",
                )),
            ),
            response=SimpleNamespace(send_modal=AsyncMock(side_effect=discord.NotFound(
                SimpleNamespace(status=404, reason="Not Found"), {"code": 10062},
            ))),
        )
        view = WebsiteAcknowledgmentView(self.service)
        with self.assertLogs("Bot.Staff.management.website_acknowledgment", level="WARNING") as logs:
            await view.review.callback(interaction)
        self.assertIn("Could not deliver", logs.output[-1])

    async def test_review_button_does_not_hide_other_not_found_errors(self):
        error = discord.NotFound(
            SimpleNamespace(status=404, reason="Not Found"), {"code": 10003},
        )
        interaction = SimpleNamespace(response=SimpleNamespace(send_modal=AsyncMock(side_effect=error)))
        view = WebsiteAcknowledgmentView(self.service)
        with self.assertRaises(discord.NotFound):
            await view.review.callback(interaction)

    async def test_checked_modal_records_current_staff_acknowledgment(self):
        self.service.client.get_guild.return_value = self.guild
        self.guild.fetch_member = AsyncMock(return_value=self.member)
        self.service.website.records = WebsiteAcknowledgments(Path(self.directory.name) / "new_private.json")
        modal = WebsiteAcknowledgmentModal(self.service)
        modal.acknowledgment._value = True
        interaction = SimpleNamespace(
            user=SimpleNamespace(id=self.member.id),
            response=SimpleNamespace(defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        await modal.on_submit(interaction)
        self.assertTrue(self.service.website.records.accepted(self.member))
        interaction.followup.send.assert_awaited_once()

    async def test_changed_notice_rejects_old_staff_modal(self):
        self.service.client.get_guild.return_value = self.guild
        self.guild.fetch_member = AsyncMock(return_value=self.member)
        modal = WebsiteAcknowledgmentModal(self.service)
        modal.acknowledgment._value = True
        interaction = SimpleNamespace(
            user=SimpleNamespace(id=self.member.id),
            response=SimpleNamespace(defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        with patch.object(config, "WEBSITE_ACKNOWLEDGMENT", "Updated notice"):
            await modal.on_submit(interaction)
            self.assertFalse(self.acknowledgments.accepted(self.member))
        self.assertIn("notice may have changed", interaction.followup.send.await_args.args[0])

    async def test_startup_rebuilds_export_and_drops_departed_members(self):
        self.records.save_member(self.member, "Current")
        self.service.website.write({"999": {"name": "Departed"}})

        async def fetch_members(limit):
            yield self.member

        self.guild.fetch_members = fetch_members
        await self.service.sync_roster(self.guild)
        self.assertEqual(set(self.read()), {self.public_id})
        self.assertEqual(self.read()[self.public_id]["role"], "CEO")

    async def test_member_changes_and_departure(self):
        self.service.website.sync([self.member], {})
        before = SimpleNamespace(roles=self.member.roles)
        self.member.roles = [self.roles[2]]
        self.member.display_name = "New name"
        await self.service.member_changed(self.member, before)
        self.assertEqual(self.read()[self.public_id]["name"], "New name")
        self.assertEqual(self.read()[self.public_id]["veteran"], "true")
        self.assertTrue(self.records.is_veteran(self.member))
        before = SimpleNamespace(roles=self.member.roles)
        self.member.roles = [self.roles[0]]
        await self.service.member_changed(self.member, before)
        self.assertEqual(self.read()[self.public_id]["role"], "CEO")
        self.assertEqual(self.read()[self.public_id]["veteran"], "false")
        self.assertFalse(self.records.is_veteran(self.member))
        await self.service.member_removed(self.member)
        self.assertEqual(self.read(), {})
        self.assertEqual(self.records.member_record(self.member)["status"], "Retired")
        self.assertEqual(self.service.forum.send.await_count, 1)
        self.assertEqual(self.service.forum.send.await_args.args[3].title, "**Retirement**")
        self.assertEqual(self.service.forum.send.await_args.args[4], "Retired")
        history = self.records.read()["staff_history"]["10"]["42"]
        self.assertEqual(history[-1]["action"], "Retire")
        self.assertEqual(history[-1]["role_ids_after"], [])
        await self.service.member_removed(self.member)
        self.assertEqual(self.service.forum.send.await_count, 1)
        self.assertEqual(len(self.records.read()["staff_history"]["10"]["42"]), 1)

    async def test_non_staff_departure_does_not_send_retirement(self):
        self.member.roles = []
        await self.service.member_removed(self.member)
        self.service.forum.send.assert_not_awaited()

    async def test_veteran_departure_does_not_send_retirement(self):
        self.member.roles = [self.roles[0], self.roles[2]]
        self.records.save_member(self.member, "Veteran")
        await self.service.member_removed(self.member)
        self.service.forum.send.assert_not_awaited()
        self.assertEqual(self.records.member_record(self.member)["status"], "Veteran")

    async def test_recorded_staff_departure_without_cached_roles(self):
        self.records.save_member(self.member, "Current")
        self.member.roles = []
        await self.service.member_removed(self.member)
        embed = self.service.forum.send.await_args.args[3]
        self.assertIn("<@&1>", embed.description)
        self.assertEqual(self.records.member_record(self.member)["status"], "Retired")

    async def test_failed_live_post_is_retried_on_sync(self):
        self.service.forum.send.side_effect = [RuntimeError("Forum unavailable"), None]
        with self.assertRaises(RuntimeError):
            await self.service.member_removed(self.member)
        self.assertEqual(self.records.member_record(self.member)["status"], "Current")

        async def fetch_members(limit):
            if False:
                yield self.member

        self.guild.fetch_members = fetch_members
        await self.service.sync_roster(self.guild)
        self.assertEqual(self.records.member_record(self.member)["status"], "Retired")
        self.assertEqual(self.service.forum.send.await_count, 2)

    async def test_failed_offline_post_does_not_block_roster_sync(self):
        self.records.save_member(self.member, "Current")
        self.service.forum.send.side_effect = RuntimeError("Forum unavailable")

        async def fetch_members(limit):
            if False:
                yield self.member

        self.guild.fetch_members = fetch_members
        with self.assertLogs("Bot.Staff.management.service", level="ERROR"):
            await self.service.sync_roster(self.guild)
        self.assertEqual(self.records.member_record(self.member)["status"], "Current")
        self.assertEqual(self.read(), {})

    async def test_sync_retires_staff_who_left_while_offline(self):
        self.records.save_member(self.member, "Current")

        async def fetch_members(limit):
            if False:
                yield self.member

        self.guild.fetch_members = fetch_members
        await self.service.sync_roster(self.guild)
        self.assertEqual(self.records.member_record(self.member)["status"], "Retired")
        self.assertEqual(self.service.forum.send.await_count, 1)
        await self.service.sync_roster(self.guild)
        self.assertEqual(self.service.forum.send.await_count, 1)

    async def test_promoting_veteran_removes_veteran_role(self):
        self.member.roles = [self.roles[2]]
        self.records.save_member(self.member, "Veteran")
        actor = SimpleNamespace(id=99, roles=[], mention="<@99>")
        snapshot = StaffSnapshot(self.guild, actor, self.member, {role.id: role for role in self.roles}, {}, False)
        self.service.forum.resolve = AsyncMock(return_value=(object(), None))
        self.service.forum.status_tags = AsyncMock(return_value=[])
        self.service.forum.send = AsyncMock()
        with patch("Bot.Staff.management.service.policy.authorize"), \
             patch("Bot.Staff.management.service.policy.destinations", return_value={1}), \
             patch.object(config, "PROMOTION_REQUIREMENTS_MEMBER", {1: set()}), \
             patch.object(config, "MANAGEMENT_ROLES", {1}), \
             patch.object(self.service, "_check_capacity"):
            await self.service._apply("Promote", snapshot, "Promotion", set(), {"1"}, set())
        self.assertNotIn(4, {role.id for role in self.member.edit.await_args.kwargs["roles"]})
        self.assertEqual(self.read()[self.public_id]["veteran"], "false")
        self.assertFalse(self.records.is_veteran(self.member))