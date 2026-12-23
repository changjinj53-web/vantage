# Vantage — Devpost submission draft (English)

> Hackathon: **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026** — https://cloud9.devpost.com/
> Submission period: November 17, 2026 11:00 am PT → **January 12, 2027 11:00 am PT** (January 13, 2027 04:00 KST).
> Judging: Jan 27 – Feb 3, 2027 · Winners: on or around **February 8, 2027**.
> Entry category: **Category 1 (VAL/GC): VALORANT Tactical Scouting — Utility Placement & Ability Analysis Engine /
> Operator Tendency & Sniper Profiler**.
> Status: **DRAFT — not submitted.** Items marked `[TO FILL]` need a real URL / action before submission.

---

## Project name

**Vantage**

## Tagline

Where the opponent stands when they cast — round-by-round cast-position heatmaps with the sample size printed on
every claim, and a coach-ready anti-strat line beside it.

## Inspiration

Cloud9's VALORANT and Game Changers coaches burn hours scrubbing VOD to answer a simple question: *where does this
opponent stand when they cast their utility, and do they do it every round?* GRID's official event feeds and the
Sky's The Limit ability supplement already record every cast with a position — but raw JSONL is not a scouting
report. Vantage turns that data into one screen an analyst can use before a match, without hiding the evidence:
every number shows its rounds, casts and series.

## What it does

- Pick an **opponent team**, **map**, **side** (defense / attack / both), **agent**, **ability** and **phase**
  (setup vs live round).
- **Cast-position heatmap**: a 28-column grid over GRID's own map bounds; hover a cell for cast and round counts;
  the top cells are listed as chips with casts, rounds and share of rounds analysed.
- **Insight cards**: each (agent, ability) placement is ranked by round-to-round reliability and written as a sentence
  with its denominator — e.g. *"G2 Esports on defense (lotus): Viper Toxic Screen is cast from cell (14,12) in 24 of
  24 rounds (100%), and the ability is used in 24 of 24 rounds (100%)."* Each card carries a confidence badge (derived
  from rounds and share), the full evidence line (rounds, rounds with cast, casts, casts/round, series, games) and an
  **anti-strat** suggestion.
- **Operator (sniper) profile**: where a team's Operator kills come from (killer position heatmap) and which player
  takes them — e.g. *Evil Geniuses on Icebox defense: yay, 8 Operator kills in 5 of 14 rounds (36%)*.
- **CLI report** (`python -m vantage report …`) prints the same insights for a coaching doc.
- **Synthetic demo mode** (`--synthetic`) runs the whole dashboard without the licensed GRID data.

## How we built it

- **Python standard library only** (plus the single `zstandard` package on Python < 3.14 — `compression.zstd` is
  built in on 3.14+). No pandas, no web framework, no JS build step, no CDN: the dashboard is one
  `web/index.html` with a canvas heatmap.
- **Extractor (`vantage/extract.py`)**: streams `val/events_*.jsonl.zst` and `val-ability-supplements/*.jsonl.zst`;
  reads map bounds, teams, sides and the **per-game roster** from each `game-started-round` full state (players switch
  agents between maps of a series); takes round start / `round-ended-freezetime` / end / winner and the kill weapon
  delta (`weaponKills`) from the event feed; assigns every supplement cast to a round by `occurred_at` (`bisect`),
  tags it **setup** (before freeze-time ends) or **live**, and drops unmapped casts into a counted bucket.
  GRID's `session_valid` / `valid` flags are respected.
- **Aggregator (`vantage/aggregate.py`)**: aspect-aware grid maths, filters, `heatmap`, `top_insights`
  (score = share × (1 + top-cell share) × (1 + 0.25·ln(1 + rounds)); confidence `high` at ≥ 20 rounds and ≥ 35%
  share, `medium` at ≥ 10 rounds and ≥ 20%), `operator_profile`, 100+ ability labels and family-based anti-strat text
  with ability-specific overrides.
- **Server (`vantage/server.py`)**: stdlib `ThreadingHTTPServer` with `/api/summary`, `/api/heatmap`,
  `/api/insights`, `/api/operators`.
- **Data licence by construction**: the GRID data is read from a local clone (`STL_DATA_DIR`), never copied into the
  repo; `build/`, `*.zst`, `*.jsonl`, the starter directory are git-ignored; only aggregate evidence is committed.
- **JetBrains tooling:** `[TO FILL — after doing docs/JETBRAINS_TOOLING.md steps: e.g. "Opened and ran in PyCharm
  (JetBrains IDE): tests, ingest and serve run from PyCharm; `.idea/` committed as supporting evidence; Junie /
  JetBrains Air used for … (only what you actually did)."]`

## Challenges

- **Joining events to the supplement.** The supplement has a cast time and position but no round; the feed has rounds
  but no cast position. Joining them by timestamp — per game, with two-session series restarting `sequenceNumber` —
  needed careful `bisect` windowing and a counted "unmapped" bucket (0 in the 28-series run).
- **Agents change between maps.** A player id is stable across a series, but the agent is not; reading the roster per
  game and keying by `(game_id, player_id)` fixed an early bug where game-3 agents leaked into game-1 casts.
- **Partial state.** `seriesState` is partial unless `includesFullState` is true; the extractor only uses explicit
  full states and delta fields.
- **Saying only what the data says.** The supplement position is the *caster's position*, not the landing spot of
  thrown utility. Every claim was reworded to "cast from cell (col, row)" and placed utility (Trapwire, Turret,
  Nanoswarm, Spycam) is called out separately.
- **Tiny samples.** One series is ~12 rounds per side. The confidence badge and the evidence line make that visible
  instead of hiding it.

## Accomplishments that we're proud of

- On the 28 Cloud9 VALORANT series in the starter (**69 games, 1,408 rounds, 48,533 casts, 9,844 kills, 0 unmapped
  casts**):
  - G2 Esports, Lotus defense: Viper **Toxic Screen** cast from cell (14,12) in **24/24 rounds (100%)**, 2 series —
    `high` confidence.
  - Sentinels, Haven attack: Killjoy **Nanoswarm** from cell (17,22) in **12/12 rounds (100%)**, 24 casts.
  - G2 Esports, Icebox attack: Killjoy **Turret** from cell (7,8) in **11/12 rounds (92%)**.
  - Leviatán Esports, Haven attack: Cypher **Trapwire** from cell (16,24) in **10/11 rounds (91%)**.
  - Evil Geniuses, Icebox defense: **yay — 8 Operator kills in 5 of 14 rounds (36%)**.
- **18 unit tests** pass without the GRID data (synthetic dataset + a hand-written GRID-shaped fixture covering the
  parser, filters, insights, operator profiler, HTTP API and dataset round-trip).
- One-command pipeline: `ingest` → `serve` → one browser tab; `report` for the terminal.

## What we learned

- The sample size *is* the product for scouting tools — a 100% that comes from 12 rounds must say 12 rounds.
- Setup vs live is a useful split: buy-phase placements (Trapwire, Turret, anchors) behave differently from mid-round
  casts, and the freeze-time boundary in the feed lets us separate them.
- GRID's data rewards checking flags (`valid`, `session_valid`) and per-game state before trusting an aggregate.

## What's next for Vantage

- Radar overlay: draw the map image under the grid (the grid already uses GRID's own map x/y bounds).
- Multi-map and multi-opponent roll-ups, plus round-timeline filters (e.g. "first 30 seconds").
- Trend deltas between patches / tournaments (the `patch` and `event` fields are already extracted).
- True landing-point estimation for thrown utility from `view` + velocity frames in the supplement.
- A "game-plan export" (Markdown/PDF) a coach can hand to players.

## Built with

`python` · `zstandard` · `http.server` · `html5 canvas` · `vanilla javascript` · `GRID esports data` ·
`[TO FILL: PyCharm / JetBrains Air / Junie — only the tool you actually used]`

## Try it out

- Repository: https://github.com/changjinj53-web/vantage
- Run locally: clone the GRID starter next to the repo → `python -m vantage ingest --team Cloud9` →
  `python -m vantage serve --dataset build/dataset.json.gz` → http://127.0.0.1:8765/
- No data? `python -m vantage serve --synthetic`
- Demo video: `[TO FILL: public YouTube URL, ≤ 3:00]`
- Evidence: `docs/EVIDENCE.md` (aggregate tables from the 28-series run)

## Team

- Changjin Jung — solo.

## Additional info — data licence

Uses the official **Cloud9 x JetBrains Sky's The Limit 2026 GRID data starter**
(`https://github.com/cloud9esports/stl-hackathon-2026-grid-starter`). The GRID data is proprietary and licensed for
building a hackathon project during the hackathon only: it is **not** redistributed in this repository (read from a
local clone via `STL_DATA_DIR`; `.gitignore` blocks it), and only aggregate results are committed.

## Submission checklist (before pressing Submit)

- [ ] GitHub repository is **public** with an OSI licence (`LICENSE`, MIT) visible in the About section
- [ ] link the repository in the Devpost form
- [ ] public YouTube demo video, **under 3:00**, shows the project working (`docs/DEMO_SCRIPT.md`)
- [ ] "Tooling Explanation" field filled from `docs/JETBRAINS_TOOLING.md` (after actually running in a JetBrains tool)
- [ ] `git ls-files | grep -Ei '\.(zst|jsonl|parquet|sqlite|duckdb)$|stl-hackathon-2026-grid-starter'` prints nothing
- [ ] check that the repo contains no personal email/phone (`grep -r …`) — only the public author name
- [ ] optional bonus "Best AI-Powered Workflow Story": only if Junie/Air was actually used (`AI_SHOWCASE.md`)
