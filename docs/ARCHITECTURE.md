# Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  GRID starter repo  (read-only, licensed — NEVER copied into this repo)    │
│  val/series.csv • val/events_*.jsonl.zst • val-ability-supplements/*.zst   │
│  meta/games.csv (session_valid, patch, map)                                 │
└───────────────┬─────────────────────────────────────────────────────────────┘
                │  streaming zstd (compression.zstd on 3.14+, else zstandard)
                ▼
        vantage/data.py            data_dir() · load_series_index() · load_games_meta() · iter_jsonl()
                │
                ▼
        vantage/extract.py         parse_series() → build_dataset()
                │   ┌── events: round start / freezetime end / round end / round winner
                │   │          kill (weaponKills delta, killer position) · per-game roster + map bounds
                │   └── supply: cast (player_id, ability, slot, interpolated position x,y, occurred_at)
                │   → round attribution by timestamp, phase = setup | live, side from round state
                ▼
        build/dataset.json.gz      { meta, games, rounds, casts, kills }   (git-ignored)
                │
                ▼
        vantage/aggregate.py
                │  select_rounds() · select_casts() · select_kills()
                │  heatmap()          grid counts, rounds_total/with_cast, share, top_cells
                │  top_insights()     (agent, ability) groups ranked by reliability + evidence + anti-strat
                │  operator_profile() killer-position heatmap, per-player kill/round counts
                │  dataset_summary()  filter lists + counts
                ▼
     ┌──────────┴───────────────┐
     ▼                          ▼
vantage/server.py          vantage/cli.py
 ThreadingHTTPServer         ingest · report · summary · serve
 /            → web/index.html
 /api/summary
 /api/heatmap    ?team=&map=&side=&character=&ability=&phase=&player=
 /api/insights   ?team=&map=&side=&phase=&limit=
 /api/operators  ?team=&map=&side=&weapon=
 /api/health
     │
     ▼
web/index.html   single file, no CDN, no build step — canvas heatmap + filter bar + insight cards
```

## Modules

| file | role |
| --- | --- |
| `vantage/data.py` | locate the data repo (`STL_DATA_DIR` / `--data-dir` / sibling dir), open `.jsonl.zst`, read `val/series.csv` and `meta/games.csv` (VALORANT rows only). |
| `vantage/extract.py` | stream one series: `game-started-round` → map bounds, teams, sides, per-game roster, round number; `round-ended-freezetime` → live start; `game-ended-round` → end; `team-won-round` → winner + win type; `player-killed-player` → weapon (from the `weaponKills` delta) and killer position. Then stream the supplement, map each cast to a round by `occurred_at` with `bisect`, compute `phase` and `side`. `build_dataset()` merges series, drops GRID-invalid games (`session_valid=false`), records `casts_unmapped`. |
| `vantage/aggregate.py` | pure functions over the dataset dict: grid spec/cell maths (aspect-aware 28-column grid), filter helpers, `heatmap`, `top_insights` (score = share × (1+top-cell share) × (1 + 0.25·ln(1+rounds)), confidence from rounds/share), `operator_profile`, ability labels and anti-strat text (family templates + ability overrides). |
| `vantage/server.py` | `ThreadingHTTPServer` handler; JSON routes; 400 with `{"error": …}` for unknown team/map; serves `web/index.html`. |
| `vantage/cli.py` | `ingest`, `report`, `summary`, `serve`; gzip-JSON dataset save/load. |
| `vantage/synthetic.py` | deterministic two-map, 24-round synthetic dataset in the same shape (for `--synthetic` and tests). |
| `web/index.html` | filter bar (team, map, side segmented control, agent, ability, phase), canvas heatmap with hover, sample-size panel, insight cards, Operator profile. |

## Design choices

- **Zero runtime dependencies** on Python 3.14+; on 3.10–3.13 only `zstandard`. No pandas, no numpy, no web framework,
  no JS build chain — a judge can read the whole codebase in ten minutes.
- **No data in the repo.** `build/`, `*.zst`, `*.jsonl`, the starter directory are git-ignored. The only committed
  data products are aggregate tables under `docs/evidence/` (allowed by the GRID licence: "aggregate results are fine
  to commit").
- **Evidence is part of the API contract.** Every `heatmap` and `insight` object carries `rounds_total`,
  `rounds_with_cast`, `casts`, `casts_per_round`, `series`, `games`, and top-cell counts — the UI never shows a claim
  without its denominator.
- **Deterministic.** No random in the pipeline; `top_insights` is sorted by the score formula and then by rounds.
- **Testable without data.** Synthetic dataset + a tiny hand-written GRID-shaped fixture exercise every layer.
