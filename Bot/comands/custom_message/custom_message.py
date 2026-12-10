# region custom messag send with color and title selection command via ! comand
"""
First line comand + title
second line color in hex code
third line the chanel it should post in (optional, if not provided it will post in the same chanel) (chanel as id or mention)
fourth line roles to ping outside of the embed (optional)
fifth line thumbnail selection (optional(options: Default, Default-text, Bot, Event-Team, Media-Team))
sixth line message content
attachments = attachments in embed (optional) (if multiple attachments new embed for each one)
"""
head_roles_pluss = [role_id for role_id in HEAD_ROLES_PLUSS_IDS if role_id is not None]


def format_embed_edit_preview(embed: discord.Embed) -> str:
    color_value = f"#{embed.color.value:06X}" if embed.color is not None else "#000000"
    title_text = embed.title or "(empty)"
    description_text = embed.description or "(empty)"
    footer_text = embed.footer.text if getattr(embed.footer, "text", None) else "(empty)"
    thumbnail_url = getattr(embed.thumbnail, "url", None) or "(none)"
    image_url = getattr(embed.image, "url", None) or "(none)"

    if len(description_text) > 800:
        description_text = description_text[:800] + "..."

    return (
        "Current embed values:\n"
        f"Title: {title_text}\n"
        f"Description: {description_text}\n"
        f"Color: {color_value}\n"
        f"Thumbnail: {thumbnail_url}\n"
        f"Image: {image_url}\n"
        f"Footer: {footer_text}"
    )


@client.command(name="edit_embed")
async def edit_embed(ctx, message_ref: str = None, channel_ref: str = None):
    # Permissions: administrator or configured head roles.
    if not ctx.author.guild_permissions.administrator:
        if not any(role.id in head_roles_pluss for role in ctx.author.roles):
            await ctx.send("You do not have permission to use this command.")
            return

    if message_ref is None:
        await ctx.send(
            "Usage: `!edit_embed <message-id or message-link> [channel-id or #channel]`\n"
            "Then reply with edit commands, one per message:\n"
            "`title <text|none>`\n"
            "`description <text|none>`\n"
            "`color <#RRGGBB>`\n"
            "`thumbnail <url|none>`\n"
            "`image <url|none>`\n"
            "`footer <text|none>`\n"
            "`done` to save, `cancel` to stop.\n\n"
            "Examples:\n"
            "`!edit_embed 123456789012345678`\n"
            "`!edit_embed 123456789012345678 #announcements`\n"
            "`title Updated Announcement`\n"
            "`description New details here`\n"
            "`color #00AEEF`\n"
            "`done`"
        )
        return

    target_channel = ctx.channel
    target_message_id = None
    ref_text = message_ref.strip()

    if "/" in ref_text:
        parts = ref_text.rstrip("/").split("/")
        if len(parts) < 2 or not parts[-1].isdigit() or not parts[-2].isdigit():
            await ctx.send("Invalid message link. Please provide a valid Discord message link.")
            return
        target_channel_id = int(parts[-2])
        target_message_id = int(parts[-1])
        target_channel = ctx.guild.get_channel(target_channel_id) or client.get_channel(target_channel_id)
    else:
        if not ref_text.isdigit():
            await ctx.send("Invalid message ID. Please provide a numeric message ID.")
            return
        target_message_id = int(ref_text)

        if channel_ref is not None:
            channel_text = channel_ref.strip()
            channel_match = re.match(r"^<#(\d+)>$", channel_text) or re.match(r"^(\d{17,20})$", channel_text)
            if not channel_match:
                await ctx.send("Invalid channel. Please provide a channel mention like `#announcements` or a numeric channel ID.")
                return
            target_channel_id = int(channel_match.group(1))
            target_channel = ctx.guild.get_channel(target_channel_id) or client.get_channel(target_channel_id)

    if target_channel is None or not hasattr(target_channel, "fetch_message"):
        await ctx.send("Could not resolve the channel for that message.")
        return

    try:
        target_message = await target_channel.fetch_message(target_message_id)
    except discord.NotFound:
        await ctx.send("Message not found. Please check the ID/link and try again.")
        return
    except Exception as e:
        await ctx.send(f"Failed to fetch message. Error: {str(e)}")
        return

    if client.user is not None and target_message.author.id != client.user.id:
        await ctx.send("I can only edit embeds on messages sent by this bot.")
        return

    if not target_message.embeds:
        await ctx.send("That message has no embeds to edit.")
        return

    working_embed = discord.Embed.from_dict(target_message.embeds[0].to_dict())
    await ctx.send(
        f"Loaded embed from message `{target_message.id}` in {target_channel.mention}.\n"
        f"{format_embed_edit_preview(working_embed)}\n\n"
        "Send an edit command now (`done` to save, `cancel` to stop)."
    )

    def check(message: discord.Message) -> bool:
        return message.author.id == ctx.author.id and message.channel.id == ctx.channel.id

    while True:
        try:
            reply = await client.wait_for("message", timeout=300, check=check)
        except asyncio.TimeoutError:
            await ctx.send("Edit session timed out. Run `!edit_embed` again if needed.")
            return

        content = reply.content.strip()
        if not content:
            continue

        if content.lower() == "cancel":
            await ctx.send("Edit session canceled.")
            return

        if content.lower() == "done":
            try:
                updated_embeds = list(target_message.embeds)
                updated_embeds[0] = working_embed
                await target_message.edit(embeds=updated_embeds)
                await ctx.send("Embed updated successfully.")
            except Exception as e:
                await ctx.send(f"Failed to update embed. Error: {str(e)}")
            return

        command, _, value = content.partition(" ")
        command = command.lower()
        value = value.strip()

        if command in {"title", "description", "color", "thumbnail", "image", "footer"} and not value:
            await ctx.send(f"Please provide a value for `{command}`.")
            continue

        try:
            if command == "title":
                working_embed.title = None if value.lower() == "none" else value[:256]
            elif command == "description":
                working_embed.description = None if value.lower() == "none" else value[:4096]
            elif command == "color":
                if not re.match(r"^#?[0-9A-Fa-f]{6}$", value):
                    await ctx.send("Invalid color format. Use `#RRGGBB`.")
                    continue
                working_embed.color = discord.Color(int(value.lstrip("#"), 16))
            elif command == "thumbnail":
                if value.lower() == "none":
                    working_embed.set_thumbnail(url=None)
                else:
                    working_embed.set_thumbnail(url=value)
            elif command == "image":
                if value.lower() == "none":
                    working_embed.set_image(url=None)
                else:
                    working_embed.set_image(url=value)
            elif command == "footer":
                if value.lower() == "none":
                    working_embed.remove_footer()
                else:
                    working_embed.set_footer(text=value[:2048])
            else:
                await ctx.send(
                    "Unknown command. Use one of: `title`, `description`, `color`, `thumbnail`, `image`, `footer`, `done`, `cancel`."
                )
                continue
        except Exception as e:
            await ctx.send(f"Failed to apply edit. Error: {str(e)}")
            continue

        await ctx.send(format_embed_edit_preview(working_embed))


@client.command(name="send_message")
async def send_custom_message(ctx, *, message_content: str = None):
    # Check permissions: administrator or a head role
    if not ctx.author.guild_permissions.administrator:
        if not any(role.id in head_roles_pluss for role in ctx.author.roles):
            await ctx.send("You do not have permission to use this command.")
            return
    if message_content is None:
        await ctx.send(
            "**Usage:**\n"
            "`!send_message <title>\n"
            "<#hexcolor>\n"
            "[#channel or channel-id] (optional)\n"
            "[@Role1 @Role2] (optional)\n"
            "[thumbnail-name] (optional: default, default-text, bot, event-team, media-team) [IMPORTANT: leave an empty line if not needed]\n"
            "<message content>`\n\n"
            "**Example:**\n"
            "`!send_message Announcement\n#FF5733\n<#1234567890>\n@Role1 @Role2\ndefault\nThis is an important announcement!`",
        )
        return
    lines = message_content.split("\n")
    if len(lines) < 2:
        await ctx.send("Invalid message format. Please provide at least a title and color.")
        return
    title = lines[0].strip()
    color_line = lines[1].strip()
    # Validate title
    if not title:
        await ctx.send("Please provide a title on the first line.")
        return
    if re.match(r'^#?[0-9A-Fa-f]{6}$', title):
        await ctx.send("It looks like you put a color where the title should be. Please provide a title on the first line.")
        return
    # Validate color
    if not re.match(r'^#?[0-9A-Fa-f]{6}$', color_line):
        await ctx.send("Invalid color format. Please provide a hex color code like `#FF5733`.")
        return
    color = int(color_line.lstrip('#'), 16)

    idx = 2

    # Detect optional channel on line idx (channel mention <#ID> or raw snowflake ID)
    target_channel = ctx.channel
    if idx < len(lines):
        ch_line = lines[idx].strip()
        ch_match = re.match(r'^<#(\d+)>$', ch_line) or re.match(r'^(\d{17,20})$', ch_line)
        if ch_match:
            channel_id = int(ch_match.group(1))
            resolved = ctx.guild.get_channel(channel_id) or client.get_channel(channel_id)
            if resolved is not None and hasattr(resolved, "send"):
                target_channel = resolved
            idx += 1  # Always advance when a channel ID pattern is detected

    # Detect optional roles on line idx (lines containing role mentions or deliberately empty)
    role_content = ""
    if idx < len(lines):
        role_line = lines[idx].strip()
        # Check if this line contains @ (role mention) or is empty
        if '@' in role_line or role_line == "":
            role_content = role_line
            idx += 1

    # Detect optional thumbnail on line idx
    thumbnail_url = thumbnail  # Default thumbnail
    if idx < len(lines):
        thumb_line = lines[idx].strip().lower()
        if thumb_line == "default":
            thumbnail_url = thumbnail
            idx += 1
        elif thumb_line == "default-text":
            thumbnail_url = thumbnail_text
            idx += 1
        elif thumb_line == "bot":
            thumbnail_url = thumbnail_Bot
            idx += 1
        elif thumb_line == "event-team":
            thumbnail_url = thumbnail_Event_Team
            idx += 1
        elif thumb_line == "media-team":
            thumbnail_url = thumbnail_Media_Team
            idx += 1
        elif thumb_line == "":
            # Empty line - skip to next
            idx += 1
        else:
            await ctx.send("Invalid thumbnail selection. Valid options are: Default, Default-text, Bot, Event-Team, Media-Team.")
            return

    # Remaining lines are the message content
    message_content_line = "\n".join(lines[idx:]).strip()

    # Prepare all attachments BEFORE deleting the message, so CDN URLs are still valid
    prepared_files = []
    for attachment in ctx.message.attachments:
        try:
            file_obj = await attachment.to_file()
            is_image_type = attachment.content_type is not None and attachment.content_type.startswith("image/")
            is_image_name = attachment.filename.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"))
            prepared_files.append((file_obj, is_image_type or is_image_name))
        except Exception as e:
            print(f"Failed to prepare attachment {attachment.filename}. Error: {e}")

    if target_channel.id == ctx.channel.id:
        await ctx.message.delete()

    if not prepared_files:
        embed = discord.Embed(title=title, description=message_content_line, color=color)
        embed.set_thumbnail(url=f"{thumbnail_url}")
        await target_channel.send(content=role_content, embed=embed)
    else:
        # One embed per attachment; only the first gets title, description, and thumbnail
        for i, (file_obj, is_image) in enumerate(prepared_files):
            if i == 0:
                embed = discord.Embed(title=title, description=message_content_line, color=color)
                embed.set_thumbnail(url=f"{thumbnail_url}")
            else:
                embed = discord.Embed(color=color)
            if is_image:
                embed.set_image(url=f"attachment://{file_obj.filename}")
            send_content = role_content if i == 0 else ""
            await target_channel.send(content=send_content, embed=embed, file=file_obj)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
