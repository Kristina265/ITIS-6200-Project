from hashlib import sha256
from pathlib import Path
import secrets
from threading import RLock

from flask import Flask, Response, jsonify, request, send_from_directory


FRONTEND_DIR = Path(__file__).resolve().parent / "Frontend"
app = Flask(
    __name__,
    static_folder=str(FRONTEND_DIR),
    static_url_path="",
)

COOKIE_NAME = "demo_session"
DEMO_USERNAME = "victim.demo"
DEMO_PASSWORD = "DemoOnly123!"
MODES = {"vulnerable", "intermediate", "protected"}


sessions = {}
sessions_lock = RLock()


LAB_SCRIPT = r"""
(() => {
    const modes = {
        vulnerable: {
            label: "Vulnerable Mode Enabled",
            description: "The session ID is retained after successful login."
        },
        intermediate: {
            label: "Intermediate Mode Enabled",
            description: "Secure cookie attributes are set, but the ID is not regenerated."
        },
        protected: {
            label: "Protected Mode Enabled",
            description: "The session ID changes after successful login."
        }
    };
    const state = {
        mode: "protected",
        currentSession: "",
        attackerSession: "",
        loggedIn: false
    };

    async function api(path, body) {
        const options = { credentials: "same-origin" };
        if (body !== undefined) {
            options.method = "POST";
            options.headers = { "Content-Type": "application/json" };
            options.body = JSON.stringify(body);
        }
        const response = await fetch(path, options);
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.error || "The request could not be completed.");
        }
        return data;
    }

    function message(text, type = "") {
        const element = document.getElementById("loginMessage");
        element.textContent = text;
        element.className = "message";
        if (type) element.classList.add(type);
    }

    function updateSession() {
        document.getElementById("currentSession").textContent =
            state.currentSession || "Not initialized";
        document.getElementById("attackerSession").textContent =
            state.attackerSession || "Not captured";
        const status = document.getElementById("loginStatus");
        status.textContent = state.loggedIn ? "AUTHENTICATED" : "ANONYMOUS";
        status.classList.toggle("authenticated", state.loggedIn);
    }

    function lifecycle(step, text) {
        for (let i = 1; i <= 3; i++) {
            const element = document.getElementById("step" + i);
            element.classList.remove("active", "complete");
            if (i < step) element.classList.add("complete");
            if (i === step) element.classList.add("active");
        }
        document.getElementById("traceMessage").textContent = text;
    }

    function attackResult(success, heading, text) {
        const element = document.getElementById("attackResult");
        element.className = success ? "result success" : "result blocked";
        element.replaceChildren();
        const title = document.createElement("strong");
        title.textContent = heading;
        const description = document.createElement("p");
        description.textContent = text;
        element.append(title, description);
    }

    function updateMode() {
        document.querySelectorAll(".mode-btn").forEach((button) => {
            button.classList.toggle("selected", button.dataset.mode === state.mode);
        });
        const notice = document.getElementById("modeNotice");
        notice.className = state.mode === "vulnerable"
            ? "notice vulnerable-notice"
            : "notice protected-notice";
        notice.replaceChildren();
        const title = document.createElement("strong");
        title.textContent = modes[state.mode].label;
        const description = document.createElement("p");
        description.textContent = modes[state.mode].description;
        notice.append(title, description);
    }

    async function setMode(mode) {
        state.mode = mode;
        state.loggedIn = false;
        try {
            const data = await api(`/api/state?mode=${encodeURIComponent(mode)}`);
            state.currentSession = data.session_id;
            state.attackerSession = data.session_id;
            sessionStorage.setItem(`captured-session-${mode}`, data.session_id);
            updateMode();
            updateSession();
            document.getElementById("captureStatus").textContent =
                "Initial session ID captured for this local simulation.";
            attackResult(false, "Waiting for test", "Sign in first, then test the saved session ID.");
            message("Mode changed. Sign in to test the session behavior.");
            lifecycle(1, "An anonymous session was created for the selected mode.");
        } catch (error) {
            message(error.message, "error");
        }
    }

    async function initialize() {
        const selector = document.querySelector(".mode-selector");
        selector.style.gridTemplateColumns = "repeat(3, minmax(0, 1fr))";
        const intermediate = document.createElement("button");
        intermediate.id = "intermediateBtn";
        intermediate.className = "mode-btn";
        intermediate.type = "button";
        intermediate.dataset.mode = "intermediate";
        intermediate.textContent = "Intermediate";
        selector.append(intermediate);
        document.getElementById("vulnerableBtn").dataset.mode = "vulnerable";
        document.getElementById("protectedBtn").dataset.mode = "protected";
        selector.addEventListener("click", (event) => {
            const button = event.target.closest(".mode-btn");
            if (button) setMode(button.dataset.mode);
        });

        const summary = document.querySelector(".overview-card h3");
        summary.textContent = "3 Authentication Modes";
        summary.nextElementSibling.textContent =
            "Vulnerable, intermediate, and protected";

        const logout = document.createElement("button");
        logout.type = "button";
        logout.className = "secondary-btn";
        logout.textContent = "Log Out";
        logout.style.width = "auto";
        logout.style.marginTop = "0";
        document.querySelector(".session-box").append(logout);
        logout.addEventListener("click", async () => {
            try {
                const data = await api("/api/logout", { mode: state.mode });
                state.loggedIn = false;
                state.currentSession = data.session_id;
                state.attackerSession = data.session_id;
                sessionStorage.setItem(`captured-session-${state.mode}`, data.session_id);
                updateSession();
                message("You have been logged out.");
                attackResult(false, "Waiting for test", "Sign in first, then test the saved session ID.");
                lifecycle(1, "Logout invalidated the authenticated session and created a new anonymous session.");
            } catch (error) {
                message(error.message, "error");
            }
        });

        document.getElementById("loginForm").addEventListener("submit", async (event) => {
            event.preventDefault();
            try {
                const data = await api("/api/login", {
                    mode: state.mode,
                    username: document.getElementById("username").value.trim(),
                    password: document.getElementById("password").value
                });
                state.loggedIn = true;
                state.currentSession = data.session_id;
                message(
                    state.mode === "protected"
                        ? "Demo login successful. The session ID was regenerated."
                        : "Demo login successful. The original session ID was retained.",
                    state.mode === "protected" ? "success" : "error"
                );
                lifecycle(2, state.mode === "protected"
                    ? "Protected mode: the prior ID was invalidated after login."
                    : `${state.mode} mode: the saved ID remains associated with the authenticated session.`);
                updateSession();
            } catch (error) {
                message(error.message, "error");
            }
        });

        document.getElementById("captureBtn").addEventListener("click", () => {
            state.attackerSession = state.currentSession;
            sessionStorage.setItem(`captured-session-${state.mode}`, state.currentSession);
            document.getElementById("captureStatus").textContent =
                "Current session ID captured in the simulated attacker panel.";
            updateSession();
            message("The simulated attacker has captured the current session ID.");
        });

        document.getElementById("attackBtn").addEventListener("click", async () => {
            if (!state.loggedIn) {
                attackResult(false, "Login required", "Sign in before testing session reuse.");
                return;
            }
            try {
                const outcome = await api("/api/attack", {
                    mode: state.mode,
                    session_id: state.attackerSession
                });
                attackResult(
                    outcome.success,
                    outcome.success
                        ? "Simulation: Session Reuse Succeeds"
                        : "Simulation: Session Reuse Blocked",
                    outcome.message
                );
                lifecycle(3, outcome.message);
            } catch (error) {
                attackResult(false, "Test failed", error.message);
            }
        });

        updateMode();
        try {
            const data = await api("/api/state?mode=protected");
            state.currentSession = data.session_id;
            state.loggedIn = Boolean(data.authenticated);
            state.attackerSession = sessionStorage.getItem("captured-session-protected") ||
                (state.loggedIn ? "" : data.session_id);
            if (!state.loggedIn) {
                sessionStorage.setItem("captured-session-protected", data.session_id);
            }
            updateSession();
            if (state.loggedIn) message(`Signed in as ${data.username}.`);
            lifecycle(1, "An anonymous session was created. Capture its ID, then sign in.");
        } catch (error) {
            message(error.message, "error");
        }
    }

    initialize();
})();
"""


def new_session_id():
    return secrets.token_urlsafe(32)


def session_binding(user_agent=None, remote_addr=None):
    context = (
        f"{remote_addr if remote_addr is not None else request.remote_addr or ''}|"
        f"{user_agent if user_agent is not None else request.user_agent.string}"
    )
    return sha256(context.encode("utf-8")).hexdigest()


def create_session(mode):
    sid = new_session_id()
    with sessions_lock:
        sessions[sid] = {"authenticated": False, "mode": mode}
    return sid


def valid_mode(value):
    return isinstance(value, str) and value in MODES


def request_data():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def current_session(mode):
    sid = request.cookies.get(COOKIE_NAME)
    with sessions_lock:
        record = sessions.get(sid)
        if record and record["mode"] == mode:
            return sid, record
        if record:
            sessions.pop(sid, None)
    sid = create_session(mode)
    return sid, sessions[sid]


def set_session_cookie(response, sid, mode):
    secure = mode != "vulnerable"
    response.set_cookie(
        COOKIE_NAME,
        sid,
        httponly=secure,
        secure=secure,
        samesite="Lax" if secure else None,
        path="/",
    )
    return response


def json_response(data, sid, mode, status=200):
    response = jsonify(data)
    response.status_code = status
    response.headers["Cache-Control"] = "no-store"
    return set_session_cookie(response, sid, mode)


@app.get("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/script.js")
def lab_script():
    response = Response(LAB_SCRIPT, mimetype="application/javascript")
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/state")
def state():
    mode = request.args.get("mode", "protected")
    if not valid_mode(mode):
        return jsonify(error="Invalid demonstration mode."), 400
    sid, record = current_session(mode)
    return json_response(
        {
            "mode": mode,
            "session_id": sid,
            "authenticated": record["authenticated"],
            "username": DEMO_USERNAME if record["authenticated"] else None,
        },
        sid,
        mode,
    )


@app.post("/api/login")
def login():
    data = request_data()
    mode = data.get("mode", "protected")
    if not valid_mode(mode):
        return jsonify(error="Invalid demonstration mode."), 400

    sid, record = current_session(mode)
    if data.get("username") != DEMO_USERNAME or data.get("password") != DEMO_PASSWORD:
        return json_response(
            {"error": "Those demo credentials do not match."}, sid, mode, 401
        )

    previous_sid = sid
    if mode == "protected":
        with sessions_lock:
            sessions.pop(previous_sid, None)
        sid = create_session(mode)
        record = sessions[sid]
        record.update(authenticated=True, binding=session_binding())
    else:
        with sessions_lock:
            record["authenticated"] = True

    return json_response(
        {
            "authenticated": True,
            "session_id": sid,
            "previous_session_id": previous_sid,
        },
        sid,
        mode,
    )


@app.post("/api/attack")
def simulate_attack():
    data = request_data()
    mode = data.get("mode", "protected")
    session_id = data.get("session_id", "")
    if not valid_mode(mode):
        return jsonify(error="Invalid demonstration mode."), 400
    if not isinstance(session_id, str):
        session_id = ""

    with sessions_lock:
        record = sessions.get(session_id)
        authenticated = bool(
            record
            and record.get("authenticated")
            and record.get("mode") == mode
        )

    if not authenticated:
        outcome = {
            "success": False,
            "message": "The saved pre-login ID is no longer an authenticated session.",
        }
    elif mode == "protected":
        binding_matches = record.get("binding") == session_binding(
            user_agent="Session Fixation Lab simulated attacker",
            remote_addr="192.0.2.99",
        )
        outcome = {
            "success": binding_matches,
            "message": (
                "The simulated attacker's browser context matches the session binding."
                if binding_matches
                else "Session binding rejected the simulated attacker's different browser context."
            ),
        }
    elif mode == "intermediate":
        outcome = {
            "success": True,
            "message": "The ID still identifies the authenticated session. Cookie flags do not rotate it.",
        }
    else:
        outcome = {
            "success": True,
            "message": "The ID still identifies the authenticated session in this local simulation.",
        }

    current_sid, _ = current_session(mode)
    response = jsonify(outcome)
    response.headers["Cache-Control"] = "no-store"
    return set_session_cookie(response, current_sid, mode)


@app.post("/api/logout")
def logout():
    mode = request_data().get("mode", "protected")
    if not valid_mode(mode):
        return jsonify(error="Invalid demonstration mode."), 400

    sid = request.cookies.get(COOKIE_NAME)
    with sessions_lock:
        sessions.pop(sid, None)
    sid = create_session(mode)
    return json_response({"authenticated": False, "session_id": sid}, sid, mode)


@app.get("/api/dashboard")
def dashboard():
    mode = request.args.get("mode", "protected")
    if not valid_mode(mode):
        return jsonify(error="Invalid demonstration mode."), 400

    sid = request.cookies.get(COOKIE_NAME)
    with sessions_lock:
        record = sessions.get(sid)
        authenticated = bool(
            record
            and record.get("authenticated")
            and record.get("mode") == mode
        )
        binding_matches = (
            mode != "protected"
            or (record and record.get("binding") == session_binding())
        )

    if not authenticated or not binding_matches:
        return jsonify(error="Access denied: please authenticate in this demo mode."), 401
    response = jsonify(authenticated=True, username=DEMO_USERNAME)
    response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, ssl_context="adhoc")
