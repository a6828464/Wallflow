#!/usr/bin/env python3
"""Wallflow local proxy (runs on the Mac, exposed through the existing cloudflared tunnel).

Host routing:
  wallflow-api.shunan.fun/* -> api.unsplash.com (client Authorization if present,
                               else the original Irvuewin proxy which injects its own key)
  wallflow-img.shunan.fun/* -> images.unsplash.com (streamed)
Only fixed Unsplash origins are contacted. Clash (127.0.0.1:7897) is used as the
upstream egress when available, because workers.dev is not directly reachable.
"""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("WALLFLOW_PROXY_PORT", "18765"))
API_DIRECT = "https://api.unsplash.com"
API_LEGACY = "https://unsplash-api-proxy.wangy325.workers.dev"
IMAGE_ORIGIN = "https://images.unsplash.com"
CLASH_PROXY = os.environ.get("WALLFLOW_UPSTREAM_PROXY", "http://127.0.0.1:7897")
API_RE = re.compile(r"^/(photos|collections|users|search|topics)(/|$)")
DOWNLOAD_RE = re.compile(r"^/photos/[^/]+/download$")
CORS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Accept, Accept-Version",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def build_opener(use_proxy):
    handlers = [NoRedirect()]
    if use_proxy:
        handlers.append(urllib.request.ProxyHandler({"http": CLASH_PROXY, "https": CLASH_PROXY}))
    else:
        handlers.append(urllib.request.ProxyHandler({}))  # no environment proxies: true direct
    return urllib.request.build_opener(*handlers)


def do_fetch(url, method, headers, use_proxy, timeout):
    req = urllib.request.Request(url, method=method, headers=headers)
    try:
        return build_opener(use_proxy).open(req, timeout=timeout), use_proxy
    except urllib.error.HTTPError as e:
        return e, use_proxy


def fetch(url, method, headers, timeout, modes):
    last = None
    for i, use_proxy in enumerate(modes):
        try:
            resp, used = do_fetch(url, method, headers, use_proxy, timeout)
            status = getattr(resp, "status", None) or getattr(resp, "code", None) or 200
            # Retry a 5xx on the other egress only; keep upstream 4xx intact.
            if status >= 500 and i < len(modes) - 1:
                try:
                    resp.close()
                except Exception:
                    pass
                last = Exception("upstream " + str(status))
                continue
            return resp, used
        except Exception as e:
            last = e
    raise last


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "WallflowProxy/1.0"

    def log_message(self, fmt, *args):
        # Keep a compact access log in launchd's stdout log.
        print("%s %s" % (self.address_string(), fmt % args), flush=True)

    def do_OPTIONS(self):
        self.send_response(204)
        for k, v in CORS.items():
            self.send_header(k, v)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        self.handle_request("GET")

    def do_HEAD(self):
        self.handle_request("HEAD")

    def send_json(self, status, obj, extra=None):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        for k, v in CORS.items():
            self.send_header(k, v)
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def stream(self, resp, status=None, extra_headers=None):
        hdrs = {}
        for k, v in resp.headers.items():
            if k.lower() in ("content-type", "etag", "last-modified", "link", "x-ratelimit-limit", "x-ratelimit-remaining"):
                hdrs[k] = v
        if extra_headers:
            hdrs.update(extra_headers)
        length = resp.headers.get("Content-Length")
        self.send_response(status or getattr(resp, "status", None) or getattr(resp, "code", None) or 200)
        for k, v in hdrs.items():
            self.send_header(k, v)
        for k, v in CORS.items():
            self.send_header(k, v)
        if length:
            self.send_header("Content-Length", length)
        else:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        try:
            if self.command == "HEAD":
                return
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)
        finally:
            try:
                resp.close()
            except Exception:
                pass

    def handle_request(self, method):
        try:
            parsed = urllib.parse.urlsplit(self.path)
            host = (self.headers.get("Host") or "").split(":")[0].lower()
            path = parsed.path

            if path == "/healthz":
                return self.send_json(200, {"ok": True, "service": "wallflow-local-proxy", "port": PORT})

            if host.startswith("wallflow-img"):
                kind = "image"
            elif host.startswith("wallflow-api"):
                kind = "api"
            elif API_RE.match(path):
                kind = "api"
            elif path.startswith("/photo-") or path.startswith("/premium_photo-"):
                kind = "image"
            else:
                return self.send_json(200, {
                    "service": "wallflow-local-proxy",
                    "usage": {
                        "api": "https://wallflow-api.shunan.fun/<unsplash-api-path>",
                        "image": "https://wallflow-img.shunan.fun/<unsplash-image-path>",
                    },
                })

            if kind == "api":
                if not API_RE.match(path):
                    return self.send_json(404, {"error": "not_found"})
                headers = {
                    "Accept": self.headers.get("Accept") or "application/json",
                    "Accept-Version": self.headers.get("Accept-Version") or "v1",
                    "User-Agent": "Wallflow-Proxy/1.0",
                }
                auth = self.headers.get("Authorization")
                if auth:
                    headers["Authorization"] = auth
                    target = API_DIRECT + self.path
                    modes = [False, True]
                    upstream = "direct"
                else:
                    target = API_LEGACY + self.path
                    modes = [True, False]
                    upstream = "legacy"
                try:
                    resp, used = fetch(target, method, headers, 25, modes)
                except Exception as e:
                    return self.send_json(502, {"error": "upstream_unreachable", "detail": str(e)})
                status = getattr(resp, "status", None) or getattr(resp, "code", None) or 200
                if DOWNLOAD_RE.match(path) and status in (301, 302, 303, 307, 308):
                    loc = resp.headers.get("Location") or ""
                    resp.close()
                    return self.send_json(200, {"url": loc}, {"X-Wallflow-Upstream": upstream})
                return self.stream(resp, status, {"Cache-Control": resp.headers.get("Cache-Control") or "no-store",
                                                   "X-Wallflow-Upstream": upstream})

            # image
            if path == "/":
                return self.send_json(200, {"service": "wallflow-local-proxy", "kind": "image"})
            headers = {"Accept": self.headers.get("Accept") or "image/*,*/*;q=0.8"}
            try:
                resp, used = fetch(IMAGE_ORIGIN + self.path, method, headers, 60, [False, True])
            except Exception as e:
                return self.send_json(502, {"error": "image_upstream_unreachable", "detail": str(e)})
            status = getattr(resp, "status", None) or getattr(resp, "code", None) or 200
            return self.stream(resp, status, {"Cache-Control": "public, max-age=86400", "X-Wallflow-Image": "1"})
        except Exception as e:
            try:
                self.send_json(500, {"error": "internal_error", "detail": str(e)})
            except Exception:
                pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print("wallflow local proxy listening on 127.0.0.1:%d" % PORT, flush=True)
    srv.serve_forever()
