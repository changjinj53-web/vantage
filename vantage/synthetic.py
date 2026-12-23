"""A small, fully synthetic dataset in the same shape as the GRID extract.

It exists so the dashboard, the CLI and the unit tests can run without the
licensed GRID data repo (``--synthetic``). The numbers are made up — it never
mixes with real data.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

SYN_TEAMS = {"9001": "Cloud9", "9002": "Synthetic Opponent", "9003": "Synthetic Rival"}
SYN_MAPS = {
    "demo-bay": {"min": {"x": 0.0, "y": 0.0}, "max": {"x": 1000.0, "y": 800.0}},
    "demo-ridge": {"min": {"x": -500.0, "y": -400.0}, "max": {"x": 500.0, "y": 400.0}},
}
_PLAYERS = {
    "9001": [("c9-1", "c9-alpha", "jett"), ("c9-2", "c9-bravo", "sova"), ("c9-3", "c9-charlie", "omen"),
             ("c9-4", "c9-delta", "killjoy"), ("c9-5", "c9-echo", "viper")],
    "9002": [("opp-1", "opp-alpha", "cypher"), ("opp-2", "opp-bravo", "killjoy"), ("opp-3", "opp-charlie", "sova"),
             ("opp-4", "opp-delta", "raze"), ("opp-5", "opp-echo", "viper")],
    "9003": [("rival-1", "rival-alpha", "cypher"), ("rival-2", "rival-bravo", "killjoy"), ("rival-3", "rival-charlie", "sova"),
             ("rival-4", "rival-delta", "jett"), ("rival-5", "rival-echo", "omen")],
}


def build_synthetic(seed: int = 7) -> Dict[str, Any]:
    rng = random.Random(seed)
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rounds: List[dict] = []
    casts: List[dict] = []
    kills: List[dict] = []
    games: List[dict] = []
    series_ids = {"demo-bay": "s-1", "demo-ridge": "s-2"}

    for map_name, bounds in SYN_MAPS.items():
        sid = series_ids[map_name]
        gid = f"g-{map_name}"
        games.append({
            "series_id": sid, "game_id": gid, "map": map_name, "bounds": bounds,
            "teams": {"9001": "Cloud9", "9002": "Synthetic Opponent"}, "valid": True, "patch": "demo",
        })
        minx, maxx = bounds["min"]["x"], bounds["max"]["x"]
        miny, maxy = bounds["min"]["y"], bounds["max"]["y"]
        w = maxx - minx
        h = maxy - miny
        # cell centres on the 28-column grid used by aggregate.map_grid_spec
        cols, rows = 28, round(28 * h / w)
        def cc(col, row):
            return (minx + (col + 0.5) / cols * w, miny + (row + 0.5) / rows * h)
        tw = cc(7, 16)    # trapwire cluster cell
        ab = cc(13, 9)    # alarmbot cluster cell
        op_cell = cc(22, 14)  # operator angle cell
        opp_team = "9002"
        # 24 rounds: rounds 1-12 Opp = defense, 13-24 Opp = attack (Cloud9 swaps)
        for i in range(1, 25):
            opp_side = "defense" if i <= 12 else "attack"
            c9_side = "attack" if i <= 12 else "defense"
            start = t0 + timedelta(minutes=2 * i, seconds=rng.randint(0, 20))
            rounds.append({
                "series_id": sid, "game_id": gid, "map": map_name, "round": i, "round_id": f"round-{i}",
                "start": start.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "live_start": (start + timedelta(seconds=30)).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "end": (start + timedelta(seconds=90)).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "sides": {"9001": c9_side, "9002": opp_side},
                "winner": rng.choice(["9001", "9002"]), "win_type": "opponentEliminated",
            })
            # Synthetic Opponent, defense: cypher trapwire at a fixed cluster (9 of 12 rounds)
            if opp_side == "defense":
                if i <= 9:
                    x = tw[0] + rng.uniform(-10, 10)
                    y = tw[1] + rng.uniform(-10, 10)
                    casts.append({
                        "series_id": sid, "game_id": gid, "map": map_name, "round": i,
                        "phase": "setup" if i % 4 else "live", "player_id": "opp-1", "player": "opp-alpha",
                        "team_id": opp_team, "team": "Synthetic Opponent", "character": "cypher",
                        "ability": "trapwire", "slot": "ABILITY_2", "side": "defense",
                        "x": round(x, 1), "y": round(y, 1),
                        "t": (start + timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                    })
                if i % 3 == 0:
                    casts.append({
                        "series_id": sid, "game_id": gid, "map": map_name, "round": i,
                        "phase": "setup", "player_id": "opp-2", "player": "opp-bravo",
                        "team_id": opp_team, "team": "Synthetic Opponent", "character": "killjoy",
                        "ability": "alarmbot", "slot": "ABILITY_1", "side": "defense",
                        "x": round(ab[0] + rng.uniform(-8, 8), 1), "y": round(ab[1] + rng.uniform(-8, 8), 1),
                        "t": (start + timedelta(seconds=8)).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                    })
                # an Operator kill from a fixed angle in a few rounds
                if i in (2, 5, 7, 10):
                    kills.append({
                        "series_id": sid, "game_id": gid, "map": map_name, "round": i,
                        "attacker_id": "opp-3", "attacker": "opp-charlie", "attacker_team_id": opp_team,
                        "attacker_team": "Synthetic Opponent", "attacker_character": "sova", "attacker_side": "defense",
                        "victim_id": "c9-1", "victim": "c9-alpha", "victim_team_id": "9001", "victim_team": "Cloud9",
                        "victim_character": "jett", "weapon": "operator",
                        "x": round(op_cell[0] + rng.uniform(-10, 10), 1), "y": round(op_cell[1] + rng.uniform(-10, 10), 1),
                        "t": (start + timedelta(seconds=45)).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                    })
            # Cloud9 attack: some noise casts so team filters matter
            if i % 2 == 0:
                casts.append({
                    "series_id": sid, "game_id": gid, "map": map_name, "round": i,
                    "phase": "live", "player_id": "c9-2", "player": "c9-bravo",
                    "team_id": "9001", "team": "Cloud9", "character": "sova",
                    "ability": "recon-bolt", "slot": "ABILITY_1", "side": c9_side,
                    "x": round(minx + 0.5 * w + rng.uniform(-20, 20), 1), "y": round(miny + 0.5 * h + rng.uniform(-20, 20), 1),
                    "t": (start + timedelta(seconds=50)).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                })

    rounds.sort(key=lambda r: (r["map"], r["round"]))
    return {
        "meta": {
            "source": "Vantage synthetic demo dataset (not GRID data)",
            "license": "Synthetic — MIT, bundled with the project",
            "generated_at": "2026-01-01T00:00:00Z",
            "series_ids": ["s-1", "s-2"],
            "maps": SYN_MAPS,
            "counts": {
                "series_used": 2, "games": len(games), "rounds": len(rounds),
                "casts": len(casts), "kills": len(kills),
            },
        },
        "games": games,
        "rounds": rounds,
        "casts": casts,
        "kills": kills,
    }
