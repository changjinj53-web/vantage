"""Turn GRID VALORANT event feeds + ability supplements into a flat dataset.

What is extracted
-----------------
* ``games``  — one entry per VALORANT map played (map name + map bounds, teams)
* ``rounds`` — round start / freeze-time end / end timestamps, team sides,
               winner and win type
* ``casts``  — one row per ability cast recorded in the ability supplement:
               who, which agent, which ability, when (setup vs live phase),
               the round it belongs to and its map position (x, y)
* ``kills``  — one row per kill: attacker, victim, weapon, position, round

Everything is derived from the public starter repository; the raw data is
read from ``STL_DATA_DIR`` and never copied into the project.
"""
from __future__ import annotations

import bisect
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from . import data as _data

_SIDE_NORMALIZE = {
    "attacker": "attack",
    "attacker ": "attack",
    "defender": "defense",
    "defense": "defense",
    "attack": "attack",
}


def parse_ts(value: str) -> float:
    """ISO-8601 timestamp (GRID uses ``...Z``) → POSIX seconds."""
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def norm_side(side: Optional[str]) -> Optional[str]:
    if not side:
        return None
    return _SIDE_NORMALIZE.get(str(side).strip().lower(), str(side).strip().lower())


def _character_name(character: Optional[Dict[str, Any]]) -> Optional[str]:
    if not character:
        return None
    return character.get("name") or character.get("id")


def _find_round(sorted_rounds: List[dict], ts: float) -> Optional[dict]:
    """Return the round whose [start, next_start) window contains ``ts``."""
    starts = [r["_start_ts"] for r in sorted_rounds]
    idx = bisect.bisect_right(starts, ts) - 1
    if idx < 0:
        return None
    r = sorted_rounds[idx]
    if r.get("_end_ts") is not None and ts > r["_end_ts"] + 5.0:
        return None  # after the round ended and before the next one started
    return r


def parse_series(
    series_row: Dict[str, str],
    ddir: Path,
    games_meta: Optional[Dict[str, Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Parse one VALORANT series (event feed + ability supplement)."""
    ddir = Path(ddir)
    series_id = str(series_row["series_id"])
    events_path = ddir / series_row["file"]
    supp_path = ddir / series_row["ability_supplement"]

    rounds: Dict[Tuple[str, str], dict] = {}
    sides_by_round: Dict[Tuple[str, str], Dict[str, str]] = {}
    games: Dict[str, dict] = {}
    # roster is per game: players switch agents between maps of a series
    players: Dict[str, Dict[str, dict]] = {}
    kills_raw: List[dict] = []
    valid = True

    cur_game: Optional[str] = None

    for env in _data.iter_jsonl(events_path):
        occurred = env.get("occurredAt")
        for ev in env.get("events", []):
            typ = ev.get("type")

            if ev.get("includesFullState"):
                ss = ev.get("seriesState")
                if isinstance(ss, dict) and "valid" in ss:
                    valid = bool(ss["valid"])

            if typ == "game-started-round":
                actor = ev.get("actor") or {}
                st = actor.get("state") or {}
                gid = str(st.get("id") or cur_game)
                if not gid:
                    continue
                cur_game = gid
                mp = st.get("map") or {}
                g = games.setdefault(
                    gid,
                    {"game_id": gid, "series_id": series_id, "map": mp.get("name"), "bounds": mp.get("bounds"), "teams": {}},
                )
                if mp.get("name"):
                    g["map"] = mp["name"]
                if mp.get("bounds"):
                    g["bounds"] = mp["bounds"]
                roster = players.setdefault(gid, {})
                for tm in st.get("teams", []) or []:
                    tid = str(tm.get("id"))
                    g["teams"][tid] = tm.get("name")
                    for pl in tm.get("players", []) or []:
                        pid = str(pl.get("id"))
                        entry = roster.setdefault(pid, {"player_id": pid, "name": pl.get("name"), "team_id": tid, "character": None})
                        entry["name"] = pl.get("name") or entry.get("name")
                        entry["team_id"] = tid
                        ch = _character_name(pl.get("character"))
                        if ch:
                            entry["character"] = ch
                seg = ((actor.get("stateDelta") or {}).get("segments") or [])
                if not seg:
                    continue
                rid = str(seg[0].get("id"))
                rnum = seg[0].get("sequenceNumber")
                key = (gid, rid)
                rd = rounds.setdefault(key, {"round_id": rid, "game_id": gid, "number": rnum})
                rd["number"] = rnum
                rd["start"] = occurred
                sides_by_round[key] = {
                    str(tm.get("id")): norm_side(tm.get("side")) for tm in st.get("teams", []) or []
                }

            elif typ == "round-ended-freezetime":
                actor = ev.get("actor") or {}
                rid = str(actor.get("id") or ((actor.get("stateDelta") or {}).get("id") or ""))
                key = (cur_game, rid)
                if key in rounds:
                    rounds[key]["live_start"] = occurred

            elif typ == "game-ended-round":
                actor = ev.get("actor") or {}
                seg = ((actor.get("stateDelta") or {}).get("segments") or [])
                rid = str(seg[0].get("id")) if seg else None
                key = (cur_game, rid)
                if rid and key in rounds:
                    rounds[key]["end"] = occurred

            elif typ == "team-won-round":
                target = ev.get("target") or {}
                actor = ev.get("actor") or {}
                rid = str(target.get("id") or "")
                key = (cur_game, rid)
                if key in rounds:
                    winner = actor.get("id")
                    rounds[key]["winner"] = str(winner) if winner is not None else None
                    tdelta = (target.get("stateDelta") or {}).get("teams") or []
                    if tdelta:
                        rounds[key]["win_type"] = tdelta[0].get("winType")

            elif typ == "player-killed-player":
                actor = ev.get("actor") or {}
                target = ev.get("target") or {}
                adelta = actor.get("stateDelta") or {}
                gdelta = adelta.get("game") or {}
                wk = gdelta.get("weaponKills") or {}
                weapon = next(iter(wk.keys()), None) if isinstance(wk, dict) and wk else None
                pos = ((actor.get("state") or {}).get("game") or {}).get("position") or {}
                kills_raw.append(
                    {
                        "t": occurred,
                        "game_hint": cur_game,
                        "attacker_id": str(actor.get("id")),
                        "victim_id": str(target.get("id")),
                        "weapon": weapon,
                        "x": pos.get("x"),
                        "y": pos.get("y"),
                    }
                )

    # ---- rounds with sides, sorted per game ---------------------------------
    round_objs: List[dict] = []
    by_game: Dict[str, List[dict]] = {}
    for (gid, rid), rd in rounds.items():
        if not rd.get("start"):
            continue
        g = games.get(gid, {})
        r = {
            "series_id": series_id,
            "game_id": gid,
            "map": g.get("map"),
            "round": rd.get("number"),
            "round_id": rid,
            "start": rd.get("start"),
            "live_start": rd.get("live_start"),
            "end": rd.get("end"),
            "sides": sides_by_round.get((gid, rid), {}),
            "winner": rd.get("winner"),
            "win_type": rd.get("win_type"),
            "_start_ts": parse_ts(rd["start"]),
            "_end_ts": parse_ts(rd["end"]) if rd.get("end") else None,
        }
        round_objs.append(r)
        by_game.setdefault(gid, []).append(r)
    for lst in by_game.values():
        lst.sort(key=lambda r: r["_start_ts"])

    # ---- ability casts from the supplement ----------------------------------
    casts: List[dict] = []
    unmapped = 0
    if supp_path.exists():
        for d in _data.iter_jsonl(supp_path):
            if d.get("in_grid") is False:
                continue
            gid = str(d.get("game_id") or "")
            occurred = d.get("occurred_at")
            if not occurred:
                unmapped += 1
                continue
            ts = parse_ts(occurred)
            r = _find_round(by_game.get(gid, []), ts)
            if r is None:
                unmapped += 1
                continue
            pos = (
                ((d.get("interpolated") or {}).get("position"))
                or ((d.get("frame_after") or {}).get("position"))
                or ((d.get("frame_before") or {}).get("position"))
                or {}
            )
            x, y = pos.get("x"), pos.get("y")
            if x is None or y is None:
                unmapped += 1
                continue
            pid = str(d.get("player_id") or "")
            pl = (players.get(gid) or {}).get(pid) or {}
            tid = pl.get("team_id")
            phase = "setup" if (r.get("live_start") and occurred < r["live_start"]) else "live"
            casts.append(
                {
                    "series_id": series_id,
                    "game_id": gid,
                    "map": r.get("map"),
                    "round": r.get("round"),
                    "phase": phase,
                    "player_id": pid,
                    "player": pl.get("name"),
                    "team_id": tid,
                    "team": (games.get(gid, {}).get("teams") or {}).get(tid),
                    "character": pl.get("character"),
                    "ability": d.get("ability"),
                    "slot": d.get("slot"),
                    "side": (r.get("sides") or {}).get(tid),
                    "x": round(float(x), 1),
                    "y": round(float(y), 1),
                    "t": occurred,
                }
            )

    # ---- kills mapped to rounds --------------------------------------------
    kills: List[dict] = []
    for k in kills_raw:
        if k.get("x") is None or k.get("y") is None or not k.get("t"):
            continue
        ts = parse_ts(k["t"])
        gid = k.get("game_hint")
        r = _find_round(by_game.get(gid, []), ts) if gid else None
        if r is None:
            continue
        a = (players.get(gid) or {}).get(k["attacker_id"]) or {}
        v = (players.get(gid) or {}).get(k["victim_id"]) or {}
        aid, vid = a.get("team_id"), v.get("team_id")
        kills.append(
            {
                "series_id": series_id,
                "game_id": gid,
                "map": r.get("map"),
                "round": r.get("round"),
                "attacker_id": k["attacker_id"],
                "attacker": a.get("name"),
                "attacker_team_id": aid,
                "attacker_team": (games.get(gid, {}).get("teams") or {}).get(aid),
                "attacker_character": a.get("character"),
                "attacker_side": (r.get("sides") or {}).get(aid),
                "victim_id": k["victim_id"],
                "victim": v.get("name"),
                "victim_team_id": vid,
                "victim_team": (games.get(gid, {}).get("teams") or {}).get(vid),
                "victim_character": v.get("character"),
                "weapon": k.get("weapon"),
                "x": round(float(k["x"]), 1),
                "y": round(float(k["y"]), 1),
                "t": k["t"],
            }
        )

    # ---- per-game validity (meta/games.csv is authoritative when present) --
    gm = games_meta or {}
    out_games = []
    for gid, g in games.items():
        meta_row = gm.get(gid)
        if meta_row is not None and "session_valid" in meta_row:
            game_valid = str(meta_row["session_valid"]).strip().lower() == "true"
        else:
            game_valid = valid
        out_games.append(
            {
                "series_id": series_id,
                "game_id": gid,
                "map": g.get("map"),
                "bounds": g.get("bounds"),
                "teams": g.get("teams", {}),
                "valid": game_valid,
                "patch": (meta_row or {}).get("patch"),
            }
        )

    for r in round_objs:
        r.pop("_start_ts", None)
        r.pop("_end_ts", None)

    return {
        "series_id": series_id,
        "valid": valid,
        "games": out_games,
        "rounds": round_objs,
        "casts": casts,
        "kills": kills,
        "unmapped_casts": unmapped,
    }


def build_dataset(
    ddir: Path,
    limit: Optional[int] = None,
    team: Optional[str] = None,
    include_invalid: bool = False,
    progress: Optional[callable] = None,
) -> Dict[str, Any]:
    """Parse every (filtered) VALORANT series and merge into one dataset dict."""
    ddir = Path(ddir)
    rows = _data.load_series_index(ddir)
    if team:
        needle = team.lower()
        rows = [r for r in rows if needle in r.get("teams", "").lower()]
    if limit:
        rows = rows[:limit]
    games_meta = _data.load_games_meta(ddir)

    dataset: Dict[str, Any] = {
        "meta": {
            "source": "GRID esports data — Cloud9 x JetBrains Sky's The Limit 2026 starter (val)",
            "license": "GRID hackathon data licence — derived aggregates only; raw data is not redistributed",
            "generated_at": iso_now(),
            "series_ids": [],
            "maps": {},
            "counts": {},
        },
        "games": [],
        "rounds": [],
        "casts": [],
        "kills": [],
    }
    skipped_series = 0
    skipped_games = 0
    unmapped_total = 0

    for i, row in enumerate(rows, 1):
        res = parse_series(row, ddir, games_meta)
        if progress:
            progress(i, len(rows), row)
        if not res["valid"] and not include_invalid:
            skipped_series += 1
            continue
        valid_games = {g["game_id"] for g in res["games"] if g["valid"] or include_invalid}
        if not valid_games:
            skipped_series += 1
            continue
        skipped_games += len(res["games"]) - len(valid_games)

        dataset["meta"]["series_ids"].append(res["series_id"])
        for g in res["games"]:
            if g["game_id"] not in valid_games:
                continue
            if g.get("map") and g.get("bounds"):
                dataset["meta"]["maps"][g["map"]] = g["bounds"]
            dataset["games"].append(g)
        dataset["rounds"].extend(r for r in res["rounds"] if r["game_id"] in valid_games)
        dataset["casts"].extend(c for c in res["casts"] if c["game_id"] in valid_games)
        dataset["kills"].extend(k for k in res["kills"] if k["game_id"] in valid_games)
        unmapped_total += res.get("unmapped_casts", 0)

    dataset["meta"]["counts"] = {
        "series_scanned": len(rows),
        "series_used": len(dataset["meta"]["series_ids"]),
        "series_skipped_invalid": skipped_series,
        "games": len(dataset["games"]),
        "games_skipped_invalid": skipped_games,
        "rounds": len(dataset["rounds"]),
        "casts": len(dataset["casts"]),
        "kills": len(dataset["kills"]),
        "casts_unmapped": unmapped_total,
    }
    return dataset
