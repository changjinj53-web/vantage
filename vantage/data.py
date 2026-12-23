"""Access to the GRID Sky's The Limit 2026 starter data repository.

The hackathon data is licensed for use inside the hackathon only and must
never be committed to this repository (see README "Data licence"). This module
only READS from a local clone of the data repository; nothing here copies data
into the project tree.
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

DEFAULT_DATA_DIRNAME = "stl-hackathon-2026-grid-starter"


def zstd_open(path: Path, mode: str = "rt"):
    """Open a zstd-compressed JSON Lines file as text.

    Uses the Python 3.14+ standard library when present and falls back to the
    ``zstandard`` package otherwise (Python 3.10–3.13).
    """
    if "b" not in mode:
        try:  # Python 3.14+
            from compression import zstd as _zstd  # type: ignore

            return _zstd.open(path, mode, encoding="utf-8")
        except Exception:  # pragma: no cover - depends on interpreter
            pass
        try:
            import zstandard  # type: ignore
        except ImportError as exc:  # pragma: no cover - depends on env
            raise RuntimeError(
                "Reading .jsonl.zst needs Python 3.14+ (stdlib compression.zstd) or the "
                "'zstandard' package (pip install zstandard)."
            ) from exc
        return zstandard.open(path, mode, encoding="utf-8")
    try:  # binary mode (not used by Vantage, kept for completeness)
        from compression import zstd as _zstd  # type: ignore

        return _zstd.open(path, mode)
    except Exception:
        import zstandard  # type: ignore

        return zstandard.open(path, mode)


def data_dir(explicit: Optional[str] = None) -> Path:
    """Resolve the GRID data repository root.

    Order: explicit path → ``STL_DATA_DIR`` → sibling directory next to the
    project (``../stl-hackathon-2026-grid-starter``).
    """
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get("STL_DATA_DIR")
    if env:
        return Path(env).expanduser().resolve()
    project_root = Path(__file__).resolve().parent.parent
    return (project_root.parent / DEFAULT_DATA_DIRNAME).resolve()


def load_series_index(ddir: Path) -> List[Dict[str, str]]:
    """``val/series.csv`` → one dict per VALORANT series."""
    path = Path(ddir) / "val" / "series.csv"
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_games_meta(ddir: Path) -> Dict[str, Dict[str, str]]:
    """``meta/games.csv`` → ``game_id`` → row (VALORANT rows only)."""
    path = Path(ddir) / "meta" / "games.csv"
    if not path.exists():
        return {}
    out: Dict[str, Dict[str, str]] = {}
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row.get("title") == "val":
                out[row["game_id"]] = row
    return out


def iter_jsonl(path: Path) -> Iterator[Dict[str, Any]]:
    """Stream one ``.jsonl.zst`` file, yielding parsed JSON objects."""
    with zstd_open(Path(path), "rt") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)
