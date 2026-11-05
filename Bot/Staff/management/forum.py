import discord

from Bot import config


class StaffForum:
    def __init__(self, client):
        self.client = client

    def status_tag(self, forum, status):
        tag_id = config.FORUM_TAG_IDS.get(status)
        names = {name.casefold() for name in config.FORUM_TAG_NAMES[status]}
        tag = next((tag for tag in forum.available_tags if tag.id == tag_id), None) if tag_id is not None else next(
            (tag for tag in forum.available_tags if tag.name.casefold() in names), None,
        )
        if tag is None:
            raise ValueError(f"Create the {status} tag in the production staff forum, or configure FORUM_TAG_IDS/FORUM_TAG_NAMES.")
        return tag

    def status_tags(self, forum, status, post=None):
        destination = self.status_tag(forum, status)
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
        tags = self.status_tags(forum, status, post) if status is not None else None
        if post is None:
            kwargs = {"name": str(member), "embed": embed}
            if tags is not None:
                kwargs["applied_tags"] = tags
            await forum.create_thread(**kwargs)
            return
        if tags is not None and {tag.id for tag in tags} != {tag.id for tag in post.applied_tags}:
            await post.edit(applied_tags=tags)
        await post.send(embed=embed)

