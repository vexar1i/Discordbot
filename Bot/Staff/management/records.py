import json
import tempfile
from pathlib import Path

import discord

from Bot import config


class StaffRecords:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else config.RECORDS_PATH

    def read(self):
        text = self.path.read_text(encoding="utf-8") if self.path.exists() else ""
        records = json.loads(text) if text.strip() else {}
        if not isinstance(records, dict) or not isinstance(records.get("staff_bans", {}), dict):
            raise ValueError("Invalid staff records: expected an object containing staff_bans.")
        if any(not isinstance(bans, dict) for bans in records.get("staff_bans", {}).values()):
            raise ValueError("Invalid staff records: each server's staff bans must be an object.")
        return records

    def write(self, records):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as temporary:
                temporary_path = Path(temporary.name)
                json.dump(records, temporary, indent=2)
            temporary_path.replace(self.path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    def ban_for(self, member):
        return self.read().get("staff_bans", {}).get(str(member.guild.id), {}).get(str(member.id))

    def ban(self, actor, member, reason):
        records = self.read()
        records.setdefault("staff_bans", {}).setdefault(str(member.guild.id), {})[str(member.id)] = {
            "reason": reason,
            "banned_by": actor.id,
            "date": discord.utils.utcnow().isoformat(),
        }
        self.write(records)

    def unban(self, member):
        records = self.read()
        bans = records.get("staff_bans", {}).get(str(member.guild.id), {})
        if str(member.id) not in bans:
            raise ValueError("This member is not blacklisted from staff.")
        del bans[str(member.id)]
        self.write(records)