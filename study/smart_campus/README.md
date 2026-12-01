# Smart Campus – College Companion

A full-stack Flask + SQLite web application designed to help college students manage their weekly timetable, study tasks, campus notices, and college events, paired with a dedicated Administrator Console for campus-wide content management.

## Tech Stack

- **Backend:** Python, Flask, Flask Sessions, Werkzeug Security
- **Database:** SQLite (`instance/smart_campus.db`) with SQLAlchemy ORM (`Flask-SQLAlchemy`)
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Font Awesome 6, Chart.js

## Features

### Student Portal
- **Authentication & Profile:** Registration, login, logout, password hashing, profile editing, and password updates.
- **Personalized Dashboard:** Welcome banner, today's date, upcoming events summary, pending study tasks, study progress chart, today's timetable, and latest notices.
- **My Timetable:** Weekly class schedule with day filtering, faculty names, classroom numbers, and timings.
- **Notice Board:** Searchable and filterable circulars by category and priority (`Normal`, `Important`, `Urgent`), with full notice detail modals.
- **College Events:** Upcoming and past campus events with category filters, venue, date, and time.
- **Personal Study Planner:** Private, per-student task manager with deadlines, priorities, completion toggling, editing, deletion with confirmation dialogs, and status filters.
- **Global Search & Alerts:** Top navigation search across modules and live campus alert notifications.

### Admin Console
- **Separate Admin Login (`/admin/login`):** Strictly protected admin-only routes and session authorization.
- **Admin Dashboard:** Total students, notices, events, and timetable entries, plus platform statistics charts.
- **Full CRUD Management:** Add, edit, and delete timetable entries, notices, and events; search registered students.

## Project Structure

```text
smart_campus/
├── app.py
├── config.py
├── init_db.py
├── models.py
├── requirements.txt
├── README.md
├── instance/
│   └── smart_campus.db
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── timetable.html
│   ├── notices.html
│   ├── events.html
│   ├── planner.html
│   ├── profile.html
│   ├── admin_dashboard.html
│   └── search.html
└── static/
    ├── css/
    │   └── style.css
    ├── js/
    │   └── script.js
    └── images/
        └── logo.svg
```

## Setup & Installation

1. **Navigate to the project directory:**
   ```bash
   cd smart_campus
   ```

2. **Create and activate a virtual environment (recommended):**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the SQLite database with demonstration data (optional — `app.py` also auto-seeds on first run):**
   ```bash
   python init_db.py
   ```

5. **Run the application:**
   ```bash
   python app.py
   ```

6. **Open in your browser:**
   Visit [http://127.0.0.1:5000](http://127.0.0.1:5000)

## Demo Credentials

| Role | Portal URL | Email | Password |
| :--- | :--- | :--- | :--- |
| **Student** | `/login` | `aarav@smartcampus.edu` | `Student@123` |
| **Student** | `/login` | `maya@smartcampus.edu` | `Student@123` |
| **Admin** | `/admin/login` | `admin@smartcampus.edu` | `Admin@123` |
