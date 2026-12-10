# Bot Structure

This folder contains the requested modular structure.

- `bot.py` is the active entry point and loads the modular feature files.
- `bot_legacy_full.py` is the older monolithic implementation and is not loaded by the active entry point.
- Feature files are prepared in subfolders for incremental migration.

For the single, plain-language handout covering all active commands and bot features, see the [Bot Commands Guide](COMMANDS_GUIDE.md).

## Staff request claims

New Support, Something else/Other, legacy ticket, and Drive Request panels include a **Claim** button and a **Claimed by** field. Restart the bot after updating to register the persistent button handlers. Panels posted before this update are not rewritten automatically.

Ticket/contact claims use `TICKET_CHANNEL_ROLES_DEFAULT`; drive-request claims use `DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT`. Server administrators can also claim. Requesters without an eligible staff role cannot claim requests. Claiming records the staff member without changing channel access or preventing other staff from using the existing review/close actions.

Only one staff member can own a request at a time. The owner can press **Release claim**; other staff cannot take or release that claim. Ownership is stored as a `[claimed-by=USER_ID]` marker in the channel topic and is checked against Discord when the button is pressed, so it survives restarts and concurrent clicks do not overwrite another staff member's claim. Closed requests cannot be claimed. Drive accept/deny actions preserve the claim and retain the correct review/close controls.

The bot needs **Manage Channels** to update the topic, plus access to read and edit its request-panel message. Claiming never changes permission overwrites. If the panel cannot be refreshed after a claim is saved, the private response says so and the owner remains recorded in the topic.

Run the isolated claim tests without logging in to Discord:

```powershell
py -m unittest discover -s Bot/tickets -p "test_*.py" -v
```

## Ticket, drive-request, and application deletion

**Close Ticket**, **Close Application**, and the drive/event-change decision's **Close** start the 24-hour inactivity timer. **Close now**, or expiry of that timer, permanently deletes the channel instead of moving it to a closed category. New messages reset the timer; stopping auto-close leaves the channel open. Application close controls are restricted to application reviewers and administrators.

On startup, previously closed channels named `closed-ticket-*`, `closed-drive-request-*`, or `closed-application-*` are also deleted. Open channels without an active close timer and calendar event posts are not deleted by cleanup. Save important request/application history before closing. Event images sourced from uploads in a deleted event-change request can stop working; move needed images to a retained location and update the event post first.

The bot needs **Manage Channels** to delete channels. Restart the bot to apply this behavior and clean up existing closed requests.

## Discord Message Studio

Open [Message Studio](comands/custom_message/FurryServicesMessageStudio.html) directly in a browser. All message sending, loading, and editing happens in the HTML through Discord's webhook API. No web server or browser-side bot token is required. The bot only provides the staff-only permanent webhook command described below; it no longer registers message send/edit prefix commands. The editor saves its current draft in local browser storage, but never saves the webhook URL. Fonts, icons, and the sanitized Markdown preview use CDN libraries; without internet access, composition and JSON backups still work with a plain-text preview.

### Send, load, and edit through a webhook

1. In Discord, open **Server Settings > Integrations > Webhooks**, create or select a webhook for the destination channel, and copy its webhook URL. This requires Manage Webhooks permission. Paste the URL into **Webhook URL** in the editor, not into chat.
2. Compose content and up to 10 embeds. Leave **Message ID or message link** empty and press **Send message** to post directly to Discord.
3. To edit an existing webhook message, paste its message link or ID and press **Load**. The editor fetches its content and all embeds. Change the message and press **Edit message**. Setting a message link automatically switches to editing; loading first is optional, but editing without loading replaces the existing content and embed list with the current draft.
4. After a successful send, the editor fills in the new message link so subsequent submissions edit that message. Select **New message** to clear that target before posting another message.

The webhook can only load or edit messages originally sent by that same webhook. It cannot edit ordinary user messages, messages from this bot, or messages sent by a different webhook. The destination channel is determined by the webhook, not by an editable channel field.

For existing threads, enter **Thread ID**; a thread message link also supplies its thread ID automatically. For a new post in a forum/media channel, enter **New thread name** instead. A numeric message ID alone needs the thread ID when the message is inside a thread.

No bot token is needed, but the webhook URL itself contains a secret token: anyone with that URL can use the webhook. The URL stays in the current page's input, is sent only to Discord's API, and is omitted from saved drafts and exported JSON. Clear it with the disconnect button when finished. Do not share screenshots with the URL revealed. Discord's API still requires this webhook credential; a message link alone cannot authorize an edit. Load and Send/Edit report a missing webhook rather than falling back to Discord commands. Network failures are not retried automatically because retrying a send could create a duplicate message.

Discohook's right-click **Apps > Restore** feature belongs to its installed bot. This standalone webhook editor does not register a Discord context-menu command; its **Load** button provides direct restoration for messages owned by the supplied webhook.

### Permanent staff webhooks

Run `/get_webhook channel:#announcements` to get your permanent webhook for the selected text channel. If one already exists and its URL is available, the bot privately returns the same URL. Otherwise, when no webhook exists, it creates a new **Furry Services** webhook with the logo avatar. Webhooks do not expire and are never deleted automatically for being old. `/creat_temp_webhook` remains available as a compatibility alias, but also creates permanent webhooks. Fully restart the bot after updating to synchronize the command descriptions; reloading config alone is not enough.

Members can use both webhook commands if they have any role in `WEBHOOK_PERMISSIONS` **or** their user ID is in `WEBHOOK_PERMISSIONS_USER_ID`. These lists live in the active [config.py](config.py); the user-ID list is optional and can be empty. Administrator and general staff roles do not bypass the lists. Authorization is checked before creating a webhook or returning an existing URL. The sender must still be able to view and send messages in the selected channel. The bot needs **Manage Webhooks** there, plus **View Channel**, **Send Messages**, and **Embed Links** in the configured `random_log_channel_id` channel.

The webhook URL is delivered only in an ephemeral response. Creation and URL retrieval are logged in Random Logs with the requesting staff member, destination channel, webhook ID, and **Expires: Never (manual deletion only)**. Logs and records never contain the secret URL. A newly created webhook is revoked only if its creation cannot be saved or logged, before its URL is delivered. Retrieval failures never delete existing webhooks. Both command names share a one-request-per-minute cooldown per user, with at most one tracked webhook per user and channel at a time.

Run the command again for the same channel if you lose the private response. The bot checks the saved webhook against Discord and returns the existing URL when available. Confirmed-deleted records are removed and replaced, and moved webhooks no longer block their original channel. If an existing webhook's URL cannot be recovered, it is left unchanged to preserve access to its old messages; copy the URL from channel Integrations instead. Permission or network errors do not erase tracking or create a duplicate; check Manage Webhooks permission and retry instead.

Paste the returned URL into Message Studio. Staff-only creation does not make the URL itself staff-only: anyone who obtains it can use the webhook until an administrator deletes or revokes it. Keep it private. Preserve the same webhook to keep loading and editing its older messages. A replacement webhook cannot edit messages created by a deleted webhook, and deleting the webhook does not remove its posted messages.

Tracking metadata remains in `Bot/infosaves/temp_webhooks.json` for compatibility with existing installations; the filename is historical, not an expiry policy. On startup, existing records are migrated by removing their old `expires_at` fields without deleting or replacing any webhooks, including those whose old deadline has already passed. There is no cleanup timer. Already-deleted webhooks and their original message-editing access cannot be restored by this migration.

### JSON backups and editing

Select **Export JSON** to view the current message backup, then **Copy JSON** or **Download JSON**. Select **Import JSON** to restore a backup from a file, or **JSON data** to edit the payload and **Apply JSON** to load it into the composer. Backups never include the webhook URL, and exporting or importing JSON does not send anything to Discord. Existing saved drafts and JSON backups remain compatible.

Keep the permanent webhook intact for long-term message editing. Existing image URLs from Discord may expire independently of the webhook. Newly added images use publicly accessible HTTP(S) URLs, not local image uploads. Existing message attachments and interactive buttons are preserved by updates, but are not editable in this tool. Updates replace message content and the full embed list. Components V2 messages cannot be loaded as regular embed messages through the webhook editor.

The editor supports up to 10 embeds, 25 fields per embed, author/footer icons, title links, thumbnails, images, timestamps, and JSON editing. It validates Discord's text limits, including the combined 6,000-character embed budget. User/role pings are opt-in; `@everyone` and `@here` are always suppressed. Keep backups private when they contain private message content. Restart the bot after updating to stop registering the removed prefix commands.

### Appearance and custom themes

Use the sun/moon icon in the header to switch between light and dark mode. The first visit follows the browser's preferred color scheme; later visits remember your selection.

Open the palette icon (**Customize themes**) to select a saved theme or create one with **Create theme**. Name the theme, choose **Light palette** or **Dark palette**, and edit the color swatches or hex values. Changes preview immediately; **Save theme** keeps them locally, while Close or Escape discards the preview. Each theme includes both palettes, so the mode switch also works with custom themes. Up to 100 custom themes can be saved; the trash icon deletes the selected custom theme. The built-in Furry Services theme is always available.

Use **Export theme** to download a theme JSON file and **Import theme** to preview a theme from a file, then save it. Theme imports accept only named, versioned Furry Services theme files containing six-digit hex colors for both palettes, with a 16 KB file limit. Files cannot supply arbitrary CSS or scripts. Theme files are separate from message backups and contain neither message content nor webhook credentials. Appearance changes never modify embed colors or message payloads; the Discord preview follows the selected light/dark mode.

Run the isolated tests without logging the bot in:

```powershell
py -m unittest discover -s Bot/comands/custom_message -p "test_*.py" -v
```

## Private staff management panel

The real bot registers `/staff member:<member>` for the configured server. Start it from the repository root:

```powershell
py -m Bot.bot
```

Install the repository requirements and set `DISCORD_BOT_TOKEN` in the environment or in a `.env` file at the repository root or in `Bot/`.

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

Staff applicants must acknowledge the website publication notice before their private application channel is created. The notice, applicant, and UTC acceptance timestamp are stored in that channel and in `infosaves/website_acknowledgments.json`, which is excluded from Git. Keep this file private and back it up securely. Current staff and veterans without an acknowledgment of the current notice receive a single DM; delivered prompts are recorded so restarts do not resend the notice, and a new DM is only sent after the notice text changes. Staff can also use `/website_acknowledgment` in the server if DMs are closed. Existing channel-only acknowledgments are not imported, so staff must acknowledge the current notice again. Gallery photos are not covered by this acknowledgment.

If Discord rejects a website notice button interaction with error `10062`, the bot logs the interaction age and attempts to DM retry instructions without changing the saved acknowledgment. Click the button again or use `/website_acknowledgment` in the staff server. Repeated failures warrant checking bot responsiveness and Discord connectivity.

The panel is sender-only and expires after ten minutes. Actions use fresh member/slot checks and configured management roles; Administrator does not bypass staff permissions and only grants direct tag editing. Self-management is blocked. Staff bans do not ban members from Discord, and removing a staff ban does not restore roles. Audit embeds remain in the member's staff forum post.

Setting Veteran replaces each held team rank with that team's normal role, removes the generic Staff role, and applies the Veteran forum tag. Veterans remain available as normal team members but do not use staff rank slots. Their status and role IDs are stored in the guild-scoped roster, synchronized when the bot starts, and imported from existing Veteran-tagged forum posts on the first sync. Recruiting or promoting a Veteran back into active staff changes the roster and forum status to Current.

The bot maintains `infosaves/website_staff.json` for the configured server. Only staff and veterans who acknowledged the current notice are exported. Each random public identifier maps to a display name, a generic avatar, comma-separated staff rank names (excluding the generic Staff role), and a `veteran` string of `"true"` or `"false"`. The generic avatar avoids exposing Discord IDs embedded in Discord avatar URLs. The file is rebuilt on startup and updated for staff actions, member and profile changes, role renames, and departures.

### Automatic website commits

Set `WEBSITE_GITHUB_TOKEN` in the environment or your ignored `.env` file, then restart the bot. Use a fine-grained GitHub personal access token with access only to `FurryServices/FurryServices.github.io` and **Contents: Read and write** permission. The token must be permitted by the organization and allowed to commit directly to `main`; branch protection may prevent this. Do not put the token in Python configuration or commit it to Git.

After a successful startup roster sync, the bot checks the public export every 30 seconds and automatically commits changes to `website_html_code/data/staff.json` on `main`. The destination is configured by `WEBSITE_GITHUB_REPOSITORY`, `WEBSITE_GITHUB_BRANCH`, and `WEBSITE_GITHUB_PATH` in the central config. Missing credentials disable publishing with a startup warning.

Only the validated public staff export is uploaded, never acknowledgment records, acceptance timestamps, or other saved data. Unchanged data creates no commit, including after a restart. Multiple changes between checks are combined. Network, permissions, and conflicting-edit failures are logged and retried on subsequent checks using the latest local export and a freshly fetched remote file SHA. Publishing runs separately from Discord interaction callbacks and stops when the bot closes.

Publishing replaces any old Discord-ID keys and avatar URLs in the website's current staff file. Previously committed copies may remain accessible in Git history and caches; updating the current file does not erase those copies.

When active staff leave the server, the bot posts an automatic retirement in their staff forum thread, marks them Retired, and records the action in staff history. Departures missed while the bot is offline are reconciled from the saved roster at startup or the next roster sync. Failed forum posts are retried on a later sync. This requires Server Members Intent and access to the staff forum; departed veterans and non-staff members do not receive another retirement post.

`/activity` opens a private staff activity panel, like `/staff`. Choose Add, Remove, Check member, or Get activity from the action menu. Add/remove are limited to staff roles held by the selected member that the sender is allowed to promote; the amount is set from the panel. Check shows the selected member's current-month activity. Get activity lets authorized staff choose a stored month, prints the whole team including zeroes, and optionally filters to one staff rank. The optional `/activity member:<member>` argument defaults to the command sender. Activity is grouped by year, month, rank and member in `activity.json`.

## Tests

Automated tests for webhook behavior, moderation guards, and ticket claims are under their respective feature folders. Run them from the repository root with `py -m unittest discover -s <test-folder> -p "test_*.py" -v`. They use mocks and do not log in to Discord.
