# Campus Lost & Found Desk
Reconstructed web project based on the supplied FINAL_PRD.md. Python 3.10+; no runtime dependencies beyond the standard library.

## Start
Extract the ZIP. Open a terminal in the CampusLostFound folder and run:

- Windows: `python web/server.py` or double-click `run_website.bat`.
- macOS/Linux: `python3 web/server.py` or `./run_website.sh`.

Open http://127.0.0.1:8080 in your browser. Keep the terminal open. Register a student/visitor account using the sign-in page. A first-launch staff password is randomly generated and printed to the terminal; the default staff email is staff@campus.local. Save that password securely. The database is created automatically and retains records across restarts. Change passwords via Account. To choose initial staff credentials, set CAMPUS_STAFF_EMAIL and CAMPUS_STAFF_PASSWORD before first launch (minimum 10 characters). These settings do not reset an existing account.

## Tests
Run `python test_website.py` (or python3). This launches an isolated server with a temporary SQLite database and checks HTTP requests, access controls and core workflows. It does not alter your actual data. `node --check web/public/app.js` optionally checks JavaScript syntax. `test_browser.py` is an optional Playwright/Chromium UI test; install Playwright and set CHROMIUM_PATH to your Chromium executable if needed.

## Scope and limitations
- Original upload contained documentation only. This is a fresh implementation of the web portal, not an edit of the missing original source. No original Java/NetBeans console code is included. The original documents are retained unchanged for reference; their historical test claims do not apply to this rebuild.
- Student/visitor accounts use email and password, not university SSO or Google/Microsoft OAuth. No email verification or password reset service is configured. Staff credentials are provisioned locally, not via public registration.
- API integration workflow passed; JavaScript and Python syntax checks passed. Browser execution was attempted but blocked by the environment's browser policy (ERR_BLOCKED_BY_ADMINISTRATOR), so UI behavior and mobile responsiveness are not fully verified. See the included logs. Tests are representative, not exhaustive.
- Queue board hides visitor names and private details. The estimated wait is a simple ten-minute-per-waiting-visitor estimate, not a measured forecast. Matching is a simple word/category/location score. The date/time uses the server's local timezone. Appointment slots are 09:00–16:30, two active bookings per slot. Check-in is limited to the booked date; pickup requires an approved claim.
- This is a local educational prototype. Before internet deployment, add HTTPS (set CAMPUS_SECURE_COOKIE=1 behind HTTPS), login rate limiting, email verification/recovery, production hosting, backups, monitoring and a security/privacy review. Do not publish the SQLite database or real student data.
