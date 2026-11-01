


javascript

const state = {
    mode: "protected",
    currentSession: "SG-INITIAL-7F2A",
    attackerSession: "SG-INITIAL-7F2A",
    loggedIn: false
};



function generateSessionId() {
    return "SG-" +
        Math.random().toString(36).substring(2, 6).toUpperCase() +
        "-" +
        Math.random().toString(36).substring(2, 6).toUpperCase();
}


// Update session information on the page.
function updateSessionDisplay() {
    document.getElementById("currentSession").textContent =
        state.currentSession;

    document.getElementById("attackerSession").textContent =
        state.attackerSession;

    const status = document.getElementById("loginStatus");

    status.textContent = state.loggedIn
        ? "AUTHENTICATED"
        : "ANONYMOUS";

    status.classList.toggle("authenticated", state.loggedIn);
}


// Update the session lifecycle display.
function updateLifecycle(step, message) {
    for (let i = 1; i <= 3; i++) {
        const element = document.getElementById("step" + i);

        element.classList.remove("active", "complete");

        if (i < step) {
            element.classList.add("complete");
        }

        if (i === step) {
            element.classList.add("active");
        }
    }

    document.getElementById("traceMessage").textContent = message;
}


// Display a message to the user.
function showLoginMessage(message, type = "") {
    const element = document.getElementById("loginMessage");

    element.textContent = message;
    element.className = "message";

    if (type) {
        element.classList.add(type);
    }
}


// Switch between vulnerable and protected modes.
function setMode(mode) {
    state.mode = mode;
    state.loggedIn = false;

    // a fresh anonymous session.
    state.currentSession = generateSessionId();

    // Simulate the attacker session ID.
    state.attackerSession = state.currentSession;

    document.getElementById("vulnerableBtn")
        .classList.toggle("selected", mode === "vulnerable");

    document.getElementById("protectedBtn")
        .classList.toggle("selected", mode === "protected");

    const notice = document.getElementById("modeNotice");

    if (mode === "vulnerable") {
        notice.className = "notice vulnerable-notice";

        notice.innerHTML = `
            <strong>Vulnerable Mode Enabled</strong>
            <p>
                The application keeps the same session ID after login.
            </p>
        `;
    } else {
        notice.className = "notice protected-notice";

        notice.innerHTML = `
            <strong>Protected Mode Enabled</strong>
            <p>
                The session ID changes after successful login.
            </p>
        `;
    }

    document.getElementById("captureStatus").textContent =
        "Initial session ID captured.";

    document.getElementById("attackResult").className = "result";

    document.getElementById("attackResult").innerHTML = `
        <strong>Waiting for test</strong>
        <p>Sign in first, then test the saved session ID.</p>
    `;

    showLoginMessage(
        "Mode changed. Sign in to test the session behavior."
    );

    updateSessionDisplay();

    updateLifecycle(
        1,
        "An anonymous session was created. The attacker has captured its ID."
    );
}


// Handle the vulnerable mode button.
document.getElementById("vulnerableBtn")
    .addEventListener("click", function () {
        setMode("vulnerable");
    });


// Handle the protected mode button.
document.getElementById("protectedBtn")
    .addEventListener("click", function () {
        setMode("protected");
    });


// Simulate successful authentication.
document.getElementById("loginForm")
    .addEventListener("submit", function (event) {
        event.preventDefault();

        const username =
            document.getElementById("username").value.trim();

        const password =
            document.getElementById("password").value;

        if (!username || !password) {
            showLoginMessage(
                "Please enter the demo username and password.",
                "error"
            );

            return;
        }

    
        state.loggedIn = true;

        if (state.mode === "protected") {

            // Demonstration rotates the session ID.
            state.currentSession = generateSessionId();

            showLoginMessage(
                "Demo login successful. The session ID was regenerated.",
                "success"
            );

            updateLifecycle(
                2,
                "Protected mode: a new session ID was generated after login."
            );

        } else {

            // Demonstration keeps the original ID.
            showLoginMessage(
                "Demo login successful, but the original session ID was retained.",
                "error"
            );

            updateLifecycle(
                2,
                "Vulnerable mode: the known session ID remains associated with the logged-in user."
            );
        }

        updateSessionDisplay();
    });


// Displayed the session ID.
document.getElementById("captureBtn")
    .addEventListener("click", function () {

        state.attackerSession = state.currentSession;

        document.getElementById("captureStatus").textContent =
            "Current session ID captured.";

        updateSessionDisplay();

        showLoginMessage(
            "The attacker has captured the current session ID."
        );
    });


// attacker attempting to reuse the saved ID.
document.getElementById("attackBtn")
    .addEventListener("click", function () {

        const result = document.getElementById("attackResult");

        if (!state.loggedIn) {
            result.className = "result";

            result.innerHTML = `
                <strong>Login required</strong>
                <p>Sign in before testing session reuse.</p>
            `;

            return;
        }

        // In vulnerable mode, the original ID is retained.
        const attackSucceeded =
            state.mode === "vulnerable" &&
            state.attackerSession === state.currentSession;

        if (attackSucceeded) {

            result.className = "result success";

            result.innerHTML = `
                <strong>Simulation: Session Reuse Succeeds</strong>
                <p>
                    The saved ID matches the authenticated session.
                    This models the session-fixation vulnerability.
                </p>
            `;

            updateLifecycle(
                3,
                "Vulnerable mode: the saved session ID still matches the authenticated session."
            );

        } else {

            result.className = "result blocked";

            result.innerHTML = `
                <strong>Simulation: Session Reuse Blocked</strong>
                <p>
                    The saved ID does not match the new authenticated
                    session ID. Session rotation blocks this reuse path.
                </p>
            `;

            updateLifecycle(
                3,
                "Protected mode: the original session ID no longer matches the authenticated session."
            );
        }
    });



updateSessionDisplay();

updateLifecycle(
    1,
    "Start by signing in to demonstrate session fixation."
);

