import asyncio

import discord

from Bot import config

from . import policy
from .service import ACTIONS, ASSIGNMENT_ACTIONS


# region Staff management interaction panel
def action_label(action):
    return "Staff ban" if action == "Blacklist" else action


class StaffSelect(discord.ui.Select):
    def __init__(self, panel, field, options, row, multiple=False, optional=False):
        super().__init__(
            placeholder={"action": "Action", "sources": "Previous ranks", "targets": "Destination ranks", "tags": "Forum tags"}[field],
            options=options, min_values=0 if optional else 1,
            max_values=len(options) if multiple else 1, row=row, custom_id=f"staff:{field}",
        )
        self.panel = panel
        self.field = field

    async def callback(self, interaction):
        if self.panel.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer()
        async with self.panel.lock:
            if self.field == "action":
                self.panel.action = self.values[0]
                self.panel.sources.clear()
                self.panel.targets.clear()
                self.panel.tags.clear()
                self.panel.reason = ""
            else:
                setattr(self.panel, self.field, set(self.values))
            await self.panel.refresh(interaction)


class ReasonModal(discord.ui.Modal, title="Staff action reason"):
    reason = discord.ui.TextInput(label="Reason", style=discord.TextStyle.paragraph, max_length=1000)

    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.action = panel.action
        self.reason.default = panel.reason

    async def on_submit(self, interaction):
        if interaction.user.id != self.panel.owner_id or self.panel.is_finished() or self.action != self.panel.action:
            await interaction.response.send_message("This reason form is no longer available. Open a new one from your panel.", ephemeral=True)
            return
        if self.panel.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer()
        async with self.panel.lock:
            self.panel.reason = self.reason.value.strip()
            await self.panel.refresh(interaction)


class StaffPanel(discord.ui.View):
    def __init__(self, service, guild, owner_id, member_id):
        super().__init__(timeout=600)
        self.service = service
        self.guild = guild
        self.owner_id = owner_id
        self.member_id = member_id
        self.action = None
        self.sources = set()
        self.targets = set()
        self.tags = set()
        self.reason = ""
        self.message = None
        self.data = None
        self.lock = asyncio.Lock()

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id or interaction.guild_id != self.guild.id:
            await interaction.response.send_message("This staff panel belongs to its command sender.", ephemeral=True)
            return False
        return True

    async def load(self):
        self.data = await self.service.snapshot(self.guild, self.owner_id, self.member_id)
        self.build()

    def source_choices(self, action):
        held = policy.held_ids(self.data.member)
        allowed = policy.allowed_ids(self.data.actor)
        if action == "Demote":
            if self.service.records.is_veteran(self.data.member):
                return set()
            return held.intersection(config.DEMOTION_REQUIREMENTS, allowed)
        if action == "Special promote" and not self.data.banned:
            if policy.held_ids(self.data.actor).intersection(config.SPECIAL_PROMOTION_INTERACTION_USER_ROLES):
                return held.intersection(config.SPECIAL_PROMOTION_REQUIREMENTS_MEMBER, allowed)
        return set()

    def target_choices(self, action, enforce_permissions=True, sources=None):
        held = policy.held_ids(self.data.member)
        allowed = policy.allowed_ids(self.data.actor)
        if action == "Kick":
            values = {str(role_id) for role_id in held.intersection(config.ROLE_HIERARCHY, allowed)}
            if allowed and held.intersection([*config.ROLE_HIERARCHY, config.STAFF_ROLE_ID]) and held.intersection(config.ROLE_HIERARCHY).issubset(allowed):
                values.add("all")
            return values
        if self.data.banned and action in ASSIGNMENT_ACTIONS:
            return set()
        if action == "Add vet team" and not self.service.records.is_veteran(self.data.member):
            return set()
        source_ids = {int(value) for value in (self.sources if sources is None else sources)}
        possible = policy.destinations(action, self.data.member, source_ids)
        if enforce_permissions:
            possible.intersection_update(allowed)
        return {
            str(role_id) for role_id in possible
            if role_id in self.data.roles and (action == "Add vet team" or policy.has_space(role_id, self.data.counts))
        }

    def status_allowed(self, action):
        held = policy.held_ids(self.data.member)
        allowed = policy.allowed_ids(self.data.actor)
        if action == "Remove blacklist":
            return self.data.banned and bool(policy.held_ids(self.data.actor).intersection(config.REMOVE_BLACKLIST_INTERACTION_USER_ROLES))
        manageable = bool(allowed) and held.intersection(config.ROLE_HIERARCHY).issubset(allowed)
        if action == "Blacklist":
            return manageable
        if action == "Retire":
            return manageable and not self.data.banned and bool(held.intersection([*config.ROLE_HIERARCHY, config.STAFF_ROLE_ID]))
        if action == "Set veteran":
            return manageable and not self.data.banned
        if action == "Change tags":
            return self.data.actor.guild_permissions.administrator
        return False

    def available_actions(self):
        actions = []
        for action in ACTIONS:
            if action in ("Recruit", "Special recruit", "Set veteran") or (action == "Remove blacklist" and self.data.banned):
                actions.append(action)
            elif action == "Demote" and self.source_choices(action):
                actions.append(action)
            elif action == "Special promote" and any(
                self.target_choices(action, sources={str(source_id)}) for source_id in self.source_choices(action)
            ):
                actions.append(action)
            elif action in ("Promote", "Kick", "Add vet team") and self.target_choices(action):
                actions.append(action)
            elif self.status_allowed(action):
                actions.append(action)
        return actions

    def can_execute(self):
        if self.owner_id == self.member_id or self.action not in self.available_actions():
            return False
        if self.action not in ("Recruit", "Change tags") and not self.reason:
            return False
        if self.action == "Change tags":
            return bool(self.tags) and self.status_allowed(self.action)
        if self.action in ("Demote", "Special promote"):
            sources = {int(value) for value in self.sources}
            if not sources or not sources.issubset(self.source_choices(self.action)) or not self.targets.issubset(self.target_choices(self.action)):
                return False
            targets = {int(value) for value in self.targets}
            if self.action == "Special promote":
                return policy.special_selection_valid(self.data.member, sources, targets)
            result = (policy.held_ids(self.data.member) - sources) | targets
            return len(sources) == 1 and len(result.intersection(config.MANAGEMENT_ROLES)) <= 1
        if self.action in ("Recruit", "Promote", "Special recruit", "Kick", "Add vet team"):
            return len(self.targets) == 1 and self.targets.issubset(self.target_choices(self.action))
        return self.status_allowed(self.action)

    def role_options(self, values, selected, capacity=False):
        options = []
        ordered = sorted(values, key=lambda value: config.ROLE_HIERARCHY.index(int(value)) if value != "all" else len(config.ROLE_HIERARCHY))
        limits = policy.role_limits()
        for value in ordered:
            if value == "all":
                options.append(discord.SelectOption(label="Whole staff", value=value, default=value in selected))
            elif int(value) in self.data.roles:
                role = self.data.roles[int(value)]
                description = f"Slots: {self.data.counts.get(role.id, 0)}/{limits[role.id]}" if capacity else None
                options.append(discord.SelectOption(label=role.name[:100], value=value, default=value in selected, description=description))
        return options

    def build(self):
        items = []
        actions = self.available_actions()
        if self.action not in actions:
            self.action = None
            self.sources.clear()
            self.targets.clear()
        items.append(StaffSelect(self, "action", [discord.SelectOption(label=action_label(action), value=action, default=action == self.action) for action in actions], 0))
        source_ids = {str(role_id) for role_id in self.source_choices(self.action)}
        self.sources.intersection_update(source_ids)
        if source_ids:
            items.append(StaffSelect(self, "sources", self.role_options(source_ids, self.sources), 1, multiple=self.action == "Special promote"))
        target_ids = self.target_choices(self.action, enforce_permissions=self.action not in ("Recruit", "Special recruit"))
        self.targets.intersection_update(target_ids)
        if target_ids:
            items.append(StaffSelect(self, "targets", self.role_options(target_ids, self.targets, capacity=self.action not in ("Kick", "Add vet team")), 2, multiple=self.action in ("Demote", "Special promote"), optional=self.action == "Demote"))
        elif self.action in ("Recruit", "Promote", "Special recruit", "Kick", "Add vet team"):
            items.append(discord.ui.Select(
                placeholder="Member is banned from staff" if self.data.banned and self.action in ASSIGNMENT_ACTIONS else "No eligible ranks with free slots",
                options=[discord.SelectOption(label="No eligible rank", value="unavailable")], disabled=True, row=2, custom_id="staff:unavailable",
            ))
        if self.action == "Change tags":
            items.append(StaffSelect(self, "tags", [discord.SelectOption(label=name, value=name, default=name in self.tags) for name in config.FORUM_TAG_NAMES], 2, multiple=True))
        for label, style, callback, disabled in [
            ("Reason", discord.ButtonStyle.secondary, self.enter_reason, self.action in (None, "Recruit", "Change tags")),
            (action_label(self.action) if self.action else "Apply", discord.ButtonStyle.danger if self.action in ("Kick", "Blacklist", "Retire", "Set veteran") else discord.ButtonStyle.success, self.execute, not self.can_execute()),
            ("Refresh", discord.ButtonStyle.secondary, self.reload, False),
            ("Close", discord.ButtonStyle.secondary, self.close_panel, False),
        ]:
            button = discord.ui.Button(label=label, style=style, disabled=disabled, row=3, custom_id=f"staff:{callback.__name__}")
            button.callback = callback
            items.append(button)
        desired_ids = {item.custom_id for item in items}
        existing = {item.custom_id: item for item in self.children}
        for child in list(self.children):
            if child.custom_id not in desired_ids:
                self.remove_item(child)
        for item in items:
            current = existing.get(item.custom_id)
            if current is None:
                self.add_item(item)
                continue
            current.disabled = item.disabled
            if isinstance(item, discord.ui.Select):
                current.options = item.options
                current.placeholder = item.placeholder
                current.min_values = item.min_values
                current.max_values = item.max_values
            else:
                current.label = item.label
                current.style = item.style

    def embed(self, result=None):
        embed = discord.Embed(title="Staff Management", color=discord.Color.green())
        embed.add_field(name="Member", value=self.data.member.mention, inline=False)
        embed.add_field(name="Action", value=action_label(self.action) if self.action else "No action selected", inline=False)
        if self.service.records.is_veteran(self.data.member):
            embed.add_field(name="Status", value="Veteran; excluded from staff slots", inline=False)
        if not policy.allowed_ids(self.data.actor):
            embed.add_field(name="Staff permissions required", value="Your Discord roles do not match a configured staff management role. Administrator permission alone only grants tag editing.", inline=False)
        if self.data.banned and self.action in ASSIGNMENT_ACTIONS | {"Set veteran"}:
            embed.add_field(name="Unavailable", value="This member is banned from staff. Remove the blacklist first.", inline=False)
        elif self.action in ("Recruit", "Special recruit") and not self.target_choices(self.action, enforce_permissions=False):
            embed.add_field(name="Unavailable", value="No eligible destination ranks with free slots are available.", inline=False)
        if self.sources:
            embed.add_field(name="Previous ranks", value=", ".join(self.data.roles[int(value)].mention for value in sorted(self.sources)), inline=False)
        if self.targets:
            embed.add_field(name="Selected ranks", value=", ".join("Whole staff" if value == "all" else self.data.roles[int(value)].mention for value in sorted(self.targets)), inline=False)
        if self.reason:
            embed.add_field(name="Reason", value=self.reason, inline=False)
        if result:
            embed.add_field(name="Result", value=result[:1000], inline=False)
        return embed

    async def refresh(self, interaction, result=None, reload=False):
        try:
            if reload:
                await self.load()
            else:
                self.build()
            if self.is_finished():
                for child in self.children:
                    child.disabled = True
            await interaction.edit_original_response(embed=self.embed(result), view=self)
        except Exception as error:
            await interaction.followup.send(f"Could not refresh staff panel: {error}"[:1800], ephemeral=True)

    async def enter_reason(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        await interaction.response.send_modal(ReasonModal(self))

    async def reload(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer()
        async with self.lock:
            await self.refresh(interaction, reload=True)

    async def execute(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer()
        async with self.lock:
            try:
                await self.load()
                if not self.can_execute():
                    raise ValueError("The selection is not eligible. Review your permissions and the refreshed choices.")
                result = await self.service.execute(
                    self.action, self.guild, self.owner_id, self.member_id, self.reason,
                    sources=frozenset(self.sources), targets=frozenset(self.targets), tags=frozenset(self.tags),
                )
                self.sources.clear()
                self.targets.clear()
                self.tags.clear()
                self.reason = ""
                self.action = None
                await self.refresh(interaction, result, reload=True)
            except Exception as error:
                await self.refresh(interaction, f"{type(error).__name__}: {error}", reload=True)

    async def close_panel(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An operation is already in progress.", ephemeral=True)
            return
        self.stop()
        await interaction.response.edit_message(content="Staff panel closed.", embed=None, view=None)

    async def on_timeout(self):
        async with self.lock:
            for child in self.children:
                child.disabled = True
            if self.message is not None:
                try:
                    await self.message.edit(view=self)
                except discord.HTTPException:
                    pass

    async def on_error(self, interaction, error, item):
        message = f"Staff panel error: {error}"[:1800]
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
# endregion