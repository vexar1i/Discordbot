from datetime import datetime, timezone


# region Pic of the month system
# region auto add emojy on message send in 
@client.event
async def on_message(message):
    if message.author == client.user:
        return  # Ignore messages from the bot itself
    
    # cheing if pic of the month chanel
    if message.channel.id == pic_of_the_month_channel_id:
        # cheing if message hase an attachment
        if message.attachments:
            # adding reaction to the message
            try:
                await message.add_reaction("👍")
                await message.add_reaction("👎")
            except Exception as e:
                print(f"Failed to add reactions to message {message.id} in pic of the month channel. Error: {str(e)}")
    
    # Process text commands (like !send_message)
    await client.process_commands(message)
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
# region getting the top pics of the month and posting them in the chanel with the crown reaction for the winner
@client.tree.command(name="get_potm", description=f"Gets picture of the month based on tiers max {max_pic_of_the_month} pics", guild=GUILD_ID)
@app_commands.describe(month="Month to calculate in YYYY-MM format; defaults to the current month")
async def get_top_pics(interaction: discord.Interaction, month: str | None = None):
    async def send_ephemeral(content: str):
        if interaction.response.is_done():
            await interaction.followup.send(content, ephemeral=True)
        else:
            await interaction.response.send_message(content, ephemeral=True)

    try:
        if not (interaction.user.guild_permissions.administrator or any(role.id in HEAD_ROLES_PLUSS_IDS for role in interaction.user.roles if role.id is not None)):
            await send_ephemeral("You do not have permission to use this command.")
            return

        if month is None:
            selected_month = time.strftime("%Y-%m", time.localtime())
        else:
            try:
                parsed_month = datetime.strptime(month, "%Y-%m")
                if parsed_month.strftime("%Y-%m") != month:
                    raise ValueError
            except ValueError:
                await send_ephemeral("Month must be in YYYY-MM format, for example 2026-01.")
                return
            selected_month = month

        year, month_number = (int(value) for value in selected_month.split("-"))
        start_date = datetime(year, month_number, 1, tzinfo=timezone.utc)
        if month_number == 12:
            end_date = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
        else:
            end_date = datetime(year, month_number + 1, 1, tzinfo=timezone.utc)

        # Defer immediately so long processing does not expire the interaction token.
        await interaction.response.defer(ephemeral=True)

        channel = client.get_channel(pic_of_the_month_channel_id)
        if channel and hasattr(channel, "history"):
            messages = []
            async for message in channel.history(limit=None, after=start_date, before=end_date):
                if message.attachments:
                    # Remove any previous bot crown reaction before recalculating winners.
                    crown_removed = False
                    for reaction in message.reactions:
                        if str(reaction.emoji) == "👑" and reaction.me and client.user is not None:
                            try:
                                await reaction.remove(client.user)
                                crown_removed = True
                            except Exception as e:
                                print(f"Failed to remove crown reaction from message {message.id}. Error: {str(e)}")
                            break

                    if crown_removed:
                        # Refresh reaction cache after crown removal so score reads are up to date.
                        try:
                            message = await channel.fetch_message(message.id)
                        except Exception:
                            pass

                    thumbs_up = 0
                    thumbs_down = 0
                    for reaction in message.reactions:
                        if str(reaction.emoji) == "👍":
                            thumbs_up = reaction.count - 1 if reaction.me else reaction.count
                        elif str(reaction.emoji) == "👎":
                            thumbs_down = reaction.count - 1 if reaction.me else reaction.count
                    messages.append((message, thumbs_up, thumbs_down))

            if not messages:
                await interaction.followup.send(
                    f"No pictures found for {selected_month} in the configured channel.",
                    ephemeral=True,
                )
                return

            chanel = interaction.channel
            # sorting by the most thumbs up and least thumbs down
            messages.sort(key=lambda x: (x[1], -x[2]), reverse=True)

            # Tier 1 always included in full (all entries sharing the best score)
            best_score = (messages[0][1], -messages[0][2])
            top_messages = [m for m in messages if (m[1], -m[2]) == best_score]

            # Add tier 2 only if it won't push the total over max_pic_of_the_month
            tier2_candidates = [m for m in messages if (m[1], -m[2]) != best_score]
            if tier2_candidates:
                tier2_score = (tier2_candidates[0][1], -tier2_candidates[0][2])
                tier2 = [m for m in tier2_candidates if (m[1], -m[2]) == tier2_score]
                if len(top_messages) + len(tier2) <= max_pic_of_the_month:
                    top_messages.extend(tier2)

                    # Add tier 3 only if it won't push the total over max_pic_of_the_month
                    tier3_candidates = [m for m in tier2_candidates if (m[1], -m[2]) != tier2_score]
                    if tier3_candidates:
                        tier3_score = (tier3_candidates[0][1], -tier3_candidates[0][2])
                        tier3 = [m for m in tier3_candidates if (m[1], -m[2]) == tier3_score]
                        if len(top_messages) + len(tier3) <= max_pic_of_the_month:
                            top_messages.extend(tier3)

                        else:
                            print(f"Tier 3 was not included because it would exceed the max of {max_pic_of_the_month} pics by {len(top_messages) + len(tier3) - max_pic_of_the_month}")

                else:
                    print(f"Tier 2 was not included because it would exceed the max of {max_pic_of_the_month} pics by {len(top_messages) + len(tier2) - max_pic_of_the_month}")

            embed = discord.Embed(
                title=f"Top Pics of {selected_month}",
                description=f"Here are the top pics of {selected_month} based on reactions:",
            )
            embed.set_thumbnail(url=f"{thumbnail}")
            await chanel.send(embed=embed)
            # add the ranked pictures as embeds
            previous_score = None
            current_rank = 0
            score_counts = {}
            for _, up_votes, down_votes in top_messages:
                score_key = (up_votes, -down_votes)
                score_counts[score_key] = score_counts.get(score_key, 0) + 1
            for i, (message, thumbs_up, thumbs_down) in enumerate(top_messages, start=1):
                score = (thumbs_up, -thumbs_down)
                if score != previous_score:
                    current_rank += 1
                    previous_score = score

                rank_title = f"Rank {current_rank}"
                if score_counts.get(score, 0) > 1:
                    rank_title = f"Rank {current_rank} (Tie)"

                if score == best_score and len(message.attachments) > 1:
                    attachment_url = random.choice(message.attachments).url
                else:
                    attachment_url = message.attachments[0].url
                embed = discord.Embed(
                    title=rank_title,
                    description=(
                        f"Submitted by: {message.author.mention}\n"
                        f"👍 {thumbs_up} | 👎 {thumbs_down}\n"
                        f"[View Original Message]({message.jump_url})"
                    )
                )
                embed.set_image(url=attachment_url)
                embed.set_thumbnail(url=f"{thumbnail}")
                await chanel.send(embed=embed)
                if score == best_score:
                    try:
                        await message.add_reaction("👑")
                    except Exception as e:
                        print(f"Failed to add crown reaction to message {message.id}. Error: {str(e)}")

            await interaction.followup.send("Top pics posted.", ephemeral=True)
        else:
            await interaction.followup.send("Pic of the month channel was not found.", ephemeral=True)
    except Exception as e:
        await send_ephemeral(f"An error occurred while fetching top pics: {str(e)}")
# --------------------------------------------------------------------------------------------
# endregion
# --------------------------------------------------------------------------------------------
