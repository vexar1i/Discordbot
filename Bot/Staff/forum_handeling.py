import re

import discord
from discord import app_commands


async def _resolve_forum(
    interaction: discord.Interaction,
    server_id: int | None,
    forum_id: int | None,
) -> discord.ForumChannel:
    target_server_id = server_id if server_id is not None else interaction.guild_id
    target_forum_id = forum_id if forum_id is not None else staff_tracking_forum_id

    if target_server_id is None:
        raise ValueError("Provide a server ID when using this command outside a server.")

    channel = await client.fetch_channel(target_forum_id)
    if not isinstance(channel, discord.ForumChannel):
        raise ValueError(f"Channel {target_forum_id} is not a forum channel.")
    if channel.guild.id != target_server_id:
        raise ValueError(
            f"Forum {target_forum_id} belongs to server {channel.guild.id}, "
            f"not the selected server {target_server_id}."
        )

    # The local test app has no Discord user (id is None), so there is nobody to check.
    if getattr(interaction.user, "id", None) is not None:
        try:
            member = await channel.guild.fetch_member(interaction.user.id)
        except (discord.NotFound, discord.Forbidden) as error:
            raise ValueError("You must be a member of the selected server to use its forum.") from error
        if not member.guild_permissions.administrator:
            raise ValueError("You must be an administrator in the selected server.")

    return channel


async def _resolve_post(
    forum: discord.ForumChannel,
    post_id: int,
) -> discord.Thread:
    post = await client.fetch_channel(post_id)
    if not isinstance(post, discord.Thread) or post.parent_id != forum.id:
        raise ValueError(f"Post {post_id} is not a post in forum {forum.id}.")
    return post


def _find_tag(forum: discord.ForumChannel, tag_name: str) -> discord.ForumTag:
    tag = discord.utils.find(
        lambda available_tag: available_tag.name.casefold() == tag_name.casefold(),
        forum.available_tags,
    )
    if tag is None:
        names = ", ".join(tag.name for tag in forum.available_tags) or "none"
        raise ValueError(f"Tag '{tag_name}' was not found. Available tags: {names}.")
    return tag


async def _report_error(interaction: discord.Interaction, error: Exception) -> None:
    await interaction.followup.send(str(error), ephemeral=True)


@client.tree.command(
    name="forum_create_post",
    description="Create a post in a forum for testing.",
    guild=GUILD_ID,
)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(
    title="Title of the new forum post",
    message="Text for the first message in the post",
    tag_name="Optional existing forum tag to apply",
    forum_id="Forum channel ID (defaults to the configured staff forum)",
    server_id="Server ID (defaults to the server where you ran this command)",
)
async def forum_create_post(
    interaction: discord.Interaction,
    title: str,
    message: str,
    tag_name: str | None = None,
    forum_id: int | None = None,
    server_id: int | None = None,
) -> None:
    await interaction.response.defer(ephemeral=True)
    try:
        forum = await _resolve_forum(interaction, server_id, forum_id)
        tags = [_find_tag(forum, tag_name)] if tag_name else []
        created = await forum.create_thread(
            name=title,
            content=message,
            applied_tags=tags,
            reason=f"Forum test post requested by {interaction.user}",
        )
        await interaction.followup.send(
            f"Created post **{title}** (`{created.thread.id}`) in forum `{forum.id}` "
            f"on server `{forum.guild.id}`.",
            ephemeral=True,
        )
    except (ValueError, discord.HTTPException) as error:
        await _report_error(interaction, error)


@client.tree.command(
    name="forum_add_tag",
    description="Add an existing tag to a forum post.",
    guild=GUILD_ID,
)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(
    post_id="ID of the forum post (thread)",
    tag_name="Name of an existing tag in the forum",
    forum_id="Forum channel ID (defaults to the configured staff forum)",
    server_id="Server ID (defaults to the server where you ran this command)",
)
async def forum_add_tag(
    interaction: discord.Interaction,
    post_id: int,
    tag_name: str,
    forum_id: int | None = None,
    server_id: int | None = None,
) -> None:
    await interaction.response.defer(ephemeral=True)
    try:
        forum = await _resolve_forum(interaction, server_id, forum_id)
        post = await _resolve_post(forum, post_id)
        tag = _find_tag(forum, tag_name)
        applied_tags = list(post.applied_tags)
        if any(applied_tag.id == tag.id for applied_tag in applied_tags):
            raise ValueError(f"Tag '{tag.name}' is already applied to post {post.id}.")
        await post.edit(applied_tags=[*applied_tags, tag])
        await interaction.followup.send(
            f"Added tag **{tag.name}** to post `{post.id}`.",
            ephemeral=True,
        )
    except (ValueError, discord.HTTPException) as error:
        await _report_error(interaction, error)


@client.tree.command(
    name="forum_remove_tag",
    description="Remove a tag from a forum post.",
    guild=GUILD_ID,
)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(
    post_id="ID of the forum post (thread)",
    tag_name="Name of the tag to remove",
    forum_id="Forum channel ID (defaults to the configured staff forum)",
    server_id="Server ID (defaults to the server where you ran this command)",
)
async def forum_remove_tag(
    interaction: discord.Interaction,
    post_id: int,
    tag_name: str,
    forum_id: int | None = None,
    server_id: int | None = None,
) -> None:
    await interaction.response.defer(ephemeral=True)
    try:
        forum = await _resolve_forum(interaction, server_id, forum_id)
        post = await _resolve_post(forum, post_id)
        tag = _find_tag(forum, tag_name)
        applied_tags = [applied_tag for applied_tag in post.applied_tags if applied_tag.id != tag.id]
        if len(applied_tags) == len(post.applied_tags):
            raise ValueError(f"Tag '{tag.name}' is not applied to post {post.id}.")
        await post.edit(applied_tags=applied_tags)
        await interaction.followup.send(
            f"Removed tag **{tag.name}** from post `{post.id}`.",
            ephemeral=True,
        )
    except (ValueError, discord.HTTPException) as error:
        await _report_error(interaction, error)


@client.tree.command(
    name="forum_send_message",
    description="Send a message in an existing forum post.",
    guild=GUILD_ID,
)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(
    post_id="ID of the forum post (thread)",
    message="Message to send in the post",
    forum_id="Forum channel ID (defaults to the configured staff forum)",
    server_id="Server ID (defaults to the server where you ran this command)",
)
async def forum_send_message(
    interaction: discord.Interaction,
    post_id: int,
    message: str,
    forum_id: int | None = None,
    server_id: int | None = None,
) -> None:
    await interaction.response.defer(ephemeral=True)
    try:
        forum = await _resolve_forum(interaction, server_id, forum_id)
        post = await _resolve_post(forum, post_id)
        await post.send(message)
        await interaction.followup.send(
            f"Sent your message in post `{post.id}`.",
            ephemeral=True,
        )
    except (ValueError, discord.HTTPException) as error:
        await _report_error(interaction, error)


# Staff actions: each one is called by a single test command in test_staff.py.
def change_user_str(user_str: str) -> str:
    return re.sub(r"[^a-z0-9-]", "", user_str.lower().replace(" ", "-"))


async def _get_staff_post(
    forum: discord.ForumChannel,
    member: discord.Member,
    create: bool,
) -> discord.Thread:
    post_name = change_user_str(member.name)
    threads = [thread for thread in await forum.guild.active_threads() if thread.parent_id == forum.id]
    threads += [thread async for thread in forum.archived_threads(limit=None)]
    post = discord.utils.find(lambda thread: thread.name == post_name, threads)
    if post is not None:
        if post.archived:
            await post.edit(archived=False)
        return post
    if not create:
        raise ValueError(f"No forum post named '{post_name}' exists for {member.mention}.")
    created = await forum.create_thread(
        name=post_name,
        content=f"Staff tracking post for {member.mention}",
        reason="Staff post created",
    )
    return created.thread


async def _send_staff_embed(
    interaction: discord.Interaction,
    member: discord.Member,
    title: str,
    fields: dict[str, str],
    color: discord.Color,
    server_id: int | None,
    forum_id: int | None,
    create: bool = False,
) -> str:
    forum = await _resolve_forum(interaction, server_id, forum_id)
    post = await _get_staff_post(forum, member, create)
    embed = discord.Embed(title=title, color=color, timestamp=discord.utils.utcnow())
    embed.add_field(name="User", value=member.mention, inline=False)
    for name, value in fields.items():
        embed.add_field(name=name, value=value, inline=False)
    embed.add_field(name="By", value=interaction.user.mention, inline=False)
    await post.send(embed=embed)
    return f"{title} logged in {post.mention}."


async def staff_recruit(
    interaction: discord.Interaction,
    member: discord.Member,
    team: discord.Role,
    server_id: int | None = None,
    forum_id: int | None = None,
) -> str:
    return await _send_staff_embed(
        interaction, member, "Recruitment", {"Team": team.mention},
        discord.Color.green(), server_id, forum_id, create=True,
    )


async def staff_promote(
    interaction: discord.Interaction,
    member: discord.Member,
    old_role: discord.Role,
    new_role: discord.Role,
    server_id: int | None = None,
    forum_id: int | None = None,
) -> str:
    return await _send_staff_embed(
        interaction, member, "Promotion",
        {"From": old_role.mention, "To": new_role.mention},
        discord.Color.blue(), server_id, forum_id,
    )


async def staff_demote(
    interaction: discord.Interaction,
    member: discord.Member,
    old_role: discord.Role,
    new_role: discord.Role,
    server_id: int | None = None,
    forum_id: int | None = None,
) -> str:
    return await _send_staff_embed(
        interaction, member, "Demotion",
        {"From": old_role.mention, "To": new_role.mention},
        discord.Color.red(), server_id, forum_id,
    )


async def staff_set_veteran(
    interaction: discord.Interaction,
    member: discord.Member,
    veteran_role: discord.Role,
    server_id: int | None = None,
    forum_id: int | None = None,
) -> str:
    return await _send_staff_embed(
        interaction, member, "Veteran",
        {"Role": veteran_role.mention},
        discord.Color.gold(), server_id, forum_id,
    )
