import discord

import Bot.config as config
from Bot.config import staff_tracking_forum_id


# region Forum Handling
# --------------------------------------------------------------------------------------------
# region change user str

def change_user_str(user_str):
    import re
    user_str_slug = re.sub(r"[^a-z0-9-]", "", user_str.lower().replace(" ", "-"))
    return user_str_slug
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Creat Post
async def create_post(user_str):
    try:
        forum_channel = client.get_channel(staff_tracking_forum_id)
        if forum_channel is None:
            print(f"Forum channel {staff_tracking_forum_id} not found.")
            return None


        await forum_channel.create_thread(name=user_str, applied_tags="Current", archived=False, reason="Initial post creation")

    except Exception as e:
        print(f"Error creating thread: {e}")
        return None
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region get post
async def get_post(user_str, type):
    """
    Cheks if posts exists and if not creates a new if its an recruit
    If non recrut and does not exist = error and returns None.
    """
    try:
        forum_channel = client.get_channel(staff_tracking_forum_id)
        if forum_channel is None:
            print(f"Forum channel {staff_tracking_forum_id} not found.")
            return None

        threads = forum_channel.threads
        for thread in threads:
            if thread.name == user_str:
                return thread
        if type == "recruit":
            return await create_post(user_str)
        else:
            print(f"Error: Thread for {user_str} does not exist and type is not recruit.")
            return None
    except Exception as e:
        print(f"Error fetching threads: {e}")
        return None
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Manuel Create Post

async def manuel_create_post(user_str):
    return await create_post(user_str)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Command for mauel creat post

@client.tree.command(name="creat_staff_member_maual", description="Creat a staff member manualy", guild=GUILD_ID)
async def creat_staff_member_maual_command(interaction: discord.Interaction, user_str: str):
    try:
        if interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("Creating", ephemeral=True)
            user_str = change_user_str(user_str)
            await manuel_create_post(user_str)
        else:
            await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
            return
    except Exception as e:
        await interaction.response.send_message(f"Error: {e}", ephemeral=True)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region Tag editing

def list_forum_tags():
    guild = client.get_guild(GUILD_ID.id if hasattr(GUILD_ID, "id") else GUILD_ID)
    if guild is None:
        print("Guild not cached yet; cannot list forum tags.")
        return []

    forum_channel = guild.get_channel(staff_tracking_forum_id)
    if forum_channel is None:
        print(f"Forum channel {staff_tracking_forum_id} not found in guild {guild.id}.")
        return []

    return [tag.name for tag in forum_channel.available_tags]
# --------------------------------------------------------------------------------------------
# region add Tag

async def add_tag(user_str, tag):
    try:
        user_str = change_user_str(user_str)
        guild = client.get_guild(GUILD_ID.id if hasattr(GUILD_ID, "id") else GUILD_ID)
        if guild is None:
            print("Guild not cached yet; cannot add forum tag.")
            return

        forum_channel = guild.get_channel(staff_tracking_forum_id)
        if forum_channel is None:
            print(f"Forum channel {staff_tracking_forum_id} not found in guild {guild.id}.")
            return

        if tag not in [t.name for t in forum_channel.available_tags]:
            print(f"Tag '{tag}' not found in forum channel {forum_channel.id}.")
            return

        post = await get_post(user_str, "tag edit")
        await post.add_tags(tag)
        
        print(f"Adding tag '{tag}' to user '{user_str}'.")
    except Exception as e:
        print(f"Error adding tag '{tag}' to user '{user_str}': {e}")

# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region remove Tag

def remove_tag(user_str, tag):
    try:
        user_str = change_user_str(user_str)
        guild = client.get_guild(GUILD_ID.id if hasattr(GUILD_ID, "id") else GUILD_ID)
        if guild is None:
            print("Guild not cached yet; cannot remove forum tag.")
            return

        forum_channel = guild.get_channel(staff_tracking_forum_id)
        if forum_channel is None:
            print(f"Forum channel {staff_tracking_forum_id} not found in guild {guild.id}.")
            return

        if tag not in [t.name for t in forum_channel.available_tags]:
            print(f"Tag '{tag}' not found in forum channel {forum_channel.id}.")
            return

        post = await get_post(user_str, "tag edit")
        await post.remove_tags(tag)
        
        print(f"Removing tag '{tag}' from user '{user_str}'.")
    except Exception as e:
        print(f"Error removing tag '{tag}' from user '{user_str}': {e}")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region 