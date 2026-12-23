"""Vantage unit tests — stdlib unittest, no GRID data required.

    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import csv
import gzip
import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

try:
    import zstandard  # type: ignore
except ImportError:  # pragma: no cover
    zstandard = None

from vantage import aggregate as agg
from vantage import cli, extract, server
from vantage.synthetic import build_synthetic


def _write_zst(path: Path, lines) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = ("\n".join(json.dumps(x) for x in lines) + "\n").encode("utf-8")
    if zstandard is None:
        raise unittest.SkipTest("zstandard not installed")
    with open(path, "wb") as fh:
        fh.write(zstandard.ZstdCompressor().compress(raw))


class SyntheticDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = build_synthetic()

    def test_summary(self):
        s = agg.dataset_summary(self.ds)
        self.assertEqual(set(s["maps"]), {"demo-bay", "demo-ridge"})
        self.assertIn("Synthetic Opponent", [t["name"] for t in s["teams"]])
        self.assertIn("cypher", s["characters"])
        self.assertIn("trapwire", s["abilities"])

    def test_team_resolution_by_name_and_id(self):
        self.assertEqual(agg.resolve_team(self.ds, "Synthetic Opponent")[0], "9002")
        self.assertEqual(agg.resolve_team(self.ds, "9002")[1], "Synthetic Opponent")
        self.assertEqual(agg.resolve_team(self.ds, "no-such-team"), (None, None))

    def test_grid_mapping(self):
        bounds = {"min": {"x": 0.0, "y": 0.0}, "max": {"x": 1000.0, "y": 800.0}}
        cols, rows = agg.map_grid_spec(bounds, 28)
        self.assertEqual(cols, 28)
        self.assertEqual(rows, round(28 * 800 / 1000))
        self.assertEqual(agg.cell_of(bounds, 0, 0, cols, rows), (0, 0))
        self.assertEqual(agg.cell_of(bounds, 999.9, 799.9, cols, rows), (cols - 1, rows - 1))
        # out-of-bounds clamps instead of crashing
        self.assertEqual(agg.cell_of(bounds, -50, 5000, cols, rows), (0, rows - 1))
        cx, cy = agg.cell_center(bounds, 0, 0, cols, rows)
        self.assertGreater(cx, 0)
        self.assertGreater(cy, 0)

    def test_heatmap_round_counts_and_share(self):
        hm = agg.heatmap(self.ds, team="Synthetic Opponent", map_="demo-bay", side="defense")
        self.assertEqual(hm["rounds_total"], 12)
        self.assertEqual(hm["casts"], 9 + 4)  # 9 trapwires + 4 alarmbots
        # the trapwire cluster is 9 of 12 rounds in one cell (3x3 jitter stays inside one cell)
        self.assertEqual(hm["top_cells"][0]["rounds"], 9)
        self.assertAlmostEqual(hm["top_cells"][0]["share_rounds"], 9 / 12, places=3)
        self.assertEqual(max(max(r) for r in hm["grid"]), hm["max"])

    def test_ability_and_phase_filters(self):
        hm = agg.heatmap(self.ds, team="Synthetic Opponent", map_="demo-bay", side="defense", ability="trapwire")
        self.assertEqual(hm["casts"], 9)
        self.assertEqual(hm["rounds_with_cast"], 9)
        setup = agg.heatmap(self.ds, team="Synthetic Opponent", map_="demo-bay", side="defense", ability="trapwire", phase="setup")
        live = agg.heatmap(self.ds, team="Synthetic Opponent", map_="demo-bay", side="defense", ability="trapwire", phase="live")
        # rounds 4 and 8 are the live-phase trapwires (7 are setup)
        self.assertEqual(live["casts"], 2)
        self.assertEqual(setup["casts"], 7)

    def test_attack_side_is_separate(self):
        hm = agg.heatmap(self.ds, team="Synthetic Opponent", map_="demo-bay", side="attack")
        self.assertEqual(hm["rounds_total"], 12)
        self.assertEqual(hm["casts"], 0)  # the synthetic opponent only casts on defense

    def test_insights_have_claims_and_evidence(self):
        ins = agg.top_insights(self.ds, team="Synthetic Opponent", map_="demo-bay", side="defense")
        self.assertTrue(ins)
        top = ins[0]
        self.assertEqual(top["character"], "cypher")
        self.assertEqual(top["ability"], "trapwire")
        m = top["metrics"]
        self.assertEqual(m["rounds_total"], 12)
        self.assertEqual(m["rounds_with_cast"], 9)
        self.assertEqual(m["top_cell_rounds"], 9)
        self.assertIn("Synthetic Opponent", top["claim"])
        self.assertIn("Cypher Trapwire", top["claim"])
        self.assertEqual(top["confidence"], "medium")
        self.assertTrue(top["anti_strat"])

    def test_operator_profile(self):
        op = agg.operator_profile(self.ds, team="Synthetic Opponent", map_="demo-bay", side="defense", weapon="operator")
        self.assertEqual(op["kills"], 4)
        self.assertEqual(op["rounds_with_kill"], 4)
        self.assertEqual(op["rounds_total"], 12)
        self.assertEqual(op["players"][0]["player"], "opp-charlie")
        self.assertEqual(op["players"][0]["kills"], 4)
        self.assertEqual(op["top_cells"][0]["kills"], 4)

    def test_error_on_unknown_map_or_team(self):
        with self.assertRaises(ValueError):
            agg.heatmap(self.ds, team="Synthetic Opponent", map_="nope")
        with self.assertRaises(ValueError):
            agg.top_insights(self.ds, team="nope", map_="demo-bay")


class ExtractFixtureTests(unittest.TestCase):
    """End-to-end parse of a tiny GRID-shaped series (events + supplement)."""

    def setUp(self):
        if zstandard is None:
            self.skipTest("zstandard not installed")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        self.ddir = d
        (d / "val").mkdir(parents=True)
        (d / "meta").mkdir(parents=True)
        (d / "val-ability-supplements").mkdir(parents=True)

        gid = "game-1"
        bounds = {"min": {"x": 0.0, "y": 0.0}, "max": {"x": 1000.0, "y": 1000.0}}
        teams = [
            {"id": "10", "name": "Alpha", "side": "defender", "players": [
                {"id": "p1", "name": "a1", "character": {"name": "cypher"}},
                {"id": "p2", "name": "a2", "character": {"name": "sova"}},
            ]},
            {"id": "20", "name": "Beta", "side": "attacker", "players": [
                {"id": "p3", "name": "b1", "character": {"name": "jett"}},
                {"id": "p4", "name": "b2", "character": {"name": "omen"}},
            ]},
        ]

        def round_start(n, t, side_a="defender"):
            tms = [dict(teams[0], side=side_a), dict(teams[1], side="attacker" if side_a == "defender" else "defender")]
            return {"occurredAt": t, "events": [{
                "id": f"rs{n}", "type": "game-started-round", "includesFullState": True,
                "actor": {"type": "game", "id": gid,
                          "state": {"id": gid, "map": {"name": "testmap", "bounds": bounds}, "teams": tms},
                          "stateDelta": {"id": gid, "segments": [{"id": f"round-{n}", "type": "round", "sequenceNumber": n, "started": True}]}},
                "target": {"type": "round", "id": f"round-{n}"},
            }]}

        events = [
            {"occurredAt": "2026-01-01T00:00:00.000Z", "events": [{
                "id": "s0", "type": "series-started-game", "includesFullState": True,
                "actor": {"type": "series", "id": "555", "stateDelta": {"id": "555", "games": [{"id": gid, "started": True}]}},
                "seriesState": {"id": "555", "valid": True, "games": [{"id": gid}]},
            }]},
            round_start(1, "2026-01-01T00:01:00.000Z"),
            {"occurredAt": "2026-01-01T00:01:30.000Z", "events": [{
                "id": "f1", "type": "round-ended-freezetime",
                "actor": {"type": "round", "id": "round-1"},
                "target": {"type": "freezetime", "id": "freezetime-1"},
            }]},
            {"occurredAt": "2026-01-01T00:02:00.000Z", "events": [{
                "id": "k1", "type": "player-killed-player",
                "actor": {"type": "player", "id": "p3",
                          "stateDelta": {"game": {"weaponKills": {"operator": 1}}},
                          "state": {"id": "p3", "name": "b1", "teamId": "20", "side": "attacker",
                                    "game": {"position": {"x": 500, "y": 500}}}},
                "target": {"type": "player", "id": "p1"},
            }]},
            {"occurredAt": "2026-01-01T00:02:30.000Z", "events": [{
                "id": "w1", "type": "team-won-round",
                "actor": {"type": "team", "id": "20"},
                "target": {"type": "round", "id": "round-1", "stateDelta": {"teams": [{"id": "20", "won": True, "winType": "opponentEliminated"}]}},
            }]},
            {"occurredAt": "2026-01-01T00:03:00.000Z", "events": [{
                "id": "e1", "type": "game-ended-round",
                "actor": {"type": "game", "id": gid, "stateDelta": {"segments": [{"id": "round-1", "finished": True}]}},
            }]},
            round_start(2, "2026-01-01T00:04:00.000Z", side_a="attacker"),
            {"occurredAt": "2026-01-01T00:04:30.000Z", "events": [{
                "id": "f2", "type": "round-ended-freezetime",
                "actor": {"type": "round", "id": "round-2"}, "target": {"type": "freezetime", "id": "freezetime-1"},
            }]},
            {"occurredAt": "2026-01-01T00:05:00.000Z", "events": [{
                "id": "w2", "type": "team-won-round",
                "actor": {"type": "team", "id": "10"},
                "target": {"type": "round", "id": "round-2", "stateDelta": {"teams": [{"id": "10", "won": True, "winType": "bombDefused"}]}},
            }]},
            {"occurredAt": "2026-01-01T00:06:00.000Z", "events": [{
                "id": "e2", "type": "game-ended-round",
                "actor": {"type": "game", "id": gid, "stateDelta": {"segments": [{"id": "round-2", "finished": True}]}},
            }]},
        ]
        _write_zst(d / "val" / "events_555_grid.jsonl.zst", events)

        def cast(t, pid, ability):
            return {"series_id": "555", "game_id": gid, "grid_event_id": "x", "in_grid": True,
                    "occurred_at": t, "player_id": pid, "ability": ability, "slot": "ABILITY_1",
                    "interpolated": {"position": {"x": 250.0, "y": 250.0, "z": 0.0}}}

        supp = [
            cast("2026-01-01T00:01:10.000Z", "p1", "trapwire"),   # round 1, setup
            cast("2026-01-01T00:02:00.000Z", "p1", "cyber-cage"), # round 1, live
            cast("2026-01-01T00:04:10.000Z", "p1", "trapwire"),   # round 2, setup (Alpha now attacker)
            cast("2026-01-01T00:03:30.000Z", "p1", "trapwire"),   # between rounds -> unmapped
        ]
        _write_zst(d / "val-ability-supplements" / "555.jsonl.zst", supp)

        with (d / "val" / "series.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["series_id", "event", "stage", "scheduled_start", "teams", "file", "ability_supplement"])
            w.writerow(["555", "Test Cup", "Final", "2026-01-01T00:00:00Z", "Alpha vs Beta",
                        "val/events_555_grid.jsonl.zst", "val-ability-supplements/555.jsonl.zst"])
        with (d / "meta" / "games.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["title", "series_id", "game_id", "map", "patch", "session_valid"])
            w.writerow(["val", "555", gid, "testmap", "10.0", "True"])
        self.ds = extract.build_dataset(d)

    def test_rounds_and_sides(self):
        rounds = self.ds["rounds"]
        self.assertEqual(len(rounds), 2)
        r1, r2 = sorted(rounds, key=lambda r: r["round"])
        self.assertEqual(r1["sides"], {"10": "defense", "20": "attack"})
        self.assertEqual(r2["sides"], {"10": "attack", "20": "defense"})
        self.assertEqual(r1["winner"], "20")
        self.assertEqual(r1["win_type"], "opponentEliminated")
        self.assertEqual(r2["win_type"], "bombDefused")
        self.assertIsNotNone(r1["live_start"])

    def test_casts_round_phase_and_character(self):
        casts = self.ds["casts"]
        self.assertEqual(len(casts), 3)  # the between-rounds cast is dropped
        self.assertEqual(self.ds["meta"]["counts"]["casts_unmapped"], 1)
        c1 = [c for c in casts if c["round"] == 1 and c["phase"] == "setup"][0]
        self.assertEqual(c1["ability"], "trapwire")
        self.assertEqual(c1["character"], "cypher")
        self.assertEqual(c1["team"], "Alpha")
        self.assertEqual(c1["side"], "defense")
        c2 = [c for c in casts if c["round"] == 1 and c["phase"] == "live"][0]
        self.assertEqual(c2["ability"], "cyber-cage")
        c3 = [c for c in casts if c["round"] == 2][0]
        self.assertEqual(c3["side"], "attack")  # Alpha swapped sides in round 2

    def test_kill_extracted_with_weapon(self):
        kills = self.ds["kills"]
        self.assertEqual(len(kills), 1)
        k = kills[0]
        self.assertEqual(k["weapon"], "operator")
        self.assertEqual(k["attacker"], "b1")
        self.assertEqual(k["attacker_team"], "Beta")
        self.assertEqual(k["attacker_character"], "jett")
        self.assertEqual(k["round"], 1)

    def test_heatmap_on_parsed_fixture(self):
        hm = agg.heatmap(self.ds, team="Alpha", map_="testmap")
        self.assertEqual(hm["rounds_total"], 2)
        self.assertEqual(hm["casts"], 3)
        hm_def = agg.heatmap(self.ds, team="Alpha", map_="testmap", side="defense")
        self.assertEqual(hm_def["rounds_total"], 1)
        self.assertEqual(hm_def["casts"], 2)


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = build_synthetic()
        cls.httpd = server.make_server(cls.ds, "127.0.0.1", 0)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as r:
            return r.status, r.read().decode("utf-8")

    def test_index_html(self):
        status, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("VANTAGE", body)

    def test_summary_and_heatmap(self):
        status, body = self.get("/api/summary")
        self.assertEqual(status, 200)
        s = json.loads(body)
        self.assertIn("demo-bay", s["maps"])

        status, body = self.get("/api/heatmap?team=Synthetic%20Opponent&map=demo-bay&side=defense")
        self.assertEqual(status, 200)
        hm = json.loads(body)
        self.assertEqual(hm["rounds_total"], 12)
        self.assertEqual(hm["casts"], 13)

    def test_insights_and_operators(self):
        status, body = self.get("/api/insights?team=Synthetic%20Opponent&map=demo-bay&side=defense")
        self.assertEqual(status, 200)
        ins = json.loads(body)["insights"]
        self.assertTrue(ins)
        self.assertEqual(ins[0]["ability"], "trapwire")

        status, body = self.get("/api/operators?team=Synthetic%20Opponent&map=demo-bay&side=defense")
        self.assertEqual(status, 200)
        op = json.loads(body)
        self.assertEqual(op["kills"], 4)

    def test_bad_request(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/api/heatmap?team=Synthetic%20Opponent&map=nope")
        self.assertEqual(ctx.exception.code, 400)


class CliRoundTripTests(unittest.TestCase):
    def test_save_load_dataset_roundtrip(self):
        ds = build_synthetic()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "d.json.gz"
            cli.save_dataset(ds, path)
            back = cli.load_dataset(path)
            self.assertEqual(back["meta"]["counts"], ds["meta"]["counts"])
            # gzip payload is valid JSON
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["meta"]["maps"].keys(), ds["meta"]["maps"].keys())


if __name__ == "__main__":
    unittest.main()
