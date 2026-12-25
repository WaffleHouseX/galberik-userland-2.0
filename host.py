import argparse
import functools
import http.server
import ipaddress
import os
import posixpath
import re
import signal
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
CERT = os.path.join(ROOT, "certs", "localhost.pem")
DOCUMENT_ROOT = os.path.join(ROOT, "document")
PAYLOAD_ROOT = os.path.join(DOCUMENT_ROOT, "en", "ps5", "elnino", "payloads")
PAYLOAD_NAMES = ["kstuff.elf", "shadowmountplus.elf", "nexHEN-PS5.elf", "pldmgr_v0.6.6.elf"]
PAYLOAD_WAIT_AFTER = {"kstuff.elf": 10.0, "pldmgr_v0.6.6.elf": 1.0}
PAYLOAD_WAIT_DEFAULT = 5.0
PAYLOAD_LOCK = threading.Lock()
PAYLOAD_STATE = {"last": 0.0}
DNS_SCRIPT = os.path.join(ROOT, "scripts", "fakedns.py")
BIND = "0.0.0.0"
DNS_START_WAIT = 1.0


class HostHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_request(self, code="-", size="-"):
        print("[LOG] %s %s %s" % (self.command, self.path, code), flush=True)

    def log_error(self, fmt, *args):
        print("[LOG][ERR] " + (fmt % args), flush=True)

    def replace_locale(self):
        self.path = re.sub(r"^/document/(\w{2})/ps5", "/document/en/ps5", self.path)

    def resolve_target(self):
        raw = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if "\x00" in raw or "\\" in raw:
            return None
        if raw != "/document" and not raw.startswith("/document/"):
            return None
        normalized = posixpath.normpath(raw)
        if normalized != "/document" and not normalized.startswith("/document/"):
            return None
        relative = normalized[len("/document"):].strip("/")
        fs_path = os.path.join(DOCUMENT_ROOT, relative.replace("/", os.sep)) if relative else DOCUMENT_ROOT
        if os.path.isdir(fs_path):
            if not os.path.isfile(os.path.join(fs_path, "index.html")):
                return None
            return normalized.rstrip("/") + "/index.html"
        if not os.path.isfile(fs_path):
            return None
        return normalized

    def serve_document(self, head_only):
        self.replace_locale()
        target = self.resolve_target()
        if target is None:
            self.send_error(404)
            return
        self.path = target
        if head_only:
            super().do_HEAD()
        else:
            super().do_GET()

    def do_GET(self):
        split = urllib.parse.urlsplit(self.path)
        if split.path.endswith("/elnino-config.js"):
            ip = getattr(self.server, "pc_ip", "")
            port = getattr(self.server, "payload_port", 8080)
            base = "http://%s:%d/" % (ip, port)
            lines = [
                "window.PM_URL = '%spldmgr_v0.6.6.elf';" % base,
                "window.PAYLOAD_URLS = [",
                "  '%skstuff.elf'," % base,
                "  '%sshadowmountplus.elf'," % base,
                "  '%snexHEN-PS5.elf'," % base,
                "];",
            ]
            data = ("\n".join(lines) + "\n").encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.serve_document(False)

    def do_HEAD(self):
        self.serve_document(True)

    def do_POST(self):
        split = urllib.parse.urlsplit(self.path)
        if not split.path.startswith("/beacon/"):
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        body = self.rfile.read(length) if length > 0 else b""
        tag = split.path[len("/beacon/"):]
        query = urllib.parse.parse_qs(split.query)
        line = "%s rid=%s seq=%s tag=%s body=%s\n" % (
            time.strftime("%Y-%m-%d %H:%M:%S"),
            (query.get("rid") or [""])[0],
            (query.get("seq") or [""])[0],
            tag,
            body.decode("utf-8", "replace").replace("\n", " "),
        )
        with open(os.path.join(ROOT, "beacon-log.txt"), "a", encoding="utf-8") as log_file:
            log_file.write(line)
        body_text = body.decode("utf-8", "replace").replace("\n", " ")
        print("[BEACON] " + tag + " " + body_text[:160], flush=True)
        if (tag == "VERDICT" and body_text.startswith("P12FD_GPU_WRITE")) or ("Jailbreak complete" in body_text):
            maybe_start_payloads(self, self.client_address[0])
        self.send_response(204)
        self.end_headers()


def wait_for_loader(ip, port=9021, timeout=45.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((ip, port), timeout=2.0):
                return True
        except OSError:
            time.sleep(0.5)
    return False


def send_payload(ip, url):
    target = "/?uri=" + urllib.parse.quote(url, safe="")
    request = ("GET %s HTTP/1.1\r\nHost: %s:9021\r\nConnection: close\r\n\r\n" % (target, ip)).encode("ascii")
    reply = b""
    try:
        with socket.create_connection((ip, 9021), timeout=5.0) as sock:
            sock.sendall(request)
            sock.settimeout(2.0)
            while len(reply) < 4096:
                try:
                    chunk = sock.recv(1024)
                except socket.timeout:
                    break
                if not chunk:
                    break
                reply += chunk
    except OSError as error:
        return "error: %s" % error
    lines = reply.decode("utf-8", "replace").splitlines()
    return lines[0][:80] if lines else "no reply"


def deliver_payloads(ps5_ip, pc_ip, payload_port):
    print("[PAYLOAD] waiting for elfldr on %s:9021" % ps5_ip, flush=True)
    if not wait_for_loader(ps5_ip):
        print("[PAYLOAD] elfldr on %s:9021 not reachable; payloads not sent" % ps5_ip, flush=True)
        return
    for name in PAYLOAD_NAMES:
        url = "http://%s:%d/%s" % (pc_ip, payload_port, name)
        result = send_payload(ps5_ip, url)
        print("[PAYLOAD] %s -> %s" % (name, result), flush=True)
        time.sleep(PAYLOAD_WAIT_AFTER.get(name, PAYLOAD_WAIT_DEFAULT))
    print("[PAYLOAD] all payloads sent", flush=True)


def maybe_start_payloads(handler, ps5_ip):
    with PAYLOAD_LOCK:
        now = time.monotonic()
        if now - PAYLOAD_STATE["last"] < 30.0:
            return
        PAYLOAD_STATE["last"] = now
    pc_ip = getattr(handler.server, "pc_ip", "") or ""
    payload_port = getattr(handler.server, "payload_port", 8080)
    if not pc_ip:
        print("[PAYLOAD] no PC IP known; payloads not sent", flush=True)
        return
    print("[PAYLOAD] jailbreak done from %s; sending payloads from %s:%d" % (ps5_ip, pc_ip, payload_port), flush=True)
    threading.Thread(target=deliver_payloads, args=(ps5_ip, pc_ip, payload_port), daemon=True).start()


class HostServer(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        print("[LOG][ERR] connection from %s failed: %s" % (client_address[0], sys.exc_info()[1]), flush=True)


class PayloadHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".elf": "application/octet-stream",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def parse_port(text):
    try:
        port = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError("invalid port: " + text)
    if port < 1 or port > 65535:
        raise argparse.ArgumentTypeError("port out of range: " + text)
    return port


def parse_ip(text):
    try:
        return str(ipaddress.IPv4Address(text))
    except ValueError:
        raise argparse.ArgumentTypeError("invalid IPv4 address: " + text)


def build_parser():
    parser = argparse.ArgumentParser(description="HTTPS host and fake DNS launcher for the PS5 User's Guide page")
    parser.add_argument("--port", type=parse_port, default=443)
    parser.add_argument("--dns-port", type=parse_port, default=53)
    parser.add_argument("--payload-port", type=parse_port, default=8080)
    parser.add_argument("--ip", type=parse_ip, default=None)
    parser.add_argument("--no-dns", action="store_true")
    return parser


def local_ip():
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("1.1.1.1", 80))
        return probe.getsockname()[0]
    except OSError:
        return None
    finally:
        probe.close()


def require_cert():
    if os.path.isfile(CERT) and os.path.getsize(CERT) > 0:
        return True
    print("[LOG][ERR] missing certificate " + CERT + ", restore it from the repository", flush=True)
    return False


def start_dns(ip, port):
    command = [sys.executable, "-u", DNS_SCRIPT, "--port", str(port), "--bind", BIND, "--ip", ip]
    process = subprocess.Popen(command)
    deadline = time.monotonic() + DNS_START_WAIT
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return None
        time.sleep(0.05)
    return process if process.poll() is None else None


def stop_dns(process):
    if process is None:
        return
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
    print("[LOG] dns stopped", flush=True)


def create_server(port):
    handler = functools.partial(HostHandler, directory=ROOT)
    server = HostServer((BIND, port), handler)
    try:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certfile=CERT)
        server.socket = context.wrap_socket(server.socket, server_side=True)
    except (OSError, ssl.SSLError):
        server.server_close()
        raise
    return server


def create_payload_server(port):
    handler = functools.partial(PayloadHandler, directory=PAYLOAD_ROOT)
    return HostServer((BIND, port), handler)


def interrupt(signum, frame):
    raise KeyboardInterrupt


def main(argv=None):
    args = build_parser().parse_args(argv)
    ip = args.ip or local_ip()
    if not ip:
        print("[LOG][ERR] cannot detect the local IPv4 address, pass --ip", flush=True)
        return 1
    if not require_cert():
        return 1
    dns_process = None
    if not args.no_dns:
        dns_process = start_dns(ip, args.dns_port)
        if dns_process is None:
            print("[LOG][ERR] dns failed on port %d" % args.dns_port, flush=True)
            return 1
    try:
        payload_server = create_payload_server(args.payload_port)
    except OSError as error:
        print("[LOG][ERR] cannot start payload server on %s:%d: %s" % (BIND, args.payload_port, error), flush=True)
        stop_dns(dns_process)
        return 1
    try:
        server = create_server(args.port)
    except (OSError, ssl.SSLError) as error:
        print("[LOG][ERR] cannot start HTTPS host on %s:%d: %s" % (BIND, args.port, error), flush=True)
        payload_server.server_close()
        stop_dns(dns_process)
        return 1
    server.pc_ip = ip
    server.payload_port = args.payload_port
    payload_thread = threading.Thread(target=payload_server.serve_forever, kwargs={"poll_interval": 0.5}, daemon=True)
    payload_thread.start()
    print("[LOG] serving[%s]:%d" % (ip, args.port), flush=True)
    print("[LOG] payloads on http://%s:%d (kstuff, shadowmountplus, nexHEN, pldmgr)" % (ip, args.payload_port), flush=True)
    signal.signal(signal.SIGTERM, interrupt)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        payload_server.shutdown()
        payload_server.server_close()
        stop_dns(dns_process)
    return 0


if __name__ == "__main__":
    sys.exit(main())
