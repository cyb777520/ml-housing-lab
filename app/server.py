"""零依赖的本地 Web 服务：把线性回归结果变成可交互的估价面板。

启动：
    python app/server.py
然后访问 http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
STATIC = Path(__file__).resolve().parent / "static"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analysis import analyze  # noqa: E402


def _bool(value: str | None, default: bool = True) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _analysis_payload(query: dict[str, list[str]]) -> dict:
    clean = _bool(query.get("clean", ["1"])[0])
    impute = query.get("impute", ["median"])[0]
    if impute not in {"median", "drop"}:
        raise ValueError("impute 只能是 median 或 drop")
    area_text = query.get("area", ["96"])[0]
    area = float(area_text)
    return analyze(clean=clean, impute=impute, area=area)


class Handler(SimpleHTTPRequestHandler):
    server_version = "HousingLab/1.0"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api(parsed)
            return
        if parsed.path in {"", "/"}:
            self.path = "/index.html"
        else:
            self.path = parsed.path
        super().do_GET()

    def _handle_api(self, parsed) -> None:
        query = parse_qs(parsed.query)
        try:
            if parsed.path == "/api/health":
                payload = {"ok": True, "service": "housing-lab"}
            elif parsed.path in {"/api/analysis", "/api/predict"}:
                payload = _analysis_payload(query)
            else:
                self._json({"error": "unknown endpoint"}, status=404)
                return
        except (ValueError, KeyError) as exc:
            self._json({"error": str(exc)}, status=400)
            return
        except Exception as exc:  # pragma: no cover - 仅用于本地演示
            self._json({"error": f"internal error: {exc}"}, status=500)
            return
        self._json(payload)

    def _json(self, payload: dict, status: int = 200) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def end_headers(self) -> None:
        if self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt: str, *args) -> None:
        if args and str(args[0]).startswith("GET /api/"):
            return
        super().log_message(fmt, *args)


def main() -> None:
    parser = argparse.ArgumentParser(description="二手房估价实验室")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"二手房估价实验室已启动: http://{args.host}:{args.port}")
    print("按 Ctrl+C 停止。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
