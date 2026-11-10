# Staff and Contact Guide

This guide covers `/staff`, `/activity`, and the Contact Us workflows for Support, Something else, and Drive Request.

## `/staff`

Use `/staff member:@member` in the configured production server. The bot opens a private panel visible only to the person who ran the command. The target must be another server member. The panel expires after 10 minutes; use **Refresh** to reload current roles, slot counts, and staff status, or run the command again for a new panel.

Choose an action from the dropdown. The panel shows only actions and rank selections that appear eligible for that target. Available actions are:

- **Recruit**: add a member to an eligible staff rank in a team they have not joined.
- **Promote**: change a member to a rank allowed by the configured promotion requirements.
- **Demote**: select the member's current rank and an eligible lower rank, or no replacement where allowed.
- **Special recruit** and **Special promote**: use the configured exception paths. Special promotions can involve multiple previous/destination ranks, but must follow the configured team and management-rank rules.
- **Kick**: remove one held staff rank or **Whole staff**. The member remains in the server.
- **Blacklist**: ban a member from staff, not from Discord.
- **Remove blacklist**: remove an existing staff blacklist. Only the configured management roles can do this.
- **Retire**: remove active staff ranks and set the forum status to Retired.
- **Set veteran**: remove active staff ranks and assign the Veteran role/status. Veterans do not occupy active staff slots.
- **Add vet team**: assign an eligible normal team rank to a Veteran.
- **Change tags**: directly edit forum tags; this action requires Discord Administrator permission.

For **Demote** and **Special promote**, select the previous rank(s) before destination rank(s). For **Recruit**, **Promote**, **Special recruit**, **Special promote**, **Kick**, and **Add vet team**, select the requested rank or whole-staff option. Some actions need a reason: select **Reason**, enter it in the modal, then apply. Recruit and direct tag changes do not require a reason.

Rank access comes from the configured role hierarchy and `POSSIBLE_CHANGE_INTERACTION_USER`; the target's slot eligibility and current roles are checked again when applying. Full ranks, management-rank conflicts, staff blacklists, and self-management prevent an action. Administrator permission alone does not grant staff rank management; it only enables direct forum-tag editing. Successful membership actions update the staff forum record and append to the staff history in `Bot/infosaves/staff.json`.

## `/activity`

Use `/activity` to open a private panel for yourself, or `/activity member:@member` to choose another member. The panel is sender-only and expires after 10 minutes. Its action dropdown provides:

- **Add activity**: add an amount to a staff rank the selected member currently holds and you are allowed to manage.
- **Remove activity**: subtract an amount from that same kind of rank. The total cannot go below zero.
- **Check member**: show the selected member's current-month activity by their held staff ranks. You can check yourself without whole-team report permission; checking another member requires report access.
- **Get activity**: report a saved month for the whole staff team, including zero totals, or optionally one staff rank. The month selector includes the current month and months with saved data.

For Add/Remove, choose the action and staff rank, select **Amount** to enter a positive number (1 through 100,000), then press **Add** or **Remove**. Changes apply to the current month. The member must currently hold the selected role, and your roles must authorize activity changes for that rank. Removal is rejected if the balance is too small.

Viewing another member's activity or using **Get activity** requires at least one configured staff-management rank. Activity records are stored by year, month, role, and member in `Bot/infosaves/activity.json`. The display uses the member's and role's current names; records are not deleted when the activity total reaches zero.

## Contact Us

### Set up the menu

An administrator runs `/setup_contact_us` in the channel where the menu should appear. The bot posts a **Contact Us** message with **Contact support**, **Drive request**, and **Something else** buttons. The bot needs permission to send messages and embeds in that channel. Run the command again if you want to post another menu; it does not move or replace earlier menus.

### Support and Something else

Either button creates a private text channel for the requester and grants access to the configured `TICKET_CHANNEL_ROLES_DEFAULT` roles. The opening message includes the request type, requester, staff pings, a **Claim** button, a **Claimed by** field, and **Close Ticket**. The requester receives a private link to the new channel.

Staff in `TICKET_CHANNEL_ROLES_DEFAULT`, or a server Administrator, can claim an open ticket. The first claim wins; the claimant can press **Release claim**, while another staff member cannot replace or release that person's claim. The claim owner is kept in the channel topic and the message field. A claim does not change who can view the channel.

Select **Close Ticket**, then confirm in the private confirmation prompt. The channel is renamed with `closed-`, moved to the Closed Tickets category, made read-only for the configured visible staff roles, and the close controls are removed from the opening message. The channel and its history are retained.

### Drive Request

Select **Drive request** to open the form. Enter the event date as `YYYY-MM-DD` (today or later), time as 24-hour `HH:MM`, the VTC/host name, and the invite message. If that date is already booked or has another pending request, the bot rejects it and offers **Try again**.

The bot creates a private Drive Requests channel for the requester and the configured `DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT` roles. Its review message contains the request details, **Claim**, **Accept Drive Request**, and **Deny Drive Request** buttons.

Drive-request staff in `DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT`, or a server Administrator, can claim, accept, or deny. A claim is exclusive to its owner until released and does not change channel access. Accept rechecks that the date is still free, posts the event in the events forum, and marks the request accepted. Accept replaces the review controls with **Claim** and **Close Drive Request** controls while preserving the claim. Deny marks the request denied and closes it immediately: the channel is moved to Closed Drive Requests, requester replies are locked, and review controls are removed. Denying and closing use one channel update, so staff do not need a second Close click for denied requests.

The requester or drive-request staff can close the channel. Closing moves it to Closed Drive Requests, removes the close controls, and prevents the requester from sending further messages. The request and its history are retained. Close clicks are serialized per channel; after one click closes the channel, later clicks report that it is already closed instead of sending another channel update. Discord may still rate-limit unrelated channel edits, in which case discord.py waits for Discord's retry interval.

### Claims and permissions

Claims are stored as a `[claimed-by=USER_ID]` marker in the channel topic, so they survive bot restarts. A simultaneous competing claim is rejected. The bot needs **Manage Channels** to update the topic, plus permission to read and edit the request panel message. Closing channels also requires Manage Channels; ticket setup requires access to the configured open and closed categories (the bot can create overflow categories).

Contact-channel visibility and action permissions are separate: being able to view a request channel does not itself permit claiming or reviewing it. Role lists are configured in `Bot/config.py`. Requests are private to the requester and their assigned staff roles until the workflow's close step changes the channel permissions.

## Setup checklist

- Run the production bot with its token configured and all repository requirements installed.
- Enable **Server Members Intent** in the Discord Developer Portal for member fetches used by staff management, and make sure the bot can view the configured guild.
- Configure staff hierarchy, role-management mappings, slot limits, `TICKET_CHANNEL_ROLES_DEFAULT`, and `DRIVE_REQUEST_CHANNEL_ROLES_DEFAULT` in `Bot/config.py`.
- Give the bot Manage Roles and an appropriate role position for `/staff` changes; give it access to the configured staff forum and its tags.
- Give the bot permission to create and manage ticket/request text channels and categories, edit channel topics for claims, send messages, read history, and embed links.
- Restart the bot after code or configuration changes so persistent views and guild slash commands are registered.

Run the related isolated checks without logging in to Discord:

```powershell
py -m unittest discover -s Bot/tickets -p "test_*.py" -v
py -m unittest discover -s Bot/comands/custom_message -p "test_*.py" -v
```