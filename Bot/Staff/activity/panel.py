import asyncio

import discord

from Bot import config
from Bot.Staff.management import policy

from .commands import (
    ACTIVITY_LOCK,
    MAX_ACTIVITY_CHANGE,
    _activity_totals,
    _available_months,
    _change_activity,
    _current_month,
    _read_activity,
    _require_report_access,
    _table_messages,
    _team_activity_rows,
)


ACTIVITY_ACTIONS = ("Add activity", "Remove activity", "Check member", "Get activity")


# region Staff activity interaction panel
class ActivitySelect(discord.ui.Select):
    def __init__(self, panel, field, options, row, optional=False, disabled=False):
        super().__init__(
            placeholder={"action": "Activity action", "role": "Staff role", "month": "Activity month"}[field],
            options=options,
            min_values=0 if optional else 1,
            max_values=1,
            row=row,
            custom_id=f"activity:{field}",
            disabled=disabled,
        )
        self.panel = panel
        self.field = field

    async def callback(self, interaction):
        if self.panel.lock.locked():
            await interaction.response.send_message("An activity operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer()
        async with self.panel.lock:
            values = self.values
            if self.field == "action":
                self.panel.action = values[0]
                self.panel.role_id = None
                self.panel.month = _current_month()
                self.panel.amount = 1
                self.panel.result = None
            elif self.field == "role":
                self.panel.role_id = int(values[0]) if values else None
            else:
                self.panel.month = values[0]
            await self.panel.refresh(interaction)


class ActivityAmountModal(discord.ui.Modal, title="Activity amount"):
    amount = discord.ui.TextInput(label="Amount", min_length=1, max_length=6, default="1")

    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.action = panel.action
        self.amount.default = str(panel.amount)

    async def on_submit(self, interaction):
        if self.panel.is_finished() or self.action != self.panel.action:
            await interaction.response.send_message("This amount form is no longer available.", ephemeral=True)
            return
        try:
            amount = int(self.amount.value)
            if not 1 <= amount <= MAX_ACTIVITY_CHANGE:
                raise ValueError
        except ValueError:
            await interaction.response.send_message(
                f"Enter an amount between 1 and {MAX_ACTIVITY_CHANGE}.",
                ephemeral=True,
            )
            return
        await interaction.response.defer()
        async with self.panel.lock:
            self.panel.amount = amount
            self.panel.result = f"Activity amount set to {amount}."
            await self.panel.refresh(interaction)


class ActivityPanel(discord.ui.View):
    def __init__(self, guild, owner, member):
        super().__init__(timeout=600)
        self.guild = guild
        self.owner = owner
        self.owner_id = owner.id
        self.member = member
        self.action = None
        self.role_id = None
        self.month = _current_month()
        self.amount = 1
        self.result = None
        self.message = None
        self.lock = asyncio.Lock()
        self.build()

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id or interaction.guild_id != self.guild.id:
            await interaction.response.send_message("This activity panel belongs to its command sender.", ephemeral=True)
            return False
        return True

    def _role_options(self):
        if self.action in ("Add activity", "Remove activity"):
            held_ids = {role.id for role in self.member.roles}
            available_ids = held_ids.intersection(config.ROLE_HIERARCHY, policy.allowed_ids(self.owner))
        else:
            available_ids = set(config.ROLE_HIERARCHY)
        roles = {role.id: role for role in self.guild.roles}
        return [
            discord.SelectOption(
                label=roles[role_id].name[:100],
                value=str(role_id),
                default=role_id == self.role_id,
            )
            for role_id in config.ROLE_HIERARCHY
            if role_id in available_ids and role_id in roles
        ]

    def can_execute(self):
        if self.action in ("Add activity", "Remove activity"):
            return self.role_id is not None and self.role_id in {
                role.id for role in self.member.roles
            }.intersection(policy.allowed_ids(self.owner)) and 1 <= self.amount <= MAX_ACTIVITY_CHANGE
        if self.action == "Check member":
            if self.member.id == self.owner_id:
                return True
            try:
                _require_report_access(self.owner)
                return True
            except ValueError:
                return False
        if self.action == "Get activity":
            try:
                _require_report_access(self.owner)
                return True
            except ValueError:
                return False
        return False

    def build(self):
        self.clear_items()
        action_options = [
            discord.SelectOption(label=label, value=label, default=label == self.action)
            for label in ACTIVITY_ACTIONS
        ]
        self.add_item(ActivitySelect(self, "action", action_options, row=0))

        if self.action in ("Add activity", "Remove activity", "Get activity"):
            role_options = self._role_options()
            if role_options:
                self.add_item(ActivitySelect(
                    self,
                    "role",
                    role_options,
                    row=1,
                    optional=self.action == "Get activity",
                ))
            else:
                self.add_item(discord.ui.Select(
                    placeholder="You have no eligible staff ranks" if self.action != "Get activity" else "No staff ranks configured",
                    options=[discord.SelectOption(label="No eligible staff rank", value="unavailable")],
                    disabled=True,
                    row=1,
                    custom_id="activity:unavailable",
                ))

        if self.action == "Get activity":
            month_options = [
                discord.SelectOption(label=period, value=period, default=period == self.month)
                for period in _available_months(_read_activity())
            ]
            self.add_item(ActivitySelect(self, "month", month_options, row=2))

        if self.action in ("Add activity", "Remove activity"):
            amount_button = discord.ui.Button(
                label=f"Amount: {self.amount}",
                style=discord.ButtonStyle.secondary,
                row=3,
                custom_id="activity:amount",
            )
            amount_button.callback = self.set_amount
            self.add_item(amount_button)

        run_label = {
            "Add activity": "Add",
            "Remove activity": "Remove",
            "Check member": "Check",
            "Get activity": "Get activity",
        }.get(self.action, "Run")
        run_button = discord.ui.Button(
            label=run_label,
            style=discord.ButtonStyle.danger if self.action == "Remove activity" else discord.ButtonStyle.success,
            disabled=not self.can_execute(),
            row=3,
            custom_id="activity:run",
        )
        run_button.callback = self.execute
        self.add_item(run_button)

        close_button = discord.ui.Button(
            label="Close",
            style=discord.ButtonStyle.secondary,
            row=3,
            custom_id="activity:close",
        )
        close_button.callback = self.close_panel
        self.add_item(close_button)

    def embed(self):
        embed = discord.Embed(title="Staff Activity", color=discord.Color.green())
        embed.add_field(name="Member", value=self.member.mention, inline=False)
        embed.add_field(name="Action", value=self.action or "Select an action", inline=False)
        if self.action in ("Add activity", "Remove activity"):
            role = self.guild.get_role(self.role_id) if self.role_id is not None else None
            embed.add_field(name="Staff role", value=role.mention if role else "Select one of the member's staff roles", inline=False)
            embed.add_field(name="Amount", value=str(self.amount), inline=True)
        elif self.action == "Get activity":
            role = self.guild.get_role(self.role_id) if self.role_id is not None else None
            embed.add_field(name="Month", value=self.month, inline=True)
            embed.add_field(name="Team", value=role.mention if role else "All staff ranks", inline=True)
        elif self.action == "Check member":
            embed.add_field(name="Month", value=_current_month(), inline=True)
        if self.result:
            embed.add_field(name="Result", value=self.result[:1000], inline=False)
        if self.action in ("Add activity", "Remove activity") and not self._role_options():
            embed.add_field(name="Unavailable", value="The selected member must hold a staff rank you are allowed to promote.", inline=False)
        if self.action == "Get activity" and not self.can_execute():
            embed.add_field(name="Unavailable", value="Your roles do not allow viewing whole-team activity.", inline=False)
        return embed

    async def refresh(self, interaction):
        try:
            self.build()
            await interaction.edit_original_response(embed=self.embed(), view=self)
        except Exception as error:
            await interaction.followup.send(f"Could not refresh activity panel: {error}"[:1800], ephemeral=True)

    async def set_amount(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An activity operation is already in progress.", ephemeral=True)
            return
        await interaction.response.send_modal(ActivityAmountModal(self))

    async def execute(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An activity operation is already in progress.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        async with self.lock:
            try:
                if not self.can_execute():
                    raise ValueError("The selected activity action is not permitted.")
                if self.action in ("Add activity", "Remove activity"):
                    role = next(role for role in self.member.roles if role.id == self.role_id)
                    delta = 1 if self.action == "Add activity" else -1
                    period, total = await _change_activity(interaction, self.member, role, self.amount, delta)
                    self.result = f"{self.action} completed for {period}. New total: {total}."
                elif self.action == "Check member":
                    if self.member.id != self.owner_id:
                        _require_report_access(self.owner)
                    period = _current_month()
                    async with ACTIVITY_LOCK:
                        data = _read_activity()
                        totals = _activity_totals(data, period)
                    rows = [
                        (self.member.display_name, role.name, totals.get((str(role.id), str(self.member.id)), 0))
                        for role in self.member.roles
                        if role.id in config.ROLE_HIERARCHY
                    ]
                    rows.sort(key=lambda row: row[1].casefold())
                    for message in _table_messages(period, rows, self.member.display_name):
                        await interaction.followup.send(message, ephemeral=True)
                    self.result = f"Current-month activity shown for {self.member.display_name}."
                else:
                    _require_report_access(self.owner)
                    async with ACTIVITY_LOCK:
                        data = _read_activity()
                        rows = await _team_activity_rows(
                            self.guild,
                            data,
                            self.month,
                            role_id=self.role_id,
                        )
                    for message in _table_messages(self.month, rows):
                        await interaction.followup.send(message, ephemeral=True)
                    self.result = f"Team activity shown for {self.month}."
                await interaction.edit_original_response(embed=self.embed(), view=self)
            except Exception as error:
                self.result = f"{type(error).__name__}: {error}"
                await interaction.edit_original_response(embed=self.embed(), view=self)

    async def close_panel(self, interaction):
        if self.lock.locked():
            await interaction.response.send_message("An activity operation is already in progress.", ephemeral=True)
            return
        self.stop()
        await interaction.response.edit_message(content="Activity panel closed.", embed=None, view=None)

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
        message = f"Activity panel error: {error}"[:1800]
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
# endregion