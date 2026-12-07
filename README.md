# VolunteerConnect – Live Shift Planner

Django web application for volunteer, organizer, zone-lead and administrator workflows.

## Features
- Registration and login; self-registration is limited to Volunteer and Organizer roles.
- Role-aware dashboard and staff-only event, shift, announcement and audit pages.
- Event, zone, shift, signup, attendance, announcement and audit records.
- Server-side overlap checking and capacity/waitlist handling, including waitlist registration from the dashboard.
- One signup per volunteer per shift (database unique constraint).
- Dashboard polling endpoint (`/api/live/`) refreshes shift counts and server timestamp every five seconds.
- Automated tests for signup, capacity/waitlist, overlap rejection, waitlist promotion, non-volunteer restrictions and cancellation permissions.
- Demo data command.

## Requirements
Python 3.10+ recommended. Django 5.1+.

## Windows setup (VS Code / PowerShell)
1. Extract the ZIP file.
2. Open the extracted `VolunteerConnect_Live_Shift_Planner` folder in VS Code.
3. Open Terminal > New Terminal. Confirm the terminal is in the folder containing `manage.py`.
4. Create a virtual environment:
   `py -m venv venv`
5. Activate it:
   `venv\Scripts\Activate.ps1`
   If PowerShell blocks activation, run this once in that terminal:
   `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`
   Then activate again.
6. Install packages:
   `python -m pip install --upgrade pip`
   `pip install -r requirements.txt`
7. Create database tables:
   `python manage.py makemigrations planner`
   `python manage.py migrate`
8. Add sample data:
   `python manage.py seed_demo`
9. Start the server:
   `python manage.py runserver`
10. Open `http://127.0.0.1:8000/` in Chrome.

## Demo accounts
| Role | Username | Password |
|---|---|---|
| Admin | admin | Admin123! |
| Organizer | organizer | Organize123! |
| Zone Lead | zonelead | ZoneLead123! |
| Volunteer | volunteer | Volunteer123! |
| Volunteer | volunteer2 | Volunteer123! |

Change demo passwords before using this outside a classroom demo. Do not deploy with the development SECRET_KEY or DEBUG enabled.

## How to demonstrate
1. Login as `organizer`; create an event and a shift.
2. Open a second browser/incognito window and login as `volunteer`.
3. Sign up for a shift. When full, the dashboard offers a waitlist option. Return to organizer dashboard and observe live shift counts refresh.
4. Use `volunteer2` to test a full shift and waitlist.
5. Try signing up for overlapping shifts as the same volunteer; server rejects the second assignment.
6. Cancel a confirmed signup; the earliest waitlisted volunteer is promoted.
7. Publish an announcement and inspect `/audit/`.
8. Mark attendance from the staff dashboard.

## Tests
Run:
`python manage.py test planner`

## Important implementation notes
- The project uses SQLite for simple local setup. SQLite does not provide full row-level `SELECT FOR UPDATE` locking; production multi-user deployment should use PostgreSQL and configure its database settings. The transaction, server-side validation and unique constraint are included, but high-concurrency production acceptance testing must be done with PostgreSQL.
- Live updates use polling, an approach explicitly permitted by the SRS.
- This is a student project starter implementation. Review and extend it with your mentor's exact additional rules before final submission.
\n\n## Notes on this updated package\n- The initial database migration is included in `planner/migrations/0001_initial.py`; run `python manage.py migrate` directly after extracting.\n- Staff users have an Attendance management section on the dashboard for confirmed signups.\n- Volunteer registration is limited to volunteer-role accounts.\n- Waitlist promotion skips a volunteer if promoting them would create an overlapping confirmed assignment.\n- Dashboard shift counts refresh through the polling endpoint every five seconds.\n