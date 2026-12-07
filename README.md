# Campus Lost & Found Desk

**GitHub Repository:** https://github.com/HamzaIssa1971/Campus-Lost-Found-Desk

Campus Lost & Found Desk is a web-based student services portal for lost-and-found inventory, ownership claims, appointments, check-in, walk-in queues, and staff desk operations.

## Live Website
https://campus-lost-found-desk.onrender.com/

## Start Locally
Extract the ZIP. Open a terminal in the CampusLostFound folder and run:

- Windows: `python web/server.py` or double-click `run_website.bat`.
- macOS/Linux: `python3 web/server.py` or `./run_website.sh`.

Open http://127.0.0.1:8080 in your browser. Keep the terminal open.

## Tests
Run `python test_website.py` (or `python3`). This launches an isolated server with a temporary SQLite database and checks HTTP requests, access controls and core workflows.

## Scope and limitations
- Student/visitor accounts use email and password, not university SSO.
- Queue board hides visitor names and private details.
- Matching is a simple word/category/location score.
- This is an educational prototype. Before broader production use, add production-grade security, backups, monitoring, and privacy review.
