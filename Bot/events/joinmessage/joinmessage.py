# region Events and other event related logic
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region join event
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# region Join message
@client.event
async def on_member_join(member):
    print(f'{member} has joined the server.')
    channel = client.get_channel(welcome_channel_id)
    embed = discord.Embed(
        title="Welcome", 
        description=welcome_message.format(member=member),
        color=discord.Color.green()
        )
    embed.add_field(
        name= "Information for you",
        value=extra_info_welcome,
        inline=False
          )
    embed.set_thumbnail(url=f"{thumbnail}")
    if channel and hasattr(channel, "send"):
        await channel.send(embed=embed)

    if driver_role_id is not None:
        role = member.guild.get_role(driver_role_id)
        if role is None:
            print(f"Default driver role {driver_role_id} not found.")
            return

        # Retry transient API failures (e.g. 503) a few times on join.
        for attempt in range(1, 4):
            try:
                await member.add_roles(role, reason="Auto-assign default driver role on join")
                break
            except discord.errors.Forbidden:
                print("Missing permissions to assign default driver role.")
                break
            except discord.errors.HTTPException as e:
                if getattr(e, "status", None) in {500, 502, 503, 504} and attempt < 3:
                    await asyncio.sleep(attempt * 2)
                    continue
                print(f"Failed to assign default driver role to {member}. Error: {e}")
                break
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------
