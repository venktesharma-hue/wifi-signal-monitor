"""Local wireless reader. Run on the Windows laptop connected to your home Wi-Fi."""
import ipaddress
import json
import re
import secrets
import subprocess
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = Path(__file__).with_name('index.html')
NETWORK = """
$ErrorActionPreference='Stop'
$n=[Windows.Networking.Connectivity.NetworkInformation,Windows.Networking.Connectivity,ContentType=WindowsRuntime]
$p=$n::GetInternetConnectionProfile()
if(!$p.IsWlanConnectionProfile){exit 1}
"""
ADDRESS = NETWORK + """
$n::GetHostNames() | Where-Object {$_.Type -eq 'Ipv4' -and $_.IPInformation.NetworkAdapter.NetworkAdapterId -eq $p.NetworkAdapter.NetworkAdapterId} | Select-Object -First 1 -ExpandProperty CanonicalName
"""


def command(*args):
    try:
        result = subprocess.run(args, capture_output=True, timeout=6,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode == 0:
            return result.stdout.decode(errors='replace').strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return ''


def powershell(script):
    return command('powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script)


def read_signal():
    output = command('netsh.exe', 'wlan', 'show', 'interfaces')
    for key, unit, low, high in [('RSSI', 'dBm', -120, -1), ('Signal', '%', 0, 100)]:
        match = re.search(rf'(?im)^[ \t]*{key}[ \t]*:[ \t]*(-?\d+)', output)
        if match and low <= int(match[1]) <= high:
            return dict(value=int(match[1]), unit=unit)
    bars = powershell(NETWORK + '$p.GetSignalBars()')
    if bars in ('0','1','2','3','4','5'):
        return dict(value=int(bars), unit='bars')
    return dict(error='No Wi-Fi reading')


class Reader:
    def __init__(self):
        self.lock = threading.Lock()
        self.updated = 0
        self.last = None

    def sample(self):
        with self.lock:
            if self.last is None or time.monotonic() - self.updated >= .85:
                self.last = dict(read_signal(), id=time.monotonic_ns() // 1000000)
                self.updated = time.monotonic()
            return self.last


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        server = self.server
        if self.headers.get('Host') != server.host:
            return self.send_error(403)
        if self.path == server.prefix.rstrip('/'):
            self.send_response(302)
            self.send_header('Location', server.prefix)
            self.end_headers()
            return
        if self.path == server.prefix:
            data, mime = PAGE.read_bytes(), 'text/html'
        elif self.path == server.prefix + 'signal':
            data = json.dumps(server.reader.sample()).encode()
            mime = 'application/json'
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)


def make_server(ip):
    server = ThreadingHTTPServer((ip, 0), Handler)
    server.reader = Reader()
    server.host = f'{ip}:{server.server_port}'
    server.prefix = f'/{secrets.token_hex(6)}/'
    return server


if __name__ == '__main__':
    try:
        ip = ipaddress.IPv4Address(powershell(ADDRESS))
        if not any(ip in ipaddress.ip_network(block) for block in
                   ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']):
            raise ValueError
    except ValueError:
        raise SystemExit('Connect to your private home Wi-Fi and try again.')
    with make_server(str(ip)) as server:
        url = 'http://' + server.host + server.prefix
        print('Open this private link on your phone on the same Wi-Fi:', flush=True)
        print(url, flush=True)
        print('Keep this window open. Press Ctrl+C to stop sharing.', flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


