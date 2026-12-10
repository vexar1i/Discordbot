# region update every thumbnail to default (in case of error or change)
@client.tree.command(name="reset_thumbnails", description="Resets bot embed thumbnails (optionally in one channel)", guild=GUILD_ID)
@app_commands.describe(channel="Optional: only reset in this channel")
async def reset_thumbnails(interaction: discord.Interaction, channel: discord.TextChannel | None = None):
    start_time = time.perf_counter()

    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    if interaction.guild is None:
        await interaction.followup.send("This command can only be used in a server.", ephemeral=True)
        return

    if not thumbnail:
        await interaction.followup.send("Default thumbnail is not configured.", ephemeral=True)
        return

    scope_hint = f"in #{channel.name}" if channel is not None else "across all text channels"
    progress_message = await interaction.followup.send(
        f"Scanning {scope_hint}... this may take a while.",
        ephemeral=True,
        wait=True,
    )

    updated_messages = 0
    updated_embeds = 0
    scanned_bot_messages = 0
    skipped_channels = 0
    edit_errors = 0
    channel_stats: dict[int, dict[str, int | str]] = {}
    error_details: list[str] = []

    target_channels = [channel] if channel is not None else interaction.guild.text_channels

    for target_channel in target_channels:
        if not isinstance(target_channel, discord.TextChannel):
            skipped_channels += 1
            continue
        if not hasattr(target_channel, "history"):
            continue

        channel_stats[target_channel.id] = {
            "name": target_channel.name,
            "updated_messages": 0,
            "updated_embeds": 0,
        }

        try:
            async for message in target_channel.history(limit=None):
                if client.user is None or message.author.id != client.user.id:
                    continue
                if not message.embeds:
                    continue

                scanned_bot_messages += 1
                new_embeds = []
                message_changed = False

                for existing_embed in message.embeds:
                    embed_dict = existing_embed.to_dict()
                    existing_thumbnail = embed_dict.get("thumbnail", {})
                    existing_url = existing_thumbnail.get("url") if isinstance(existing_thumbnail, dict) else None

                    if existing_url != thumbnail:
                        embed_dict["thumbnail"] = {"url": thumbnail}
                        message_changed = True

                    new_embeds.append(discord.Embed.from_dict(embed_dict))

                if message_changed:
                    try:
                        await message.edit(embeds=new_embeds)
                        updated_messages += 1
                        updated_embeds += len(new_embeds)
                        channel_stats[target_channel.id]["updated_messages"] += 1
                        channel_stats[target_channel.id]["updated_embeds"] += len(new_embeds)
                    except Exception as e:
                        edit_errors += 1
                        error_details.append(f"Edit failed in #{target_channel.name} on message {message.id}: {e}")
                        print(f"Failed to edit message {message.id} in #{target_channel.name}. Error: {e}")
        except discord.Forbidden:
            skipped_channels += 1
            error_details.append(f"Missing permissions to read #{target_channel.name}.")
        except Exception as e:
            skipped_channels += 1
            error_details.append(f"History read failed in #{target_channel.name}: {e}")
            print(f"Failed to read history for #{target_channel.name}. Error: {e}")

    scope_text = f"in {channel.mention}" if channel is not None else "across all text channels"
    elapsed_seconds = time.perf_counter() - start_time
    elapsed_text = f"{elapsed_seconds:.2f}s"

    # Send summary to the random log channel.
    log_channel = interaction.guild.get_channel(random_log_channel_id) or client.get_channel(random_log_channel_id)
    if log_channel and hasattr(log_channel, "send"):
        log_embed = discord.Embed(
            title="Thumbnails Reset",
            description=(
                f"Triggered by: {interaction.user.mention}\n"
                f"Scope: {scope_text}\n"
                f"Updated embeds: {updated_embeds}\n"
                f"Updated messages: {updated_messages}\n"
                f"Scanned bot embed messages: {scanned_bot_messages}\n"
                f"Skipped channels: {skipped_channels}\n"
                f"Edit errors: {edit_errors}\n"
                f"Duration: {elapsed_text}"
            ),
            color=discord.Color.blue(),
        )
        log_embed.set_thumbnail(url=f"{thumbnail}")

        updated_channel_lines = []
        for stats in channel_stats.values():
            if stats["updated_messages"] == 0:
                continue
            updated_channel_lines.append(
                f"#{stats['name']}: {stats['updated_embeds']} embeds in {stats['updated_messages']} messages"
            )

        if updated_channel_lines:
            if len(updated_channel_lines) > 20:
                extra_count = len(updated_channel_lines) - 20
                updated_channel_lines = updated_channel_lines[:20]
                updated_channel_lines.append(f"... and {extra_count} more channels")
            log_embed.add_field(
                name="Updated Channels",
                value="\n".join(updated_channel_lines)[:1024],
                inline=False,
            )
        else:
            log_embed.add_field(name="Updated Channels", value="No channel updates were needed.", inline=False)

        if error_details:
            error_lines = error_details[:10]
            if len(error_details) > 10:
                error_lines.append(f"... and {len(error_details) - 10} more errors")
            log_embed.add_field(
                name="Errors",
                value="\n".join(error_lines)[:1024],
                inline=False,
            )

        await log_channel.send(embed=log_embed)
    else:
        print("Bot log channel not found. Could not log thumbnail reset summary.")

    await progress_message.edit(
        content=(
            f"Thumbnail reset complete {scope_text}. Updated {updated_embeds} embeds across {updated_messages} messages.\n"
            f"Scanned {scanned_bot_messages} bot messages with embeds.\n"
            f"Skipped channels: {skipped_channels}. Edit errors: {edit_errors}.\n"
            f"Duration: {elapsed_text}."
        ),
    )
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
def run() -> None:
    client.run(TOKEN)
