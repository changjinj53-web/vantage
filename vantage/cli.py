"""Vantage command line interface.

    python -m vantage ingest --data-dir ../stl-hackathon-2026-grid-starter
    python -m vantage report --dataset build/dataset.json.gz --team "NRG" --map fracture --side defense
    python -m vantage serve  --dataset build/dataset.json.gz --port 8765
    python -m vantage serve  --synthetic            # no GRID data needed
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from . import aggregate as agg
from . import data as data_mod
from . import extract
from .synthetic import build_synthetic

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_WEB_DIR = PROJECT_ROOT / "web"
DEFAULT_DATASET = PROJECT_ROOT / "build" / "dataset.json.gz"


def save_dataset(ds: Dict[str, Any], path: Path) -> int:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(ds, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if str(path).endswith(".gz"):
        with gzip.open(path, "wb", compresslevel=6) as fh:
            fh.write(payload)
    else:
        path.write_bytes(payload)
    return len(payload)


def load_dataset(path: Path) -> Dict[str, Any]:
    path = Path(path)
    if str(path).endswith(".gz"):
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return json.load(fh)
    return json.loads(path.read_text(encoding="utf-8"))


def _dataset_from_args(args) -> Dict[str, Any]:
    if getattr(args, "synthetic", False):
        return build_synthetic()
    path = Path(getattr(args, "dataset", None) or DEFAULT_DATASET)
    if not path.exists():
        sys.exit(
            f"dataset not found: {path}\nRun `python -m vantage ingest --data-dir <GRID repo>` first, "
            "or pass --synthetic to try the dashboard without GRID data."
        )
    return load_dataset(path)


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #

def cmd_ingest(args) -> int:
    ddir = data_mod.data_dir(args.data_dir)
    if not (ddir / "val" / "series.csv").exists():
        sys.exit(
            f"GRID data repo not found at {ddir}. Clone "
            "https://github.com/cloud9esports/stl-hackathon-2026-grid-starter and pass --data-dir."
        )

    def progress(i: int, n: int, row: dict) -> None:
        print(f"[{i}/{n}] series {row.get('series_id')}  {row.get('teams')}", file=sys.stderr)

    print(f"Reading VALORANT data from {ddir}", file=sys.stderr)
    ds = extract.build_dataset(ddir, limit=args.limit, team=args.team, include_invalid=args.include_invalid, progress=progress)
    out = Path(args.out)
    raw_size = save_dataset(ds, out)
    counts = ds["meta"]["counts"]
    print(json.dumps({"out": str(out), "json_bytes": raw_size, "counts": counts}, indent=2))
    return 0


def cmd_report(args) -> int:
    ds = _dataset_from_args(args)
    team = args.team or (agg.dataset_summary(ds)["teams"][0]["name"] if agg.dataset_summary(ds)["teams"] else None)
    if not team:
        sys.exit("no team given and dataset has no teams")
    if not args.map:
        sys.exit("--map is required (one of: " + ", ".join(agg.dataset_summary(ds)["maps"]) + ")")
    side = args.side
    phase = args.phase

    hm = agg.heatmap(ds, team=team, map_=args.map, side=side, phase=phase)
    print(f"== Vantage report — {team} on {args.map} ({side or 'both sides'}) ==")
    print(
        f"rounds analysed: {hm['rounds_total']}  |  casts: {hm['casts']}  |  "
        f"rounds with a cast: {hm['rounds_with_cast']}  |  series: {hm['series']}  |  games: {hm['games']}"
    )
    insights = agg.top_insights(ds, team=team, map_=args.map, side=side, phase=phase, limit=args.limit)
    print(f"\nTop {len(insights)} utility insights (sample size shown on every line):")
    for i, ins in enumerate(insights, 1):
        m = ins["metrics"]
        print(f"\n{i}. [{ins['confidence']}] {ins['claim']}")
        print(
            f"   evidence: rounds {m['rounds_total']} | rounds with cast {m['rounds_with_cast']} "
            f"| casts {m['casts']} ({m['casts_per_round']}/round) | top-cell casts {m['top_cell_casts']} "
            f"| series {m['series']}"
        )
        print(f"   anti-strat: {ins['anti_strat']}")

    if args.operators:
        op = agg.operator_profile(ds, team=team, map_=args.map, side=side, weapon=args.weapon)
        print(
            f"\n== Operator profile ({op['weapon']}): {op['kills']} kills in {op['rounds_with_kill']} of "
            f"{op['rounds_total']} rounds ({round(op['share_rounds'] * 100)}%) =="
        )
        for p in op["players"]:
            print(f"   {p['player']} ({p['character']}) — {p['kills']} kills in {p['rounds']} rounds")
        for c in op["top_cells"]:
            print(f"   cell ({c['col']},{c['row']}) — {c['kills']} kills, {c['rounds']} rounds ({round(c['share_rounds'] * 100)}%)")
    return 0


def cmd_summary(args) -> int:
    ds = _dataset_from_args(args)
    s = agg.dataset_summary(ds)
    s["teams"] = s["teams"][:30]
    print(json.dumps(s, indent=2, ensure_ascii=False))
    return 0


def cmd_serve(args) -> int:
    from .server import make_server

    ds = _dataset_from_args(args)
    httpd = make_server(ds, args.host, args.port, web_dir=Path(args.web_dir))
    host, port = httpd.server_address[:2]
    print(f"Vantage dashboard: http://{host}:{port}/  (Ctrl+C to stop)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()
    return 0


# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vantage", description="Vantage — Cloud9 VALORANT utility atlas")
    sub = p.add_subparsers(dest="command", required=True)

    ing = sub.add_parser("ingest", help="parse the GRID starter repo into a dataset cache")
    ing.add_argument("--data-dir", default=None, help="path to stl-hackathon-2026-grid-starter (or STL_DATA_DIR)")
    ing.add_argument("--out", default=str(DEFAULT_DATASET))
    ing.add_argument("--team", default=None, help="only series whose teams field contains this text (e.g. Cloud9)")
    ing.add_argument("--limit", type=int, default=None)
    ing.add_argument("--include-invalid", action="store_true", help="keep games GRID flags invalid (session_valid=false)")
    ing.set_defaults(func=cmd_ingest)

    rep = sub.add_parser("report", help="print insights for one team/map/side")
    rep.add_argument("--dataset", default=None)
    rep.add_argument("--synthetic", action="store_true")
    rep.add_argument("--team", default=None)
    rep.add_argument("--map", default=None, dest="map")
    rep.add_argument("--side", choices=["attack", "defense"], default=None)
    rep.add_argument("--phase", choices=["setup", "live"], default=None)
    rep.add_argument("--limit", type=int, default=6)
    rep.add_argument("--operators", action="store_true", help="also print the Operator (sniper) profile")
    rep.add_argument("--weapon", default="operator")
    rep.set_defaults(func=cmd_report)

    summ = sub.add_parser("summary", help="dataset summary JSON")
    summ.add_argument("--dataset", default=None)
    summ.add_argument("--synthetic", action="store_true")
    summ.set_defaults(func=cmd_summary)

    srv = sub.add_parser("serve", help="local dashboard (API + static page)")
    srv.add_argument("--dataset", default=None)
    srv.add_argument("--synthetic", action="store_true")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8765)
    srv.add_argument("--web-dir", default=str(DEFAULT_WEB_DIR))
    srv.set_defaults(func=cmd_serve)
    return p


def main(argv: Optional[list] = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
