# Review notes — Muse.ai and self-review

## Muse.ai attempt (2026-12-23 10:25 KST)

Muse was asked for a short critique of the Vantage concept and submission plan (weaknesses, wow point, 3-minute demo
order, must-have metrics, one-line pitch). On this run **muse.ai did not finish loading its chat** — the page stayed on
"채팅 읽어들이는 중" for over a minute, the textbox accepted the message and cleared, but no send button or reply ever
appeared (a second reload behaved the same). No Muse reply was received, so none is quoted here. The checklist below is
the team's own self-review of the same questions.

## Self-review checklist

### Weaknesses (and what the prototype does about them)

1. **Cast position ≠ landing position.** Thrown utility (smokes, flashes, grenades) lands away from where the player
   cast it. → The UI/claims say "cast from cell (col, row)" everywhere; placed utility (Trapwire, Turret, Alarms,
   Spycam, Cyber Cage) is the group where cast position *is* the placement, and those highlights are shown separately
   in `docs/EVIDENCE.md`.
2. **Small samples.** One series gives ~12 rounds on one side of one map. → Every claim prints `rounds_total`,
   `rounds_with_cast`, `casts`, `series`, `games`; the confidence badge stays `medium` under 20 rounds.
3. **No map art.** The heatmap is a grid over GRID's map bounds, not a radar image. → Declared as a limitation; the
   grid coordinates match the supplement's x/y, so a radar overlay can be added without touching the pipeline.
4. **Anti-strat text is templated.** → Labelled as ability-family starting points (with overrides for Toxic Screen,
   Trapwire, Turret, Nanoswarm, Guided Salvo…), not a data claim.
5. **One map per ingest filter can hide multi-map trends.** → The dashboard filters (team / map / side / agent /
   ability / phase) and the CLI are cheap to re-run; a cross-map roll-up is next.

### Differentiation / "wow"

- **Evidence-first UX**: every insight card is a sentence with its denominator under it; confidence is derived, not
  vibes.
- **Setup vs live phase split**: `round-ended-freezetime` lets Vantage separate pre-round placements (buy-phase
  Trapwire/Turret/Anchor) from mid-round casts — most public tooling lumps them together.
- **Per-game rosters + GRID validity handling** baked into the extractor (players switch agents between maps; invalid
  sessions skipped).
- **Two views from the same cast positions**: utility cast heatmap and an **Operator (sniper) profiler** (killer
  position + player breakdown).
- **Zero-dep, readable stack**: stdlib Python + one HTML file; a coach can run it on a laptop.

### 3-minute demo order

See `docs/DEMO_SCRIPT.md`: title → filters → G2 Lotus Toxic Screen 24/24 → Sentinels Haven Nanoswarm 12/12 →
G2 Icebox Turret 11/12 → Operator profiler (EG Icebox, yay 8 kills) → CLI report → architecture →
closing card.

### Must-have metrics / tests before submission

| check | status |
| --- | --- |
| unit tests | 18/18 OK (`docs/evidence/unittest.txt`) |
| ingest completeness | 28/28 series, 69 games, 1,408 rounds, 48,533 casts, **0 unmapped casts** |
| GRID validity respected | 0 invalid games skipped correctly; fixture test covers `session_valid=false` |
| evidence on every insight | asserted in `test_insights_have_claims_and_evidence` and the HTTP tests |
| no GRID data in repo | `git ls-files` check + `.gitignore` (see `docs/METHODOLOGY.md` §6) |
| demo video | **to record** (script ready) |
| JetBrains tool use | **to do** before submission — see `docs/JETBRAINS_TOOLING.md` |

### One-line pitch

> **Vantage turns the official GRID VALORANT data into one coach-readable sentence — where the opponent stands when
> they cast, how often, and what to do about it — with the sample size printed on every claim.**
