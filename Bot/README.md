# Bot Structure

This folder contains the requested modular structure.

- The active runnable code is currently in `Bot/bot.py`.
- `main.py` is now a small launcher that calls `Bot.bot.run()`.
- Feature files are prepared in subfolders for incremental migration.

## Discord Message Studio

Open [Message Studio](comands/custom_message/message_editor.html) directly in a browser. All message sending, loading, and editing happens in the HTML through Discord's webhook API. No web server or browser-side bot token is required. The bot only provides the staff-only temporary webhook command described below; it no longer registers message send/edit prefix commands. The editor saves its current draft in local browser storage, but never saves the webhook URL. Fonts, icons, and the sanitized Markdown preview use CDN libraries; without internet access, composition and JSON backups still work with a plain-text preview.

### Send, load, and edit through a webhook

1. In Discord, open **Server Settings > Integrations > Webhooks**, create or select a webhook for the destination channel, and copy its webhook URL. This requires Manage Webhooks permission. Paste the URL into **Webhook URL** in the editor, not into chat.
2. Compose content and up to 10 embeds. Leave **Message ID or message link** empty and press **Send message** to post directly to Discord.
3. To edit an existing webhook message, paste its message link or ID and press **Load**. The editor fetches its content and all embeds. Change the message and press **Edit message**. Setting a message link automatically switches to editing; loading first is optional, but editing without loading replaces the existing content and embed list with the current draft.
4. After a successful send, the editor fills in the new message link so subsequent submissions edit that message. Select **New message** to clear that target before posting another message.

The webhook can only load or edit messages originally sent by that same webhook. It cannot edit ordinary user messages, messages from this bot, or messages sent by a different webhook. The destination channel is determined by the webhook, not by an editable channel field.

For existing threads, enter **Thread ID**; a thread message link also supplies its thread ID automatically. For a new post in a forum/media channel, enter **New thread name** instead. A numeric message ID alone needs the thread ID when the message is inside a thread.

No bot token is needed, but the webhook URL itself contains a secret token: anyone with that URL can use the webhook. The URL stays in the current page's input, is sent only to Discord's API, and is omitted from saved drafts and exported JSON. Clear it with the disconnect button when finished. Do not share screenshots with the URL revealed. Discord's API still requires this webhook credential; a message link alone cannot authorize an edit. Load and Send/Edit report a missing webhook rather than falling back to Discord commands. Network failures are not retried automatically because retrying a send could create a duplicate message.

Discohook's right-click **Apps > Restore** feature belongs to its installed bot. This standalone webhook editor does not register a Discord context-menu command; its **Load** button provides direct restoration for messages owned by the supplied webhook.

### Temporary staff webhooks

Run `/creat_temp_webhook channel:#announcements` to create a webhook for the selected text channel with a one-hour lifetime. The command name intentionally matches `creat_temp_webhook`. Restart the bot to register and synchronize the new slash command.

Only members with the configured `STAFF_ROLE_ID` or a rank in `ROLE_HIERARCHY` can use this command; Administrator alone does not bypass this staff-role requirement. The sender must be able to view and send messages in the selected channel. The bot needs **Manage Webhooks** there, plus **View Channel**, **Send Messages**, and **Embed Links** in the configured `random_log_channel_id` channel.

The webhook URL is delivered only in an ephemeral response. Creation and expiry are logged in Random Logs with the requesting staff member, destination channel, webhook ID, and expiry time. Logs and expiry records never contain the secret URL. Creation is rolled back if its expiry cannot be saved or its creation cannot be logged. Requests are limited to one per minute per user, with at most one tracked webhook per user and channel at a time.

Paste the returned URL into Message Studio. Staff-only creation does not make the URL itself staff-only: anyone who obtains it can use the webhook until it is deleted. Keep it private. When the webhook expires, messages already posted remain in Discord, but that webhook can no longer load, send, or edit messages. Export a JSON backup before expiry if needed.

Expiry metadata is saved under `Bot/infosaves/temp_webhooks.json`. Cleanup checks every 15 seconds while the bot is online, resumes after restarts, and retries failed deletions. If the bot is offline at expiry, deletion is delayed until it comes back. Discord has no built-in timed webhook expiry, so the bot must retain permission to delete the webhook; administrators can revoke it manually under the channel's Integrations settings if necessary.

### JSON backups and editing

Select **Export JSON** to view the current message backup, then **Copy JSON** or **Download JSON**. Select **Import JSON** to restore a backup from a file, or **JSON data** to edit the payload and **Apply JSON** to load it into the composer. Backups never include the webhook URL, and exporting or importing JSON does not send anything to Discord. Existing saved drafts and JSON backups remain compatible.

A temporary webhook cannot be used after it is deleted, and a replacement webhook cannot edit its old messages. For long-term message editing, use a persistent webhook. Existing image URLs from Discord may expire. Newly added images use publicly accessible HTTP(S) URLs, not local image uploads. Existing message attachments and interactive buttons are preserved by updates, but are not editable in this tool. Updates replace message content and the full embed list. Components V2 messages cannot be loaded as regular embed messages through the webhook editor.

The editor supports up to 10 embeds, 25 fields per embed, author/footer icons, title links, thumbnails, images, timestamps, and JSON editing. It validates Discord's text limits, including the combined 6,000-character embed budget. User/role pings are opt-in; `@everyone` and `@here` are always suppressed. Keep backups private when they contain private message content. Restart the bot after updating to stop registering the removed prefix commands.

Run the isolated tests without logging the bot in:

```powershell
py -m unittest discover -s Bot/comands/custom_message -p "test_*.py" -v
```

## Private staff management panel

The real bot registers `/staff member:<member>` for the production server. Start it from the repository root:

```powershell
py -m Bot.bot
```

Set `DISCORD_BOT_TOKEN` in the environment or `.env`, and install the repository requirements. No testing bot or local window is needed for production.

All production settings live in [config.py](config.py). Its **Staff management** region contains permissions, recruitment/promotion/demotion requirements, special-action rules, forum tag names/optional IDs, and the staff-record path. Existing role IDs, slot limits, guild ID and staff forum ID remain in the same file. The staff package has no separate config file.

Implementation files in [Staff/management](Staff/management) are separated by responsibility:

- `commands.py`: production slash-command registration.
- `panel.py`: private Discord controls and reason modal.
- `policy.py`: permissions and rank eligibility.
- `service.py`: validated role changes and audit entries.
- `forum.py`: forum posts and status tags.
- `records.py`: persistent staff bans, guild-scoped current rosters, and append-only rank-change history in `infosaves/staff.json`.
- `activity/commands.py`: manually managed monthly activity by member and staff rank in `infosaves/activity.json`.

Enable **Server Members Intent** in the Developer Portal and include the `applications.commands` installation scope. The bot needs Manage Roles, a role above every rank it manages, and access to create/send/edit staff forum posts and tags. Configure the forum tags **Current**, **Kicked**, **Blacklist** (or **Banned**), **Retired** and **Veteran**; aliases and explicit tag ID overrides are editable in the central config.

The panel is sender-only and expires after ten minutes. Actions use fresh member/slot checks and configured management roles; Administrator does not bypass staff permissions and only grants direct tag editing. Self-management is blocked. Staff bans do not ban members from Discord, and removing a staff ban does not restore roles. Audit embeds remain in the member's staff forum post.

Setting Veteran replaces each held team rank with that team's normal role, removes the generic Staff role, and applies the Veteran forum tag. Veterans remain available as normal team members but do not use staff rank slots. Their status and role IDs are stored in the guild-scoped roster, synchronized when the bot starts, and imported from existing Veteran-tagged forum posts on the first sync. Recruiting or promoting a Veteran back into active staff changes the roster and forum status to Current.

`/activity` opens a private staff activity panel, like `/staff`. Choose Add, Remove, Check member, or Get activity from the action menu. Add/remove are limited to staff roles held by the selected member that the sender is allowed to promote; the amount is set from the panel. Check shows the selected member's current-month activity. Get activity lets authorized staff choose a stored month, prints the whole team including zeroes, and optionally filters to one staff rank. The optional `/activity member:<member>` argument defaults to the command sender. Activity is grouped by year, month, rank and member in `activity.json`.

## Standalone Staff Testing Tool

The standalone staff tool registers `/staff member:<member>` in its configured server on startup. It opens an ephemeral panel visible only to the command sender, with the same staff actions as the local window. Rank choices and execution use the sender's actual roles, the configured requirements, member eligibility, staff bans, and slot limits. Special promotion and demotion support multiple destination ranks; demotion also permits no replacement.

Run without opening the local window:

```powershell
py Bot\Staff\test_staff.py --discord-only
```

Running without `--discord-only` retains the local window and also registers `/staff`. Enable **Server Members Intent** in the Discord Developer Portal, and ensure the bot installation includes the `applications.commands` scope. The bot needs access to manage the configured roles and staff forum posts.

Choose an action and ranks, enter a reason where required, then use the action button to apply it. Choices refresh on interaction and are revalidated immediately before execution. The private panel expires after ten minutes; staff audit embeds still go to the member's staff forum post. The panel does not bypass the configured staff permissions, even for Discord administrators.
