import ast
import re
import time
import unittest
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord


# region Moderation permission and command tests
ROOT = Path(__file__).resolve().parents[2]
BOT_TREE = ast.parse((ROOT / "bot.py").read_text(encoding="utf-8"))
HELPER = next(node for node in BOT_TREE.body if isinstance(node, ast.FunctionDef) and node.name == "can_moderate_member")
SCOPE = {"discord": discord, "config": SimpleNamespace(ROLE_HIERARCHY=[100, 200, 300])}
exec(compile(ast.Module(body=[HELPER], type_ignores=[]), str(ROOT / "bot.py"), "exec"), SCOPE)


def member(guild, member_id, role_ids=(), administrator=False):
    return SimpleNamespace(
        id=member_id, guild=guild, roles=[SimpleNamespace(id=role_id) for role_id in role_ids],
        guild_permissions=SimpleNamespace(administrator=administrator), mention=f"<@{member_id}>",
    )


class ModerationGuardTests(unittest.TestCase):
    def setUp(self):
        self.guild = SimpleNamespace(id=1, owner_id=99)
        self.actor = member(self.guild, 10, [200])
        self.guard = SCOPE["can_moderate_member"]

    def test_self_target_is_denied_even_for_owner(self):
        self.assertFalse(self.guard(self.actor, self.actor))
        owner = member(self.guild, 99, [100], administrator=True)
        self.assertFalse(self.guard(owner, owner))

    def test_higher_staff_is_denied(self):
        self.assertFalse(self.guard(self.actor, member(self.guild, 11, [100])))

    def test_equal_staff_is_denied(self):
        self.assertFalse(self.guard(self.actor, member(self.guild, 11, [200])))

    def test_lower_staff_is_allowed(self):
        self.assertTrue(self.guard(self.actor, member(self.guild, 11, [300])))

    def test_non_staff_target_is_allowed(self):
        self.assertTrue(self.guard(self.actor, member(self.guild, 11)))

    def test_unranked_administrator_cannot_bypass_staff_ranks(self):
        actor = member(self.guild, 10, administrator=True)
        self.assertFalse(self.guard(actor, member(self.guild, 11, [300])))

    def test_owner_is_protected(self):
        self.assertFalse(self.guard(self.actor, member(self.guild, 99)))

    def test_owner_can_moderate_other_staff(self):
        owner = member(self.guild, 99, administrator=True)
        self.assertTrue(self.guard(owner, member(self.guild, 11, [100])))

    def test_cross_guild_target_is_denied(self):
        other = member(SimpleNamespace(id=2, owner_id=98), 11)
        self.assertFalse(self.guard(self.actor, other))

    def test_highest_configured_rank_is_used(self):
        self.actor.roles = [SimpleNamespace(id=300), SimpleNamespace(id=100)]
        self.assertTrue(self.guard(self.actor, member(self.guild, 11, [200, 300])))

    def test_shared_guard_is_defined_before_feature_loading(self):
        loader = next(node for node in BOT_TREE.body if isinstance(node, ast.For) and isinstance(node.iter, ast.Name) and node.iter.id == "_LOAD_ORDER")
        self.assertLess(HELPER.lineno, loader.lineno)


class WarningCommandTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.messages = []

        async def history(*, limit):
            for message in self.messages[:limit]:
                yield message

        self.channel = SimpleNamespace(history=history, send=AsyncMock())
        self.guild = SimpleNamespace(id=1, owner_id=99, get_channel=Mock(return_value=self.channel))
        self.actor = member(self.guild, 10, [100])
        self.target = member(self.guild, 11, [300])
        self.interaction = SimpleNamespace(user=self.actor, guild=self.guild, response=SimpleNamespace(send_message=AsyncMock()))
        client = SimpleNamespace(tree=SimpleNamespace(command=lambda **kwargs: lambda callback: callback), get_channel=Mock(return_value=self.channel))
        self.scope = {
            **SCOPE, "client": client, "GUILD_ID": discord.Object(id=1),
            "WARN_PERMISSION": [100, 200, 300], "REMOVE_WARN_PERMISSION": [100, 200, 300],
            "warn_log_channel_id": 500, "thumbnail": "https://example.com/logo.png", "re": re,
        }
        path = ROOT / "comands" / "moderation" / "warn" / "warn_removewarn.py"
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), self.scope)

    async def test_self_warning_rejected_before_log_access(self):
        await self.scope["warn_user"](self.interaction, self.actor, "Test")
        self.interaction.response.send_message.assert_awaited_once_with("You cannot warn yourself.", ephemeral=True)
        self.guild.get_channel.assert_not_called()
        self.channel.send.assert_not_awaited()

    async def test_administrator_cannot_warn_self(self):
        self.actor.guild_permissions.administrator = True
        await self.scope["warn_user"](self.interaction, self.actor, "Test")
        self.interaction.response.send_message.assert_awaited_once_with("You cannot warn yourself.", ephemeral=True)
        self.guild.get_channel.assert_not_called()

    async def test_self_warning_removal_rejected_before_log_access(self):
        await self.scope["remove_warn"](self.interaction, self.actor, 1)
        self.interaction.response.send_message.assert_awaited_once_with("You cannot remove your own warnings.", ephemeral=True)
        self.guild.get_channel.assert_not_called()

    async def test_equal_staff_warning_rejected(self):
        self.target.roles = [SimpleNamespace(id=100)]
        await self.scope["warn_user"](self.interaction, self.target, "Test")
        self.assertIn("equal or higher rank", self.interaction.response.send_message.await_args.args[0])
        self.channel.send.assert_not_awaited()

    async def test_warning_permission_still_required(self):
        self.actor.roles = []
        await self.scope["warn_user"](self.interaction, self.target, "Test")
        self.interaction.response.send_message.assert_awaited_once_with("You do not have permission to use this command.", ephemeral=True)
        self.guild.get_channel.assert_not_called()

    async def test_normal_warning_is_logged(self):
        self.messages.append(SimpleNamespace(embeds=[discord.Embed(title="User warn 2", description=self.target.mention)]))
        await self.scope["warn_user"](self.interaction, self.target, "Test warning")
        embed = self.channel.send.await_args.kwargs["embed"]
        self.assertEqual(embed.title.strip(), "User warn 3")
        self.assertIn("Test warning", embed.description)
        self.assertTrue(self.interaction.response.send_message.await_args.kwargs["ephemeral"])

    async def test_normal_warning_removal_still_works(self):
        message = SimpleNamespace(embeds=[discord.Embed(title="User warn 2", description=self.target.mention)], edit=AsyncMock())
        self.messages.append(message)
        await self.scope["remove_warn"](self.interaction, self.target, 2)
        self.assertEqual(message.edit.await_args.kwargs["embed"].title, "User warn 2 (Removed)")
        self.assertTrue(self.interaction.response.send_message.await_args.kwargs["ephemeral"])


class OtherModerationCommandTests(unittest.IsolatedAsyncioTestCase):
    commands = {
        "ban_user": ("ban", {}, "You cannot ban yourself."),
        "temp_ban_user": ("ban", {"duration": "1h"}, "You cannot temporarily ban yourself."),
        "kick_user": ("kick", {}, "You cannot kick yourself."),
        "timeout_user": ("timeout", {"duration": "1h"}, "You cannot timeout yourself."),
        "remove_timeout": ("timeout", {}, "You cannot remove your own timeout."),
    }

    def setUp(self):
        self.channel = SimpleNamespace(send=AsyncMock())
        self.guild = SimpleNamespace(id=1, owner_id=99, get_channel=Mock(return_value=self.channel))
        self.actor = member(self.guild, 10, [100])
        self.target = member(self.guild, 11, [300])
        for target in (self.actor, self.target):
            target.name = str(target.id)
            target.ban = AsyncMock()
            target.kick = AsyncMock()
            target.timeout = AsyncMock()
        client = SimpleNamespace(tree=SimpleNamespace(command=lambda **kwargs: lambda callback: callback), get_channel=Mock(return_value=self.channel), user=SimpleNamespace(id=999))
        self.scope = {
            **SCOPE, "client": client, "GUILD_ID": discord.Object(id=1),
            "thumbnail": "https://example.com/logo.png", "re": re, "time": time, "timedelta": timedelta,
            "asyncio": SimpleNamespace(sleep=AsyncMock(), create_task=Mock(side_effect=lambda coroutine: coroutine.close())),
            "app_commands": discord.app_commands,
        }
        for key in ("BAN_PERMISSION", "TEMP_BAN_UPTO_2_WEEKS_PERMISSION", "KICK_PERMISSION", "TIMEOUT_PERMISSION", "REMOVE_TIMEOUT_PERMISSION", "MESSAGE_PURGE_NO_RESTRICTIONS_PERMISSIONS", "MESSAGE_PURGE_RESTRICTED_PERMISSIONS"):
            self.scope[key] = [100, 200]
        self.scope["MESSAGE_PURGE_ROLES_TO_IGNORE_WHEN_PURGING"] = [200]
        for key in ("ban_log_channel_id", "kick_log_channel_id", "timeout_log_channel_id", "purge_log_channel_id"):
            self.scope[key] = 500
        for relative in ("ban/ban_unban_tempban.py", "kick/kick.py", "timeout/timeout_removetimeout.py", "purge/purge.py"):
            path = ROOT / "comands" / "moderation" / relative
            exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), self.scope)

    def interaction(self):
        return SimpleNamespace(
            user=self.actor, guild=self.guild, channel=self.channel,
            response=SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )

    async def test_self_actions_rejected_before_api_or_log_access(self):
        for name, (_, kwargs, message) in self.commands.items():
            with self.subTest(command=name):
                interaction = self.interaction()
                await self.scope[name](interaction, self.actor, **kwargs)
                interaction.response.send_message.assert_awaited_once_with(message, ephemeral=True)
                self.actor.ban.assert_not_awaited()
                self.actor.kick.assert_not_awaited()
                self.actor.timeout.assert_not_awaited()
                self.guild.get_channel.assert_not_called()
                self.channel.send.assert_not_awaited()

    async def test_administrator_cannot_moderate_self(self):
        self.actor.roles = []
        self.actor.guild_permissions.administrator = True
        await self.test_self_actions_rejected_before_api_or_log_access()

    async def test_equal_and_higher_staff_and_owner_are_protected(self):
        self.actor.roles = [SimpleNamespace(id=200)]
        for roles, target_id in (([100], 11), ([200], 11), ([], self.guild.owner_id)):
            self.target.roles = [SimpleNamespace(id=role_id) for role_id in roles]
            self.target.id = target_id
            for name, (_, kwargs, _) in self.commands.items():
                with self.subTest(command=name, roles=roles, target_id=target_id):
                    interaction = self.interaction()
                    await self.scope[name](interaction, self.target, **kwargs)
                    self.assertIn("server owner", interaction.response.send_message.await_args.args[0])
                    self.assertTrue(interaction.response.send_message.await_args.kwargs["ephemeral"])
        self.target.ban.assert_not_awaited()
        self.target.kick.assert_not_awaited()
        self.target.timeout.assert_not_awaited()

    async def test_action_permissions_still_required(self):
        self.actor.roles = []
        for name, (_, kwargs, _) in self.commands.items():
            with self.subTest(command=name):
                interaction = self.interaction()
                await self.scope[name](interaction, self.target, **kwargs)
                interaction.response.send_message.assert_awaited_once_with("You do not have permission to use this command.", ephemeral=True)
        self.target.ban.assert_not_awaited()
        self.target.kick.assert_not_awaited()
        self.target.timeout.assert_not_awaited()

    async def test_normal_actions_on_lower_staff_work(self):
        for name, (action, kwargs, _) in self.commands.items():
            with self.subTest(command=name):
                interaction = self.interaction()
                operation = getattr(self.target, action)
                operation.reset_mock()
                await self.scope[name](interaction, self.target, reason="Test moderation", **kwargs)
                operation.assert_awaited_once()
                self.assertTrue(interaction.response.send_message.await_args.kwargs["ephemeral"])
                self.assertNotIn("Failed", interaction.response.send_message.await_args.args[0])

    async def test_purge_denies_unauthorized_members(self):
        self.actor.roles = []
        interaction = self.interaction()
        await self.scope["purge_messages"](interaction, "123456789012345678")
        interaction.response.send_message.assert_awaited_once_with("You do not have permission to use this command.", ephemeral=True)
        interaction.response.defer.assert_not_awaited()

    async def test_purge_defers_and_rejects_non_text_channels(self):
        interaction = self.interaction()
        await self.scope["purge_messages"](interaction, "123456789012345678")
        interaction.response.defer.assert_awaited_once_with(ephemeral=True)
        self.assertIn("text channel", interaction.followup.send.await_args.args[0])


if __name__ == "__main__":
    unittest.main()
# endregion