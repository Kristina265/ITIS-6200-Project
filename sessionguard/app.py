"""Main app for the session lab."""
import re
from urllib.parse import urlencode
from hashlib import sha256
from pathlib import Path
from cachelib.file import FileSystemCache
from flask import Flask, redirect, render_template, request, session
from flask_session import Session
try:
    from .lab_runtime import FRONTEND_DIR, ATTACKER_URL, TARGET_PORT, TARGET_URL, canonical_address, run_https
except ImportError:  # Lets us run this file directly.
    from lab_runtime import FRONTEND_DIR, ATTACKER_URL, TARGET_PORT, TARGET_URL, canonical_address, run_https

MODE_META = {
    'vulnerable': {'desc': 'No cookie hardening; login retains the session ID.', 'flags': [('HttpOnly', False), ('Secure', False), ('SameSite', False)]},
    'intermediate': {'desc': 'Hardened cookie; login retains the session ID.', 'flags': [('HttpOnly', True), ('Secure', True), ('SameSite', True)]},
    'protected': {'desc': 'Hardened cookie, login rotation, old-ID invalidation and browser binding.', 'flags': [('HttpOnly', True), ('Secure', True), ('SameSite', True)]},
}
DEMO_USER = {'username': 'victim.demo', 'email': 'victim@lab.test'}


def create_app(cache_dir=None):
    # Grab the shared HTML and CSS.
    app = Flask(__name__, template_folder=str(FRONTEND_DIR / 'templates'),
                static_folder=str(FRONTEND_DIR / 'static'))
    canonical_address(app, TARGET_URL)
    app.jinja_env.globals.update(attacker_url=ATTACKER_URL, target_url=TARGET_URL)
    # Cookie gets the ID, server keeps the login data.
    # Share the cookie domain for all three modes.
    app.config.update(SESSION_TYPE='cachelib',
        SESSION_CACHELIB=FileSystemCache(str(cache_dir or Path(__file__).parent / '.sessions')),
        SESSION_COOKIE_NAME='session', SESSION_COOKIE_DOMAIN='lab.test',
        SESSION_COOKIE_PATH='/', SESSION_PERMANENT=False, SESSION_ID_LENGTH=32,
        LAB_MODE='vulnerable', SESSION_COOKIE_HTTPONLY=False,
        SESSION_COOKIE_SECURE=False, SESSION_COOKIE_SAMESITE=None)
    Session(app)

    def binding():
        # Check browser details in protected mode too.
        return sha256(f'{request.remote_addr}|{request.user_agent.string}'.encode()).hexdigest()

    def context(authenticated=None):
        mode = app.config['LAB_MODE']
        return dict(mode=mode, mode_desc=MODE_META[mode]['desc'],
            flags=[{'name': n, 'on': v} for n, v in MODE_META[mode]['flags']],
            session_id=session.sid,
            # Show the cookie ID even if the server replaces it.
            presented_id=request.cookies.get('session', '(none)'),
            login_id=session.get('login_id'),
            replay=request.args.get('replay') == '1',
            authenticated=bool(session.get('username')) if authenticated is None else authenticated,
            **DEMO_USER)

    @app.before_request
    def load_session():
        if request.path.startswith('/static/'):
            return
        mode = app.config['LAB_MODE']
        # Start fresh when the mode changes.
        if session.get('mode') != mode:
            session.clear()
            session['mode'] = mode
            app.session_interface.regenerate(session)
        if mode == 'protected' and session.get('username') and session.get('binding') != binding():
            # Block the replay but keep the victim logged in.
            return render_template('account.html', **context(authenticated=False)), 401

    @app.after_request
    def no_cache(response):
        # Keep the browser from showing old results.
        response.headers['Cache-Control'] = 'no-store'
        return response

    @app.get('/')
    def home():
        return render_template('home.html', **context())

    @app.post('/login')
    def login():
        if request.form.get('username') != DEMO_USER['username'] or request.form.get('password') != 'DemoOnly123!':
            return render_template('home.html', error='Invalid demo credentials.', **context()), 401
        session['username'] = DEMO_USER['username']
        # Save the old ID so we can compare it.
        session['login_id'] = session.sid
        if app.config['LAB_MODE'] == 'protected':
            session['binding'] = binding()
            # Swap the ID and remove the old session.
            app.session_interface.regenerate(session)
        # The other modes keep the same ID on purpose.
        return redirect('/')

    @app.post('/logout')
    def logout():
        session.clear()  # Clear the session and cookie.
        return redirect('/')

    @app.get('/account')
    def account():
        ctx = context()
        return render_template('account.html', **ctx), 200 if ctx['authenticated'] else 401

    @app.get('/mode/<name>')
    def set_mode(name):
        if name not in MODE_META:
            return 'Unknown mode', 400
        hardened = name != 'vulnerable'
        app.config.update(LAB_MODE=name, SESSION_COOKIE_HTTPONLY=hardened,
            SESSION_COOKIE_SECURE=hardened, SESSION_COOKIE_SAMESITE='Lax' if hardened else None)
        session.clear()
        session['mode'] = name
        app.session_interface.regenerate(session)
        return redirect('/')

    @app.post('/lab/start')
    def start_trial():
        """Reset the demo with the saved ID."""
        name = request.form.get('mode', '')
        sid = request.form.get('sid', '')
        if name not in MODE_META or not re.fullmatch(r'[A-Za-z0-9_-]{20,128}', sid):
            return 'Choose a mode and supply the saved session ID.', 400
        # Clear out the last demo run.
        app.session_interface.cache.clear()
        hardened = name != 'vulnerable'
        app.config.update(LAB_MODE=name, SESSION_COOKIE_HTTPONLY=hardened,
            SESSION_COOKIE_SECURE=hardened, SESSION_COOKIE_SAMESITE='Lax' if hardened else None)
        session.clear()
        # Only the demo reset can reuse a chosen ID.
        session.sid = sid
        session['mode'] = name
        return redirect(ATTACKER_URL + '/?' + urlencode({'sid': sid, 'mode': name}))

    return app


app = create_app()


def run():
    run_https(app, TARGET_URL, TARGET_PORT)


if __name__ == '__main__':
    run()
