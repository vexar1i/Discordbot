# Bot Structure

This folder contains the requested modular structure.

- The active runnable code is currently in `Bot/bot.py`.
- `main.py` is now a small launcher that calls `Bot.bot.run()`.
- Feature files are prepared in subfolders for incremental migration.

## Forum testing commands

Administrators can use these guild slash commands to test the staff forum:

- `/forum_create_post` creates a post with a title and first message. An existing tag can optionally be applied.
- `/forum_add_tag` and `/forum_remove_tag` edit a post's tags.
- `/forum_send_message` sends a message to an existing post.

The tag and message commands take the forum post's thread ID as `post_id`. Each command accepts optional `server_id` and `forum_id` values; omitted values use the server where the command was run and the configured `staff_tracking_forum_id`, respectively. To target a different server, the command user must also be an administrator there, and the bot must have access to the selected forum.

## Private staff management panel

The standalone staff tool registers `/staff member:<member>` in its configured server on startup. It opens an ephemeral panel visible only to the command sender, with the same staff actions as the local window. Rank choices and execution use the sender's actual roles, the configured requirements, member eligibility, staff bans, and slot limits. Special promotion and demotion support multiple destination ranks; demotion also permits no replacement.

Run without opening the local window:

```powershell
py Bot\Staff\test_staff.py --discord-only
```

Running without `--discord-only` retains the local window and also registers `/staff`. Enable **Server Members Intent** in the Discord Developer Portal, and ensure the bot installation includes the `applications.commands` scope. The bot needs access to manage the configured roles and staff forum posts.

Choose an action and ranks, enter a reason where required, then use the action button to apply it. Choices refresh on interaction and are revalidated immediately before execution. The private panel expires after ten minutes; staff audit embeds still go to the member's staff forum post. The panel does not bypass the configured staff permissions, even for Discord administrators.
