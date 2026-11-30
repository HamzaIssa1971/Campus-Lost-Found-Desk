# Project Checklist

**Project:** Campus Lost & Found Desk (Web Portal + NetBeans Core)  
**Last Updated:** 2026-11-30

---

## 1. Core Java / NetBeans Foundation
- [x] `LostItem`, `FoundItem`, and `Claim` domain models (`src/campuslostfound/`)
- [x] `LostFoundManager` with `ArrayList`, `HashMap`, `HashSet`, `Queue`, linear search, and selection sort
- [x] `Main` CLI menu with sample inventory seeding (`Blue Water Bottle`, `Black Backpack`, `Silver Keys`)
- [x] Fixed Ant/NetBeans `nbproject/project.properties` build configuration (`README_FIXED.txt`)

## 2. Web Backend & Database (`web/server.py`)
- [x] Python `ThreadingHTTPServer` serving static frontend and JSON REST API (`/api/*`)
- [x] SQLite schema and thread-safe locking (`found_items`, `lost_items`, `claims`, `appointments`, `walk_ins`)
- [x] Automatic initial database seeding on first launch
- [x] Appointment slot availability calculation (`09:00 AM`–`04:30 PM`, 2 bookings per 30-min slot)
- [x] Unique appointment confirmation code generation (`APT-XXXX`)
- [x] Self-service appointment check-in endpoint with queue position calculation
- [x] Walk-in ticket generation (`W-XXX`) and live queue ordering
- [x] Staff queue controls (`call-next`, status transitions for appointments & walk-ins)
- [x] Lost & Found search/sort, lost-item reporting, claim review, and item return confirmation

## 3. Web Frontend UI (`web/public/`)
- [x] **Desk Home**: Live wait time, waiting/checked-in/item counters, quick action cards, and auto-refreshing Live Lobby Queue Board
- [x] **Appointments**: Service selector, date picker, interactive time-slot grid, confirmation banner, rescheduling modal, and filterable appointment list
- [x] **Check-In**: Kiosk search by confirmation code, student ID, or name, plus one-click Check In Now and lobby pass
- [x] **Walk-Ins**: Instant walk-in registration form, ticket confirmation banner, live walk-in queue display, and visitor Leave Queue action
- [x] **Lost & Found**: Live search, A–Z sort, status filter, ownership claim modal, one-click Book Pickup pre-fill, lost-item report form, and Smart Lost-to-Found match suggestions
- [x] **Staff Desk**: Call Next Visitor / Appointment / Walk-In buttons, queue status actions, claim approve/reject/return, found-item intake, live Desk Analytics, and CSV report export
- [x] Responsive layout (`styles.css`), XSS-safe rendering (`escapeHtml`), and toast feedback (`app.js`)
- [x] One-command startup script (`run_website.sh`)

## 4. Testing & Verification
- [x] Automated in-process API test suite covering all 15 core functions (overview, slots, appointment booking, rescheduling, check-in, walk-in tickets & leave queue, found/lost items, smart matches, claims, return, `call-next`, analytics, and CSV export)
- [x] End-to-end live browser verification at `http://127.0.0.1:8080` across all 6 views with zero console errors

## 5. Final Submission Deliverables
- [x] Final PRD created (`FINAL_PRD.md`)
- [x] `PROJECT_CHECKLIST.md` created
- [x] `DEVELOPMENT_LOG.md` created
- [ ] Push project to GitHub and record the live URL in `GITHUB_REPOSITORY.txt`
- [ ] Add group member names to `FINAL_PRD.md` and submit the final `.zip` archive
