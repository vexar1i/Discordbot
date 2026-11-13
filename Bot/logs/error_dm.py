import math
import sys
import traceback
import discord
from discord.ext import commands

TARGET_ERROR_DM_USER_ID = 496722557454778368


# region Error report delivery
async def dm_error_report(error: Exception, location: str) -> None:
    try:
        user = await client.fetch_user(TARGET_ERROR_DM_USER_ID)
        if user is None:
            return

        traceback_text = "".join(traceback.format_exception(type(error), error, error.__traceback__))
        message = (
            "🚨 Bot Error Report\n\n"
            f"Location: {location}\n"
            f"Error: {type(error).__name__}: {error}\n\n"
            "Traceback:\n"
            f"```python\n{traceback_text}\n```"
        )

        if len(message) > 2000:
            message = message[:1800] + "\n\n[trimmed because the report was too long]"

        await user.send(message)
    except Exception:
        pass
# endregion


# region Discord error handlers
@client.event
async def on_error(event_method, *args, **kwargs):
    error = sys.exc_info()[1]
    if error is not None:
        await dm_error_report(error, f"event:{event_method}")


@client.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return

    location = (
        f"command:{ctx.command} "
        f"guild:{getattr(ctx.guild, 'name', 'DM')} "
        f"channel:{getattr(ctx.channel, 'name', 'unknown')}"
    )
    await dm_error_report(error, location)


@client.tree.error
async def on_app_command_error(interaction: discord.Interaction, error):
    if isinstance(error, (discord.app_commands.MissingPermissions, discord.app_commands.CommandOnCooldown)):
        if interaction.response.is_done():
            return
        if isinstance(error, discord.app_commands.CommandOnCooldown):
            seconds = max(1, math.ceil(error.retry_after))
            message = f"Please wait {seconds} seconds before using this command again."
        else:
            message = "You do not have permission to use this command."
        try:
            await interaction.response.send_message(message, ephemeral=True)
        except Exception:
            pass
        return

    location = (
        f"slash_command:{interaction.data.get('name') if interaction.data else 'unknown'} "
        f"guild:{interaction.guild.name if interaction.guild else 'DM'} "
        f"channel:{interaction.channel.name if interaction.channel else 'unknown'}"
    )
    await dm_error_report(error, location)

    try:
        await interaction.response.send_message("An unexpected error occurred. The error was reported.", ephemeral=True)
    except Exception:
        pass
# endregion


# region Error logging test command
@client.tree.command(name="test_error_log", description="Send a test DM to the configured error-log recipient.", guild=GUILD_ID)
@app_commands.checks.has_permissions(administrator=True)
async def test_error_log(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    try:
        await dm_error_report(
            RuntimeError("This is a test error log DM from /test_error_log"),
            "manual: /test_error_log",
        )
        await interaction.followup.send("Test error-log DM sent successfully.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"Failed to send test error-log DM: {e}", ephemeral=True)
# endregion
