import asyncio
import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import aiohttp
from aiohttp import web

from Bot.Staff.management.website_publisher import WebsiteStaffPublisher


class WebsiteStaffPublisherTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "website_staff.json"
        self.entries = {
            "a" * 32: {
                "name": "Staff member",
                "picture": "https://cdn.discordapp.com/embed/avatars/0.png",
                "role": "Moderator",
                "veteran": "false",
            },
        }
        self.path.write_text(json.dumps(self.entries), encoding="utf-8")
        self.remote = {}
        self.sha = "initial-sha"
        self.put_status = 200
        self.requests = []
        self.commits = []
        app = web.Application()
        app.router.add_route("*", "/staff", self.handle_request)
        runner = web.AppRunner(app)
        await runner.setup()
        self.addAsyncCleanup(runner.cleanup)
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        self.publisher = WebsiteStaffPublisher(self.path, "test-token")
        self.publisher.url = f"http://127.0.0.1:{runner.addresses[0][1]}/staff"
        self.session = aiohttp.ClientSession()
        self.addAsyncCleanup(self.session.close)

    async def handle_request(self, request):
        self.requests.append((request.method, dict(request.query)))
        if request.method == "GET":
            if self.remote is None:
                return web.json_response({"message": "Not Found"}, status=404)
            return web.json_response({
                "sha": self.sha,
                "encoding": "base64",
                "content": base64.b64encode(json.dumps(self.remote).encode("utf-8")).decode("ascii"),
            })
        payload = await request.json()
        self.commits.append(payload)
        if self.put_status != 200:
            return web.json_response({"message": "Update failed"}, status=self.put_status)
        if self.remote is not None and payload.get("sha") != self.sha:
            return web.json_response({"message": "Stale SHA"}, status=409)
        self.remote = json.loads(base64.b64decode(payload["content"]))
        self.sha = "updated-sha"
        return web.json_response({"commit": {"sha": "commit-sha"}})

    async def test_changed_export_commits_only_public_data_to_requested_branch(self):
        await self.publisher.publish_once(self.session)
        self.assertEqual(self.requests, [("GET", {"ref": "main"}), ("PUT", {})])
        self.assertEqual(self.remote, self.entries)
        self.assertEqual(self.commits[0]["branch"], "main")
        self.assertEqual(self.commits[0]["sha"], "initial-sha")
        await self.publisher.publish_once(self.session)
        self.assertEqual(len(self.requests), 2)

    async def test_restart_and_formatting_changes_do_not_create_commits(self):
        self.remote = self.entries
        await self.publisher.publish_once(self.session)
        self.path.write_text(json.dumps(self.entries, indent=4), encoding="utf-8")
        await self.publisher.publish_once(self.session)
        self.assertEqual(self.requests, [("GET", {"ref": "main"})])
        self.assertEqual(self.commits, [])

    async def test_later_changes_and_removals_are_committed(self):
        await self.publisher.publish_once(self.session)
        self.path.write_text("{}", encoding="utf-8")
        await self.publisher.publish_once(self.session)
        self.assertEqual(self.remote, {})
        self.assertEqual(len(self.commits), 2)
        self.assertEqual(self.commits[-1]["sha"], "updated-sha")

    async def test_conflict_is_retried_with_latest_local_data_and_remote_sha(self):
        self.put_status = 409
        with self.assertRaises(aiohttp.ClientResponseError):
            await self.publisher.publish_once(self.session)
        self.sha = "concurrent-edit-sha"
        self.put_status = 200
        self.entries["a" * 32]["role"] = "Head Moderator"
        self.path.write_text(json.dumps(self.entries), encoding="utf-8")
        await self.publisher.publish_once(self.session)
        self.assertEqual(self.commits[-1]["sha"], "concurrent-edit-sha")
        self.assertEqual(self.remote, self.entries)
        self.assertEqual(len(self.commits), 2)

    async def test_missing_remote_file_is_created(self):
        self.remote = None
        await self.publisher.publish_once(self.session)
        self.assertNotIn("sha", self.commits[0])
        self.assertEqual(self.remote, self.entries)

    async def test_private_or_malformed_data_never_reaches_github(self):
        invalid_exports = [
            {"123456789012345678": {"notice": "Private acknowledgment"}},
            {"a" * 32: {**self.entries["a" * 32], "accepted_at": "private"}},
            {"a" * 32: {**self.entries["a" * 32], "veteran": False}},
            [],
        ]
        for entries in invalid_exports:
            with self.subTest(entries=entries):
                self.path.write_text(json.dumps(entries), encoding="utf-8")
                with self.assertRaises(ValueError):
                    await self.publisher.publish_once(self.session)
        self.assertEqual(self.requests, [])

    async def test_worker_authenticates_and_stops_cleanly(self):
        async def publish_and_stop(session):
            self.assertEqual(session.headers["Authorization"], "Bearer test-token")
            await WebsiteStaffPublisher.publish_once(self.publisher, session)
            raise asyncio.CancelledError

        with patch.object(self.publisher, "publish_once", side_effect=publish_and_stop):
            with self.assertRaises(asyncio.CancelledError):
                await self.publisher.run()
        self.assertEqual(self.remote, self.entries)

    async def test_worker_logs_failures_and_schedules_retry(self):
        with (
            patch.object(self.publisher, "publish_once", AsyncMock(
                side_effect=aiohttp.ClientConnectionError("offline"),
            )),
            patch("Bot.Staff.management.website_publisher.asyncio.sleep", AsyncMock(
                side_effect=asyncio.CancelledError,
            )) as sleep,
            self.assertLogs("Bot.Staff.management.website_publisher", level="ERROR") as logs,
        ):
            with self.assertRaises(asyncio.CancelledError):
                await self.publisher.run()
        sleep.assert_awaited_once_with(30)
        self.assertIn("retrying in 30 seconds", logs.output[0])
