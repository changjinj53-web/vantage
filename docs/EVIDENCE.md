# Evidence — the real-data run behind Vantage

Run on **2026-12-23** against the official `cloud9esports/stl-hackathon-2026-grid-starter` repository
(VALORANT only; the 28 series in the starter whose `teams` field contains Cloud9 — VCT Americas 2025
Kickoff (3), Stage 1 (7), Stage 2 (9), and Game Changers NA 2026 Split 2 (9)).

Reproduce:

```bash
python -m vantage ingest --team Cloud9 --out build/dataset.json.gz
python -m vantage report --dataset build/dataset.json.gz --team "G2 Esports" --map icebox --side attack --operators
```

Machine-readable aggregates: [`docs/evidence/dataset_summary.json`](evidence/dataset_summary.json),
[`docs/evidence/real_insights.json`](evidence/real_insights.json),
[`docs/evidence/operator_highlights.json`](evidence/operator_highlights.json).
Console output: [`docs/evidence/report_real_examples.txt`](evidence/report_real_examples.txt),
[`docs/evidence/report_synthetic.txt`](evidence/report_synthetic.txt).

## Dataset

| metric | value |
| --- | --- |
| series scanned / used | 28 / 28 |
| series skipped (GRID `valid=false`) | 0 |
| games (maps) | 69 |
| games skipped (`session_valid=false`) | 0 |
| rounds | 1,408 |
| ability casts (supplement) | 48,533 |
| casts not attributable to a round | **0** |
| kills (with position) | 9,844 |
| maps covered | 12 — lotus 21, haven 12, pearl 8, icebox 4, fracture 4, split 4, ascent 4, abyss 3, corrode 3, summit 3, bind 2, sunset 1 |
| phase split | setup 11,943 (24.6%) · live 36,590 (75.4%) |
| side split | attack 24,758 · defense 23,775 |
| teams appearing in cast data | 20 (Cloud9, Cloud9 GC + 18 opponents) |
| agents / ability ids | 27 / 104 |
| averages | 2.46 games per series · 20.4 rounds per game · 34.5 casts per round · 7.0 kills per round |

## Top insights (all ability groups, by score)

| team · map · side | insight (cast position) | evidence | confidence |
| --- | --- | --- | --- |
| G2 Esports · Lotus · defense | Viper **Toxic Screen** → cell (14,12) — **100% (24/24 rounds)** | 24 casts, 2 series / 2 games | high |
| Sentinels · Lotus · defense | Viper **Toxic Screen** → cell (14,12) — **96% (23/24 rounds)** | 23 casts, 2 series / 2 games | high |
| Evil Geniuses · Icebox · attack | Viper **Toxic Screen** → cell (16,8) — 100% (14/14 rounds) | 14 casts, 1 series | medium |
| Evil Geniuses · Icebox · defense | Viper **Toxic Screen** → cell (8,19) — 100% (14/14 rounds) | 14 casts, 1 series | medium |
| 100 Thieves · Icebox · defense | Viper **Toxic Screen** → cell (8,19) — 100% (13/13 rounds) | 13 casts, 1 series | medium |
| 100 Thieves · Icebox · attack | Viper **Toxic Screen** → cell (16,8) — 100% (13/13 rounds) | 13 casts, 1 series | medium |
| FURIA · Haven · defense | Viper **Toxic Screen** → cell (12,14) — 100% (12/12 rounds) | 12 casts, 1 series | medium |
| Sentinels · Haven · attack | Viper **Toxic Screen** → cell (19,22) — 100% (12/12 rounds) | 12 casts, 1 series | medium |
| Sentinels · Haven · attack | Killjoy **Nanoswarm** → cell (17,22) — 100% (12/12 rounds) | 24 casts, 1 series | medium |
| 2GAME eSports · Bind · attack | Viper **Toxic Screen** → cell (7,14) — 100% (12/12 rounds) | 12 casts, 1 series | medium |
| 2GAME eSports · Lotus · attack | Viper **Toxic Screen** → cell (7,22) — 100% (12/12 rounds) | 12 casts, 1 series | medium |
| SEN Otters · Lotus · attack | Viper **Toxic Screen** → cell (7,22) — 100% (12/12 rounds) | 12 casts, 1 series | medium |

## Placed-utility highlights (Trapwire, Turret, Nanoswarm, Spycam — cast position = placement spot)

| team · map · side | insight (placement cell) | evidence |
| --- | --- | --- |
| Sentinels · Haven · attack | Killjoy **Nanoswarm** → cell (17,22) — **100% (12/12 rounds)** | 24 casts |
| G2 Esports · Icebox · attack | Killjoy **Turret** → cell (7,8) — **92% (11/12 rounds)** | 14 casts |
| HIMMERS · Ascent · defense | Killjoy **Nanoswarm** → cell (6,9) — 92% (11/12 rounds) | 25 casts |
| Leviatán Esports · Haven · attack | Cypher **Trapwire** → cell (16,24) — **91% (10/11 rounds)** | 23 casts |
| 100 Thieves · Icebox · attack | Killjoy **Turret** → cell (7,8) — 85% (11/13 rounds) | 15 casts |
| MIBR (1) · Abyss · attack | Cypher **Trapwire** → cell (17,25) — 83% (10/12 rounds) | 17 casts |
| Evil Geniuses · Haven · attack | Cypher **Trapwire** → cell (16,23) — 83% (10/12 rounds) | 37 casts |
| MIBR (1) · Haven · attack | Cypher **Trapwire** → cell (5,22) — 75% (9/12 rounds) | 24 casts |
| Evil Geniuses · Icebox · attack | Killjoy **Turret** → cell (8,8) — 64% (9/14 rounds) | 21 casts |
| Evil Geniuses · Icebox · defense | Killjoy **Turret** → cell (12,20) — 64% (9/14 rounds) | 17 casts |
| FlyQuest Red · Pearl · attack | Killjoy **Turret** → cell (8,11) — 67% (8/12 rounds) | 19 casts |
| Leviatán Esports · Haven · defense | Cypher **Spycam** → cell (4,12) — 58% (7/12 rounds) | 14 casts |

## Operator (sniper) profile — killer position heatmap

| team · map · side | Operator kills | players |
| --- | --- | --- |
| Evil Geniuses · Icebox · defense | **8 kills in 5/14 rounds (36%)** | yay (jett) 8 |
| :3 · Summit · attack | 8 kills in 5/12 rounds (42%) | Elab0rate (chamber) 8 |
| SwimTrek Blue · Haven · attack | 8 kills in 4/12 rounds (33%) | Bob (sova) 6, zoriental (jett) 2 |
| HIMMERS · Ascent · defense | 7 kills in 4/12 rounds (33%) | ennui (jett) 7 |
| Evil Geniuses · Fracture · defense | 5 kills in 3/12 rounds (25%) | icy (raze) 5 |
| :3 · Split · attack | 5 kills in 3/13 rounds (23%) | Elab0rate (chamber) 5 |

Operator kills are sparse per slice (the weapon is a minority pick), which is why the profiler reports
`kills`, `rounds_with_kill` and `rounds_total` together rather than a bare total.

## Tests

`python -m unittest discover -s tests -v` → **18 tests, OK** (`docs/evidence/unittest.txt`).
Synthetic run (`--synthetic`, 2 demo maps, 24 rounds): `docs/evidence/report_synthetic.txt` —
Cypher Trapwire cell (7,16) in 9/12 rounds (75%), Killjoy Alarmbot (13,9) 4/12, Operator 4 kills in 4/12.

## What this does not prove yet

- One series per opponent slice is a **12-round sample** → confidence `medium` (by design). Only the two-series
  G2/Sentinels Lotus slices reach `high` (24 rounds). The full 857-series VALORANT starter would lift most slices
  to `high`; ingest runs the same way without `--team Cloud9`.
- The supplement gives the **caster's position at cast time**, not the landing position of thrown utility
  (smokes/flashes/grenades). Claims say "cast from cell", and placed utility (Trapwire, Turret, etc.) is where the
  placement is the cast position.
- No map image is bundled: the heatmap draws the grid over GRID's own map bounds (cell coordinates), not the radar
  art. A radar overlay is the natural next step.
