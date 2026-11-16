1. Run the apps

Use https://app.lab.test:5000 for the app and https://evil.lab.test:5001 for the attacker page.
Make sure your Windows hosts file has the line: 127.0.0.1 app.lab.test evil.lab.test

Run .\.venv\Scripts\python.exe sessionguard/app.py in one terminal.
Run .\.venv\Scripts\python.exe sessionguard/evil.py in another terminal.
Accept the local certificate warnings. Use separate browser profiles for the attacker and victim so their cookies do not get mixed up.

2. Get the session ID

In the attacker browser, open the app without logging in. Copy the ID under Current session. You can also find it in DevTools under Application > Cookies by copying the value of the session cookie.

Open the attacker page and paste it into Original ID known to the attacker. Click Start vulnerable trial. Save this original ID for all three tests. The trial buttons clear the old sessions and set up a fresh run.

3. Make the link and log in as the victim

There are two ways to make the same planting link.

First, click Generate planting link on the attacker page, then Copy link.

Second, make it yourself using https://evil.lab.test:5001/plant?sid=YOUR_ID and replace YOUR_ID with your saved session ID.

Open the link in the victim browser. evil.py sets the cookie and sends the victim to the app. Check that the ID matches, then log in with username victim.demo and password DemoOnly123!. Leave the victim logged in.

4. Replay the ID and try the other modes

Go back to the attacker browser. Keep the original ID in the field and click Replay saved ID against account. Do not copy the victim's new ID.

In vulnerable mode, the ID stays the same and the attacker gets account access.

In intermediate mode, cookie settings are on, but the ID stays the same, so the attacker still gets access.

In protected mode, login changes the ID and deletes the old session, so replay of the original ID is blocked with a 401.

Go back to the attacker page and click Start intermediate trial, then repeat steps 3 and 4. Do the same with Start protected trial. You can keep the same saved ID and planting link for all three.

Only start a new trial before the victim logs in. Changing modes or resetting between login and replay clears the session and ruins that test.
