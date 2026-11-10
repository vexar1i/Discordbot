# Bot Structure

This folder contains the requested modular structure.

- The active runnable code is currently in `Bot/bot.py`.
- `main.py` is now a small launcher that calls `Bot.bot.run()`.
- Feature files are prepared in subfolders for incremental migration.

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
