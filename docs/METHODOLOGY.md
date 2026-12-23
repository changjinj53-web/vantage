# Methodology, data contract and caveats

## 1. What one row means

- **Cast row** (`casts[]`): one ability cast recorded in `val-ability-supplements/{seriesId}.jsonl.zst`.
  - `x`, `y` — the **caster's position at the moment of the cast** (`interpolated.position`, falling back to
    `frame_after` / `frame_before`). For *placed* utility (Cypher Trapwire/Spycam/Cyber Cage, Killjoy Turret/Alarmbot)
    this is the placement spot; for *thrown* utility (smokes, flashes, grenades) it is the release point, not the
    landing point. The UI and every claim say "cast from cell (col,row)" for this reason.
  - `round` — assigned by timestamp: the round whose `[start, next start)` window contains the cast's `occurred_at`
    (sorting round starts per game, `bisect_right`). Casts outside every round window are dropped and counted in
    `meta.counts.casts_unmapped` (0 for the 28-series run).
  - `phase` — `setup` if the cast is before `round-ended-freezetime` of that round (buy phase), else `live`.
  - `side` — normalized from the round state (`attacker` → `attack`, `defender` → `defense`).
  - `character` — read from the **per-game roster** in the `game-started-round` state (`teams[].players[].character`).
    Players change agents between maps of a series, so the roster is keyed by `(game_id, player_id)`.
- **Round row** (`rounds[]`): `start` = `game-started-round.occurredAt`, `live_start` = `round-ended-freezetime`,
  `end` = `game-ended-round`, `sides` = team id → `attack|defense` from the round-start state,
  `winner` / `win_type` from `team-won-round`.
- **Kill row** (`kills[]`): attacker, victim, teams, characters, side; `weapon` = key of the `weaponKills` delta in
  `player-killed-player` (`actor.stateDelta.game.weaponKills`); `x`, `y` = killer position at the kill.

## 2. Dataset construction

```
python -m vantage ingest --team Cloud9 --out build/dataset.json.gz
```

- `val/series.csv` is the index; `meta/games.csv` (VALORANT rows) is authoritative for `session_valid`. A game with
  `session_valid=false`, or a series whose final `seriesState.valid` is false, is skipped unless `--include-invalid`.
- `meta.maps[map]` keeps the `bounds` GRID reports per map (`min/max x/y`). The grid is 28 columns wide and the number of
  rows follows the map's aspect ratio (e.g. Demobay 1000×800 → 28×22), so cells are close to square and vary by map.
- Cell index: `col = floor((x − minx)/(maxx − minx) · cols)` clamped to `[0, cols-1]`, same for rows.

## 3. Definitions used by the dashboard and the report

| metric | definition |
| --- | --- |
| `rounds_total` | rounds on that map where the team played the chosen side (or all rounds on the map if no team/side given). This is the denominator. |
| `rounds_with_cast` | distinct rounds in `rounds_total` that contain ≥ 1 cast matching the filters. |
| `share_rounds` | `rounds_with_cast / rounds_total`. |
| `casts` / `casts_per_round` | matching casts; casts ÷ `rounds_total`. |
| top cell | cell with the most distinct rounds (ties: most casts). `share_rounds` of the cell = its rounds ÷ `rounds_total`. |
| `series` / `games` | distinct series / games the matching casts come from — the breadth behind the sample. |
| confidence | `high`: `rounds_total ≥ 20` and `share_rounds ≥ 0.35`; `medium`: `rounds_total ≥ 10` and `share_rounds ≥ 0.2`; else `low`. |
| insight score | `share_rounds × (1 + top_cell_share_rounds) × (1 + 0.25·ln(1 + rounds_total))`; groups are `(character, ability)` pairs. |

`min_rounds` (default 3) hides ability groups used in fewer than three rounds.

## 4. What a claim does and does not say

- A claim such as "G2 Esports on defense (lotus): Viper Toxic Screen is cast from cell (14,12) in 24 of 24 rounds
  (100%)" means **the player standing at that spot at the moment of the cast**, across the rounds in the dataset.
  It does not claim the wall's landing cells.
- Sample sizes are shown because a single series (≈ 12 rounds on one side of one map) is a **small sample**;
  the confidence badge keeps `medium` until ≥ 20 rounds. Coaches should read a one-series finding as a lead, not a
  rule.
- Anti-strat text is **generic by ability family** (smoke / flash / molly / recon / mobility / trap) with a few
  ability-specific overrides (Toxic Screen, Trapwire, Turret, Nanoswarm, Guided Salvo, …). It is a starting point
  for the coach, not a claim computed from the data.

## 5. Data caveats observed in the starter (2026-12-23)

- **Two feed sessions.** A few series restart `sequenceNumber` at 1 at a second `grid-started-feed`. Vantage keys
  rounds by `(game_id, round_id)` and orders by timestamp, so this is handled.
- **Partial `seriesState`.** Partial states only hold what changed; the extractor only reads the full game state
  that `game-started-round` carries (`actor.state`) and the explicit delta fields it needs.
- **Missing `weaponKills` delta.** 29 kills in the 2-series trial lacked a weapon delta (None) — those kills are kept
  but ignored by the Operator profiler (it filters by weapon).
- **`session_valid`.** None of the 28 Cloud9 series were flagged invalid; the filter exists and is tested with a
  fixture.
- **`meta/games.csv` patch column** is present for most games (None for 3) — kept in `games[].patch`, not used in
  scoring yet.
- **Ability names are GRID ids** (e.g. `high-gear`, `toxic-screen`, `guided-salvo`). `aggregate.ABILITY_LABELS`
  maps 100+ of them to human labels; unknown ids fall back to `Title Case`.

## 6. Licence hygiene (checked before every commit)

```bash
git ls-files | grep -Ei '\.(zst|jsonl|parquet|sqlite|duckdb)$|stl-hackathon-2026-grid-starter'   # must print nothing
```

`.gitignore` excludes `build/`, `*.zst`, `*.jsonl`, `stl-hackathon-2026-grid-starter/`, `*.parquet`, `*.sqlite`,
`*.duckdb`. Only aggregate results (`docs/evidence/*.json`, `docs/EVIDENCE.md`) are committed. The GRID licence
allows aggregate results, charts and screenshots; raw data must not be redistributed.
