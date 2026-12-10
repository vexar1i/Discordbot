import json
import tempfile
import uuid
from pathlib import Path

import discord

from Bot import config


class WebsiteAcknowledgments:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else config.RECORDS_PATH.parent / "website_acknowledgments.json"

    def read(self):
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def get(self, member):
        return self.read().get(str(member.guild.id), {}).get(str(member.id))

    def accepted(self, member):
        record = self.get(member)
        return record is not None and record.get("notice") == config.WEBSITE_ACKNOWLEDGMENT

    def prompted(self, member):
        record = self.get(member)
        return record is not None and record.get("prompted_notice") == config.WEBSITE_ACKNOWLEDGMENT

    def record_prompt(self, member, notice, timestamp):
        records = self.read()
        members = records.setdefault(str(member.guild.id), {})
        record = members.setdefault(str(member.id), {"public_id": uuid.uuid4().hex})
        record["prompted_notice"] = notice
        record["prompted_at"] = timestamp
        self._write(records)

    def acknowledge_website(self, member, notice, timestamp):
        records = self.read()
        members = records.setdefault(str(member.guild.id), {})
        existing = members.get(str(member.id), {})
        members[str(member.id)] = {
            "public_id": existing.get("public_id") or uuid.uuid4().hex,
            "accepted_at": timestamp,
            "notice": notice,
        }
        self._write(records)

    def _write(self, records):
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


class WebsiteStaff:
    def __init__(self, path=None, records=None):
        self.path = Path(path) if path is not None else config.RECORDS_PATH.parent / "website_staff.json"
        self.records = records if records is not None else WebsiteAcknowledgments()

    def entry(self, member, role_ids=None, veteran=False):
        role_ids = set(role_ids) if role_ids is not None else {role.id for role in member.roles}
        roles = {role.id: role.name for role in member.guild.roles}
        names = [roles[role_id] for role_id in config.ROLE_HIERARCHY if role_id in role_ids and role_id in roles]
        if not veteran and not role_ids.intersection(set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID}):
            return None
        return {
            "name": member.display_name,
            "picture": "https://cdn.discordapp.com/embed/avatars/0.png",
            "role": ", ".join(names),
            "veteran": "true" if veteran else "false",
        }

    def write(self, entries):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as temporary:
                temporary_path = Path(temporary.name)
                json.dump(entries, temporary, indent=2, ensure_ascii=False)
            temporary_path.replace(self.path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    def sync(self, members, roster):
        entries = {}
        for member in members:
            acknowledgment = self.records.get(member)
            if acknowledgment is None or acknowledgment.get("notice") != config.WEBSITE_ACKNOWLEDGMENT:
                continue
            veteran = roster.get(str(member.id), {}).get("status") == "Veteran" or any(
                role.id == config.veteran_role_id for role in member.roles
            )
            entry = self.entry(member, veteran=veteran)
            if entry is not None:
                entries[acknowledgment["public_id"]] = entry
        self.write(entries)

    def update(self, member, role_ids=None, veteran=False):
        entries = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        acknowledgment = self.records.get(member)
        entries.pop(str(member.id), None)
        if acknowledgment is None or acknowledgment.get("notice") != config.WEBSITE_ACKNOWLEDGMENT:
            if acknowledgment is not None:
                entries.pop(acknowledgment["public_id"], None)
            self.write(entries)
            return
        public_id = acknowledgment["public_id"]
        entry = self.entry(member, role_ids=role_ids, veteran=veteran)
        if entry is None:
            entries.pop(public_id, None)
        else:
            entries[public_id] = entry
        self.write(entries)

    def remove(self, member):
        entries = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        entries.pop(str(member.id), None)
        acknowledgment = self.records.get(member)
        if acknowledgment is not None:
            entries.pop(acknowledgment["public_id"], None)
        self.write(entries)


# region Staff records and roster synchronization
class StaffRecords:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else config.RECORDS_PATH

    def read(self):
        text = self.path.read_text(encoding="utf-8") if self.path.exists() else ""
        records = json.loads(text) if text.strip() else {}
        if (
            not isinstance(records, dict)
            or not isinstance(records.get("staff_bans", {}), dict)
            or not isinstance(records.get("staff_members", {}), dict)
            or not isinstance(records.get("staff_history", {}), dict)
        ):
            raise ValueError("Invalid staff records: expected objects containing staff_bans and staff_members.")
        if any(not isinstance(bans, dict) for bans in records.get("staff_bans", {}).values()):
            raise ValueError("Invalid staff records: each server's staff bans must be an object.")
        if any(not isinstance(roster, dict) for roster in records.get("staff_members", {}).values()):
            raise ValueError("Invalid staff records: each server's staff roster must be an object.")
        if any(not isinstance(history, dict) for history in records.get("staff_history", {}).values()):
            raise ValueError("Invalid staff records: each server's staff history must be an object.")
        if any(
            not isinstance(entries, list)
            for history in records.get("staff_history", {}).values()
            for entries in history.values()
        ):
            raise ValueError("Invalid staff records: each member's history must be a list.")
        return records

    def write(self, records):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as temporary:
                temporary_path = Path(temporary.name)
                json.dump(records, temporary, indent=2)
            # Replace the complete file so an interrupted write cannot leave partial JSON.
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

    def has_roster(self, guild_id):
        return str(guild_id) in self.read().get("staff_members", {})

    def member_record(self, member):
        return self.read().get("staff_members", {}).get(str(member.guild.id), {}).get(str(member.id))

    def is_veteran(self, member):
        record = self.member_record(member)
        return record is not None and record.get("status") == "Veteran"

    def save_member(self, member, status, role_ids=None, history_entry=None):
        tracked_ids = set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID, config.veteran_role_id}
        if role_ids is None:
            role_ids = {role.id for role in member.roles}
        record = {
            "name": str(member),
            "role_ids": sorted(set(role_ids).intersection(tracked_ids)),
            "status": status,
            "updated_at": discord.utils.utcnow().isoformat(),
        }
        records = self.read()
        records.setdefault("staff_members", {}).setdefault(str(member.guild.id), {})[str(member.id)] = record
        if history_entry is not None:
            history = records.setdefault("staff_history", {}).setdefault(str(member.guild.id), {}).setdefault(str(member.id), [])
            history.append(history_entry)
        self.write(records)

    def sync_members(self, guild, members):
        tracked_ids = set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID, config.veteran_role_id}
        records = self.read()
        staff_members = records.setdefault("staff_members", {})
        changed = str(guild.id) not in staff_members
        roster = staff_members.setdefault(str(guild.id), {})
        # A Veteran keeps normal team roles, so role IDs alone cannot identify active staff.
        for member in members:
            role_ids = {role.id for role in member.roles}.intersection(tracked_ids)
            existing = roster.get(str(member.id), {})
            if role_ids:
                status = "Veteran" if config.veteran_role_id in role_ids or existing.get("status") == "Veteran" else "Current"
                updated = {"name": str(member), "role_ids": sorted(role_ids), "status": status}
            elif existing.get("status") == "Current":
                updated = {"name": str(member), "role_ids": [], "status": "Inactive"}
            else:
                continue
            if any(existing.get(key) != value for key, value in updated.items()):
                updated["updated_at"] = discord.utils.utcnow().isoformat()
                roster[str(member.id)] = updated
                changed = True
        if changed:
            self.write(records)

        counts = {}
        for member in members:
            # Retained team roles do not consume staff slots for Veterans.
            if roster.get(str(member.id), {}).get("status") == "Veteran":
                continue
            for role in member.roles:
                if role.id in config.ROLE_HIERARCHY:
                    counts[role.id] = counts.get(role.id, 0) + 1
        return counts
    # endregion