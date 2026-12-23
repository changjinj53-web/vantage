# JetBrains tooling — what is in the repo and what remains

The hackathon requires every project to be **built using at least one JetBrains tool** (a JetBrains IDE such as
PyCharm/IntelliJ IDEA/WebStorm/Rider, **JetBrains Air**, or the **AI Coding Agent Junie**) and asks for a short
**Tooling Explanation** in the Devpost form.

## Status (be accurate before submitting)

This prototype (code, tests, dashboard, docs) was written **before** the submitter registered for the hackathon, in a
plain Linux environment without a JetBrains IDE installed. So:

- **Do not** mark the Devpost "Tooling Explanation" as done until the steps below are actually performed.
- The repo is ready for PyCharm and for Junie / JetBrains Air: see `AGENTS.md` and `.junie/guidelines.md` (the folder
  JetBrains recommends for Junie guidelines), and `pyproject.toml` (pytest/unittest-friendly project metadata).

## Steps to complete the JetBrains part (≈10 minutes, inside the submission period)

1. **Register** on Devpost (`https://cloud9.devpost.com/`) — each eligible registrant receives **1 All Products Pack
   code and 1 AI Ultimate code while supplies last** (Official Rules §4). No purchase is needed for the hackathon.
2. **Activate** the code and open this folder in **PyCharm** (or open it in **JetBrains Air** / use **Junie**).
   - PyCharm will pick up the Python interpreter and the `vantage/` package automatically.
   - Set `STL_DATA_DIR` in Run → Edit Configurations → Environment variables to the local
     `stl-hackathon-2026-grid-starter` clone (never inside the project).
3. Run from the IDE (this is the build step that makes "built with a JetBrains tool" true):
   - `python -m unittest discover -s tests -v` → expect **18 tests OK**.
   - `python -m vantage ingest --team Cloud9 --out build/dataset.json.gz` → 28 series, 69 games, 1,408 rounds,
     48,533 casts.
   - `python -m vantage serve --dataset build/dataset.json.gz` → open `http://127.0.0.1:8765/`.
4. Optional (bonus prize "Best AI-Powered Workflow Story"): use **Junie** or **JetBrains Air** for one real change,
   e.g. jump to `vantage/aggregate.py::top_insights` and fix a finding, then write `AI_SHOWCASE.md` (≤ half a page)
   describing what the agent did. Only claim this if you do it.
5. **Commit `.idea/`** (or `.junie/`, `.air/`) — the Submission Specifics explicitly encourage committing them as
   supporting evidence. `.gitignore` already allows them.
6. In the Devpost form, fill the **Tooling Explanation** with something like:

   > PyCharm (JetBrains IDE) was the development environment: the project was opened, tests
   > (`python -m unittest discover -s tests -v` → 18/18) and the ingest/serve run configurations were run from
   > PyCharm, and the `.idea/` project settings are committed as supporting evidence. `AGENTS.md` and
   > `.junie/guidelines.md` give the agent instructions used with JetBrains Junie.

   Replace the bracketed-detail with what you actually did. If you only used PyCharm, say PyCharm.

## What is already in the repo for JetBrains tools

| file | purpose |
| --- | --- |
| `AGENTS.md` | agent instructions for Junie / JetBrains Air (commands, data licence rule, where to change what) |
| `.junie/guidelines.md` | Junie's project guidelines file (duplicated essentials from `AGENTS.md`) |
| `pyproject.toml` | project metadata (`requires-python >= 3.10`, optional `zstandard`), test command hint |
| `vantage/cli.py` | every workflow is a `python -m vantage …` command so IDE run configurations need no arguments beyond these |

## Suggested IDE run configurations

| name | script | parameters | working dir |
| --- | --- | --- | --- |
| Vantage tests | `python -m unittest` | `discover -s tests -v` | project root |
| Vantage ingest (Cloud9) | `python -m vantage` | `ingest --team Cloud9 --out build/dataset.json.gz` | project root |
| Vantage serve (dataset) | `python -m vantage` | `serve --dataset build/dataset.json.gz --port 8765` | project root |
| Vantage serve (synthetic) | `python -m vantage` | `serve --synthetic --port 8765` | project root |
