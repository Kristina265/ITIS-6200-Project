"""Shared URLs and HTTPS setup."""
import os
import socket
import webbrowser
from pathlib import Path
from threading import Timer

from flask import redirect, request
from werkzeug.serving import make_server

TARGET_PORT = int(os.environ.get('TARGET_PORT', '5000'))
ATTACKER_PORT = int(os.environ.get('ATTACKER_PORT', '5001'))
TARGET_URL = f'https://app.lab.test:{TARGET_PORT}'
ATTACKER_URL = f'https://evil.lab.test:{ATTACKER_PORT}'
FRONTEND_DIR = Path(__file__).resolve().parent.parent / 'Frontend'


def canonical_address(app, url):
    """Send localhost visits to the lab URL."""
    @app.before_request
    def use_lab_hostname():
        if request.host.split(':')[0].lower() in {'127.0.0.1', 'localhost'}:
            path = request.full_path.rstrip('?')
            # Keep form data when redirecting too.
            return redirect(url + path, code=307)


def run_https(app, url, port):
    hostname = url.split('/')[2].split(':')[0]
    try:
        resolved = socket.gethostbyname(hostname)
    except OSError:
        resolved = None
    if resolved != '127.0.0.1':
        raise SystemExit(
            'Add this mapping to your Windows hosts file before starting:\n'
            '127.0.0.1 app.lab.test evil.lab.test'
        )
    # Get the server ready before opening the browser.
    # HTTPS lets us use Secure cookies.
    server = make_server('127.0.0.1', port, app, threaded=True, ssl_context='adhoc')
    print(f'\nOpen this lab address: {url}\n'
          'Session cookies require the lab.test hostname.\n'
          'Accept the local HTTPS certificate warning. Press Ctrl+C to stop.\n', flush=True)
    timer = None
    if os.environ.get('LAB_OPEN_BROWSER', '1') != '0':
        timer = Timer(0.5, webbrowser.open, args=(url,))
        timer.daemon = True
        timer.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if timer is not None:
            timer.cancel()
        server.server_close()
