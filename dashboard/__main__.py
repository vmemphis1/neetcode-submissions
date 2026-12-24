"""Run with python3 -m dashboard. Only the loopback address is served."""

import argparse
from contextlib import closing
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sqlite3
from urllib.parse import parse_qs, urlsplit

from . import model, views

ROOT = Path(__file__).resolve().parent.parent
STYLE = Path(__file__).with_name("style.css")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Don't put problem names or request data in logs.
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self' 'unsafe-inline'; "
                         "form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        super().end_headers()

    def respond(self, content, mime="text/html"):
        data = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.handle_request(write=False)

    def do_POST(self):
        self.handle_request(write=True)

    def handle_request(self, write):
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host or (write and self.headers.get("Origin") != "http://" + host):
            return self.send_error(403)
        try:
            with closing(model.open_db(ROOT)) as db:
                self.route(write, db)
        except (ValueError, KeyError):
            self.send_error(400, "Invalid request")
        except sqlite3.Error:
            self.send_error(500, "Cannot access progress database. Check the local file before retrying.")

    def route(self, write, db):
        url = urlsplit(self.path)
        query = parse_qs(url.query, max_num_fields=4)
        if url.path == "/style.css" and not write:
            return self.respond(STYLE.read_text("utf-8"), "text/css")
        today = date.today()
        problems = model.load(ROOT, db)
        if url.path == "/" and not write:
            days = model.archive_days(ROOT, problems)
            return self.respond(views.dashboard(problems, days, today, query.get("tab", ["All"])[0]))
        p = problems.get(query.get("id", [""])[0])
        if url.path != "/problem" or not p:
            return self.send_error(404)
        if write:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1024 or self.headers.get_content_type() != "application/x-www-form-urlencoded":
                return self.send_error(400)
            form = parse_qs(self.rfile.read(size).decode(), max_num_fields=3)
            action = form["action"][0]
            model.save(db, p, today, form["status"][0], form["difficulty"][0], action)
            saved = {"Save": "labels", "Undo": "undo"}.get(action, "review")
            self.send_response(303)
            self.send_header("Location", views.link(p) + "&saved=" + saved)
            self.end_headers()
            return
        groups = model.queue(problems, today)
        ready = groups["Due"] + groups["New"]
        following = next((other for other in ready if other != p), None)
        self.respond(views.review(p, today, following, query.get("saved", [None])[0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Open http://127.0.0.1:{server.server_port}/  (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
