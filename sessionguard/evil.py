"""
evil.lab.test — attacker console
================================

FRONTEND SCAFFOLD. Renders the attacker page and its "planted" confirmation
state so the UI can be seen and tested. The actual cookie-planting response is
left to the backend work — see the TODO in /plant.

Run:
    python evil.py                # http://evil.lab.test:5001
    PORT=5002 python evil.py      # if 5001 is taken
"""

import os
from flask import Flask, request, render_template

app = Flask(__name__)

# Where the "Open target app" link points. Change the port here if you run the
# target app somewhere other than 5000 (e.g. http://app.lab.test:8000).
TARGET_URL = os.environ.get("TARGET_URL", "http://app.lab.test:5000")
DEFAULT_SID = "attacker-chosen-0001"


@app.route("/")
def home():
    return render_template("evil.html", planted=None,
                           default_sid=DEFAULT_SID, target_url=TARGET_URL)


@app.route("/plant")
def plant():
    sid = request.args.get("sid", DEFAULT_SID)
    # >>> BACKEND TODO (planting):
    #   Return a response that sets the cross-subdomain cookie, e.g.
    #       resp = make_response(render_template(...))
    #       resp.set_cookie("session", sid, domain=".lab.test", path="/")
    #       return resp
    #   For now we only show the confirmation UI; no cookie is actually set.
    return render_template("evil.html", planted=sid,
                           default_sid=sid, target_url=TARGET_URL)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5001"))
    app.run(host="0.0.0.0", port=port, debug=True)
