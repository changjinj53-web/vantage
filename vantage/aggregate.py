"""Filtering, heatmaps, sample-size-backed insights and operator profiling.

The dataset produced by :mod:`vantage.extract` is a plain dict::

    {"meta": {...}, "games": [...], "rounds": [...], "casts": [...], "kills": [...]}

Every number the dashboard or CLI reports is computed here from that dict, and
every headline carries its sample size (rounds, casts, series) with it.
"""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Tuple

DEFAULT_COLS = 28

ABILITY_LABELS = {
    # Omen
    "dark-cover": "Dark Cover (smoke)",
    "shrouded-step": "Shrouded Step",
    "paranoia": "Paranoia",
    "from-the-shadows": "From the Shadows",
    # Astra
    "stars": "Stars",
    "nebula-dissipate": "Nebula / Dissipate",
    "gravity-well": "Gravity Well",
    "nova-pulse": "Nova Pulse",
    # Breach
    "fault-line": "Fault Line",
    "flashpoint": "Flashpoint",
    "aftershock": "Aftershock",
    "rolling-thunder": "Rolling Thunder",
    # Raze
    "blast-pack": "Blast Pack",
    "paint-shells": "Paint Shells",
    "boom-bot": "Boom Bot",
    "showstopper": "Showstopper",
    # Tejo
    "guided-salvo": "Guided Salvo",
    "stealth-drone": "Stealth Drone",
    "special-delivery": "Special Delivery",
    "armageddon": "Armageddon",
    # Sova
    "recon-bolt": "Recon Bolt",
    "shock-bolt": "Shock Bolt",
    "owl-drone": "Owl Drone",
    "hunter's-fury": "Hunter's Fury",
    # Brimstone
    "sky-smoke": "Sky Smoke",
    "stim-beacon": "Stim Beacon",
    "incendiary": "Incendiary",
    "orbital-strike": "Orbital Strike",
    # Clove
    "ruse": "Ruse",
    "meddle": "Meddle",
    "pick-me-up": "Pick-Me-Up",
    "not-dead-yet": "Not Dead Yet",
    # Yoru
    "gatecrash": "Gatecrash",
    "blindside": "Blindside",
    "fakeout": "Fakeout",
    "dimensional-drift": "Dimensional Drift",
    # Killjoy
    "turret": "Turret",
    "alarmbot": "Alarmbot",
    "nanoswarm": "Nanoswarm",
    "lockdown": "Lockdown",
    # Viper
    "poison-cloud": "Poison Cloud",
    "toxic-screen": "Toxic Screen",
    "snake-bite": "Snake Bite",
    "viper's-pit": "Viper's Pit",
    # Fade
    "haunt": "Haunt",
    "seize": "Seize",
    "prowler": "Prowler",
    "nightfall": "Nightfall",
    # KAY/O
    "zero-point": "ZERO/point",
    "flash-drive": "FLASH/drive",
    "frag-ment": "FRAG/ment",
    "null-cmd": "NULL/cmd",
    # Deadlock
    "sonic-sensor": "Sonic Sensor",
    "barrier-mesh": "Barrier Mesh",
    "gravnet": "GravNet",
    "annihilation": "Annihilation",
    # Chamber
    "trademark": "Trademark",
    "headhunter": "Headhunter",
    "rendezvous": "Rendezvous",
    "tour-de-force": "Tour De Force",
    # Vyse
    "arc-rose": "Arc Rose",
    "razorvine": "Razorvine",
    "shear": "Shear",
    "steel-garden": "Steel Garden",
    # Jett
    "cloudburst": "Cloudburst",
    "tailwind": "Tailwind",
    "updraft": "Updraft",
    "blade-storm": "Blade Storm",
}

# Ability families → a sentence a coach can act on against the placement.
_ANTI_STRAT_FAMILY = {
    "smoke": (
        "This is a default smoke cell — don't read a dry push off it: use the smoke timer "
        "(wait it out from cover, or hit the opposite lane on the same beat) and keep a recon "
        "ready for the one-way angle the shooter takes inside it."
    ),
    "flash": (
        "Expect a flash from this cell: turn the corner off the flash, hold the angle from "
        "cover, or send the flash back with a Recon Bolt before swinging."
    ),
    "molly": (
        "This is an area-denial default: don't hold the cell as a post-plant spot, take one "
        "step off the common lineup, and clear the lineup player before the plant goes down."
    ),
    "recon": (
        "Expect to be tagged from this cell: break the utility quickly (a Shock Bolt for "
        "bolts, a bullet for drones) or rotate through the lane it cannot see."
    ),
    "mobility": (
        "Expect a fast reposition or boost from this cell: hold the off-angle behind it and "
        "check the anchor before committing numbers to the site."
    ),
    "trap": (
        "Clear this cell before committing: a Recon Bolt, a Snake Bite or a Jett Cloudburst "
        "into the choke lets an entry pair break the trap without giving a body."
    ),
}

_ABILITY_FAMILY = {}
for _a in ("dark-cover", "sky-smoke", "nebula-dissipate", "toxic-screen", "poison-cloud", "cloudburst", "ruse"):
    _ABILITY_FAMILY[_a] = "smoke"
for _a in ("flashpoint", "flash-drive", "paranoia", "blindside", "curveball", "guiding-light", "flash"):
    _ABILITY_FAMILY[_a] = "flash"
for _a in ("nanoswarm", "paint-shells", "incendiary", "aftershock", "snake-bite", "shear", "frag-ment",
           "razorvine", "special-delivery", "meddle", "armageddon", "orbital-strike", "nova-pulse",
           "gravity-well", "steel-garden", "hunter's-fury", "shock-bolt"):
    _ABILITY_FAMILY[_a] = "molly"
for _a in ("recon-bolt", "owl-drone", "haunt", "sonic-sensor", "stealth-drone", "camera", "gatecrash",
           "prowler", "dimensional-drift", "trademark", "seize"):
    _ABILITY_FAMILY[_a] = "recon"
for _a in ("shrouded-step", "tailwind", "updraft", "from-the-shadows", "blast-pack", "rendezvous", "fakeout"):
    _ABILITY_FAMILY[_a] = "mobility"
for _a in ("trapwire", "alarmbot", "turret", "cyber-cage", "barrier-mesh", "barrier", "arc-rose",
           "steel-garden", "lockdown", "gravnet", "spycam"):
    _ABILITY_FAMILY[_a] = "trap"

# Agents added after the first dictionary pass (Neon, Waylay, Harbor, Skye, Gekko, Iso, Sage, Phoenix, Reyna ...)
ABILITY_LABELS.update({
    "high-gear": "High Gear", "relay-bolt": "Relay Bolt", "fast-lane": "Fast Lane", "light-speed": "Light Speed",
    "trapwire": "Trapwire", "cyber-cage": "Cyber Cage", "spycam": "Spycam", "neural-theft": "Neural Theft",
    "guiding-light": "Guiding Light", "trailblazer": "Trailblazer", "regrowth": "Regrowth", "seekers": "Seekers",
    "curveball": "Curveball", "hot-hands": "Hot Hands", "blaze": "Blaze", "slow-orb": "Slow Orb",
    "barrier-orb": "Barrier Orb", "healing-orb": "Healing Orb", "resurrection": "Resurrection",
    "cascade": "Cascade", "high-tide": "High Tide", "cove": "Cove", "storm-surge": "Storm Surge",
    "convergent-paths": "Convergent Paths", "refract": "Refract", "double-tap": "Double Tap",
    "undercut": "Undercut", "kill-contract": "Kill Contract", "saturate": "Saturate", "contingency": "Contingency",
    "reckoning": "Reckoning", "dizzy": "Dizzy", "wingman": "Wingman", "mosh-pit": "Mosh Pit", "thrash": "Thrash",
    "leer": "Leer", "devour": "Devour", "dismiss": "Dismiss", "empress": "Empress", "snake-bite": "Snake Bite",
})
_ABILITY_FAMILY.update({
    "high-gear": "mobility", "fast-lane": "mobility", "light-speed": "mobility", "refract": "mobility",
    "double-tap": "mobility", "contingency": "mobility", "dismiss": "mobility", "empress": "molly",
    "relay-bolt": "molly", "hot-hands": "molly", "slow-orb": "molly", "blaze": "molly", "cascade": "molly",
    "storm-surge": "molly", "convergent-paths": "molly", "saturate": "molly", "reckoning": "molly",
    "kill-contract": "molly", "mosh-pit": "molly", "devour": "recon",
    "guiding-light": "flash", "curveball": "flash", "undercut": "flash", "dizzy": "flash", "leer": "flash",
    "trailblazer": "recon", "regrowth": "recon", "seekers": "recon", "neural-theft": "recon",
    "wingman": "recon", "thrash": "recon", "resurrection": "recon",
    "high-tide": "smoke", "cove": "smoke", "barrier-orb": "trap", "healing-orb": "recon",
})


def pretty_ability(ability: Optional[str]) -> str:
    if not ability:
        return "Ability"
    key = str(ability).strip().lower()
    if key in ABILITY_LABELS:
        return ABILITY_LABELS[key]
    return key.replace("-", " ").title()


def pretty_character(character: Optional[str]) -> str:
    if not character:
        return "Unknown"
    return str(character).replace("-", " ").title()


# --------------------------------------------------------------------------- #
# Teams & grid helpers
# --------------------------------------------------------------------------- #

def team_table(ds: Dict[str, Any]) -> Dict[str, str]:
    """team_id → most common display name."""
    names: Dict[str, str] = {}
    for g in ds.get("games", []):
        for tid, name in (g.get("teams") or {}).items():
            if name:
                names[str(tid)] = name
    return names


def resolve_team(ds: Dict[str, Any], team: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """Accept a team id or display name → (team_id, display name)."""
    if not team:
        return None, None
    names = team_table(ds)
    if team in names:
        return team, names[team]
    low = team.strip().lower()
    for tid, name in names.items():
        if name.strip().lower() == low:
            return tid, name
    return None, None


def map_grid_spec(bounds: Dict[str, Any], cols: int = DEFAULT_COLS) -> Tuple[int, int]:
    """Choose (cols, rows) so cells stay close to square for the map bounds."""
    w = float(bounds["max"]["x"]) - float(bounds["min"]["x"])
    h = float(bounds["max"]["y"]) - float(bounds["min"]["y"])
    if w <= 0 or h <= 0:
        return cols, cols
    rows = max(6, int(round(cols * h / w)))
    return cols, rows


def cell_of(bounds: Dict[str, Any], x: float, y: float, cols: int, rows: int) -> Tuple[int, int]:
    minx, miny = float(bounds["min"]["x"]), float(bounds["min"]["y"])
    maxx, maxy = float(bounds["max"]["x"]), float(bounds["max"]["y"])
    fx = (x - minx) / (maxx - minx) if maxx > minx else 0.0
    fy = (y - miny) / (maxy - miny) if maxy > miny else 0.0
    fx = min(max(fx, 0.0), 0.999999)
    fy = min(max(fy, 0.0), 0.999999)
    return int(fx * cols), int(fy * rows)


def cell_center(bounds: Dict[str, Any], col: int, row: int, cols: int, rows: int) -> Tuple[float, float]:
    minx, miny = float(bounds["min"]["x"]), float(bounds["min"]["y"])
    maxx, maxy = float(bounds["max"]["x"]), float(bounds["max"]["y"])
    x = minx + (col + 0.5) / cols * (maxx - minx)
    y = miny + (row + 0.5) / rows * (maxy - miny)
    return round(x, 1), round(y, 1)


def _round_key(r: Dict[str, Any]) -> Tuple[str, str, Any]:
    return (r.get("series_id"), r.get("game_id"), r.get("round"))


# --------------------------------------------------------------------------- #
# Filtering
# --------------------------------------------------------------------------- #

def select_rounds(
    ds: Dict[str, Any],
    team_id: Optional[str] = None,
    map_: Optional[str] = None,
    side: Optional[str] = None,
    phase: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Rounds on a map, optionally only those where team_id played ``side``."""
    out = []
    for r in ds.get("rounds", []):
        if map_ and (r.get("map") or "").lower() != map_.lower():
            continue
        if team_id:
            if r.get("sides", {}).get(team_id) is None:
                continue
            if side and r["sides"].get(team_id) != side:
                continue
        out.append(r)
    return out


def select_casts(
    ds: Dict[str, Any],
    team_id: Optional[str] = None,
    map_: Optional[str] = None,
    side: Optional[str] = None,
    character: Optional[str] = None,
    ability: Optional[str] = None,
    phase: Optional[str] = None,
    player: Optional[str] = None,
    series: Optional[str] = None,
) -> List[Dict[str, Any]]:
    out = []
    char_l = character.lower() if character else None
    abil_l = ability.lower() if ability else None
    player_l = player.lower() if player else None
    for c in ds.get("casts", []):
        if team_id and c.get("team_id") != team_id:
            continue
        if map_ and (c.get("map") or "").lower() != map_.lower():
            continue
        if side and c.get("side") != side:
            continue
        if char_l and (c.get("character") or "").lower() != char_l:
            continue
        if abil_l and (c.get("ability") or "").lower() != abil_l:
            continue
        if phase and c.get("phase") != phase:
            continue
        if player_l and (c.get("player") or "").lower() != player_l:
            continue
        if series and str(c.get("series_id")) != str(series):
            continue
        out.append(c)
    return out


def select_kills(
    ds: Dict[str, Any],
    team_id: Optional[str] = None,
    map_: Optional[str] = None,
    side: Optional[str] = None,
    weapon: Optional[str] = None,
    player: Optional[str] = None,
) -> List[Dict[str, Any]]:
    out = []
    weapon_l = weapon.lower() if weapon else None
    player_l = player.lower() if player else None
    for k in ds.get("kills", []):
        if team_id and k.get("attacker_team_id") != team_id:
            continue
        if map_ and (k.get("map") or "").lower() != map_.lower():
            continue
        if side and k.get("attacker_side") != side:
            continue
        if weapon_l and (k.get("weapon") or "").lower() != weapon_l:
            continue
        if player_l and (k.get("attacker") or "").lower() != player_l:
            continue
        out.append(k)
    return out


# --------------------------------------------------------------------------- #
# Heatmap
# --------------------------------------------------------------------------- #

def heatmap(
    ds: Dict[str, Any],
    team: Optional[str] = None,
    map_: Optional[str] = None,
    side: Optional[str] = None,
    character: Optional[str] = None,
    ability: Optional[str] = None,
    phase: Optional[str] = None,
    player: Optional[str] = None,
    cols: int = DEFAULT_COLS,
) -> Dict[str, Any]:
    """Cell grid + sample-size summary for the filtered casts."""
    if not map_:
        raise ValueError("map is required")
    bounds = ds.get("meta", {}).get("maps", {}).get(map_)
    if not bounds:
        raise ValueError(f"map not found in dataset: {map_!r}")
    team_id, team_name = resolve_team(ds, team)
    cols, rows = map_grid_spec(bounds, cols)

    rounds_sel = select_rounds(ds, team_id=team_id, map_=map_, side=side)
    round_keys = {_round_key(r) for r in rounds_sel}
    casts_sel = select_casts(
        ds,
        team_id=team_id,
        map_=map_,
        side=side,
        character=character,
        ability=ability,
        phase=phase,
        player=player,
    )
    # only casts that belong to a selected round (when team+side given)
    if team_id:
        casts_sel = [c for c in casts_sel if (c.get("series_id"), c.get("game_id"), c.get("round")) in round_keys or not round_keys]

    grid = [[0 for _ in range(cols)] for _ in range(rows)]
    cell_rounds: Dict[Tuple[int, int], set] = defaultdict(set)
    cast_rounds = set()
    for c in casts_sel:
        col, row = cell_of(bounds, c["x"], c["y"], cols, rows)
        grid[row][col] += 1
        rk = (c.get("series_id"), c.get("game_id"), c.get("round"))
        cell_rounds[(col, row)].add(rk)
        cast_rounds.add(rk)

    rounds_total = len(rounds_sel)
    rounds_with_cast = len(cast_rounds & round_keys) if round_keys else len(cast_rounds)
    max_count = max((max(row) for row in grid), default=0)

    top_cells = []
    for (col, row), rset in sorted(cell_rounds.items(), key=lambda kv: (-len(kv[1]), -grid[kv[0][1]][kv[0][0]])):
        n = grid[row][col]
        cx, cy = cell_center(bounds, col, row, cols, rows)
        top_cells.append(
            {
                "col": col,
                "row": row,
                "x": cx,
                "y": cy,
                "casts": n,
                "rounds": len(rset),
                "share_casts": round(n / len(casts_sel), 3) if casts_sel else 0.0,
                "share_rounds": round(len(rset) / rounds_total, 3) if rounds_total else 0.0,
            }
        )

    return {
        "map": map_,
        "team": team_name,
        "team_id": team_id,
        "side": side,
        "character": character,
        "ability": ability,
        "phase": phase,
        "player": player,
        "cols": cols,
        "rows": rows,
        "bounds": bounds,
        "grid": grid,
        "max": max_count,
        "casts": len(casts_sel),
        "rounds_total": rounds_total,
        "rounds_with_cast": rounds_with_cast,
        "share_rounds": round(rounds_with_cast / rounds_total, 3) if rounds_total else 0.0,
        "casts_per_round": round(len(casts_sel) / rounds_total, 2) if rounds_total else 0.0,
        "series": len({c.get("series_id") for c in casts_sel}),
        "games": len({c.get("game_id") for c in casts_sel}),
        "top_cells": top_cells[:12],
    }


# --------------------------------------------------------------------------- #
# Insights
# --------------------------------------------------------------------------- #

def _confidence(rounds_total: int, share_rounds: float) -> str:
    if rounds_total >= 20 and share_rounds >= 0.35:
        return "high"
    if rounds_total >= 10 and share_rounds >= 0.2:
        return "medium"
    return "low"


_ABILITY_OVERRIDE = {
    "toxic-screen": (
        "This cell is the Viper's wall-cast anchor: the wall usually goes up before the round starts. "
        "Pressure or flash the Viper before the cast (or take the lane the wall leaves open) instead of walking into it."
    ),
    "poison-cloud": (
        "A default Viper smoke cell: don't read a dry push off it — wait the cloud out from cover, "
        "or hit the opposite lane on the same beat and keep a recon for the one-way angle inside it."
    ),
    "dark-cover": (
        "A default Omen smoke cell: don't read a dry push off it — wait the smoke out from cover, "
        "or hit the opposite lane on the same beat and keep a recon for the one-way angle inside it."
    ),
    "sky-smoke": (
        "A default Brimstone smoke cell: the smokes are timed, so a fast lane change on the first "
        "beat usually beats them; keep a recon ready for the one-way angle inside the smoke."
    ),
    "nebula-dissipate": (
        "An Astra star/dissipate anchor: the star is pre-placed and triggered on cue. Watch for the "
        "gravity-well follow-up and don't stand shoulder-to-shoulder in the cell."
    ),
    "stars": (
        "Astra stars are pre-placed here: expect a Nebula smoke or Gravity Well to land on this cell "
        "— path around it or trigger it early."
    ),
    "guided-salvo": (
        "Tejo's Guided Salvo is cast from this cell toward the site: the missiles hit a fixed footprint, "
        "so step off the default lineup line and clear the caster before the execute."
    ),
    "nanoswarm": (
        "Killjoy Nanoswarm default: the grenade lands on a post-plant/deny spot. Clear the lineup "
        "player before the plant or plant on the far side of the cell."
    ),
    "trapwire": (
        "Clear this cell before committing: a Recon Bolt, a Snake Bite or a Jett Cloudburst into the choke "
        "lets an entry pair break the wire without giving a body."
    ),
    "turret": (
        "Break the turret from cover before the round starts, or flash the arc it watches before the entry; "
        "don't walk its rail with a dry push."
    ),
    "alarmbot": (
        "Bait or destroy the bot from outside its range with a long-range shot or cheap utility before the entry."
    ),
    "cyber-cage": (
        "Pre-clear or recon the cage cell; don't enter the cage blind — Cypher usually plays off the tag."
    ),
    "spycam": (
        "Treat the cell as watched before the round: path around the camera cone or break it from cover."
    ),
    "arc-rose": (
        "The Vyse rose is planted here: it flashes on a trigger — wait it out or break the rose before entering."
    ),
    "razorvine": (
        "The Razorvine line covers this cell: rotate around the end of the vine or break it with a grenade before stepping through."
    ),
}


def anti_strat_for(ability: Optional[str], side: Optional[str]) -> str:
    key = (ability or "").strip().lower()
    if key in _ABILITY_OVERRIDE:
        text = _ABILITY_OVERRIDE[key]
    else:
        family = _ABILITY_FAMILY.get(key)
        text = _ANTI_STRAT_FAMILY.get(family) if family else None
    if not text:
        text = (
            "Pre-clear this cell with a recon/flash or a grenade before committing bodies, "
            "and keep a second lane available if the utility lands on your default timing."
        )
    if side == "defense":
        text = "On attack against this setup: " + text[0].lower() + text[1:]
    return text


def top_insights(
    ds: Dict[str, Any],
    team: str,
    map_: str,
    side: Optional[str] = None,
    phase: Optional[str] = None,
    min_rounds: int = 3,
    limit: int = 6,
) -> List[Dict[str, Any]]:
    """Rank (agent, ability) placements by how reliably they recur round to round."""
    team_id, team_name = resolve_team(ds, team)
    if not team_id:
        raise ValueError(f"team not found: {team!r}")
    bounds = ds.get("meta", {}).get("maps", {}).get(map_)
    if not bounds:
        raise ValueError(f"map not found: {map_!r}")
    cols, rows = map_grid_spec(bounds)

    rounds_total = len(select_rounds(ds, team_id=team_id, map_=map_, side=side))
    if rounds_total == 0:
        return []

    base_casts = select_casts(ds, team_id=team_id, map_=map_, side=side, phase=phase)
    groups: Dict[Tuple[str, str], int] = defaultdict(int)
    for c in base_casts:
        groups[(c.get("character") or "", c.get("ability") or "")] += 1

    insights: List[Dict[str, Any]] = []
    for (character, ability), cast_count in groups.items():
        hm = heatmap(
            ds,
            team=team_id,
            map_=map_,
            side=side,
            character=character or None,
            ability=ability or None,
            phase=phase,
        )
        if hm["rounds_with_cast"] < min_rounds:
            continue
        top = hm["top_cells"][0] if hm["top_cells"] else None
        if not top:
            continue
        share = hm["share_rounds"]
        top_share = top["share_rounds"]
        score = share * (1.0 + top_share) * (1.0 + 0.25 * math.log1p(hm["rounds_total"]))
        label = pretty_ability(ability)
        agent = pretty_character(character)
        side_txt = "defense" if side == "defense" else ("attack" if side == "attack" else "both sides")
        claim = (
            f"{team_name} on {side_txt} ({map_}): {agent} {label} is cast from cell "
            f"({top['col']},{top['row']}) in {top['rounds']} of {hm['rounds_total']} rounds "
            f"({round(top_share * 100)}%), and the ability is used in {hm['rounds_with_cast']} of "
            f"{hm['rounds_total']} rounds ({round(share * 100)}%)."
        )
        insights.append(
            {
                "kind": "cast_position",
                "score": round(score, 3),
                "team": team_name,
                "map": map_,
                "side": side,
                "character": character,
                "character_name": agent,
                "ability": ability,
                "ability_name": label,
                "cell": {"col": top["col"], "row": top["row"], "x": top["x"], "y": top["y"]},
                "claim": claim,
                "confidence": _confidence(hm["rounds_total"], share),
                "anti_strat": anti_strat_for(ability, side),
                "metrics": {
                    "rounds_total": hm["rounds_total"],
                    "rounds_with_cast": hm["rounds_with_cast"],
                    "share_rounds": share,
                    "casts": hm["casts"],
                    "casts_per_round": hm["casts_per_round"],
                    "top_cell_rounds": top["rounds"],
                    "top_cell_share_rounds": top_share,
                    "top_cell_casts": top["casts"],
                    "series": hm["series"],
                    "games": hm["games"],
                },
            }
        )

    insights.sort(key=lambda x: (-x["score"], -x["metrics"]["rounds_with_cast"]))
    return insights[:limit]


# --------------------------------------------------------------------------- #
# Operator (sniper) profile
# --------------------------------------------------------------------------- #

def operator_profile(
    ds: Dict[str, Any],
    team: str,
    map_: str,
    side: Optional[str] = None,
    weapon: str = "operator",
    cols: int = DEFAULT_COLS,
    limit: int = 5,
) -> Dict[str, Any]:
    """Where a team's Operator kills come from (killer position heatmap)."""
    team_id, team_name = resolve_team(ds, team)
    if not team_id:
        raise ValueError(f"team not found: {team!r}")
    bounds = ds.get("meta", {}).get("maps", {}).get(map_)
    if not bounds:
        raise ValueError(f"map not found: {map_!r}")
    cols, rows = map_grid_spec(bounds, cols)

    rounds_sel = select_rounds(ds, team_id=team_id, map_=map_, side=side)
    rounds_total = len(rounds_sel)
    kills_sel = select_kills(ds, team_id=team_id, map_=map_, side=side, weapon=weapon)

    grid = [[0 for _ in range(cols)] for _ in range(rows)]
    cell_rounds: Dict[Tuple[int, int], set] = defaultdict(set)
    kill_rounds = set()
    by_player: Dict[str, dict] = {}
    for k in kills_sel:
        col, row = cell_of(bounds, k["x"], k["y"], cols, rows)
        grid[row][col] += 1
        rk = (k.get("series_id"), k.get("game_id"), k.get("round"))
        cell_rounds[(col, row)].add(rk)
        kill_rounds.add(rk)
        name = k.get("attacker") or "?"
        p = by_player.setdefault(name, {"player": name, "character": k.get("attacker_character"), "kills": 0, "rounds": set()})
        p["kills"] += 1
        p["rounds"].add(rk)

    top_cells = []
    for (col, row), rset in sorted(cell_rounds.items(), key=lambda kv: -len(kv[1]))[:limit]:
        cx, cy = cell_center(bounds, col, row, cols, rows)
        top_cells.append(
            {
                "col": col,
                "row": row,
                "x": cx,
                "y": cy,
                "kills": grid[row][col],
                "rounds": len(rset),
                "share_rounds": round(len(rset) / rounds_total, 3) if rounds_total else 0.0,
            }
        )
    players = sorted(
        (
            {
                "player": p["player"],
                "character": p["character"],
                "kills": p["kills"],
                "rounds": len(p["rounds"]),
                "share_rounds": round(len(p["rounds"]) / rounds_total, 3) if rounds_total else 0.0,
            }
            for p in by_player.values()
        ),
        key=lambda x: (-x["kills"], x["player"]),
    )

    return {
        "team": team_name,
        "map": map_,
        "side": side,
        "weapon": weapon,
        "cols": cols,
        "rows": rows,
        "bounds": bounds,
        "grid": grid,
        "max": max((max(r) for r in grid), default=0),
        "kills": len(kills_sel),
        "rounds_total": rounds_total,
        "rounds_with_kill": len(kill_rounds),
        "share_rounds": round(len(kill_rounds) / rounds_total, 3) if rounds_total else 0.0,
        "series": len({k.get("series_id") for k in kills_sel}),
        "games": len({k.get("game_id") for k in kills_sel}),
        "top_cells": top_cells,
        "players": players,
    }


# --------------------------------------------------------------------------- #
# Dataset summary (for dashboard filters)
# --------------------------------------------------------------------------- #

def dataset_summary(ds: Dict[str, Any]) -> Dict[str, Any]:
    names = team_table(ds)
    team_counts: Dict[str, int] = defaultdict(int)
    for c in ds.get("casts", []):
        if c.get("team"):
            team_counts[c["team"]] += 1
    teams = sorted(team_counts.items(), key=lambda kv: -kv[1])
    maps = sorted(ds.get("meta", {}).get("maps", {}).keys())
    chars = sorted({c.get("character") for c in ds.get("casts", []) if c.get("character")})
    abilities = sorted({c.get("ability") for c in ds.get("casts", []) if c.get("ability")})
    return {
        "teams": [{"name": name, "team_id": tid, "casts": team_counts.get(name, 0)} for tid, name in names.items() if team_counts.get(name)],
        "maps": maps,
        "characters": chars,
        "abilities": abilities,
        "counts": ds.get("meta", {}).get("counts", {}),
        "generated_at": ds.get("meta", {}).get("generated_at"),
        "source": ds.get("meta", {}).get("source"),
    }
