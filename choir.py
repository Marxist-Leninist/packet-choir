"""Packet Choir: an isolated dependency monitor turned into a three-part synth."""
import argparse
import json
import os
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, build_opener

NAMES = ('Metronome', 'Melody', 'Bass')
SPECS = ((200,0),(200,.36),(503,0))
ROOT = Path(__file__).resolve().parent

class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.rehearsal_until = 0
        self.voices = [{'name':n, 'state':'checking', 'ms':None} for n in NAMES]
        self.events = deque(maxlen=24)
    def snapshot(self):
        with self.lock:
            return {'mode': 'rehearsal' if time.monotonic() < self.rehearsal_until else 'normal',
                    'voices': self.voices[:], 'events': list(self.events)}
    def save(self, i, result, ms):
        with self.lock:
            name = NAMES[i]; old = self.voices[i]['state']
            self.voices[i] = {'name':name, 'state':result, 'ms':ms}
            if result != old:
                self.events.appendleft({'time':time.strftime('%H:%M:%S',time.gmtime()),'name':name,'state':result})
    def rehearse(self):
        with self.lock:
            self.rehearsal_until = time.monotonic() + 15

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def deliver(self, body, status=200, kind='text/plain; charset=utf-8'):
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        try: self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError): pass

def fixtures(state):
    class Fixtures(Handler):
        def do_GET(self):
            if self.path not in ('/0','/1','/2'):
                self.deliver(b'Not found',404); return
            i = int(self.path[-1]); play = state.snapshot()['mode'] == 'rehearsal'
            code, delay = SPECS[i] if play else (200,0)
            if delay: time.sleep(delay)
            self.deliver(b'ok' if code == 200 else b'rehearsal unavailable',code)
    return Fixtures

def dashboard(state):
    class Dashboard(Handler):
        def do_GET(self):
            if self.path == '/healthz':
                self.deliver(b'ok'); return
            if self.path == '/api/state':
                self.deliver(json.dumps(state.snapshot()).encode(),kind='application/json'); return
            files = {'/':('index.html','text/html; charset=utf-8'),'/ui.js':('ui.js','text/javascript'),'/ui.css':('ui.css','text/css')}
            if self.path not in files:
                self.deliver(b'Not found',404); return
            filename, kind = files[self.path]
            self.deliver((ROOT/filename).read_bytes(),kind=kind)
        def do_POST(self):
            if self.path != '/api/rehearse':
                self.deliver(b'Not found',404); return
            # Non-simple custom header + no CORS blocks cross-site scripts and forms.
            if self.headers.get('X-Choir-Demo') != '1':
                self.deliver(b'Forbidden',403); return
            state.rehearse()
            self.deliver(b'ok')
    return Dashboard

def probe(state, port, stop):
    opener = build_opener(ProxyHandler({}))
    while not stop.is_set():
        for i in range(3):
            before = time.monotonic()
            try:
                with opener.open(f'http://127.0.0.1:{port}/{i}',timeout=.8) as response:
                    code = response.status
            except HTTPError as ex:
                code = ex.code; ex.close()
            except (OSError,URLError):
                code = 0
            ms = round((time.monotonic()-before)*1000)
            state.save(i,'offline' if code != 200 else 'slow' if ms >= 250 else 'healthy',ms)
        stop.wait(.65)

def serve(host, port):
    state = State(); stop = threading.Event()
    internal = ThreadingHTTPServer(('127.0.0.1',0),fixtures(state))
    external = ThreadingHTTPServer((host,port),dashboard(state))
    threading.Thread(target=internal.serve_forever,daemon=True).start()
    threading.Thread(target=probe,args=(state,internal.server_port,stop),daemon=True).start()
    print(f'Packet Choir ready on {host}:{external.server_port}',flush=True)
    try: external.serve_forever()
    finally:
        stop.set(); internal.shutdown(); internal.server_close(); external.server_close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--host',default=os.getenv('CHOIR_HOST','127.0.0.1'))
    parser.add_argument('--port',type=int,default=int(os.getenv('CHOIR_PORT','8080')))
    args = parser.parse_args()
    serve(args.host,args.port)
