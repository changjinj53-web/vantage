# AGENTS.md — instructions for AI coding agents (JetBrains Junie, JetBrains Air, others)

Read this before changing anything in Vantage (Cloud9 x JetBrains Sky's The Limit 2026, Category 1).

## The one absolute rule — never commit GRID data

The GRID starter repo (`STL_DATA_DIR`, default `../stl-hackathon-2026-grid-starter`) is **proprietary and licensed
for the hackathon only**. Never copy any of it into this repository: no `.zst`, no decompressed `.jsonl`, no `meta/`
CSV copy, no `series.csv` copy, no extract/cache derived from it. `build/`, `*.zst`, `*.jsonl`,
`stl-hackathon-2026-grid-starter/`, `*.parquet`, `*.sqlite`, `*.duckdb` are git-ignored for this reason.

Before every commit:

```bash
git ls-files | grep -Ei '\.(zst|jsonl|parquet|sqlite|duckdb)$|stl-hackathon-2026-grid-starter'   # must print nothing
```

Small aggregate results (counts, percentages, top cells) are fine in `docs/evidence/`.

## Commands

```bash
python -m unittest discover -s tests -v                                   # 18 tests, no GRID data needed
python -m vantage ingest --team Cloud9 --out build/dataset.json.gz        # needs STL_DATA_DIR
python -m vantage serve --dataset build/dataset.json.gz --port 8765       # dashboard
python -m vantage serve --synthetic --port 8765                           # demo without GRID data
python -m vantage report --dataset build/dataset.json.gz --team "G2 Esports" --map lotus --side defense --operators
python -m vantage summary --dataset build/dataset.json.gz
```

## Map of the code

| file | change it when… |
| --- | --- |
| `vantage/data.py` | locating the data repo, opening `.jsonl.zst`, reading `series.csv` / `meta/games.csv` |
| `vantage/extract.py` | event types, round attribution, phase/side, roster handling, kill weapon |
| `vantage/aggregate.py` | heatmap maths, filters, insight ranking/claim text, confidence, anti-strat labels |
| `vantage/server.py` | HTTP routes / query params |
| `vantage/cli.py` | commands and arguments |
| `vantage/synthetic.py` | deterministic synthetic dataset (tests + `--synthetic`) |
| `web/index.html` | dashboard UI (single file, canvas, no CDN) |
| `tests/test_vantage.py` | add a test for every behaviour change |

## Conventions

- Python 3.10+ compatible, **stdlib only** (the only third-party import, `zstandard`, is behind a try/except in
  `vantage/data.py` for Python < 3.14).
- Keep every claim tied to its sample size: `rounds_total`, `rounds_with_cast`, `casts`, `series`, `games`.
  If you add a metric, add it to `heatmap()`/`top_insights()` **and** to the evidence line in `web/index.html`.
- Wording: cast position is the **caster's position at cast time** — say "cast from cell (col,row)", never "lands in".
- Never write personal email addresses or phone numbers into the repo or its docs.
- Tests must pass without GRID data: use `vantage.synthetic.build_synthetic()` or the fixture in `ExtractFixtureTests`.
- After editing: run `python -m unittest discover -s tests -v` and `python -m vantage serve --synthetic` (curl
  `/api/health`).

## Good first tasks for an agent

1. Add a `--weapon` filter to the dashboard Operator panel (server already accepts `weapon`).
2. Add "round-timeline" (first N seconds) filter using `start`/`live_start` already stored on rounds.
3. Radar-image overlay in `web/index.html`: draw an image under the grid using `hm.bounds`.
4. Add a `vantage export` command that writes the current insight list to Markdown for a coaching doc.
