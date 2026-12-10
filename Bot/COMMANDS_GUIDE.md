# Furry Services Bot: Staff Guide

This guide covers the bot's commands, panels, and buttons. The bot checks permissions and eligibility before carrying out staff or moderation actions. If an option is missing, you may not have permission or the action may not be available for that member.

## Basic Command

### `/ping` or `!ping`

Check whether the bot is responding. It replies with its connection latency.

## Staff Management

### `/staff member`

Use `/staff` and select a member to open a private management panel. Only you can see it. The panel closes after 10 minutes; use **Refresh** to reload the member's current roles and available actions.

Choose an action from the first menu. Select the ranks requested by the panel, enter a reason when asked, review the summary, then press the action button. For **Demote** and **Special promote**, choose the member's current rank or ranks first, then choose the destination rank or ranks. The bot hides ranks that are full or not allowed for that member. You cannot manage yourself.

| Action | What it does |
| --- | --- |
| **Recruit** | Adds the member to an eligible team they have not joined. |
| **Promote** | Moves the member to an eligible higher rank. |
| **Demote** | Replaces a selected current rank with an eligible lower rank. |
| **Special recruit** | Recruits a member using the special recruitment rules. |
| **Special promote** | Changes one or more ranks using the special promotion rules. The member can have only one management rank. |
| **Kick** | Removes one selected staff rank, or **Whole staff** to remove all staff ranks. This does not kick the member from Discord. |
| **Blacklist** | Bans the member from staff and removes their staff roles. This does not ban them from Discord. |
| **Remove blacklist** | Removes a staff blacklist. It does not automatically give staff roles back. |
| **Retire** | Removes the member's staff roles and records them as retired. |
| **Set veteran** | Removes active staff ranks and gives the member Veteran status. |
| **Add vet team** | Adds an eligible team rank to a member who is already a Veteran. |
| **Change tags** | Changes status tags on the staff tracking post. Administrator permission is required. |

Most actions require a reason. **Recruit** and **Change tags** do not. A staff blacklist is separate from a Discord ban.

### `/activity` or `/activity member`

Use `/activity` for your own panel or select a member to open their panel. Only you can see it. It closes after 10 minutes.

| Panel action | How to use it |
| --- | --- |
| **Add activity** | Select a staff rank the member holds, press **Amount**, enter 1 to 100,000, then press **Add**. |
| **Remove activity** | Select the rank and amount, then press **Remove**. The total cannot go below zero. |
| **Check member** | View the selected member's current-month activity by rank. You can check yourself; checking another member may require additional permission. |
| **Get activity** | Choose a month and optionally a rank to view team totals. This report requires activity-report permission. |
| **Close** | Close your private panel. |

You can add or remove activity only for a rank the member currently holds and that you are allowed to manage. Reports can include members with zero activity.

## Applications

Members choose a team in the **Application** menu. The bot creates a private application channel for the member and reviewers. Members can have only one open application for a position, cannot apply to a team they already belong to, and may be unable to apply when a position is full.

Reviewers use **Approve Application** or **Deny Application**. Denying opens a form that requires a reason. The bot posts the decision in the channel and leaves the application details available. **Close Application** starts a 24-hour inactivity timer; new messages reset it, and it survives restarts. Application reviewers and administrators can use **Close now** to permanently delete the channel immediately or **Stop auto-close** to leave it open. Press **Close Application** again to restart a stopped timer. Already-closed application channels are deleted on startup. Save needed application history before closing.

## Contact Us, Tickets, and Requests

The **Contact Us** menu offers **Contact support**, **Drive request**, **Suggest event change**, and **Something else**. These options create private channels for the requester and the appropriate staff. **Suggest event change** first asks the member to choose an upcoming event.

### Support and Something else

The first post contains the request details. Staff can press **Claim** to show who is handling it; that person can press **Release claim**. Claims help staff coordinate but do not prevent others from helping.

Press **Close Ticket** to start the 24-hour inactivity timer. The bot posts an embed showing when it is scheduled to close. New messages reset the timer. The timer survives a bot restart.

- **Close now** permanently deletes the ticket channel immediately.
- **Stop auto-close** leaves the ticket open and stops the timer. Press **Close Ticket** again to start it later.

When the inactivity timer expires, the ticket channel is permanently deleted. Save any needed history before closing. On startup, the bot also deletes previously closed ticket, drive-request, and application channels.

### Drive Requests

Members complete a form with the event date (`YYYY-MM-DD`), time in 24-hour format (`HH:MM`), VTC or host name, and invite message. The date must be today or later and cannot already have a calendar event. Multiple pending requests for the same date are allowed.

Drive staff can **Claim** a request, then choose **Accept Drive Request** or **Deny Drive Request**. Claiming identifies the staff member handling the request; it does not prevent another Drive staff member from reviewing it.

- **Accept** adds the event to the calendar if the date is still available.
- **Deny** records the decision without immediately closing the channel.
- After either decision, use **Close** on the decision post to start the 24-hour inactivity timer. Its embed shows the scheduled time; new messages reset it.
- **Close now** permanently deletes the request channel immediately; the timer also deletes it when it expires. **Reopen (stop auto-close)** stops the timer and leaves the request open. Calendar events are not deleted.

### Event Change Requests

Members select an upcoming event and fill in only the fields they want changed. Leave other fields blank. To add an image, upload it in the request channel after submitting the form. Image-only requests can be submitted with the fields blank, followed by the upload.

Drive staff can claim the request, then press **Apply Event Changes** or **Reject Event Change**. Applying updates the event post and upcoming-events list; a new date is applied only if it is not already booked. The request post keeps its details and the bot posts a separate decision embed.

Pending requests have **Apply Event Changes** and **Reject Event Change**; there is no close button at this stage. After applying or rejecting, press **Close** on the decision post to start the 24-hour inactivity timer. New messages reset it. **Close now** permanently deletes the request channel immediately; the timer also deletes it when it expires. **Reopen (stop auto-close)** leaves the request channel open and stops the timer.

The event post displays uploaded images from the original request channel. Deleting the request channel can break those images; copy any needed images to a retained location and update the event post before closing.

## Moderation

Moderation commands require the configured moderator permissions or Administrator permission. The bot prevents self-targeting and actions against the server owner or staff of equal or higher rank. Successful actions are recorded in the moderation logs.

| Command | What it does and what to enter |
| --- | --- |
| `/warn_user user reason` | Records a numbered warning. A reason is required. |
| `/remove_warn user warn_number` | Marks the specified warning as removed. Enter the number shown in the warning log; the log entry remains for history. |
| `/timeout_user user duration reason` | Prevents a member from chatting for a set time. Use a number plus `s`, `m`, `h`, or `d`, such as `30m` or `2h`. Reason is optional. |
| `/remove_timeout user reason` | Removes a member's timeout. Reason is optional. |
| `/kick_user user reason` | Removes a member from the server. They can rejoin with an invite. Reason is optional. |
| `/ban_user user reason` | Bans a member from the server. The ban log has an **Unban User** button for authorized staff. Reason is optional. |
| `/temp_ban_user user duration reason` | Temporarily bans a member, then unbans them when the time ends. Use `s`, `m`, `h`, or `d`; the maximum is 14 days. Reason is optional. |
| `/purge_messages message_id channel only_user include_bot_messages cancel_filter` | Deletes messages after the specified message or link. The starting message is kept. All filters except the starting message are optional. |

For `/purge_messages`, **channel** defaults to the current channel; **only_user** limits deletion to one member; **include_bot_messages** includes this bot's messages; **cancel_filter** includes messages from roles normally skipped and is Administrator-only. Moderators with restricted purge access can delete only messages from the last 24 hours. Deleted messages cannot be restored.

## Events and Pictures

### `/add_our_event`

Authorized event staff can add a VTC-hosted event. Enter a future date, 24-hour time, host/VTC name, and invite message. The bot checks that the date is available before posting it.

### `/get_potm`

Authorized staff can calculate and post Picture of the Month results. Members submit pictures in the POTM channel. The bot adds thumbs-up and thumbs-down reactions. Results are ranked by the most thumbs-up, then the fewest thumbs-down. The bot posts the top eligible score tiers, within the configured picture limit, and adds a crown to the top-ranked pictures. Results use the reactions present when the command is run. Optionally enter a month in `YYYY-MM` format, such as `/get_potm month:2026-01`, to run results for an earlier month; if omitted, the current month is used.

## Webhook for Message Studio

### `/get_webhook channel` or `/creat_temp_webhook channel`

Authorized staff can retrieve or create the permanent Furry Services webhook for a channel. The URL is sent privately. The older command name works as an alias. There is a one-request-per-minute cooldown for each staff member.

Keep the URL private: anyone with it can post through the webhook. Keep using the same webhook to edit its older messages. If it is deleted, a replacement webhook cannot edit those messages.

## Administrator Setup and Bot Controls

Run setup commands in the channel where the messages should appear. These commands require Administrator permission.

| Command | What it does |
| --- | --- |
| `/setup_rules` | Posts the rules and adds **Verify** to the final rules post. |
| `/refresh_rules` | Replaces the bot's rules posts in the current channel with the current rules. |
| `/setup_application` | Posts the application menu and position openings. |
| `/setup_selfroles` | Posts the configured self-role menus. |
| `/setup_contact_us` | Posts the Contact Us menu. |
| `/reload_config` | Reloads the bot's settings. Use it after an approved settings change. |
| `/restart_bot` | Restarts the bot. Use it only when needed; active interactions may be interrupted. |
| `/test_error_log` | Sends a test error notice to the configured error-report recipient. Use only to test error reporting. |

## Other Buttons and Automatic Features

- **Verify** on the final rules post assigns the verified role. Contact an administrator if it fails.
- Self-role buttons add or remove the displayed role. Press a button again to remove a role you selected.
- Members applying through the application menu receive a private channel; reviewers can approve, deny with a reason, and close it.
- Staff can claim and release claims on tickets and Drive requests. Claims are shown on the request post.
- Temporary bans end automatically, and the bot checks their end times when it starts.
- Application openings refresh automatically while the bot is running.
- Past events are archived and the upcoming-events list is refreshed daily.
- Picture posts in the POTM channel receive reaction buttons automatically.
- Unexpected command failures are sent to the configured error-report recipient. Normal permission denials are not errors.

## Quick Reminders

- Commands are used in the server. Some replies, including staff panels and moderation confirmations, are private to the person who ran the command.
- Follow the prompts and review the selected member, action, and reason before confirming.
- Keep application, ticket, and request details in their private channels.
- Never share a webhook URL publicly.