# Vantage — a VALORANT utility atlas for Cloud9 coaches

**Cloud9 × JetBrains: Sky's The Limit Hackathon 2026 — Category 1 (VALORANT Tactical Scouting)**
*Utility Placement & Ability Analysis Engine / Operator Tendency Profiler.*

> Round-by-round **cast-position heatmaps** from the official GRID esports data — with the **sample size printed on
> every claim** and a coach-ready anti-strat line beside it.

Vantage turns the GRID VALORANT event feeds and the ability supplement into one screen a Cloud9 analyst can use before
a match: pick the opponent, the map and the side, and see where that team's players stand when they cast each ability,
how reliably they repeat it (rounds, casts, series), and what to do about it.

Pipeline diagram and module map: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## What it shows (real numbers from the GRID starter)

Run on the 28 Cloud9 VALORANT series available in the starter repo (VCT Americas 2025 Kickoff / Stage 1 / Stage 2
+ Game Changers NA 2026 Split 2) — **69 maps, 1,408 rounds, 48,533 ability casts, 9,844 kills, 0 unmapped casts**:

| Opponent · map · side | Insight (auto-generated) | Evidence |
| --- | --- | --- |
| G2 Esports · Lotus · defense | Viper **Toxic Screen** is cast from cell (14,12) in **24 of 24 rounds (100%)** | 24 casts, 2 series, 2 games |
| Sentinels · Haven · attack | Killjoy **Nanoswarm** is cast from cell (17,22) in **12 of 12 rounds (100%)** | 24 casts, 12 rounds |
| G2 Esports · Icebox · attack | Killjoy **Turret** is cast from cell (7,8) in **11 of 12 rounds (92%)** | 14 casts |
| Leviatán Esports · Haven · attack | Cypher **Trapwire** is cast from cell (16,24) in **10 of 11 rounds (91%)** | 23 casts |
| Evil Geniuses · Icebox · defense | **yay** has **8 Operator kills in 5 of 14 rounds (36%)** | Operator profiler |

Every insight line carries its denominator (`rounds_total`), how many rounds contained the ability, cast count, casts per
round, series and games. Confidence is `high` only when there are ≥ 20 rounds and the ability recurs in ≥ 35% of them.

Full evidence: [`docs/EVIDENCE.md`](docs/EVIDENCE.md) and [`docs/evidence/`](docs/evidence).

---

## Quick start

Requirements: Python 3.10+ (tested on 3.12) and, on Python < 3.14, the single `zstandard` package
(`pip install zstandard`; Python 3.14+ needs nothing — `compression.zstd` is in the standard library).

### 1. Get the GRID data (never commit it)

```bash
git clone https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git
# keep it NEXT TO this project, not inside it:
#   hackathon/
#     stl-hackathon-2026-grid-starter/   ← licensed GRID data (never copy into a repo)
#     vantage/                           ← this project
```

Vantage reads the data repo from `STL_DATA_DIR` or `--data-dir` (default `../stl-hackathon-2026-grid-starter`).

### 2. Ingest the VALORANT series into a local dataset cache

```bash
python -m vantage ingest --team Cloud9 --out build/dataset.json.gz
#   --team Cloud9  → only series whose teams field contains Cloud9 (28 series in the starter)
#   drop --team to parse all 857 VALORANT series
#   --limit N      → first N series (quick trial)
```

`build/` is git-ignored: the cache is a derived dataset and must stay on your machine.

### 3. Open the dashboard

```bash
python -m vantage serve --dataset build/dataset.json.gz --port 8765
# → http://127.0.0.1:8765/
```

No GRID data yet? Try the bundled **synthetic** dataset (clearly labelled in the UI):

```bash
python -m vantage serve --synthetic --port 8765
```

### 4. Or use the CLI report

```bash
python -m vantage report --dataset build/dataset.json.gz \
    --team "G2 Esports" --map icebox --side attack --operators
```

---

## What the dashboard does

- **Filters** — opponent team, map, side (defense / attack / both), agent, ability, phase (setup vs live round).
- **Cast-position heatmap** — a 28-column grid over the map's own `bounds` from GRID; hover any cell for cast and
  round counts; top cells are listed as chips with casts, rounds and share of rounds analysed.
- **Insight cards** — the (agent, ability) placements ranked by round-to-round reliability, each with a claim,
  a confidence badge, the full evidence line, and a one-line **anti-strat** suggestion written for the ability family
  (smoke, flash, molly, recon, mobility, trap, or an ability-specific override).
- **Operator (sniper) profile** — where a team's Operator kills come from (killer position heatmap), which player takes
  them, and in how many of the rounds analysed.
- **Sample-size panel** — rounds analysed, rounds with a cast (%), casts (per round), series · games.

CLI equivalents: `vantage report` prints the same insights; `vantage summary` dumps the dataset summary JSON.

---

## How it works

```
GRID starter repo (read-only, licensed)
  val/series.csv          ──►  vantage/data.py      index + meta/games.csv (session_valid)
  val/events_*.jsonl.zst  ──►  vantage/extract.py   rounds, sides, winners, kills, per-game roster
  val-ability-supplements ──►  vantage/extract.py   casts: player, agent, ability, (x,y), phase, round
                                     │
                                     ▼
                     build/dataset.json.gz   (git-ignored derived cache)
                                     │
        vantage/aggregate.py  ── heatmap() · top_insights() · operator_profile()
                                     │
              ┌──────────────────────┴──────────────────────┐
              ▼                                             ▼
     vantage/server.py  (stdlib HTTP)              vantage/cli.py  (report / summary)
              │
     web/index.html  (no build step, no CDN, canvas heatmap)
```

Details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · Method and data caveats:
[`docs/METHODOLOGY.md`](docs/METHODOLOGY.md).

### Data handling that matters

- **Per-game rosters.** Players switch agents between maps of a series; the extractor reads the roster from each
  `game-started-round` state, keyed by `(game_id, player_id)`, so a player's character is right on every map.
- **Round attribution by time.** Each supplement cast (`occurred_at`) is assigned to the round whose
  `[start, next start)` window contains it, and tagged **`setup`** (before `round-ended-freezetime`) or **`live`**.
  Casts outside any round are dropped and counted (`casts_unmapped` = 0 in the 28-series run).
- **GRID's validity flag respected.** Games whose `meta/games.csv` `session_valid` is false are skipped
  (`--include-invalid` to keep them).
- **The licence is respected by construction.** Nothing under `STL_DATA_DIR` is copied into this repo;
  `build/`, `*.zst`, `*.jsonl`, `stl-hackathon-2026-grid-starter/` are git-ignored and the pre-commit check is
  documented in `METHODOLOGY.md`. Only aggregate results live in `docs/evidence/`.

---

## Tests

```bash
python -m unittest discover -s tests -v
# Ran 18 tests — OK   (see docs/evidence/unittest.txt)
```

The suite covers grid maths, heatmap round/share counts, ability/phase/side filters, insight claims and evidence,
the Operator profiler, an end-to-end parse of a mini GRID-shaped fixture (events + supplement `.jsonl.zst`), the
HTTP API, and the dataset save/load round trip. **No GRID data is needed to run the tests** — the synthetic
dataset is generated in code.

---

## Repository layout

```
vantage/                  Python package (stdlib only + optional zstandard on Python < 3.14)
  data.py                 locate/read the GRID starter: series.csv, meta/games.csv, .jsonl.zst
  extract.py              event-feed + ability-supplement → rounds / casts / kills (validity-aware)
  aggregate.py            filters, heatmap, top_insights, operator_profile, anti-strat text
  server.py               local HTTP server: /, /api/summary, /api/heatmap, /api/insights, /api/operators
  cli.py                  ingest · report · summary · serve
  synthetic.py            deterministic synthetic dataset for the demo and tests
web/index.html            the dashboard (single file, no CDN, canvas heatmap)
tests/test_vantage.py     18 unittest cases (synthetic + GRID-shaped fixture + HTTP server)
docs/                     ARCHITECTURE · METHODOLOGY · DEMO_SCRIPT · EVIDENCE · JETBRAINS_TOOLING · evidence/
SUBMISSION.md             English Devpost submission draft ([TO FILL] items marked)
```

---

## For the submission (Category 1)

- Category: **Category 1 (VAL/GC): VALORANT Tactical Scouting, Utility Placement & Ability Analysis Engine / Operator
  Tendency & Sniper Profiler**.
- Built with a JetBrains tool: see [`docs/JETBRAINS_TOOLING.md`](docs/JETBRAINS_TOOLING.md) for the project's
  PyCharm/IntelliJ run configurations, `AGENTS.md` guidance for JetBrains Junie / JetBrains Air, and the exact
  submission text for the "Tooling Explanation" field.
- Demo video script (≤ 3:00): [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md).
- Devpost draft, pitch, what's next: [`SUBMISSION.md`](SUBMISSION.md).

## Licence

Code: MIT (see `LICENSE`). GRID data: proprietary, hackathon-use only, **not included** in this repository.
