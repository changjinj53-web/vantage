# Junie project guidelines — Vantage

Follow `AGENTS.md` in the repository root. Essentials for Junie:

- **Never commit GRID hackathon data.** The starter repo (`STL_DATA_DIR` / `../stl-hackathon-2026-grid-starter`) is
  licensed for hackathon use only. `build/`, `*.zst`, `*.jsonl`, `stl-hackathon-2026-grid-starter/` are git-ignored.
  Check `git ls-files | grep -Ei '\.(zst|jsonl|parquet|sqlite|duckdb)$|stl-hackathon-2026-grid-starter'` before commit.
- Run tests with `python -m unittest discover -s tests -v` (18 tests; no GRID data required).
- Run the demo without GRID data with `python -m vantage serve --synthetic --port 8765`.
- Keep the codebase stdlib-only Python 3.10+; the only optional dependency is `zstandard` (Python < 3.14).
- Every insight/claim must keep its denominator (`rounds_total`, `rounds_with_cast`, `casts`, `series`, `games`).
- Wording: "cast from cell (col,row)" — the supplement position is the caster's position at cast time.
- See `AGENTS.md` § "Map of the code" and § "Good first tasks for an agent".
