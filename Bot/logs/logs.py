# region unban log
@client.event
async def on_unban():
    embed = discord.Embed(
        title="User Unbanned",
        description=f"A user has been unbanned from the server.",
        color=discord.Color.green()
    )
    embed.set_thumbnail(url=f"{thumbnail}")
    chanel = client.get_channel(ban_log_channel_id) or client.get_channel(ban_log_channel_id)
    if chanel and hasattr(chanel, "send"):
        await chanel.send(embed=embed)
# --------------------------------------------------------------------------------------------
# endregion 
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
