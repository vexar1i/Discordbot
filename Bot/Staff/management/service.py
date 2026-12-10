import asyncio
import logging
from dataclasses import dataclass

import discord

from Bot import config

from . import policy
from .forum import StaffForum
from .records import StaffRecords, WebsiteStaff
from .website_acknowledgment import WebsiteAcknowledgmentView

ACTIONS = (
    "Recruit", "Promote", "Demote", "Special recruit", "Special promote", "Kick",
    "Blacklist", "Remove blacklist", "Retire", "Set veteran", "Add vet team", "Change tags",
)
ASSIGNMENT_ACTIONS = {"Recruit", "Promote", "Special recruit", "Special promote", "Add vet team"}
logger = logging.getLogger(__name__)
# region Staff management lifecycle and actions


@dataclass
class StaffSnapshot:
    guild: discord.Guild
    actor: discord.Member
    member: discord.Member
    roles: dict[int, discord.Role]
    counts: dict[int, int]
    banned: bool


@dataclass
class DepartedStaffMember:
    guild: discord.Guild
    id: int
    name: str
    roles: list

    def __str__(self):
        return self.name


class StaffService:
    def __init__(self, client, records=None):
        self.client = client
        self.records = records if records is not None else StaffRecords()
        self.website = WebsiteStaff()
        self.forum = StaffForum(client)
        self._locks = {}

    async def snapshot(self, guild, actor_id, member_id):
        lock = self._locks.setdefault(guild.id, asyncio.Lock())
        async with lock:
            return await self._snapshot(guild, actor_id, member_id)

    async def _snapshot(self, guild, actor_id, member_id):
        if guild.id != config.GUILD_ID.id:
            raise ValueError("Use staff management in the configured production server.")
        actor = await guild.fetch_member(actor_id)
        member = await guild.fetch_member(member_id)
        policy.ensure_other(actor, member)
        roles = {role.id: role for role in await guild.fetch_roles()}
        counts = await self._sync_roster(guild)
        return StaffSnapshot(guild, actor, member, roles, counts, self.records.ban_for(member) is not None)

    async def sync_roster(self, guild):
        lock = self._locks.setdefault(guild.id, asyncio.Lock())
        async with lock:
            return await self._sync_roster(guild)

    def website_eligible(self, member):
        role_ids = {role.id for role in member.roles}
        return bool(role_ids.intersection(set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID, config.veteran_role_id})) or self.records.is_veteran(member)

    async def acknowledge_website(self, member, notice=None):
        lock = self._locks.setdefault(member.guild.id, asyncio.Lock())
        async with lock:
            if (member.guild.id != config.GUILD_ID.id or not self.website_eligible(member)
                    or (notice is not None and notice != config.WEBSITE_ACKNOWLEDGMENT)):
                return False
            self.website.records.acknowledge_website(member, config.WEBSITE_ACKNOWLEDGMENT, discord.utils.utcnow().isoformat())
            veteran = self.records.is_veteran(member) or any(role.id == config.veteran_role_id for role in member.roles)
            self.website.update(member, veteran=veteran)
            return True

    async def prompt_unacknowledged(self, guild):
        try:
            async for member in guild.fetch_members(limit=None):
                if (not self.website_eligible(member) or self.website.records.accepted(member)
                        or self.website.records.prompted(member) or member.bot):
                    continue
                try:
                    await member.send(
                        "Please review the staff website notice. You can also use /website_acknowledgment in the server.",
                        view=WebsiteAcknowledgmentView(self),
                    )
                except discord.HTTPException:
                    logger.warning("Could not send website acknowledgment prompt to member %s", member.id)
                else:
                    # Remember delivered prompts so restarts do not resend the notice.
                    self.website.records.record_prompt(member, config.WEBSITE_ACKNOWLEDGMENT, discord.utils.utcnow().isoformat())
        except discord.HTTPException:
            logger.exception("Could not check members for website acknowledgment prompts")

    async def _sync_roster(self, guild):
        members = [candidate async for candidate in guild.fetch_members(limit=None)]
        if not self.records.has_roster(guild.id):
            # Older Veteran actions only persisted their forum tag, not a roster entry.
            await self._import_legacy_veterans(guild, members)
        roster = self.records.read().get("staff_members", {}).get(str(guild.id), {})
        present_ids = {member.id for member in members}
        for member_id, record in roster.items():
            if record.get("status") != "Current" or int(member_id) in present_ids:
                continue
            role_ids = set(record.get("role_ids", []))
            departed = DepartedStaffMember(guild, int(member_id), record["name"], [
                role for role in guild.roles if role.id in role_ids
            ])
            try:
                await self._retire_departed(departed, record)
            except Exception:
                logger.exception("Could not retire departed staff member %s (%s)", departed, member_id)
        counts = self.records.sync_members(guild, members)
        roster = self.records.read().get("staff_members", {}).get(str(guild.id), {})
        self.website.sync(members, roster)
        return counts

    async def member_changed(self, member, before=None):
        if member.guild.id != config.GUILD_ID.id:
            return
        lock = self._locks.setdefault(member.guild.id, asyncio.Lock())
        async with lock:
            role_ids = {role.id for role in member.roles}
            previous_ids = {role.id for role in before.roles} if before is not None else role_ids
            existing = self.records.member_record(member) or {}
            veteran = config.veteran_role_id in role_ids or (
                existing.get("status") == "Veteran" and config.veteran_role_id not in previous_ids
            )
            tracked_ids = set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID, config.veteran_role_id}
            if (role_ids ^ previous_ids) & tracked_ids:
                active = role_ids.intersection(set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID})
                self.records.save_member(member, "Veteran" if veteran else "Current" if active else "Inactive")
            self.website.update(member, veteran=veteran)

    async def member_removed(self, member):
        if member.guild.id != config.GUILD_ID.id:
            return
        lock = self._locks.setdefault(member.guild.id, asyncio.Lock())
        async with lock:
            self.website.remove(member)
            record = self.records.member_record(member)
            role_ids = {role.id for role in member.roles}
            staff_ids = set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID}
            if record is not None and record.get("status") != "Current":
                return
            if config.veteran_role_id in role_ids or (record is None and not role_ids.intersection(staff_ids)):
                return
            if record is None:
                self.records.save_member(member, "Current")
                record = self.records.member_record(member)
            await self._retire_departed(member, record or {})

    async def _retire_departed(self, member, record):
        role_ids = set(record.get("role_ids", [])) | {role.id for role in member.roles}
        tracked_ids = set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID, config.veteran_role_id}
        removed_roles = [role for role in member.guild.roles if role.id in role_ids and role.id in config.ROLE_HIERARCHY]
        previous = ", ".join(role.mention for role in removed_roles) or "None"
        reason = "Member left the server."
        embed = discord.Embed(
            title="**Retirement**",
            description=f"Retired automatically: member left the server.\nRemoved ranks: {previous}\n"
                        f"Date: {discord.utils.format_dt(discord.utils.utcnow())}\nReason: {reason}",
            color=discord.Color.red(),
        )
        forum, post = await self.forum.resolve(member)
        await self.forum.send(forum, post, member, embed, "Retired")
        history_entry = {
            "timestamp": discord.utils.utcnow().isoformat(),
            "action": "Retire",
            "actor_id": None,
            "actor_name": "Automatic",
            "reason": reason,
            "status_before": record.get("status", "Current"),
            "status_after": "Retired",
            "role_ids_before": sorted(role_ids.intersection(tracked_ids)),
            "role_ids_after": [],
        }
        self.records.save_member(member, "Retired", set(), history_entry=history_entry)

    async def _import_legacy_veterans(self, guild, members):
        try:
            forum = await self.client.fetch_channel(config.staff_tracking_forum_id)
        except discord.HTTPException:
            return
        if not isinstance(forum, discord.ForumChannel) or forum.guild.id != guild.id:
            return
        tag_id = config.FORUM_TAG_IDS.get("Veteran")
        tag_names = {name.casefold() for name in config.FORUM_TAG_NAMES.get("Veteran", ())}
        members_by_name = {str(candidate): candidate for candidate in members}
        posts = list(forum.threads)
        try:
            async for post in forum.archived_threads(limit=None):
                posts.append(post)
        except discord.HTTPException:
            pass
        for post in posts:
            if not any(
                (tag_id is not None and tag.id == tag_id) or tag.name.casefold() in tag_names
                for tag in post.applied_tags
            ):
                continue
            candidate = members_by_name.get(post.name)
            if candidate is not None:
                self.records.save_member(candidate, "Veteran")

    def _check_capacity(self, snapshot, target_ids):
        limits = policy.role_limits()
        for role_id in target_ids:
            if role_id not in snapshot.roles or role_id not in limits:
                raise ValueError("A selected staff rank or its slot limit is not configured in this server.")
            occupied = snapshot.counts.get(role_id, 0)
            if occupied >= limits[role_id]:
                raise ValueError(f"Role {snapshot.roles[role_id].name} is full ({occupied}/{limits[role_id]} slots occupied).")

    async def execute(self, action, guild, actor_id, member_id, reason="", sources=(), targets=(), tags=()):
        if action not in ACTIONS:
            raise ValueError("Unknown staff action.")
        lock = self._locks.setdefault(guild.id, asyncio.Lock())
        async with lock:
            snapshot = await self._snapshot(guild, actor_id, member_id)
            return await self._apply(action, snapshot, reason.strip(), set(sources), set(targets), set(tags))

    async def _apply(self, action, snapshot, reason, sources, targets, tags):
        actor, member = snapshot.actor, snapshot.member
        held = policy.held_ids(member)
        veteran = self.records.is_veteran(member)
        staff_ids = set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID}
        held_ranks = held.intersection(config.ROLE_HIERARCHY)
        whole_staff = "all" in targets
        target_ids = {int(value) for value in targets if value != "all"}
        source_ids = {int(value) for value in sources}
        if action not in ("Recruit", "Change tags") and not reason:
            raise ValueError("A reason is required.")
        if len(reason) > 1000:
            raise ValueError("The reason must be at most 1000 characters.")
        if snapshot.banned and action in ASSIGNMENT_ACTIONS | {"Retire", "Set veteran"}:
            raise ValueError("This member is banned from staff. Remove the blacklist first.")
        removed_ids, added_ids = set(), set()
        status = None

        if action in ("Recruit", "Special recruit"):
            if len(target_ids) != 1 or whole_staff or not target_ids.issubset(policy.destinations(action, member)):
                raise ValueError("Select one eligible destination rank in a team the member has not joined.")
            policy.authorize(actor, member, target_ids)
            if veteran:
                removed_ids = {config.veteran_role_id}
            added_ids = target_ids | ({config.STAFF_ROLE_ID} - held)
            status = "Current"
        elif action == "Add vet team":
            if not veteran:
                raise ValueError("Set this member as a veteran before adding a veteran team.")
            if len(target_ids) != 1 or whole_staff or not target_ids.issubset(policy.destinations(action, member)):
                raise ValueError("Select one normal team rank in a team the veteran has not joined.")
            policy.authorize(actor, member, target_ids)
            added_ids = (target_ids | {config.STAFF_ROLE_ID, config.veteran_role_id}) - held
            status = "Veteran"
        elif action == "Promote":
            if veteran:
                added_ids = {config.STAFF_ROLE_ID}
            if len(target_ids) != 1 or whole_staff or not target_ids.issubset(policy.destinations(action, member)):
                raise ValueError("The member does not meet the destination rank's promotion requirements.")
            removed_ids = set(config.PROMOTION_REQUIREMENTS_MEMBER[next(iter(target_ids))])
            if veteran:
                removed_ids.add(config.veteran_role_id)
            policy.authorize(actor, member, target_ids)
            added_ids |= target_ids
            if veteran:
                status = "Current"
        elif action == "Demote":
            if veteran:
                raise ValueError("Veterans are normal team members and cannot be demoted as active staff.")
            if len(source_ids) != 1 or not source_ids.issubset(held_ranks.intersection(config.DEMOTION_REQUIREMENTS)):
                raise ValueError("Select a configured staff rank the member currently holds.")
            if whole_staff or not target_ids.issubset(policy.destinations(action, member, source_ids)):
                raise ValueError("The selected replacements are not permitted for this demotion.")
            policy.authorize(actor, member, source_ids | target_ids)
            removed_ids, added_ids = source_ids, target_ids
        elif action == "Special promote":
            if whole_staff or not policy.special_selection_valid(member, source_ids, target_ids):
                raise ValueError("Each previous rank needs a configured destination; select one new rank per team and at most one management rank.")
            policy.authorize(actor, member, source_ids | target_ids, special=True)
            removed_ids, added_ids = source_ids, target_ids
            if veteran:
                added_ids.add(config.STAFF_ROLE_ID)
                removed_ids.add(config.veteran_role_id)
                status = "Current"
        elif action == "Kick":
            if whole_staff:
                if target_ids:
                    raise ValueError("Choose either Whole staff or one staff rank.")
                removed_ids = held.intersection(staff_ids)
            else:
                if len(target_ids) != 1 or not target_ids.issubset(held_ranks):
                    raise ValueError("Select a staff rank this member holds, or Whole staff.")
                removed_ids = target_ids.copy()
                if not held_ranks - removed_ids:
                    removed_ids |= held.intersection({config.STAFF_ROLE_ID})
            if not removed_ids:
                raise ValueError("This member has no staff roles to remove.")
            policy.authorize(actor, member, removed_ids)
            if not held_ranks - removed_ids and not veteran:
                status = "Kicked"
        elif action in ("Blacklist", "Retire", "Set veteran"):
            removed_ids = held.intersection(staff_ids)
            if action == "Retire" and not removed_ids:
                raise ValueError("This member has no staff roles to retire from.")
            policy.authorize(actor, member, removed_ids)
            status = {"Blacklist": "Blacklist", "Retire": "Retired", "Set veteran": "Veteran"}[action]
            if action == "Set veteran":
                added_ids = {config.veteran_role_id} - held
        elif action == "Remove blacklist":
            if not snapshot.banned:
                raise ValueError("This member is not blacklisted from staff.")
            policy.authorize(actor, member, unban=True)
            status = "Retired"
        elif action == "Change tags":
            if not actor.guild_permissions.administrator:
                raise ValueError("Administrator permission is required to edit forum tags directly.")
            if not tags or not tags.issubset(config.FORUM_TAG_NAMES):
                raise ValueError("Select configured forum status tags.")

        if action in ("Promote", "Demote", "Special promote"):
            resulting_ids = (held - removed_ids) | added_ids
            if len(resulting_ids.intersection(config.MANAGEMENT_ROLES)) > 1:
                raise ValueError("A member can hold only one management rank at a time.")
        if status != "Veteran":
            self._check_capacity(snapshot, added_ids - {config.STAFF_ROLE_ID})
        if not added_ids.issubset(snapshot.roles):
            raise ValueError("A destination rank or the staff role is missing from this server.")
        forum, post = await self.forum.resolve(member)
        if status is not None:
            prepared_tags = await self.forum.status_tags(forum, status, post)
        if action == "Change tags":
            if post is None:
                raise ValueError("This member does not have a staff forum post.")
            selected = {}
            for name in tags:
                tag = await self.forum.status_tag(forum, name)
                selected[tag.id] = tag
            await post.edit(applied_tags=list(selected.values()))
            return "Forum tags updated."
        if action == "Remove blacklist":
            if post is not None and {tag.id for tag in post.applied_tags} != {tag.id for tag in prepared_tags}:
                post = await post.edit(applied_tags=prepared_tags)
            self.records.unban(member)
        if action == "Blacklist":
            self.records.ban(actor, member, reason)

        removed_roles = [role for role in member.roles if role.id in removed_ids]
        added_roles = [snapshot.roles[role_id] for role_id in sorted(added_ids)]
        if action in ("Set veteran", "Promote", "Demote", "Special promote") or (
            action in ("Recruit", "Special recruit") and veteran
        ):
            # Apply rank transitions together so removing and adding several roles stays consistent.
            resulting_roles = {
                role.id: role
                for role in member.roles
                if role.id not in removed_ids and not role.is_default()
            }
            resulting_roles.update({role.id: role for role in added_roles})
            await member.edit(roles=list(resulting_roles.values()), reason=reason)
        elif action in ("Recruit", "Special recruit", "Add vet team"):
            await member.add_roles(*added_roles, reason=reason or "Staff recruitment")
        elif removed_roles:
            try:
                await member.remove_roles(*removed_roles, reason=reason)
            except discord.HTTPException as error:
                if action == "Blacklist":
                    raise RuntimeError("Staff ban saved, but role removal failed. Retry the staff ban to finish removal.") from error
                raise

        roster_status = status or ("Veteran" if veteran else "Current")
        resulting_ids = (held - removed_ids) | added_ids
        history_entry = {
            "timestamp": discord.utils.utcnow().isoformat(),
            "action": action,
            "actor_id": actor.id,
            "actor_name": str(actor),
            "reason": reason,
            "status_before": (self.records.member_record(member) or {}).get("status", "Inactive"),
            "status_after": roster_status,
            "role_ids_before": sorted(held.intersection(set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID, config.veteran_role_id})),
            "role_ids_after": sorted(resulting_ids.intersection(set(config.ROLE_HIERARCHY) | {config.STAFF_ROLE_ID, config.veteran_role_id})),
        }
        self.records.save_member(member, roster_status, resulting_ids, history_entry=history_entry)
        self.website.update(member, role_ids=resulting_ids, veteran=roster_status == "Veteran")

        embed = self._embed(action, actor, reason, removed_roles, added_roles)
        await self.forum.send(forum, post, member, embed, status)
        return f"{action} completed."

    def _embed(self, action, actor, reason, removed_roles, added_roles):
        titles = {
            "Recruit": "Recruitment", "Promote": "Promotion", "Demote": "Demotion",
            "Special recruit": "Special Recruitment", "Special promote": "Special Promotion",
            "Kick": "Staff Kick", "Blacklist": "Staff Ban", "Remove blacklist": "Staff Ban Removed",
            "Retire": "Retirement", "Set veteran": "Veteran", "Add vet team": "Veteran Team Added",
        }
        labels = {
            "Recruit": "Recruited by", "Special recruit": "Recruited by", "Promote": "Promoted by",
            "Special promote": "Promoted by", "Demote": "Demoted by", "Kick": "Kicked by",
            "Blacklist": "Banned by", "Remove blacklist": "Unbanned by", "Retire": "Retired by", "Set veteran": "Set by", "Add vet team": "Added by",
        }
        actor_roles = {role.id: role for role in actor.roles}
        actor_role = next((actor_roles[role_id] for role_id in config.ROLE_HIERARCHY if role_id in actor_roles), None)
        actor_label = f"{actor_role.mention} {actor.mention}" if actor_role is not None else actor.mention
        previous = ", ".join(role.mention for role in removed_roles if role.id != config.STAFF_ROLE_ID) or "None"
        destination = ", ".join(role.mention for role in added_roles if role.id != config.STAFF_ROLE_ID) or "None"
        lines = [f"{labels[action]}: {actor_label}"]
        if action in ("Promote", "Demote", "Special promote"):
            lines.append(f"Previous and new rank: {previous} \N{RIGHTWARDS ARROW} {destination}")
        elif action in ("Recruit", "Special recruit", "Add vet team"):
            lines.append(f"Recruited to team: {destination}")
        elif action == "Set veteran":
            lines.append("Veteran status granted; no team assigned.")
            lines.append(f"Previous ranks: {previous}")
        elif action != "Remove blacklist":
            lines.append(f"Removed ranks: {previous}")
        lines.append(f"Date: {discord.utils.format_dt(discord.utils.utcnow())}")
        if reason:
            lines.append(f"Reason: {reason}")
        if action in ("Kick", "Blacklist", "Demote", "Retire"):
            color = discord.Color.red()
        elif action in ("Set veteran", "Add vet team"):
            color = discord.Color.from_rgb(255, 105, 180)
        elif action in ("Special recruit", "Special promote"):
            color = discord.Color.yellow()
        else:
            color = discord.Color.green()
        return discord.Embed(title=f"**{titles[action]}**", description="\n".join(lines), color=color)
    # endregion