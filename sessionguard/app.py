"""
SessionGuard — target app (app.lab.test)
=========================================

FRONTEND SCAFFOLD. This runs today so the UI can be seen and tested, but the
session-security logic is intentionally faked. Everything a browser displays is
driven from placeholder state, not real sessions. The sections marked

    # >>> BACKEND TODO ...

are where the real logic goes. Nothing above the routes needs to change for the
UI to work; replace the stubbed behaviour inside the routes.

What's real here:  page rendering, the three-mode switch, navigating between the
                   anonymous / signed-in / account(200) / account(401) screens.
What's faked:      session IDs (random per request), "login" just flips a global
                   flag, no cookies are set, no fixation logic exists yet.

Run:
    pip install -r requirements.txt
    python app.py                 # http://app.lab.test:5000
    PORT=8000 python app.py       # if 5000 is taken (macOS AirPlay)
Add  127.0.0.1 app.lab.test evil.lab.test  to /etc/hosts first.
"""

import os
import secrets
from flask import Flask, request, redirect, render_template, make_response

app = Flask(__name__)

# --- UI metadata (safe to tweak; purely cosmetic) --------------------------

MODE_META = {
    "vulnerable": {
        "desc": "No cookie hardening. The session ID is kept after login.",
        "flags": [("HttpOnly", False), ("Secure", False), ("SameSite", False)],
    },
    "intermediate": {
        "desc": "HttpOnly, Secure and SameSite are set — but the ID is still kept after login.",
        "flags": [("HttpOnly", True), ("Secure", True), ("SameSite", True)],
    },
    "protected": {
        "desc": "Hardened cookie AND a fresh session ID issued at login.",
        "flags": [("HttpOnly", True), ("Secure", True), ("SameSite", True)],
    },
}

# --- Placeholder demo state (REPLACE with real sessions) -------------------
# A single global "are we logged in" flag just so the UI can show both states.
# Real code should track this per session, server-side.
MODE = "vulnerable"
DEMO_AUTHENTICATED = False
DEMO_USER = {"username": "victim.demo", "email": "victim@lab.test"}


def ui_context():
    """Values every page needs. session_id here is a throwaway placeholder."""
    return {
        "mode": MODE,
        "mode_desc": MODE_META[MODE]["desc"],
        "flags": [{"name": n, "on": on} for n, on in MODE_META[MODE]["flags"]],
        "session_id": "demo-" + secrets.token_urlsafe(12),   # placeholder only
        "authenticated": DEMO_AUTHENTICATED,
        "username": DEMO_USER["username"],
        "email": DEMO_USER["email"],
    }


@app.route("/")
def home():
    return render_template("home.html", **ui_context())


@app.route("/login", methods=["POST"])
def login():
    global DEMO_AUTHENTICATED
    # >>> BACKEND TODO (login):
    #   - verify username/password
    #   - create / load the server-side session
    #   - in "protected" mode, regenerate the session ID and invalidate the old one
    #   - set the session cookie with this mode's flags
    # For now we just flip the UI into its signed-in state.
    DEMO_AUTHENTICATED = True
    return redirect("/")


@app.route("/logout", methods=["POST"])
def logout():
    global DEMO_AUTHENTICATED
    # >>> BACKEND TODO (logout): destroy the server-side session, clear the cookie.
    DEMO_AUTHENTICATED = False
    return redirect("/")


@app.route("/account")
def account():
    # >>> BACKEND TODO (account):
    #   Look up the session from the incoming cookie and decide 200 vs 401.
    #   This is the page the attacker reaches with a planted, now-authenticated ID.
    ctx = ui_context()
    status = 200 if ctx["authenticated"] else 401
    return make_response(render_template("account.html", **ctx), status)


@app.route("/mode/<name>")
def set_mode(name):
    global MODE, DEMO_AUTHENTICATED
    if name in MODE_META:
        MODE = name
        DEMO_AUTHENTICATED = False      # reset the view when switching modes
    return redirect("/")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)
