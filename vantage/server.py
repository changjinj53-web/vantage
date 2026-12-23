"""Local dashboard server (stdlib only).

    python -m vantage serve --dataset build/dataset.json.gz --port 8765

Routes
------
GET /                     dashboard (web/index.html)
GET /api/summary          teams, maps, characters, abilities, dataset counts
GET /api/heatmap          ?team=&map=&side=&character=&ability=&phase=&player=
GET /api/insights         ?team=&map=&side=&phase=&limit=
GET /api/operators        ?team=&map=&side=&weapon=operator
GET /api/health
"""
from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import parse_qs, urlparse

from . import aggregate as agg


class VantageHandler(BaseHTTPRequestHandler):
    dataset: Dict[str, Any] = {}
    web_dir: Path = Path(__file__).resolve().parent.parent / "web"
    server_version = "Vantage/0.1"

    # -- helpers -----------------------------------------------------------
    def log_message(self, fmt: str, *args: Any) -> None:  # quiet default logging
        return

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self._send_json(404, {"error": "not found"})
            return
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # -- routing -----------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        parsed = urlparse(self.path)
        path = parsed.path
        q = parse_qs(parsed.query)

        def arg(name: str, default: Optional[str] = None) -> Optional[str]:
            vals = q.get(name)
            if not vals:
                return default
            v = vals[0]
            return v if v not in ("", "all", "any") else default

        try:
            if path in ("/", "/index.html"):
                self._send_file(self.web_dir / "index.html")
                return
            if path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            if path == "/api/health":
                counts = self.dataset.get("meta", {}).get("counts", {})
                self._send_json(200, {"ok": True, "counts": counts})
                return
            if path == "/api/summary":
                self._send_json(200, agg.dataset_summary(self.dataset))
                return
            if path == "/api/heatmap":
                hm = agg.heatmap(
                    self.dataset,
                    team=arg("team"),
                    map_=arg("map"),
                    side=arg("side"),
                    character=arg("character"),
                    ability=arg("ability"),
                    phase=arg("phase"),
                    player=arg("player"),
                )
                self._send_json(200, hm)
                return
            if path == "/api/insights":
                team = arg("team")
                map_ = arg("map")
                if not team or not map_:
                    self._send_json(400, {"error": "team and map are required"})
                    return
                limit = int(arg("limit", "6") or 6)
                items = agg.top_insights(
                    self.dataset, team=team, map_=map_, side=arg("side"), phase=arg("phase"), limit=limit
                )
                self._send_json(200, {"insights": items})
                return
            if path == "/api/operators":
                team = arg("team")
                map_ = arg("map")
                if not team or not map_:
                    self._send_json(400, {"error": "team and map are required"})
                    return
                op = agg.operator_profile(
                    self.dataset, team=team, map_=map_, side=arg("side"), weapon=arg("weapon", "operator") or "operator"
                )
                self._send_json(200, op)
                return
            self._send_json(404, {"error": f"unknown route: {path}"})
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
        except BrokenPipeError:
            pass
        except Exception as exc:  # pragma: no cover - safety net for the local demo
            self._send_json(500, {"error": f"{type(exc).__name__}: {exc}"})


def make_server(ds: Dict[str, Any], host: str = "127.0.0.1", port: int = 8765, web_dir: Optional[Path] = None) -> ThreadingHTTPServer:
    web = Path(web_dir) if web_dir else (Path(__file__).resolve().parent.parent / "web")
    handler = type("BoundVantageHandler", (VantageHandler,), {"dataset": ds, "web_dir": web})
    httpd = ThreadingHTTPServer((host, int(port)), handler)
    httpd.daemon_threads = True
    return httpd
