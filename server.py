# -*- coding: utf-8 -*-
"""health-monitor 的本地 HTTP 服务：接收手机端数据 + 提供看板/日报接口。"""

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import core
import import_folder
import mqtt_receiver

PORT = int(os.environ.get("HEALTH_PORT", "8123"))
_HTML = open(os.path.join(core.BASE_DIR, "dashboard.html"), encoding="utf-8").read()


class Handler(BaseHTTPRequestHandler):
    def _send(self, body, ctype, status=200):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, status=200):
        self._send(json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8", status)

    def _html(self, text, status=200):
        self._send(text, "text/html; charset=utf-8", status)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            return self._html(_HTML)
        if u.path == "/health":
            return self._json({"ok": True, "llm": core.llm_available(), "database": "ready"})
        if u.path == "/api/summary":
            days = int(q.get("days", ["7"])[0])
            series = core.series_for(days)
            return self._json({"days": days, "latest": core.latest_snapshot(series), "series": series})
        if u.path == "/api/alerts":
            return self._json({"alerts": core.detect_anomalies()})
        if u.path == "/api/trend":
            days = int(q.get("days", ["7"])[0])
            return self._json(
                {
                    "summaries": core.summarize_metrics(days),
                    "correlations": core.correlations(),
                    "alerts": core.detect_anomalies(),
                }
            )
        if u.path == "/api/history":
            return self._json({"reports": core.list_reports(20)})
        if u.path == "/api/report":
            days = int(q.get("days", ["7"])[0])
            save = q.get("save", ["0"])[0] in ("1", "true", "yes")
            return self._json(core.build_report(days, save=save))
        return self._json({"error": "not found"}, 404)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/ingest":
            try:
                n = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(n).decode("utf-8"))
                count = core.ingest(data)
                return self._json({"ok": True, "count": count})
            except Exception as e:
                return self._json({"ok": False, "error": str(e)}, 400)
        return self._json({"error": "not found"}, 404)

    def log_message(self, *args):
        pass


def main():
    core.init_db()
    def folder_loop():
        while True:
            try:
                import_folder.scan_once()
            except Exception:
                pass
            time.sleep(60)

    threading.Thread(target=folder_loop, daemon=True).start()
    mqtt_receiver.start_background()
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print("health-monitor listening on http://127.0.0.1:%d" % PORT)
    print("dashboard: http://127.0.0.1:%d/" % PORT)
    srv.serve_forever()


if __name__ == "__main__":
    main()
