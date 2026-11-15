from Bot import config


# region Staff authorization and rank eligibility
def held_ids(member):
    return {role.id for role in member.roles}


def allowed_ids(actor):
    return {
        target_id for role in actor.roles
        for target_id in config.POSSIBLE_CHANGE_INTERACTION_USER.get(role.id, ())
    }


def ensure_other(actor, member):
    if actor.guild.id != member.guild.id:
        raise ValueError("The sender and target must belong to the same server.")


def authorize(actor, member, affected_ids=(), special=False, unban=False):
    ensure_other(actor, member)
    if unban:
        if not held_ids(actor).intersection(config.REMOVE_BLACKLIST_INTERACTION_USER_ROLES):
            raise ValueError("Your roles do not permit removing staff blacklists.")
        return
    allowed = allowed_ids(actor)
    if not allowed or not (set(affected_ids) - {config.STAFF_ROLE_ID}).issubset(allowed):
        raise ValueError("Your roles do not permit managing the selected staff ranks.")
    if special and not held_ids(actor).intersection(config.SPECIAL_PROMOTION_INTERACTION_USER_ROLES):
        raise ValueError("Your roles do not permit special promotion.")


def role_limits():
    if len(config.ROLE_HIERARCHY) != len(config.ROLE_MAX_SLOTS):
        raise ValueError("ROLE_MAX_SLOTS must contain one limit for every configured staff rank.")
    if len(set(config.ROLE_HIERARCHY)) != len(config.ROLE_HIERARCHY):
        raise ValueError("Each configured staff rank must have a unique role ID.")
    return dict(zip(config.ROLE_HIERARCHY, config.ROLE_MAX_SLOTS))


def has_space(role_id, counts):
    limits = role_limits()
    return role_id in limits and counts.get(role_id, 0) < limits[role_id]


def special_recruit_targets(member):
    held = held_ids(member)
    return {
        role_id for role_id, blocked in config.SPECIAL_RECRUIT_REQUIREMENTS_MEMBER.items()
        if role_id in config.ROLE_HIERARCHY and role_id not in held
        and not held.intersection(blocked)
        and not (role_id in config.MANAGEMENT_ROLES and held.intersection(config.MANAGEMENT_ROLES))
        and not any(role_id in team and held.intersection(team) for team in config.TEAM_MAPPING)
    }


def special_promotion_options(source_id):
    return set(config.SPECIAL_PROMOTION_REQUIREMENTS_MEMBER.get(source_id, ())).intersection(config.ROLE_HIERARCHY)


def special_promotion_targets(member, sources):
    held = held_ids(member)
    if not sources or not sources.issubset(held) or not sources.issubset(config.SPECIAL_PROMOTION_REQUIREMENTS_MEMBER):
        return set()
    possible = set().union(*(special_promotion_options(role_id) for role_id in sources))
    assignable = set().union(*(set(values) for values in config.POSSIBLE_CHANGE_INTERACTION_USER.values()))
    if (held - sources).intersection(config.MANAGEMENT_ROLES):
        possible -= set(config.MANAGEMENT_ROLES)
    return (possible & assignable) - held


def special_selection_valid(member, sources, targets):
    if not targets or not targets.issubset(special_promotion_targets(member, sources)):
        return False
    if not all(targets.intersection(special_promotion_options(role_id)) for role_id in sources):
        return False
    result = (held_ids(member) - sources) | targets
    return (
        len(result.intersection(config.MANAGEMENT_ROLES)) <= 1
        and not any(len(targets.intersection(team)) > 1 for team in config.TEAM_MAPPING)
    )


def destinations(action, member, sources=()):
    held = held_ids(member)
    if action == "Add vet team":
        return {team[1] for team in config.TEAM_MAPPING if not held.intersection(team)}
    if action == "Recruit":
        return {role_id for role_id, blocked in config.RECRUIT_REQUIREMENTS_MEMBER.items() if not held.intersection(blocked)}
    if action == "Special recruit":
        return special_recruit_targets(member)
    if action == "Promote":
        return {
            role_id for role_id, required in config.PROMOTION_REQUIREMENTS_MEMBER.items()
            if required and role_id not in held and config.STAFF_ROLE_ID not in required and set(required).issubset(held)
        }
    if action == "Demote" and len(sources) == 1:
        source_id = next(iter(sources))
        possible = set(config.DEMOTION_REQUIREMENTS.get(source_id, ())) - held
        if (held - {source_id}).intersection(config.MANAGEMENT_ROLES):
            possible -= set(config.MANAGEMENT_ROLES)
        return possible
    if action == "Special promote":
        return special_promotion_targets(member, set(sources))
    return set()
# endregion