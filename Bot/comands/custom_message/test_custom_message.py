import ast
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

from Bot import config
from Bot.comands.custom_message.temp_webhook import TemporaryWebhooks, register


class WebhookEditorTests(unittest.TestCase):
    def test_prefix_commands_are_not_in_active_features(self):
        root = Path(__file__).resolve().parents[2]
        tree = ast.parse((root / "bot.py").read_text(encoding="utf-8"))
        assignment = next(node for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "_LOAD_ORDER" for target in node.targets))
        features = ast.literal_eval(assignment.value)
        self.assertNotIn("comands/custom_message/custom_message.py", features)
        for path in features:
            feature = ast.parse((root / path).read_text(encoding="utf-8"))
            for node in ast.walk(feature):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "command":
                    names = [keyword.value.value for keyword in node.keywords if keyword.arg == "name" and isinstance(keyword.value, ast.Constant)]
                    self.assertFalse({"send_message", "edit_embed"}.intersection(names), path)

    def test_html_has_no_command_export_or_load_fallback(self):
        source = Path(__file__).with_name("message_editor.html").read_text(encoding="utf-8")
        for obsolete in ("!send_message", "!edit_embed", "Export command", "Copy command", "bot commands only", "showDialog("):
            with self.subTest(obsolete=obsolete):
                self.assertNotIn(obsolete, source)
        self.assertIn("$('load').onclick=loadWebhook", source)
        self.assertIn("Export JSON", source)


class TemporaryWebhookTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.member = MagicMock(spec=discord.Member)
        self.member.id = 55
        self.member.roles = [SimpleNamespace(id=config.STAFF_ROLE_ID)]
        self.permissions = SimpleNamespace(view_channel=True, send_messages=True, manage_webhooks=True, embed_links=True)
        self.logs = SimpleNamespace(send=AsyncMock(), permissions_for=lambda member: self.permissions)
        self.guild = SimpleNamespace(id=111, me=SimpleNamespace(id=99), get_channel=lambda ident: self.logs)
        self.webhook = SimpleNamespace(id=888, guild_id=111, channel_id=222, url="https://discord.com/api/webhooks/888/FAKE_TEST_SECRET", delete=AsyncMock())
        self.channel = SimpleNamespace(
            id=222, guild=self.guild, mention="<#222>",
            permissions_for=lambda member: self.permissions,
            create_webhook=AsyncMock(return_value=self.webhook),
        )
        self.interaction = SimpleNamespace(
            guild=self.guild, user=self.member,
            response=SimpleNamespace(defer=AsyncMock(), send_message=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        self.client = SimpleNamespace(fetch_webhook=AsyncMock(return_value=self.webhook), get_guild=lambda ident: self.guild)
        self.service = TemporaryWebhooks(self.client, Path(directory.name) / "temp_webhooks.json")

    async def create(self):
        await self.service.create(self.interaction, self.channel)

    def expire_record(self):
        records = self.service.read()
        records[str(self.webhook.id)]["expires_at"] = (discord.utils.utcnow() - timedelta(seconds=1)).isoformat()
        self.service.write(records)

    async def test_slash_registration(self):
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        self.addAsyncCleanup(bot.close)
        service = register(bot)
        command = bot.tree.get_command("creat_temp_webhook", guild=config.GUILD_ID)
        self.assertIsNotNone(command)
        self.assertEqual(command.parameters[0].name, "channel")
        self.assertEqual(command.parameters[0].type, discord.AppCommandOptionType.channel)
        self.assertIn(service.start, bot.extra_events["on_ready"])

    async def test_staff_creation_is_private_and_logged(self):
        before = discord.utils.utcnow()
        await self.create()
        response = self.interaction.followup.send.await_args
        self.assertTrue(response.kwargs["ephemeral"])
        self.assertIn(self.webhook.url, response.args[0])
        record = self.service.read()[str(self.webhook.id)]
        expiry = datetime_from_iso(record["expires_at"])
        self.assertGreaterEqual(expiry, before + timedelta(hours=1))
        self.assertLessEqual(expiry, discord.utils.utcnow() + timedelta(hours=1))
        log = self.logs.send.await_args.kwargs["embed"]
        self.assertEqual(log.title, "Temporary Webhook Created")
        self.assertIn("<#222>", str(log.to_dict()))
        self.assertNotIn("FAKE_TEST_SECRET", self.service.path.read_text())
        self.assertNotIn("FAKE_TEST_SECRET", str(log.to_dict()))
        self.assertFalse(self.logs.send.await_args.kwargs["allowed_mentions"].everyone)

    async def test_non_staff_including_admin_is_denied(self):
        self.member.roles = []
        self.member.guild_permissions.administrator = True
        await self.create()
        self.channel.create_webhook.assert_not_awaited()
        self.assertTrue(self.interaction.response.send_message.await_args.kwargs["ephemeral"])

    async def test_rank_role_can_create(self):
        self.member.roles = [SimpleNamespace(id=config.ROLE_HIERARCHY[0])]
        await self.create()
        self.channel.create_webhook.assert_awaited_once()

    async def test_hidden_channel_denied(self):
        self.permissions.view_channel = False
        await self.create()
        self.channel.create_webhook.assert_not_awaited()

    async def test_manage_webhooks_required(self):
        self.permissions.manage_webhooks = False
        await self.create()
        self.channel.create_webhook.assert_not_awaited()

    async def test_duplicate_creator_channel_rejected(self):
        await self.create()
        await self.create()
        self.channel.create_webhook.assert_awaited_once()

    async def test_logging_failure_revokes_webhook(self):
        self.logs.send.side_effect = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "No access")
        await self.create()
        self.webhook.delete.assert_awaited_once()
        self.assertEqual(self.service.read(), {})
        self.assertNotIn("FAKE_TEST_SECRET", str(self.interaction.followup.send.await_args))

    async def test_storage_failure_revokes_webhook(self):
        with patch.object(self.service, "write", side_effect=OSError("Read only")):
            await self.create()
        self.webhook.delete.assert_awaited_once()
        self.assertNotIn("FAKE_TEST_SECRET", str(self.interaction.followup.send.await_args))

    async def test_restart_expiry_cleanup(self):
        await self.create()
        self.expire_record()
        restarted = TemporaryWebhooks(self.client, self.service.path)
        await restarted.expire_due()
        self.webhook.delete.assert_awaited_once()
        self.assertEqual(restarted.read(), {})
        self.assertEqual(self.logs.send.await_args.kwargs["embed"].title, "Temporary Webhook Expired")

    async def test_unexpired_webhook_is_not_deleted(self):
        await self.create()
        await self.service.expire_due()
        self.client.fetch_webhook.assert_not_awaited()

    async def test_moved_webhook_still_expires(self):
        await self.create()
        self.expire_record()
        self.webhook.channel_id = 333
        await self.service.expire_due()
        self.webhook.delete.assert_awaited_once()

    async def test_failed_delete_is_retained_and_retried(self):
        await self.create()
        self.expire_record()
        self.webhook.delete.side_effect = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "No access")
        with self.assertLogs("Bot.comands.custom_message.temp_webhook", level="WARNING"):
            await self.service.expire_due()
        self.assertIn(str(self.webhook.id), self.service.read())
        self.webhook.delete.side_effect = None
        await self.service.expire_due()
        self.assertEqual(self.service.read(), {})

    async def test_manually_deleted_webhook_clears_record(self):
        await self.create()
        self.expire_record()
        self.client.fetch_webhook.side_effect = discord.NotFound(SimpleNamespace(status=404, reason="Not Found"), "Deleted")
        await self.service.expire_due()
        self.assertEqual(self.service.read(), {})


def datetime_from_iso(value):
    from datetime import datetime
    return datetime.fromisoformat(value)


if __name__ == "__main__":
    unittest.main()