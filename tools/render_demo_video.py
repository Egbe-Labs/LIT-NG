"""Serve the browser-based LIT-NG demo renderer and receive its MP4 output."""

from __future__ import annotations

import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Handler(SimpleHTTPRequestHandler):
    output_path: Path

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/upload":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        payload = self.rfile.read(length)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path.write_bytes(payload)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"saved")
        print(f"Saved {len(payload):,} bytes to {self.output_path}", flush=True)
        self.server.shutdown_requested = True  # type: ignore[attr-defined]

    def log_message(self, format: str, *args: object) -> None:
        print(format % args, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--output", type=Path, default=Path("demo/LIT-NG-demo.mp4"))
    args = parser.parse_args()
    Handler.output_path = args.output.resolve()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.shutdown_requested = False  # type: ignore[attr-defined]
    print(f"Renderer ready on http://127.0.0.1:{args.port}", flush=True)
    while not server.shutdown_requested:  # type: ignore[attr-defined]
        server.handle_request()


if __name__ == "__main__":
    main()
