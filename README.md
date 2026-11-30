# Campus Lost & Found Desk

A reconstructed Python/SQLite campus front-desk web portal based on the supplied project requirements.

## Run locally
Python 3.10 or newer is required. Run `python web/server.py` from the repository root, then open http://127.0.0.1:8080. Register a student/visitor account from the sign-in screen. The initial staff email is staff@campus.local; the randomly generated password is printed in the terminal on first launch. You can set CAMPUS_STAFF_EMAIL and CAMPUS_STAFF_PASSWORD before first launch instead.

## Security and scope
This is an educational local prototype. Do not commit real student records or the SQLite database. Production deployment requires HTTPS, rate limiting, account recovery, email verification, backups and security/privacy review. The original Java/NetBeans source was not supplied. Browser testing is not yet fully verified.
