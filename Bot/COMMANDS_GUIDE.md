# Furry Services Bot Guide

A single handout explaining the bot's commands, buttons, and automatic features for members, staff, and administrators.

## Members

### `/ping` or `!ping`

Check whether the bot is responding. It replies with its connection latency.

### Rules and verification

Read the rules messages, then press **Verify** on the last rules message to receive the verified role. If verification fails, contact an administrator.

### Self-roles

Press a button in the self-role messages to add that role. Press it again to remove the role. These roles let you choose the options shown in the self-role menus.

### Applications

Choose a team from the dropdown in the Applications message: Discord Mod, Event Team, Drive Mod, Tracker Manager, Recruiter, Website Team, or Media Team. The bot opens a private application channel for you and the reviewers.

Use the application channel to submit your information. You can have only one open application for a position, cannot apply to a team you already belong to, and may need to wait if that position has no openings. Reviewers approve or deny applications; a denial includes a reason.

## Moderation

Moderation commands are for authorized moderators and administrators. The bot prevents self-targeting and restricts actions against the server owner and staff of equal or higher rank. Successful actions are posted to the moderation logs.

| Command | What it does | Important to know |
| --- | --- | --- |
| `/warn_user user reason` | Records a warning for a member. | A reason is required. Warnings are numbered in the warning log. |
| `/remove_warn user warn_number` | Marks a warning as removed. | Enter the warning number shown in the warning log. The log entry remains for history. |
| `/timeout_user user duration reason` | Temporarily prevents a member from chatting. | Use a number followed by `s`, `m`, `h`, or `d`, such as `30m` or `2h`. The reason is optional. |
| `/remove_timeout user reason` | Removes a member's timeout. | The reason is optional. |
| `/kick_user user reason` | Removes a member from the server. | They can rejoin if they have an invite. The reason is optional. |
| `/ban_user user reason` | Bans a member from the server. | The reason is optional. The ban-log message has an **Unban User** button for authorized staff. |
| `/temp_ban_user user duration reason` | Bans a member temporarily, then unbans them when the duration ends. | Use `s`, `m`, `h`, or `d`; the maximum is 14 days. The reason is optional. |
| `/purge_messages message_id channel only_user include_bot_messages cancel_filter` | Deletes matching messages after the specified message in a text channel. | The specified message is kept. Channel and filters are optional. Restricted moderators can only delete messages from the last day. Only administrators can use `cancel_filter`. Deleted messages cannot be restored. |

## Staff tools

### `/staff member`

Run `/staff member:@member` to open a private management panel for another member. Only you can see your panel. It expires after 10 minutes; press **Refresh** if the member's roles or available positions may have changed.

Choose an action and the ranks offered by the panel. For **Demote** and **Special promote**, select the current rank or ranks first, then the destination rank or ranks. Enter a reason when the panel asks, review your selections, and press the action button. You cannot manage yourself. Full or otherwise ineligible ranks are not offered.

Actions may include recruiting, promoting, demoting, special recruitment or promotion, removing staff ranks, staff blacklisting, removing a staff blacklist, retirement, Veteran status, adding a Veteran to a team, and changing forum tags. A staff blacklist does not ban someone from Discord. A staff kick removes their staff roles, not their server membership. Direct forum-tag changes require Administrator permission.

### `/activity member`

Run `/activity` for your own activity panel or `/activity member:@member` to select someone else. The panel is private to you and expires after 10 minutes.

- **Add activity**: select a staff rank the member currently holds, choose **Amount**, enter a positive number, and press **Add**.
- **Remove activity**: select the rank and amount, then press **Remove**. The total cannot go below zero.
- **Check member**: view current-month activity by staff rank. You can check yourself; checking another member may require additional staff permission.
- **Get activity**: select a month and optionally a rank to view team totals, including members with zero activity. This report may require additional staff permission.

Add and Remove change the current month's total. You can only change activity for a rank the member holds and that you are allowed to manage. Amounts must be between 1 and 100,000. Press **Close** when finished.

## Contact Us, tickets, and Drive Requests

The Contact Us menu has **Contact support**, **Drive request**, **Suggest event change**, and **Something else** buttons. These options open private channels for the requester and the relevant staff team, except that **Suggest event change** first asks you to select an upcoming event.

### Support and Something else

The opening post shows who requested help. Staff can press **Claim** to show who is handling the request; the claimant can press **Release claim**. A claim helps coordinate responses but does not stop other staff from helping.

To finish a Support or Something else ticket, press **Close Ticket**, then **Confirm Close**. The requester can no longer reply, and the channel history remains available to staff.

### Drive Request

Complete the form with:

- Event date as `YYYY-MM-DD`. The date must be today or later.
- Event time in 24-hour `HH:MM` format.
- VTC or host name.
- Invite message.

If the date is already booked or another request is pending for that day, choose a different date and try again.

Drive staff can claim the request, then press **Accept Drive Request** or **Deny Drive Request**. Claiming shows who is handling it but does not prevent other Drive staff from reviewing it.

- **Accept** adds the event to the events calendar if the date is still available. The request stays open until someone presses **Close Drive Request**.
- **Deny** marks the request denied and closes it immediately; no separate close step is needed.
- The requester or Drive staff can press **Close Drive Request** on an open request.

### Suggest event change

Select an upcoming event, then fill in any fields you want changed. Leave the other fields blank. The bot opens a private request channel for the requester and Drive staff. To add an image to the event, upload it in that channel; for an image-only request, submit the form with all fields blank and then upload the image.

Drive staff can claim the request, then press **Apply Event Changes** or **Reject Event Change**. Applying updates the event post and upcoming-events list; a new date is applied only if it is not already booked. The bot displays the requester's latest upload alongside any existing event pictures. Keep the original upload in the closed request channel, because the event post displays the image from that upload.

The requester or Drive staff can press **Close Event Change Request** on a pending request to close it without applying any changes.

## Events and Picture of the Month

### `/add_our_event`

Authorized event staff can use this command to add a VTC-hosted event. Complete the form with a future date, time, host/VTC name, and invite message. Check the calendar before submitting; the bot will not add an event on a day that is already booked.

### `/get_potm`

Authorized staff can post the Picture of the Month results. Members submit pictures in the POTM channel. The bot adds 👍 and 👎 reactions to picture posts. Results are ranked by positive reactions, with fewer negative reactions used as the tiebreaker. The bot posts the highest eligible tiers and adds a crown to the top-ranked posts. Results reflect the reactions present when the command is run.

## Permanent webhook for Message Studio

### `/get_webhook channel`

Authorized staff can get or create a permanent Furry Services webhook for a channel. The URL is sent privately. `/creat_temp_webhook` is an older alias that does the same thing.

Keep the URL secret: anyone who has it can post through the webhook. Keep using the same webhook to edit its older messages. If it is deleted, a replacement webhook cannot edit those messages.

## Administrator commands

Setup commands post messages in the channel where they are run, so run each one in its intended channel.

| Command | What it does |
| --- | --- |
| `/setup_rules` | Posts the server rules and Verify button. |
| `/refresh_rules` | Refreshes the rules messages in the current channel. |
| `/setup_application` | Posts the application menu and current position openings. |
| `/setup_selfroles` | Posts the self-role menus. |
| `/setup_contact_us` | Posts the Contact Us menu. |
| `/reload_config` | Reloads the bot's settings. |
| `/restart_bot` | Restarts the bot. |
| `/test_error_log` | Sends a test error notice to the person who receives bot error reports. Use it only to check error reporting. |

## Automatic features

- New members receive a welcome message and verification instructions.
- The Verify button assigns the verified role.
- Self-role buttons let members add or remove the displayed roles.
- Picture posts in the POTM channel receive 👍 and 👎 reactions.
- Temporary bans end automatically. The bot also checks their end times when it starts.
- Application openings refresh automatically while the bot is running.
- Past events are archived and the upcoming-events list is refreshed daily.
- Unexpected command failures are sent to the bot's error-report recipient. Expected permission denials and cooldowns are not treated as crashes.

## Remember

- Commands are used in the server, not in direct messages, unless a command explicitly replies privately.
- Follow the options and prompts shown by the bot. It checks permissions and eligibility before applying staff or moderation actions.
- Run `/setup_contact_us` again to post the updated Contact Us menu with **Suggest event change**.
- Keep member and request details inside their private channels.
- Never share a webhook URL publicly.