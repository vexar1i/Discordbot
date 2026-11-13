import discord

from Bot import config


# region Staff forum tags and audit posts
class StaffForum:
    def __init__(self, client):
        self.client = client

    async def status_tag(self, forum, status):
        tag_id = config.FORUM_TAG_IDS.get(status)
        names = {name.casefold() for name in config.FORUM_TAG_NAMES[status]}
        tag = next((tag for tag in forum.available_tags if tag.id == tag_id), None) if tag_id is not None else next(
            (tag for tag in forum.available_tags if tag.name.casefold() in names), None,
        )
        if tag is None:
            if tag_id is not None:
                raise ValueError(f"The configured {status} forum tag ID was not found. Correct FORUM_TAG_IDS for this server.")
            name = config.FORUM_TAG_NAMES[status][0]
            try:
                tag = await forum.create_tag(name=name, reason=f"Create missing staff status tag: {status}")
            except discord.Forbidden as error:
                raise ValueError(f"Create the {name} tag in the staff forum, or grant the bot Manage Channels to create it.") from error
            except discord.HTTPException as error:
                raise ValueError(f"Could not create the {name} staff forum tag. Check the forum tag limit and try again.") from error
        return tag

    async def status_tags(self, forum, status, post=None):
        destination = await self.status_tag(forum, status)
        status_names = {name.casefold() for names in config.FORUM_TAG_NAMES.values() for name in names}
        status_ids = set(config.FORUM_TAG_IDS.values())
        status_ids.update(tag.id for tag in forum.available_tags if tag.name.casefold() in status_names)
        tags = [tag for tag in post.applied_tags if tag.id not in status_ids] if post is not None else []
        tags.append(destination)
        if len(tags) > 5:
            raise ValueError("The post has too many unrelated tags to apply this staff status.")
        return tags

    async def resolve(self, member):
        forum = await self.client.fetch_channel(config.staff_tracking_forum_id)
        if not isinstance(forum, discord.ForumChannel) or forum.guild.id != member.guild.id:
            raise ValueError("The configured staff forum must belong to the target member's server.")
        post = next((thread for thread in forum.threads if thread.name == str(member)), None)
        if post is None:
            async for thread in forum.archived_threads(limit=None):
                if thread.name == str(member):
                    post = thread
                    break
        if post is not None and post.archived:
            post = await post.edit(archived=False)
        return forum, post

    async def send(self, forum, post, member, embed, status=None):
        tags = await self.status_tags(forum, status, post) if status is not None else None
        if post is None:
            kwargs = {"name": str(member), "embed": embed}
            if tags is not None:
                kwargs["applied_tags"] = tags
            await forum.create_thread(**kwargs)
            return
        if tags is not None and {tag.id for tag in tags} != {tag.id for tag in post.applied_tags}:
            await post.edit(applied_tags=tags)
        await post.send(embed=embed)
# endregion

