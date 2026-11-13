import ast
import json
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


# region Webhook editor and service tests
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
        source = Path(__file__).with_name("FurryServicesMessageStudio.html").read_text(encoding="utf-8")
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
        self.member.roles = [SimpleNamespace(id=config.WEBHOOK_PERMISSIONS[0])]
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

    def write_legacy_expiry(self, value="2000-01-01T00:00:00+00:00"):
        records = self.service.read()
        records[str(self.webhook.id)]["expires_at"] = value
        self.service.write(records)

    async def test_slash_registration(self):
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        self.addAsyncCleanup(bot.close)
        service = register(bot)
        command = bot.tree.get_command("creat_temp_webhook", guild=config.GUILD_ID)
        self.assertIsNotNone(command)
        self.assertEqual(command.parameters[0].name, "channel")
        self.assertEqual(command.parameters[0].type, discord.AppCommandOptionType.channel)
        get_command = bot.tree.get_command("get_webhook", guild=config.GUILD_ID)
        self.assertIsNotNone(get_command)
        self.assertEqual(get_command.parameters[0].name, "channel")
        self.assertIn("permanent", get_command.description)
        self.assertIs(get_command.checks[0], command.checks[0])
        self.assertIn(service.start, bot.extra_events["on_ready"])

    async def test_staff_creation_is_private_and_logged(self):
        await self.create()
        creation = self.channel.create_webhook.await_args.kwargs
        self.assertEqual(creation["name"], "Furry Services")
        self.assertEqual(creation["avatar"], Path(__file__).with_name("furry-services-logo.png").read_bytes())
        self.assertTrue(creation["avatar"].startswith(b"\x89PNG\r\n\x1a\n"))
        response = self.interaction.followup.send.await_args
        self.assertTrue(response.kwargs["ephemeral"])
        self.assertIn(self.webhook.url, response.args[0])
        self.assertIn("does not expire", response.args[0])
        record = self.service.read()[str(self.webhook.id)]
        self.assertNotIn("expires_at", record)
        self.assertIsInstance(record["created_at"], str)
        log = self.logs.send.await_args.kwargs["embed"]
        self.assertEqual(log.title, "Webhook Created")
        self.assertEqual(log.fields[-1].value, "Never (manual deletion only)")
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

    async def test_any_one_webhook_permission_role_is_enough(self):
        self.member.roles = [SimpleNamespace(id=999), SimpleNamespace(id=config.WEBHOOK_PERMISSIONS[-1])]
        await self.create()
        self.channel.create_webhook.assert_awaited_once()

    async def test_allowed_user_id_does_not_need_an_allowed_role(self):
        self.member.roles = []
        with patch.object(config, "WEBHOOK_PERMISSIONS", []), patch.object(config, "WEBHOOK_PERMISSIONS_USER_ID", [None, self.member.id]):
            await self.create()
        self.channel.create_webhook.assert_awaited_once()
        self.assertTrue(self.interaction.followup.send.await_args.kwargs["ephemeral"])

    async def test_empty_user_allowlist_does_not_allow_unlisted_user(self):
        self.member.roles = []
        with patch.object(config, "WEBHOOK_PERMISSIONS_USER_ID", []):
            await self.create()
        self.channel.create_webhook.assert_not_awaited()
        self.assertIn("WEBHOOK_PERMISSIONS_USER_ID", self.interaction.response.send_message.await_args.args[0])

    async def test_role_ids_are_not_treated_as_user_ids(self):
        self.member.id = config.WEBHOOK_PERMISSIONS[0]
        self.member.roles = []
        with patch.object(config, "WEBHOOK_PERMISSIONS_USER_ID", [999]):
            await self.create()
        self.channel.create_webhook.assert_not_awaited()

    async def test_allowed_user_id_can_retrieve_existing_webhook(self):
        await self.create()
        self.member.roles = []
        self.webhook.token = "FAKE_TEST_SECRET"
        with patch.object(config, "WEBHOOK_PERMISSIONS_USER_ID", [self.member.id]):
            await self.create()
        self.channel.create_webhook.assert_awaited_once()
        self.assertIn(self.webhook.url, self.interaction.followup.send.await_args.args[0])

    async def test_allowed_user_id_still_needs_channel_access(self):
        self.member.roles = []
        self.permissions.view_channel = False
        with patch.object(config, "WEBHOOK_PERMISSIONS_USER_ID", [self.member.id]):
            await self.create()
        self.channel.create_webhook.assert_not_awaited()

    async def test_unlisted_staff_and_rank_roles_are_denied(self):
        self.member.roles = [SimpleNamespace(id=config.STAFF_ROLE_ID), SimpleNamespace(id=config.JR_DISCORD_MOD_ROLE_ID)]
        await self.create()
        self.channel.create_webhook.assert_not_awaited()
        self.assertIn("WEBHOOK_PERMISSIONS", self.interaction.response.send_message.await_args.args[0])

    async def test_empty_webhook_permissions_deny_even_administrators(self):
        self.member.guild_permissions.administrator = True
        with patch.object(config, "WEBHOOK_PERMISSIONS", []):
            await self.create()
        self.channel.create_webhook.assert_not_awaited()

    async def test_webhook_permission_is_rechecked_before_returning_existing_url(self):
        await self.create()
        self.webhook.token = "FAKE_TEST_SECRET"
        self.member.roles = [SimpleNamespace(id=config.STAFF_ROLE_ID)]
        self.interaction.followup.send.reset_mock()
        await self.create()
        self.client.fetch_webhook.assert_not_awaited()
        self.interaction.followup.send.assert_not_awaited()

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

    async def test_deleted_webhook_record_does_not_block_replacement(self):
        await self.create()
        self.client.fetch_webhook.side_effect = discord.NotFound(SimpleNamespace(status=404, reason="Not Found"), "Deleted")
        replacement = SimpleNamespace(id=889, url="https://discord.com/api/webhooks/889/FAKE_REPLACEMENT_SECRET", delete=AsyncMock())
        self.channel.create_webhook.return_value = replacement
        await self.create()
        self.assertEqual(self.channel.create_webhook.await_count, 2)
        self.assertNotIn("888", self.service.read())
        self.assertIn("889", self.service.read())
        self.assertIn(replacement.url, self.interaction.followup.send.await_args.args[0])

    async def test_existing_permanent_webhook_url_is_returned_privately(self):
        await self.create()
        original_record = self.service.read()["888"]
        self.webhook.token = "FAKE_TEST_SECRET"
        await self.create()
        self.channel.create_webhook.assert_awaited_once()
        self.webhook.delete.assert_not_awaited()
        response = self.interaction.followup.send.await_args
        self.assertIn(self.webhook.url, response.args[0])
        self.assertTrue(response.kwargs["ephemeral"])
        self.assertEqual(self.service.read()["888"], original_record)
        self.assertIn("does not expire", response.args[0])
        self.assertEqual(self.logs.send.await_args.kwargs["embed"].title, "Webhook URL Retrieved")
        self.assertNotIn("FAKE_TEST_SECRET", str(self.logs.send.await_args))

    async def test_legacy_expired_webhook_is_preserved_and_returned(self):
        await self.create()
        self.write_legacy_expiry()
        self.webhook.token = "FAKE_TEST_SECRET"
        await self.create()
        self.channel.create_webhook.assert_awaited_once()
        self.webhook.delete.assert_not_awaited()
        self.assertNotIn("expires_at", json.loads(self.service.path.read_text())["888"])
        self.assertIn(self.webhook.url, self.interaction.followup.send.await_args.args[0])

    async def test_retrieval_log_failure_keeps_url_private(self):
        await self.create()
        original_record = self.service.read()["888"]
        self.webhook.token = "FAKE_TEST_SECRET"
        self.logs.send.side_effect = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "No access")
        self.interaction.followup.send.reset_mock()
        await self.create()
        self.assertEqual(self.service.read()["888"], original_record)
        self.webhook.delete.assert_not_awaited()
        self.assertNotIn("FAKE_TEST_SECRET", str(self.interaction.followup.send.await_args))

    async def test_same_webhook_survives_restart_years_later(self):
        await self.create()
        original_record = self.service.read()["888"]
        self.webhook.token = "FAKE_TEST_SECRET"
        restarted = TemporaryWebhooks(self.client, self.service.path)
        future = discord.utils.utcnow() + timedelta(days=3650)
        with patch("Bot.comands.custom_message.temp_webhook.discord.utils.utcnow", return_value=future):
            await restarted.start()
            await restarted.create(self.interaction, self.channel)
        self.webhook.delete.assert_not_awaited()
        self.channel.create_webhook.assert_awaited_once()
        self.assertEqual(self.service.read()["888"], original_record)
        self.assertIn(self.webhook.url, self.interaction.followup.send.await_args.args[0])

    async def test_legacy_expired_webhook_without_token_is_not_deleted(self):
        await self.create()
        self.write_legacy_expiry()
        await self.create()
        self.webhook.delete.assert_not_awaited()
        self.channel.create_webhook.assert_awaited_once()
        self.assertIn("Copy its URL", self.interaction.followup.send.await_args.args[0])
        self.assertNotIn("expires_at", json.loads(self.service.path.read_text())["888"])

    async def test_cannot_verify_record_does_not_create_duplicate(self):
        await self.create()
        self.client.fetch_webhook.side_effect = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "No access")
        await self.create()
        self.channel.create_webhook.assert_awaited_once()
        self.assertIn("888", self.service.read())
        self.assertIn("verify", self.interaction.followup.send.await_args.args[0])

    async def test_moved_webhook_does_not_block_original_channel(self):
        await self.create()
        self.webhook.channel_id = 333
        self.channel.create_webhook.return_value = SimpleNamespace(id=889, url="https://discord.com/api/webhooks/889/FAKE_REPLACEMENT_SECRET", delete=AsyncMock())
        await self.create()
        self.assertEqual(self.channel.create_webhook.await_count, 2)
        self.assertEqual(self.service.read()["888"]["channel_id"], 333)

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

    async def test_missing_logo_does_not_create_unbranded_webhook(self):
        with patch.object(Path, "read_bytes", side_effect=FileNotFoundError("Missing logo")):
            await self.create()
        self.channel.create_webhook.assert_not_awaited()
        self.assertIn("logo file", self.interaction.followup.send.await_args.args[0])
        self.assertTrue(self.interaction.followup.send.await_args.kwargs["ephemeral"])

    async def test_startup_migrates_all_old_deadlines_without_discord_calls(self):
        await self.create()
        record = self.service.read()["888"]
        self.service.write({
            "888": {**record, "expires_at": "2000-01-01T00:00:00+00:00"},
            "889": {**record, "expires_at": "2099-01-01T00:00:00+00:00"},
        })
        restarted = TemporaryWebhooks(self.client, self.service.path)
        await restarted.start()
        self.assertEqual(json.loads(self.service.path.read_text()), {"888": record, "889": record})
        self.client.fetch_webhook.assert_not_awaited()
        self.webhook.delete.assert_not_awaited()

    async def test_no_expiration_worker_is_available(self):
        await self.create()
        await self.service.start()
        self.assertFalse(hasattr(self.service, "cleanup"))
        self.assertFalse(hasattr(self.service, "expire_due"))
        self.client.fetch_webhook.assert_not_awaited()
        self.webhook.delete.assert_not_awaited()

    async def test_moved_legacy_webhook_is_preserved(self):
        await self.create()
        self.write_legacy_expiry()
        self.webhook.channel_id = 333
        await self.service.start()
        self.webhook.delete.assert_not_awaited()
        self.assertIn("888", self.service.read())

    async def test_malformed_old_deadline_does_not_block_migration(self):
        await self.create()
        self.write_legacy_expiry("invalid-old-date")
        await self.service.start()
        self.assertNotIn("expires_at", json.loads(self.service.path.read_text())["888"])
        self.webhook.delete.assert_not_awaited()

class WebhookCooldownTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        self.addAsyncCleanup(self.bot.close)
        register(self.bot)
        source = Path(__file__).resolve().parents[2] / "logs" / "error_dm.py"
        self.scope = {"client": self.bot, "GUILD_ID": config.GUILD_ID, "app_commands": discord.app_commands}
        exec(compile(source.read_text(encoding="utf-8"), str(source), "exec"), self.scope)
        self.report = AsyncMock()
        self.scope["dm_error_report"] = self.report
        self.response = SimpleNamespace(is_done=MagicMock(return_value=False), send_message=AsyncMock())

        async def mark_replied(*args, **kwargs):
            self.response.is_done.return_value = True

        self.response.send_message.side_effect = mark_replied
        self.interaction = SimpleNamespace(
            data={"name": "get_webhook"}, guild=SimpleNamespace(name="DEV"),
            channel=SimpleNamespace(name="staff-general"), response=self.response,
            followup=SimpleNamespace(send=AsyncMock()),
        )

    def cooldown_error(self):
        return discord.app_commands.CommandOnCooldown(discord.app_commands.Cooldown(1, 60), 53.58)

    async def test_cooldown_does_not_send_crash_report(self):
        await self.scope["on_app_command_error"](self.interaction, self.cooldown_error())
        self.report.assert_not_awaited()
        self.response.send_message.assert_awaited_once()
        self.assertIn("54", self.response.send_message.await_args.args[0])
        self.assertTrue(self.response.send_message.await_args.kwargs["ephemeral"])

    async def test_command_and_global_handlers_only_reply_once(self):
        command = self.bot.tree.get_command("get_webhook", guild=config.GUILD_ID)
        error = self.cooldown_error()
        await command.on_error(self.interaction, error)
        await self.scope["on_app_command_error"](self.interaction, error)
        self.report.assert_not_awaited()
        self.response.send_message.assert_awaited_once()
        self.interaction.followup.send.assert_not_awaited()
        self.assertIn("54", self.response.send_message.await_args.args[0])

    async def test_already_answered_cooldown_is_silent(self):
        self.response.is_done.return_value = True
        await self.scope["on_app_command_error"](self.interaction, self.cooldown_error())
        self.report.assert_not_awaited()
        self.response.send_message.assert_not_awaited()
        self.interaction.followup.send.assert_not_awaited()

    async def test_missing_permissions_is_not_a_crash_report(self):
        error = discord.app_commands.MissingPermissions(["manage_webhooks"])
        await self.scope["on_app_command_error"](self.interaction, error)
        self.report.assert_not_awaited()
        self.assertTrue(self.response.send_message.await_args.kwargs["ephemeral"])

    async def test_unexpected_error_is_still_reported(self):
        error = RuntimeError("Unexpected test failure")
        await self.scope["on_app_command_error"](self.interaction, error)
        self.report.assert_awaited_once_with(error, "slash_command:get_webhook guild:DEV channel:staff-general")
        self.assertIn("reported", self.response.send_message.await_args.args[0])


if __name__ == "__main__":
    unittest.main()
# endregion