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


class EditorClient:
    user = SimpleNamespace(id=99)

    def command(self, **kwargs):
        return lambda callback: callback


SOURCE_PATH = Path(__file__).with_name("custom_message.py")
SOURCE = SOURCE_PATH.read_text(encoding="utf-8")
SCOPE = {"client": EditorClient(), "HEAD_ROLES_PLUSS_IDS": [10, None]}
exec(compile(SOURCE, str(SOURCE_PATH), "exec"), SCOPE)


class PayloadTests(unittest.TestCase):
    def test_command_names_are_unique(self):
        tree = ast.parse(SOURCE)
        callbacks = [node.name for node in tree.body if isinstance(node, ast.AsyncFunctionDef) and node.decorator_list]
        self.assertEqual(sorted(callbacks), ["edit_embed", "send_custom_message"])

    def test_full_embed_and_safe_mentions(self):
        payload = {
            "content": "Hello <@&123456789012345678>",
            "embeds": [{
                "title": "Announcement",
                "url": "https://example.com",
                "description": "Details",
                "color": 0,
                "timestamp": "2026-11-10T12:00:00Z",
                "author": {"name": "Team", "icon_url": "https://example.com/icon.png"},
                "image": {"url": "https://example.com/image.png", "width": 100},
                "thumbnail": {"url": "https://example.com/thumb.png"},
                "fields": [{"name": "When", "value": "Today", "inline": True}],
                "footer": {"text": "Footer"},
                "type": "rich",
            }],
        }
        content, embeds, mentions = SCOPE["validate_editor_payload"](payload)
        self.assertEqual(content, payload["content"])
        self.assertEqual(embeds[0].fields[0].value, "Today")
        self.assertEqual(embeds[0].color.value, 0)
        self.assertFalse(mentions.everyone)
        self.assertFalse(mentions.users)
        self.assertFalse(mentions.roles)
        self.assertNotIn("width", embeds[0].to_dict()["image"])

    def test_mention_opt_in(self):
        _, _, mentions = SCOPE["validate_editor_payload"]({"content": "Hi", "mention_roles": True, "mention_users": True})
        self.assertTrue(mentions.roles)
        self.assertTrue(mentions.users)
        self.assertFalse(mentions.everyone)

    def test_invalid_payloads(self):
        invalid = [
            [], {}, {"content": 123}, {"content": "x" * 2001},
            {"embeds": [{}]}, {"embeds": [{"title": "x"}] * 11},
            {"embeds": [{"title": "x" * 257}]},
            {"embeds": [{"description": "x" * 4097}]},
            {"embeds": [{"description": "x" * 4000}] * 2},
            {"embeds": [{"title": "x", "color": True}]},
            {"embeds": [{"title": "x", "color": -1}]},
            {"embeds": [{"image": {"url": "javascript:alert(1)"}}]},
            {"embeds": [{"title": "x", "timestamp": "2026-11-10T12:00:00"}]},
            {"embeds": [{"title": "x", "fields": [{"name": "", "value": "x"}]}]},
            {"embeds": [{"title": "x", "fields": [{"name": "x", "value": "y", "inline": "yes"}]}]},
            {"embeds": [{"title": "x", "fields": [{"name": "x", "value": "y"}] * 26}]},
            {"content": "x", "mention_users": "yes"},
        ]
        for payload in invalid:
            with self.subTest(payload=str(payload)[:100]), self.assertRaises(ValueError):
                SCOPE["validate_editor_payload"](payload)

    def test_exact_aggregate_limit(self):
        _, embeds, _ = SCOPE["validate_editor_payload"]({"embeds": [{"description": "x" * 3000}] * 2})
        self.assertEqual(sum(len(embed) for embed in embeds), 6000)


class CommandTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.guild = SimpleNamespace(id=111111111111111111)
        self.permissions = SimpleNamespace(view_channel=True, read_message_history=True, send_messages=True)
        self.target = SimpleNamespace(
            id=333333333333333333, author=SimpleNamespace(id=99), content="Old content",
            embeds=[discord.Embed(title="Original"), discord.Embed(description="Second")],
            edit=AsyncMock(), jump_url="https://discord.com/channels/111111111111111111/222222222222222222/333333333333333333",
        )
        self.channel = SimpleNamespace(
            id=222222222222222222, guild=self.guild,
            permissions_for=lambda author: self.permissions,
            send=AsyncMock(return_value=self.target), fetch_message=AsyncMock(return_value=self.target),
        )
        self.guild.get_channel_or_thread = lambda ident: self.channel
        self.ctx = SimpleNamespace(
            guild=self.guild, channel=self.channel,
            author=SimpleNamespace(guild_permissions=SimpleNamespace(administrator=True), roles=[]),
            message=SimpleNamespace(attachments=[]), send=AsyncMock(),
        )

    async def test_send(self):
        await SCOPE["send_custom_message"](self.ctx, message_content='{"content":"Hello"}')
        self.assertEqual(self.channel.send.await_args.kwargs["content"], "Hello")

    async def test_export_edit_round_trip(self):
        await SCOPE["edit_embed"](self.ctx, str(self.target.id))
        exported = json.loads(self.ctx.send.await_args.kwargs["file"].fp.getvalue())
        self.assertEqual(exported["channel_id"], str(self.channel.id))
        self.assertEqual(exported["message_id"], str(self.target.id))
        self.assertEqual(len(exported["embeds"]), 2)
        exported["embeds"][0]["title"] = "Updated"
        exported["content"] = "New content"
        await SCOPE["edit_embed"](self.ctx, str(self.target.id), message_content=json.dumps(exported))
        values = self.target.edit.await_args.kwargs
        self.assertEqual(values["embeds"][0].title, "Updated")
        self.assertEqual(values["embeds"][1].description, "Second")
        self.assertEqual(values["content"], "New content")
        self.assertNotIn("attachments", values)
        self.assertNotIn("view", values)

    async def test_load_with_channel(self):
        await SCOPE["edit_embed"](self.ctx, str(self.target.id), message_content=str(self.channel.id))
        self.assertIn("file", self.ctx.send.await_args.kwargs)

    async def test_link_load(self):
        await SCOPE["edit_embed"](self.ctx, self.target.jump_url)
        self.channel.fetch_message.assert_awaited_once_with(self.target.id)

    async def test_attachment_update(self):
        raw = json.dumps({"content": "Attached update", "channel_id": str(self.channel.id)}).encode("utf-8")
        self.ctx.message.attachments = [SimpleNamespace(filename="message.json", size=len(raw), read=AsyncMock(return_value=raw))]
        await SCOPE["edit_embed"](self.ctx, str(self.target.id))
        self.assertEqual(self.target.edit.await_args.kwargs["content"], "Attached update")
        self.assertEqual(self.target.edit.await_args.kwargs["embeds"], [])

    async def test_attachment_send(self):
        raw = b'{"content":"Attached send"}'
        self.ctx.message.attachments = [SimpleNamespace(filename="message.json", size=len(raw), read=AsyncMock(return_value=raw))]
        await SCOPE["send_custom_message"](self.ctx)
        self.assertEqual(self.channel.send.await_args.kwargs["content"], "Attached send")

    async def test_large_attachment_rejected_before_read(self):
        attachment = SimpleNamespace(filename="message.json", size=128 * 1024 + 1, read=AsyncMock())
        self.ctx.message.attachments = [attachment]
        await SCOPE["send_custom_message"](self.ctx)
        attachment.read.assert_not_awaited()
        self.channel.send.assert_not_awaited()

    async def test_foreign_author_rejected(self):
        self.target.author.id = 100
        await SCOPE["edit_embed"](self.ctx, str(self.target.id), message_content='{"content":"Changed"}')
        self.target.edit.assert_not_awaited()
        self.assertIn("Only messages sent by this bot", self.ctx.send.await_args.args[0])

    async def test_other_guild_link_rejected(self):
        await SCOPE["edit_embed"](self.ctx, self.target.jump_url.replace(str(self.guild.id), "444444444444444444"))
        self.channel.fetch_message.assert_not_awaited()

    async def test_inaccessible_channel_rejected(self):
        self.permissions.view_channel = False
        await SCOPE["edit_embed"](self.ctx, str(self.target.id))
        self.channel.fetch_message.assert_not_awaited()

    async def test_cannot_send_to_read_only_channel(self):
        self.permissions.send_messages = False
        await SCOPE["send_custom_message"](self.ctx, message_content='{"content":"Hello"}')
        self.channel.send.assert_not_awaited()

    async def test_role_permissions(self):
        self.ctx.author.guild_permissions.administrator = False
        await SCOPE["send_custom_message"](self.ctx, message_content='{"content":"Hello"}')
        self.channel.send.assert_not_awaited()
        self.ctx.author.roles = [SimpleNamespace(id=10)]
        await SCOPE["send_custom_message"](self.ctx, message_content='{"content":"Hello"}')
        self.channel.send.assert_awaited_once()

    async def test_invalid_json_rejected(self):
        await SCOPE["send_custom_message"](self.ctx, message_content="not json")
        self.channel.send.assert_not_awaited()
        self.assertIn("Invalid JSON", self.ctx.send.await_args.args[0])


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