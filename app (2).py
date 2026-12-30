"""Reel: pick a few films you liked, get ten that fit.

Standard library server with numpy for the matrix work.
  GET  /                 the page
  GET  /static/<file>    css, js, the Arabic font
  GET  /api/meta         measured numbers and the 2,500-film catalogue
  POST /api/recommend    liked film ids in, ten ranked films out
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import numpy as np

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
PORT = 8097

Z = np.load(ROOT / "model.npz", allow_pickle=True)
SIM = Z["sim"]
ITEMS = [int(i) for i in Z["items"]]
POP = Z["pop"]
RATED = Z["rated"]
USERS = [int(u) for u in Z["users"]]
POS = {m: i for i, m in enumerate(ITEMS)}
CATALOG = {int(r["movieId"]): r for r in json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))}
RESULTS = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


def recommend(liked_ids: list[int], k: int = 10) -> list[dict]:
    idx = [POS[m] for m in liked_ids if m in POS]
    if not idx:
        order = np.argsort(-POP)[:k]
    else:
        scores = SIM[idx].sum(0)
        scores[idx] = -np.inf
        order = np.argsort(-scores)[:k]
    top = float(max(1e-6, SIM[idx].sum(0).max())) if idx else 1.0
    out = []
    for i in order:
        mid = ITEMS[int(i)]
        film = CATALOG.get(mid, {"title": str(mid), "genres": ""})
        out.append({
            "id": mid,
            "title": film["title"],
            "genres": film["genres"].replace("|", " · ") if film["genres"] else "",
            "score": round(100 * float(SIM[idx].sum(0)[i]) / top, 1) if idx else None,
        })
    return out


class Reel(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def send(self, body, status=200, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            page = STATIC / "index.html"
            if not page.exists():
                page = ROOT / "index.html"
            return self.send(page.read_text(encoding="utf-8"),
                             ctype="text/html; charset=utf-8")
        if url.path.startswith("/static/"):
            name = url.path.split("/")[-1]
            target = STATIC / name
            if not target.exists():
                target = ROOT / "fonts" / name
            if not target.exists():
                target = ROOT / name
            if not target.exists():
                return self.send({"error": "not found"}, 404)
            if target.suffix == ".ttf":
                return self.send(target.read_bytes(), ctype="font/ttf")
            kind = {"css": "text/css; charset=utf-8",
                    "js": "application/javascript; charset=utf-8"}.get(
                name.rsplit(".", 1)[-1], "text/plain; charset=utf-8")
            return self.send(target.read_text(encoding="utf-8"), ctype=kind)
        if url.path == "/api/meta":
            films = [{"id": int(r["movieId"]), "title": r["title"]} for r in CATALOG.values()]
            films.sort(key=lambda f: f["title"])
            return self.send({"results": RESULTS, "films": films})
        return self.send({"error": "not found"}, 404)

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/api/recommend":
            return self.send({"error": "not found"}, 404)
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self.send({"error": "bad json"}, 400)
        liked = [int(x) for x in (payload.get("liked") or [])]
        return self.send({"liked": liked, "films": recommend(liked)})


def main():
    print(f"Reel on http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Reel).serve_forever()


if __name__ == "__main__":
    main()
