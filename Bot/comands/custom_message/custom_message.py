import io
import json
import re
from datetime import datetime

import discord


head_roles_pluss = [role_id for role_id in HEAD_ROLES_PLUSS_IDS if role_id is not None]

MESSAGE_JSON_LIMIT = 128 * 1024

def message_editor_permission(ctx):
    return ctx.guild is not None and (
        ctx.author.guild_permissions.administrator
        or any(role.id in head_roles_pluss for role in ctx.author.roles)
    )

def validate_editor_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("The message JSON must be an object.")
    content = payload.get("content", "")
    embeds = payload.get("embeds", [])
    if not isinstance(content, str) or len(content) > 2000:
        raise ValueError("Message content must be text with at most 2,000 characters.")
    if not isinstance(embeds, list) or len(embeds) > 10:
        raise ValueError("A message can contain at most 10 embeds.")
    result = []
    total = 0

    def text(data, key, limit):
        value = data.get(key, "")
        if not isinstance(value, str) or len(value) > limit:
            raise ValueError(f"{key} must be text with at most {limit:,} characters.")
        return value

    def url(value):
        if not isinstance(value, str) or len(value) > 2048 or not re.fullmatch(r"https?://[^\s]+", value):
            raise ValueError("URLs must be HTTP(S) links of at most 2,048 characters.")
        return value

    for data in embeds:
        if not isinstance(data, dict):
            raise ValueError("Each embed must be an object.")
        clean = {}
        for key, limit in (("title", 256), ("description", 4096)):
            value = text(data, key, limit)
            if value:
                clean[key] = value
                total += len(value)
        if data.get("url"):
            clean["url"] = url(data["url"])
        if "color" in data:
            color = data["color"]
            if type(color) is not int or not 0 <= color <= 0xFFFFFF:
                raise ValueError("Embed color must be an integer between 0 and 16777215.")
            clean["color"] = color
        if data.get("timestamp"):
            timestamp = data["timestamp"]
            if not isinstance(timestamp, str):
                raise ValueError("Timestamp must be an ISO 8601 date.")
            try:
                parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                if parsed.tzinfo is None:
                    raise ValueError()
            except ValueError:
                raise ValueError("Timestamp must be an ISO 8601 date with a timezone.")
            clean["timestamp"] = timestamp
        for key in ("thumbnail", "image"):
            if key in data:
                if not isinstance(data[key], dict):
                    raise ValueError(f"{key} must be an object.")
                if data[key].get("url"):
                    clean[key] = {"url": url(data[key]["url"])}
        for key, label, limit in (("author", "name", 256), ("footer", "text", 2048)):
            if key in data:
                part = data[key]
                if not isinstance(part, dict):
                    raise ValueError(f"{key} must be an object.")
                value = text(part, label, limit)
                if value:
                    clean[key] = {label: value}
                    total += len(value)
                    for link in (("url", "icon_url") if key == "author" else ("icon_url",)):
                        if part.get(link):
                            clean[key][link] = url(part[link])
        fields = data.get("fields", [])
        if not isinstance(fields, list) or len(fields) > 25:
            raise ValueError("Each embed can contain at most 25 fields.")
        for field in fields:
            if not isinstance(field, dict):
                raise ValueError("Each field must be an object.")
            name, value = text(field, "name", 256), text(field, "value", 1024)
            if not name or not value or type(field.get("inline", False)) is not bool:
                raise ValueError("Fields need a name, value, and a boolean inline setting.")
            clean.setdefault("fields", []).append({"name": name, "value": value, "inline": field.get("inline", False)})
            total += len(name) + len(value)
        if not any(clean.get(key) for key in ("title", "description", "fields", "image", "thumbnail", "author", "footer")):
            raise ValueError("Each embed needs text, fields, an author, a footer, or an image.")
        result.append(discord.Embed.from_dict(clean))
    if total > 6000:
        raise ValueError("All embeds together must contain at most 6,000 text characters.")
    if not content.strip() and not result:
        raise ValueError("A message needs content or at least one embed.")
    mention_users = payload.get("mention_users", False)
    mention_roles = payload.get("mention_roles", False)
    if type(mention_users) is not bool or type(mention_roles) is not bool:
        raise ValueError("Mention settings must be booleans.")
    mentions = discord.AllowedMentions(everyone=False, users=mention_users, roles=mention_roles, replied_user=False)
    return content, result, mentions

async def read_editor_payload(ctx, raw):
    if raw is None:
        files = [attachment for attachment in ctx.message.attachments if attachment.filename.lower().endswith(".json")]
        if len(files) != 1:
            raise ValueError("Paste the editor JSON after the command, or attach one message.json file.")
        if files[0].size > MESSAGE_JSON_LIMIT:
            raise ValueError("The JSON file must be smaller than 128 KB.")
        raw = (await files[0].read()).decode("utf-8-sig")
    if len(raw.encode("utf-8")) > MESSAGE_JSON_LIMIT:
        raise ValueError("The message JSON must be smaller than 128 KB.")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON. Export a fresh command or JSON file from the message editor.")

async def resolve_editor_channel(ctx, reference=None, reading=False):
    if reference is None or reference == "":
        channel = ctx.channel
    else:
        match = re.fullmatch(r"(?:<#)?(\d{17,20})>?", str(reference))
        if not match:
            raise ValueError("Channel must be a channel ID or mention.")
        channel_id = int(match.group(1))
        channel = ctx.guild.get_channel_or_thread(channel_id)
        if channel is None:
            channel = await ctx.guild.fetch_channel(channel_id)
    if getattr(channel, "guild", None) is None or channel.guild.id != ctx.guild.id:
        raise ValueError("The channel must belong to this server.")
    permissions = channel.permissions_for(ctx.author)
    if not permissions.view_channel or (reading and not permissions.read_message_history):
        raise ValueError("You do not have access to read that channel.")
    if not reading:
        can_send = permissions.send_messages_in_threads if isinstance(channel, discord.Thread) else permissions.send_messages
        if not can_send:
            raise ValueError("You do not have permission to send messages in that channel.")
    if not hasattr(channel, "fetch_message") or not hasattr(channel, "send"):
        raise ValueError("Select a text channel or thread.")
    return channel

async def editor_command_error(ctx, error):
    if isinstance(error, discord.NotFound):
        message = "Message or channel not found. Check the ID/link and channel."
    elif isinstance(error, discord.Forbidden):
        message = "The bot does not have permission to access or update that message/channel."
    elif isinstance(error, discord.HTTPException):
        message = "Discord rejected the message. Check embed values and the bot's channel permissions."
    else:
        message = str(error)
    await ctx.send(message, allowed_mentions=discord.AllowedMentions.none())

@client.command(name="send_message")
async def send_custom_message(ctx, *, message_content: str = None):
    if not message_editor_permission(ctx):
        await ctx.send("This command requires a server administrator or configured head role.")
        return
    if message_content is None and not ctx.message.attachments:
        await ctx.send("Usage: `!send_message <editor JSON>` or `!send_message` with the editor's JSON file attached.")
        return
    try:
        payload = await read_editor_payload(ctx, message_content)
        content, embeds, mentions = validate_editor_payload(payload)
        channel = await resolve_editor_channel(ctx, payload.get("channel_id"))
        sent = await channel.send(content=content or None, embeds=embeds, allowed_mentions=mentions)
        await ctx.send(f"Message sent: {sent.jump_url}", allowed_mentions=discord.AllowedMentions.none())
    except (ValueError, UnicodeError, discord.HTTPException) as error:
        await editor_command_error(ctx, error)

@client.command(name="edit_embed")
async def edit_embed(ctx, message_ref: str = None, *, message_content: str = None):
    if not message_editor_permission(ctx):
        await ctx.send("This command requires a server administrator or configured head role.")
        return
    if message_ref is None:
        await ctx.send(
            "Load: `!edit_embed <message-id or message-link> [channel-id]`\n"
            "Update: `!edit_embed <message-id or message-link> <editor JSON>`\n"
            "For large updates, attach the editor's JSON file instead of pasting JSON."
        )
        return
    try:
        link = re.fullmatch(r"https://(?:(?:canary|ptb)\.)?discord(?:app)?\.com/channels/(\d{17,20})/(\d{17,20})/(\d{17,20})/?", message_ref)
        if link:
            if int(link.group(1)) != ctx.guild.id:
                raise ValueError("The message must belong to this server.")
            channel_ref, message_id = link.group(2), int(link.group(3))
        elif re.fullmatch(r"\d{17,20}", message_ref):
            channel_ref, message_id = None, int(message_ref)
        else:
            raise ValueError("Provide a numeric message ID or a Discord message link.")
        loading = not ctx.message.attachments and (message_content is None or re.fullmatch(r"(?:<#)?\d{17,20}>?", message_content.strip()))
        if loading:
            if message_content:
                channel_ref = message_content.strip()
            payload = None
        else:
            payload = await read_editor_payload(ctx, message_content)
            content, embeds, mentions = validate_editor_payload(payload)
            if not link:
                channel_ref = payload.get("channel_id")
        channel = await resolve_editor_channel(ctx, channel_ref, reading=True)
        target = await channel.fetch_message(message_id)
        if client.user is None or target.author.id != client.user.id:
            raise ValueError("Only messages sent by this bot can be loaded or edited.")
        if loading:
            exported = {
                "content": target.content,
                "embeds": [embed.to_dict() for embed in target.embeds],
                "channel_id": str(channel.id),
                "message_id": str(target.id),
                "mention_users": False,
                "mention_roles": False,
            }
            data = io.BytesIO(json.dumps(exported, ensure_ascii=False, indent=2).encode("utf-8"))
            await ctx.send("Message exported for the HTML editor. Existing attachments and buttons are not changed by edits.", file=discord.File(data, filename=f"message-{target.id}.json"))
        else:
            await target.edit(content=content or None, embeds=embeds, allowed_mentions=mentions)
            await ctx.send(f"Message updated: {target.jump_url}", allowed_mentions=discord.AllowedMentions.none())
    except (ValueError, UnicodeError, discord.HTTPException) as error:
        await editor_command_error(ctx, error)

