import asyncio
import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from Bot import config
from Bot.Staff.management.records import StaffRecords, WebsiteStaff
from Bot.Staff.management.service import StaffService, StaffSnapshot
from Bot.Staff.management.website_publisher import WebsiteStaffPublisher


class WebsiteStaffTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "website_staff.json"
        self.export = WebsiteStaff(self.path)
        self.roles = [SimpleNamespace(id=1, name="CEO"), SimpleNamespace(id=2, name="Moderator"),
                      SimpleNamespace(id=3, name="Staff"), SimpleNamespace(id=4, name="Veteran")]
        self.guild = SimpleNamespace(roles=self.roles)
        self.member = SimpleNamespace(id=42, guild=self.guild, roles=self.roles[:3], display_name="Vexari",
                                      display_avatar=SimpleNamespace(url="https://example.com/avatar"))
        for name, value in (("ROLE_HIERARCHY", [1, 2]), ("STAFF_ROLE_ID", 3), ("veteran_role_id", 4)):
            change = patch.object(config, name, value)
            change.start()
            self.addCleanup(change.stop)

    def read(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def test_sync_exports_staff_and_veterans(self):
        veteran = SimpleNamespace(id=43, guild=self.guild, roles=[self.roles[3]], display_name="Veteran",
                                  display_avatar=SimpleNamespace(url="https://example.com/veteran"))
        self.export.sync([self.member, veteran], {})
        self.assertEqual(self.read(), {
            "42": {"name": "Vexari", "picture": "https://example.com/avatar", "role": "CEO, Moderator", "veteran": "false"},
            "43": {"name": "Veteran", "picture": "https://example.com/veteran", "role": "", "veteran": "true"},
        })

    def test_updates_and_removes_entries(self):
        self.export.sync([self.member], {})
        self.export.update(self.member, role_ids={4}, veteran=True)
        self.assertEqual(self.read()["42"]["veteran"], "true")
        self.assertEqual(self.read()["42"]["role"], "")
        self.export.update(self.member, role_ids=set())
        self.assertEqual(self.read(), {})
        self.export.update(self.member, role_ids={1})
        self.export.remove(self.member)
        self.assertEqual(self.read(), {})

    def test_write_notifies_publisher_after_saving(self):
        on_change = MagicMock()
        self.export = WebsiteStaff(self.path, on_change=on_change)
        self.export.write({"42": {"name": "Vexari"}})
        on_change.assert_called_once_with(self.path)
        self.assertEqual(self.read(), {"42": {"name": "Vexari"}})


class WebsiteStaffServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        directory = Path(self.directory.name)
        self.records = StaffRecords(directory / "staff.json")
        self.service = StaffService(MagicMock(), self.records)
        self.service.website = WebsiteStaff(directory / "website_staff.json")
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
        self.assertEqual(self.read()["42"]["role"], "")
        self.assertEqual(self.read()["42"]["veteran"], "true")
        self.assertTrue(self.records.is_veteran(self.member))

    async def test_startup_rebuilds_export_and_drops_departed_members(self):
        self.records.save_member(self.member, "Current")
        self.service.website.write({"999": {"name": "Departed"}})

        async def fetch_members(limit):
            yield self.member

        self.guild.fetch_members = fetch_members
        await self.service.sync_roster(self.guild)
        self.assertEqual(set(self.read()), {"42"})
        self.assertEqual(self.read()["42"]["role"], "CEO")

    async def test_member_changes_and_departure(self):
        self.service.website.sync([self.member], {})
        before = SimpleNamespace(roles=self.member.roles)
        self.member.roles = [self.roles[2]]
        self.member.display_name = "New name"
        await self.service.member_changed(self.member, before)
        self.assertEqual(self.read()["42"]["name"], "New name")
        self.assertEqual(self.read()["42"]["veteran"], "true")
        self.assertTrue(self.records.is_veteran(self.member))
        before = SimpleNamespace(roles=self.member.roles)
        self.member.roles = [self.roles[0]]
        await self.service.member_changed(self.member, before)
        self.assertEqual(self.read()["42"]["role"], "CEO")
        self.assertEqual(self.read()["42"]["veteran"], "false")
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
        self.assertEqual(self.read()["42"]["veteran"], "false")
        self.assertFalse(self.records.is_veteran(self.member))


class WebsiteStaffPublisherTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.publisher = WebsiteStaffPublisher("secret", "owner/site", "data/staff.json", "pages", retry_delay=0)
        self.session = MagicMock()
        self.get_response = self.session.get.return_value.__aenter__.return_value
        self.put_response = self.session.put.return_value.__aenter__.return_value
        self.get_response.status = 200
        self.get_response.json = AsyncMock(return_value={"sha": "old-sha"})
        self.put_response.status = 200
        session_patch = patch("Bot.Staff.management.website_publisher.aiohttp.ClientSession")
        session_class = session_patch.start()
        self.addCleanup(session_patch.stop)
        session_class.return_value.__aenter__.return_value = self.session

    async def test_updates_existing_file_on_configured_branch(self):
        await self.publisher.publish(b'{"staff": true}')
        self.session.get.assert_called_once_with(
            "https://api.github.com/repos/owner/site/contents/data/staff.json", params={"ref": "pages"}
        )
        payload = self.session.put.call_args.kwargs["json"]
        self.assertEqual(payload["sha"], "old-sha")
        self.assertEqual(payload["branch"], "pages")
        self.assertEqual(base64.b64decode(payload["content"]), b'{"staff": true}')

    async def test_creates_missing_file(self):
        self.get_response.status = 404
        self.put_response.status = 201
        await self.publisher.publish(b"{}")
        self.assertNotIn("sha", self.session.put.call_args.kwargs["json"])

    async def test_unchanged_file_is_not_committed(self):
        content = b"{}"
        self.get_response.json.return_value = {"sha": hashlib.sha1(b"blob 2\0" + content).hexdigest()}
        await self.publisher.publish(content)
        self.session.put.assert_not_called()

    async def test_github_error_is_reported_without_the_token(self):
        self.get_response.status = 403
        with self.assertRaisesRegex(RuntimeError, "HTTP 403") as error:
            await self.publisher.publish(b"{}")
        self.assertNotIn("secret", str(error.exception))
        self.session.put.assert_not_called()

    def test_publisher_requires_repository_relative_file(self):
        with self.assertRaises(ValueError):
            WebsiteStaffPublisher("secret", "owner/site", "../staff.json")

    async def test_failure_is_retried_with_latest_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "staff.json"
            path.write_bytes(b"first")
            self.publisher.publish = AsyncMock(side_effect=[RuntimeError("failure"), None])
            with self.assertLogs("Bot.Staff.management.website_publisher", level="ERROR"):
                self.publisher.notify(path)
                await self.publisher.task
            self.assertEqual(self.publisher.publish.await_count, 2)

    async def test_changes_during_upload_are_not_lost(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "staff.json"
            path.write_bytes(b"first")
            started = asyncio.Event()
            release = asyncio.Event()
            uploads = []

            async def publish(content):
                uploads.append(content)
                if len(uploads) == 1:
                    started.set()
                    await release.wait()

            self.publisher.publish = publish
            self.publisher.notify(path)
            await started.wait()
            path.write_bytes(b"second")
            self.publisher.notify(path)
            release.set()
            await self.publisher.task
            self.assertEqual(uploads, [b"first", b"second"])