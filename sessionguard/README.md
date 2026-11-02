# SessionGuard

Frontend for the session-fixation project. Two small Flask apps that render the
UI; the security/attack logic is left as clearly-marked stubs so the backend
work can slot in without touching the templates.

- `app.py` — target app at **app.lab.test:5000** (the login app)
- `evil.py` — attacker console at **evil.lab.test:5001** (plants a session ID)
- `templates/` — the HTML (`base.html`, `home.html`, `account.html`, `evil.html`)
- `static/styles.css` — all styling, shared by both apps

## What works now vs. what's a stub

This runs today so you can click through every screen, but the session security
is **faked** — see the big header comment in `app.py`.

| Works now (UI) | Stubbed — backend TODO |
|---|---|
| All pages render | Real server-side sessions |
| Three-mode switch | Real login / password check |
| Anonymous / signed-in / account(200) / account(401) views | Session-ID regeneration at login |
| Attacker page + "planted" confirmation | The actual cross-subdomain `Set-Cookie` |

Every insertion point is marked with `# >>> BACKEND TODO ...` in `app.py` and
`evil.py`. Replace the stubbed behaviour there; the templates don't need to change.

## Setup

1. Map the hostnames (one time): add to `/etc/hosts`
   ```
   127.0.0.1 app.lab.test evil.lab.test
   ```
2. Install:
   ```
   python3 -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   ```

## Run

Two terminals, venv active in each:
```
python app.py      # http://app.lab.test:5000
python evil.py     # http://evil.lab.test:5001
```

**macOS:** port 5000 is used by AirPlay Receiver. Either turn it off
(System Settings → General → AirDrop & Handoff → AirPlay Receiver), or use
another port — the UI is identical:
```
PORT=8000 python app.py            # then open app.lab.test:8000
TARGET_URL=http://app.lab.test:8000 python evil.py   # keeps the "Open target" link correct
```

## Editing the look

All styling is in `static/styles.css`; the attacker page uses the same file via
a `body.attacker` theme. Flask serves the CSS live, so edit and refresh the
browser — no restart needed. Templates do need the app running to render (they
use Jinja), so opening the `.html` files directly will show raw `{{ }}` tags.
