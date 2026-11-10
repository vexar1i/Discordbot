import ast
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord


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


if __name__ == "__main__":
    unittest.main()