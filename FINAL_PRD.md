# Final Product Requirements Document (PRD)
## Campus Lost & Found Desk — Appointments, Check-In & Walk-In Web Portal

**Project Folder:** `CampusLostFound_NetBeans_FIXED`  
**Date:** November 30, 2026  
**Authors:** Group Submission (add group member names before final submission)  
**GitHub Repository:** See `GITHUB_REPOSITORY.txt` (add your repository URL before submitting)

---

## 1. Executive Summary
The **Campus Lost & Found Desk** system modernizes an existing Java/NetBeans console application (`campuslostfound`) into a full-stack, browser-based front-desk web portal. In addition to tracking lost items, found items, and ownership claims, the web application provides **Appointment Scheduling**, **Self-Service Check-In**, **Walk-In Queue Management**, and a **Staff Desk Operations Console** backed by SQLite persistence.

---

## 2. Problem Statement
Campus lost-and-found offices often rely on disconnected spreadsheets or manual sign-in sheets, causing:
- Long lobby wait times when students arrive to verify or pick up items.
- No visibility into open desk time slots or current lobby wait times.
- Difficulty coordinating approved ownership claims with physical item handoff.

The web portal solves this by combining inventory & claim management with structured appointments, fast self check-in, and a live walk-in queue.

---

## 3. Target Users & Personas
1. **Students / Campus Visitors**
   - Search found campus items and submit ownership claims or lost-item reports.
   - Book a 30-minute appointment for item pickup, claim verification, or item drop-off.
   - Check in upon arrival using a confirmation code, campus ID, or name.
   - Join the live walk-in queue when visiting without an appointment.
2. **Front-Desk Staff**
   - Monitor the live lobby queue (Now Serving, Checked-In Appointments, Walk-In Queue).
   - Call the next visitor (`Call Next Visitor`, `Call Next Appointment`, or `Call Next Walk-In`) and update visit status (`IN_SERVICE`, `COMPLETED`, `NO_SHOW`, `LEFT`).
   - Record newly turned-in found items, approve/reject pending ownership claims, and mark approved items as `RETURNED`.

---

## 4. Scope & Core Features

### 4.1 Desk Home & Live Lobby Board (`Desk Home`)
- Displays real-time desk metrics: estimated wait time (minutes), checked-in appointments waiting, walk-ins waiting, and available found items.
- Quick-action navigation cards for **Book an Appointment**, **Self Check-In**, and **Join Walk-In Queue**.
- Auto-refreshing (every 15 seconds) **Live Lobby Queue Board** showing `Now Serving / Called`, `Checked-In Appointments`, and `Walk-In Queue`.

### 4.2 Appointment Scheduling (`Appointments`)
- **Service Types:**
  - `Item Pickup (Approved Claim)`
  - `Claim Verification`
  - `Drop Off Found Item`
  - `Lost Item Inquiry`
- **Time-Slot Picker:** Sixteen 30-minute slots daily from `09:00 AM` to `04:30 PM`, enforcing `SLOT_CAPACITY = 2` active bookings per slot (`SCHEDULED`, `CHECKED_IN`, `IN_SERVICE`, `COMPLETED`).
- **Confirmation Code:** Generates a unique `APT-XXXX` confirmation code (e.g., `APT-1001`) with a one-click jump to **Check-In Now**.
- **Schedule Filtering, Rescheduling & Cancellation:** Filter appointments by date or status, reschedule a `SCHEDULED` appointment to another open date/time slot (`POST /api/appointments/<id>/reschedule`), check in, or cancel (`CANCELLED`).

### 4.3 Self-Service Check-In Kiosk (`Check-In`)
- Visitors search by **Confirmation Code** (e.g., `APT-1001`), **Student / Campus ID**, or **Full Name**, or click **Show Today's**.
- Clicking **Check In Now** transitions `SCHEDULED` → `CHECKED_IN`, records `checked_in_at`, and displays a lobby confirmation pass with queue position.
- Provides a direct shortcut to **Join Walk-In Queue** for visitors without an appointment.

### 4.4 Walk-In Queue (`Walk-Ins`)
- Visitors without an appointment submit name, optional student ID, reason for visit, optional related found item, and notes.
- Issues a unique ticket (`W-101`, `W-102`, ...) with `WAITING` status, automatically enters the visitor into the live queue, and lets waiting visitors leave the queue (`Leave Queue`) if plans change.

### 4.5 Lost & Found Catalog & Claims (`Lost & Found`)
- Preserves and extends the original Java application (`Main.java` / `LostFoundManager.java`):
  - Live keyword search across item name, category, location found, description, and ID.
  - Sort by ID or Name (A–Z) and filter by status (`AVAILABLE`, `RETURNED`, `ALL`).
  - Submit ownership claims via modal (`POST /api/claims`) or jump directly to **Book Pickup** pre-filled with the selected item.
  - Report lost items and view recent lost-item reports.
  - **Smart Lost & Found Matching (`GET /api/matches`):** Automatically scores and suggests potential matches between reported lost items and available found inventory with one-click claim or verification booking.

### 4.6 Staff Desk Console (`Staff Desk`)
- **Queue Control:** `Call Next Visitor` (prioritizes checked-in appointments, then waiting walk-ins), `Call Next Appointment`, `Call Next Walk-In`, plus per-record status buttons (`Check In`, `Start Service`, `Complete`, `No-Show`, `Call`, `Left`).
- **Claims Review:** Approve or reject `PENDING` claims and mark `APPROVED` items as `RETURNED`.
- **Found Item Intake:** Form to record new found items directly into inventory.
- **Desk Analytics & CSV Export:** Live breakdown of appointments, walk-ins, service types, and returned inventory (`GET /api/analytics`) plus one-click CSV export (`GET /api/export/desk-report.csv`).

---

## 5. System Architecture & Technical Stack
- **Backend:** Python 3 standard library (`http.server.ThreadingHTTPServer`, `sqlite3`, `json`) in `web/server.py`. Zero external package dependencies.
- **Database:** SQLite (`web/data/campus_lost_found.db`) with 5 tables:
  - `found_items`
  - `lost_items`
  - `claims`
  - `appointments`
  - `walk_ins`
- **Frontend:** Vanilla HTML5, CSS3, and modular JavaScript (`web/public/index.html`, `web/public/styles.css`, `web/public/app.js`) with XSS-safe HTML escaping and responsive desktop/mobile layout.
- **Legacy / Reference Core:** Original Java NetBeans console project preserved in `src/campuslostfound/` (`Main.java`, `LostFoundManager.java`, `LostItem.java`, `FoundItem.java`, `Claim.java`).

---

## 6. REST API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Server health, current date, and timestamp |
| `GET` | `/api/overview` | Live stats, serving lists, and waiting queues |
| `GET` | `/api/found-items` | Search, filter, and sort found items |
| `POST` | `/api/found-items` | Record a new found item |
| `POST` | `/api/found-items/<id>/return` | Mark an approved item as `RETURNED` |
| `GET` | `/api/lost-items` | List reported lost items |
| `POST` | `/api/lost-items` | Submit a lost-item report |
| `GET` | `/api/claims` | List ownership claims |
| `POST` | `/api/claims` | Submit an ownership claim |
| `POST` | `/api/claims/<id>/review` | Approve or reject a pending claim |
| `GET` | `/api/appointments/slots` | Check remaining capacity for a date's time slots |
| `GET` | `/api/appointments` | Search and filter appointments |
| `POST` | `/api/appointments` | Book a new appointment |
| `POST` | `/api/appointments/<id>/check-in` | Check in a scheduled appointment |
| `POST` | `/api/appointments/<id>/status` | Update appointment status |
| `POST` | `/api/appointments/<id>/reschedule` | Reschedule a scheduled appointment to a new date/slot |
| `GET` | `/api/walk-ins` | List walk-in queue tickets |
| `POST` | `/api/walk-ins` | Issue a walk-in queue ticket |
| `POST` | `/api/walk-ins/<id>/status` | Update walk-in ticket status |
| `POST` | `/api/queue/call-next` | Call next checked-in appointment or waiting walk-in |
| `GET` | `/api/matches` | Suggest smart Lost-to-Found matches |
| `GET` | `/api/analytics` | Return desk metrics and service breakdown |
| `GET` | `/api/export/desk-report.csv` | Download combined desk CSV report |

---

## 7. Non-Functional Requirements & Validation
- **Zero-Setup Runtime:** Runs on macOS/Linux/Windows with Python 3.10+ (`./run_website.sh` or `python3 web/server.py --port 8080`).
- **Concurrency & Persistence:** Thread-safe SQLite access protected by `DB_LOCK` (`threading.Lock`).
- **Security Hygiene:** Parameterized SQL queries throughout `web/server.py`; HTML escaping (`escapeHtml`) for all dynamic DOM rendering; path-traversal guard in `serve_static`.
- **Verification:** Verified via automated in-process API tests (`ALL_IN_PROCESS_CHECKS_PASSED`) and end-to-end live browser testing at `http://127.0.0.1:8080`.
