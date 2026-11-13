# region purges
# main purge command
@client.tree.command(name="purge_messages", description="Purges messages after a message ID with optional filters", guild=GUILD_ID)
@app_commands.describe(
    message_id="Message ID or message link to purge after",
    channel="Channel to purge in. Defaults to the current channel",
    only_user="Only purge messages from this user",
    include_bot_messages="Also delete this bot's own messages",
    cancel_filter="Admin only: include messages from roles normally ignored by purge",
)
async def purge_messages(
    interaction: discord.Interaction,
    message_id: str,
    channel: discord.TextChannel | None = None,
    only_user: discord.Member | None = None,
    include_bot_messages: bool = False,
    cancel_filter: bool = False,
):
    is_unrestricted = interaction.user.guild_permissions.administrator or any(
        role.id in MESSAGE_PURGE_NO_RESTRICTIONS_PERMISSIONS
        for role in interaction.user.roles
        if role.id is not None
    )
    is_restricted = any(
        role.id in MESSAGE_PURGE_RESTRICTED_PERMISSIONS
        for role in interaction.user.roles
        if role.id is not None
    )

    if not is_unrestricted and not is_restricted:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

    if cancel_filter and not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "Only administrators can use cancel_filter.",
            ephemeral=True,
        )
        return

    await interaction.response.defer(ephemeral=True)
    target_channel = channel if channel is not None else interaction.channel

    if not isinstance(target_channel, discord.TextChannel):
        await interaction.followup.send("Please provide a text channel, or run this command in a text channel.", ephemeral=True)
        return

    message_id_text = message_id.strip()
    if "/" in message_id_text:
        message_id_text = message_id_text.rstrip("/").split("/")[-1]

    if not message_id_text.isdigit():
        await interaction.followup.send("Please provide a valid message ID or message link.", ephemeral=True)
        return

    target_message_id = int(message_id_text)

    try:
        target_message = await target_channel.fetch_message(target_message_id)
    except discord.NotFound:
        await interaction.followup.send(f"Message ID {target_message_id} was not found in {target_channel.mention}.", ephemeral=True)
        return
    except Exception as e:
        await interaction.followup.send(f"Failed to fetch message ID {target_message_id}. Error: {str(e)}", ephemeral=True)
        return

    ignored_role_ids = {
        role_id for role_id in MESSAGE_PURGE_ROLES_TO_IGNORE_WHEN_PURGING if role_id is not None
    }
    restricted_cutoff = discord.utils.utcnow() - timedelta(days=1)
    messages_to_delete: list[discord.Message] = []

    async for message in target_channel.history(limit=None, after=target_message):
        if client.user is not None and message.author.id == client.user.id and not include_bot_messages:
            continue

        if only_user is not None and message.author.id != only_user.id:
            continue

        author_roles = getattr(message.author, "roles", [])
        if not cancel_filter and any(role.id in ignored_role_ids for role in author_roles if role.id is not None):
            continue

        messages_to_delete.append(message)

    if not messages_to_delete:
        await interaction.followup.send("No messages matched the selected purge filters.", ephemeral=True)
        return

    if not is_unrestricted:
        has_old_message = any(message.created_at < restricted_cutoff for message in messages_to_delete)
        if has_old_message:
            await interaction.followup.send(
                "You cannot purge this selection because at least one matching message is older than 1 day.",
                ephemeral=True,
            )
            return

    deleted_count = 0
    for message in messages_to_delete:
        try:
            await message.delete()
            deleted_count += 1
        except discord.NotFound:
            continue
        except Exception as e:
            await interaction.followup.send(
                f"Stopped after deleting {deleted_count} messages. Failed on message {message.id}: {str(e)}",
                ephemeral=True,
            )
            return

    scope_text = f" from {only_user.mention}" if only_user is not None else ""
    bot_text = " including bot messages" if include_bot_messages else ""
    cancel_filter_text = " with ignored-role filter canceled" if cancel_filter else ""

    purge_log_channel = interaction.guild.get_channel(purge_log_channel_id) or client.get_channel(purge_log_channel_id)
    if purge_log_channel and hasattr(purge_log_channel, "send"):
        permission_scope = "No restrictions" if is_unrestricted else "Restricted to 1 day"
        filter_user_text = only_user.mention if only_user is not None else "All users"
        log_embed = discord.Embed(
            title="Messages Purged",
            description=(
                f"Moderator: {interaction.user.mention}\n"
                f"Channel: {target_channel.mention}\n"
                f"After message ID: `{target_message_id}`\n"
                f"Deleted messages: {deleted_count}\n"
                f"User filter: {filter_user_text}\n"
                f"Include bot messages: {'Yes' if include_bot_messages else 'No'}\n"
                f"Cancel ignored-role filter: {'Yes' if cancel_filter else 'No'}\n"
                f"Permission scope: {permission_scope}"
            ),
            color=discord.Color.orange(),
        )
        log_embed.set_thumbnail(url=f"{thumbnail}")
        await purge_log_channel.send(embed=log_embed)

    await interaction.followup.send(
        f"Purged {deleted_count} messages in {target_channel.mention} after message ID {target_message_id}{scope_text}{bot_text}{cancel_filter_text}.",
        ephemeral=True,
    )
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
