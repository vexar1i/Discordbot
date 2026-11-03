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
