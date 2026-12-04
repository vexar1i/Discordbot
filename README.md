## OLD TOKENS
Old tokens can be found in the history of commits these are debrecated and replace and for all of you dont upload or share your tokens

# Furry Services Discord Bot

This repository contains a Discord bot for community operations and staff workflows. Its features include rules and verification, applications, drive requests, tickets, self-roles, moderation, staff management, activity tracking, webhooks, and Picture of the Month.

## Project layout

- `Bot/bot.py` is the active entry point. It loads the modular features and starts the bot.
- `Bot/bot_legacy_full.py` is the older, monolithic implementation; the active entry point does not load it.
- `Bot/config.py` contains the active server IDs, role and channel IDs, permissions, text, and limits.
- `Bot/comands/`, `Bot/Staff/`, `Bot/Application/`, `Bot/Driverequest/`, `Bot/tickets/`, and other folders contain feature implementations.
- `Bot/COMMANDS_GUIDE.md` is the user-facing guide to commands and workflows.
- `Bot/README.md` documents selected implementation details.

## Requirements and setup

Use Python 3.10 or newer. Install dependencies from the repository root:

```powershell
py -m pip install -r requirements.txt
```

Create a Discord application and bot in the [Discord Developer Portal](https://discord.com/developers/applications). Enable the **Server Members Intent** and **Message Content Intent** when required by the configured features. Invite the bot with the `bot` and `applications.commands` scopes and grant the permissions it needs, including role, channel, message, and moderation permissions used by your enabled features.

Set the bot token in an environment variable or in a `.env` file at the repository root or inside `Bot/`:

```env
DISCORD_BOT_TOKEN=your_bot_token
```

The current entry point reads `DISCORD_BOT_TOKEN`. Never commit or share a real bot token.

Update the IDs and settings in `Bot/config.py` for your server. Then start the bot from the repository root:

```powershell
py -m Bot.bot
```

## Tests

Run the isolated unit tests from the repository root:

```powershell
py -m unittest discover -s Bot/comands/custom_message -p "test_*.py" -v
py -m unittest discover -s Bot/comands/moderation -p "test_*.py" -v
py -m unittest discover -s Bot/tickets -p "test_*.py" -v
```

These tests run without logging in to Discord. `Bot/normal_config.py` and `Bot/test_config.py` are retained as requested; the active bot imports `Bot/config.py`.

## Feature documentation

See [Bot/COMMANDS_GUIDE.md](Bot/COMMANDS_GUIDE.md) for available commands, permissions, buttons, and member/staff workflows. Additional notes about webhooks, claims, and staff management are in [Bot/README.md](Bot/README.md).
