import os
import secrets
from datetime import date, datetime
from functools import wraps

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import func, or_

from config import Config
from init_db import seed_database
from models import Event, Notice, Task, Timetable, User, db

DAYS_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
NOTICE_CATEGORIES = ["Academic", "Examination", "Campus", "Placement", "Library", "General"]
NOTICE_PRIORITIES = ["Normal", "Important", "Urgent"]
EVENT_CATEGORIES = ["Technical", "Workshop", "Seminar", "Cultural", "Sports", "Campus"]
TASK_PRIORITIES = ["Low", "Medium", "High"]


def create_app() -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)

    # Seed initial demonstration data if database is empty
    seed_database(app)

    # ------------------------------------------------------------------
    # Template Filters & Security Helpers
    # ------------------------------------------------------------------
    @app.template_filter("format_time_12h")
    def format_time_12h(value: str) -> str:
        if not value:
            return ""
        for fmt in ("%H:%M", "%H:%M:%S"):
            try:
                return datetime.strptime(value.strip(), fmt).strftime("%I:%M %p")
            except ValueError:
                continue
        return value

    @app.template_filter("format_date_pretty")
    def format_date_pretty(value) -> str:
        if not value:
            return ""
        if isinstance(value, (date, datetime)):
            return value.strftime("%b %d, %Y")
        return str(value)

    def generate_csrf_token() -> str:
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_hex(32)
        return session["_csrf_token"]

    app.jinja_env.globals["csrf_token"] = generate_csrf_token

    @app.before_request
    def csrf_protect():
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            session_token = session.get("_csrf_token")
            submitted_token = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
            if not session_token or not submitted_token or not secrets.compare_digest(session_token, submitted_token):
                if request.path.startswith("/api/") or request.is_json:
                    return jsonify({"error": "Invalid or missing CSRF token."}), 400
                abort(400, description="Invalid or missing CSRF token.")

    def get_current_user():
        user_id = session.get("user_id")
        if not user_id:
            return None
        user = db.session.get(User, user_id)
        if not user:
            session.clear()
            return None
        return user

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = get_current_user()
            if not user:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required."}), 401
                flash("Please sign in to access that page.", "warning")
                return redirect(url_for("login"))
            return view(*args, **kwargs)

        return wrapped

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = get_current_user()
            if not user:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required."}), 401
                flash("Please sign in with an administrator account.", "warning")
                return redirect(url_for("admin_login"))
            if not user.is_admin:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Administrator privileges required."}), 403
                flash("Access denied. Administrator privileges are required.", "danger")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)

        return wrapped

    @app.context_processor
    def inject_globals():
        user = get_current_user()
        today = date.today()
        notifications = []
        if user:
            important_notices = (
                Notice.query.filter(Notice.priority.in_(["Urgent", "Important"]))
                .order_by(Notice.created_at.desc())
                .limit(3)
                .all()
            )
            for n in important_notices:
                notifications.append(
                    {
                        "type": "notice",
                        "title": n.title,
                        "meta": f"{n.priority} • {n.category}",
                        "url": url_for("notices", q=n.title),
                        "badge": "danger" if n.priority == "Urgent" else "warning",
                        "icon": "fa-bullhorn",
                    }
                )
            soon_events = (
                Event.query.filter(Event.event_date >= today)
                .order_by(Event.event_date.asc())
                .limit(2)
                .all()
            )
            for ev in soon_events:
                notifications.append(
                    {
                        "type": "event",
                        "title": ev.title,
                        "meta": f"{ev.event_date.strftime('%b %d')} • {ev.venue}",
                        "url": url_for("events", status="upcoming"),
                        "badge": "primary",
                        "icon": "fa-calendar-star",
                    }
                )
        return {
            "current_user": user,
            "today_date": today,
            "today_pretty": today.strftime("%A, %B %d, %Y"),
            "nav_notifications": notifications,
            "notification_count": len(notifications),
            "days_order": DAYS_ORDER,
            "notice_categories": NOTICE_CATEGORIES,
            "notice_priorities": NOTICE_PRIORITIES,
            "event_categories": EVENT_CATEGORIES,
            "task_priorities": TASK_PRIORITIES,
        }

    # ------------------------------------------------------------------
    # Authentication Routes
    # ------------------------------------------------------------------
    @app.route("/")
    def index():
        user = get_current_user()
        if user:
            return redirect(url_for("admin_dashboard" if user.is_admin else "dashboard"))
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        user = get_current_user()
        if user:
            return redirect(url_for("admin_dashboard" if user.is_admin else "dashboard"))

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if not email or not password:
                flash("Please enter both your email and password.", "danger")
                return render_template("login.html", is_admin_portal=False)

            account = User.query.filter_by(email=email).first()
            if not account or not account.check_password(password):
                flash("Invalid email or password. Please try again.", "danger")
                return render_template("login.html", is_admin_portal=False)

            if account.is_admin:
                flash("Administrator accounts must sign in through the Admin Portal.", "warning")
                return redirect(url_for("admin_login"))

            session.permanent = True
            session["user_id"] = account.id
            session["user_role"] = account.role
            flash(f"Welcome back, {account.name}!", "success")
            return redirect(url_for("dashboard"))

        return render_template("login.html", is_admin_portal=False)

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        user = get_current_user()
        if user:
            return redirect(url_for("admin_dashboard" if user.is_admin else "dashboard"))

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if not email or not password:
                flash("Please enter your administrator email and password.", "danger")
                return render_template("login.html", is_admin_portal=True)

            account = User.query.filter_by(email=email).first()
            if not account or not account.check_password(password):
                flash("Invalid administrator credentials.", "danger")
                return render_template("login.html", is_admin_portal=True)

            if not account.is_admin:
                flash("This portal is restricted to campus administrators.", "danger")
                return redirect(url_for("login"))

            session.permanent = True
            session["user_id"] = account.id
            session["user_role"] = account.role
            flash(f"Signed in as Administrator ({account.name}).", "success")
            return redirect(url_for("admin_dashboard"))

        return render_template("login.html", is_admin_portal=True)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        user = get_current_user()
        if user:
            return redirect(url_for("admin_dashboard" if user.is_admin else "dashboard"))

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            student_id = request.form.get("student_id", "").strip().upper()
            course = request.form.get("course", "").strip()
            semester = request.form.get("semester", "").strip()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not all([name, email, student_id, course, semester, password, confirm_password]):
                flash("All registration fields are required.", "danger")
                return render_template("register.html", form=request.form)

            if "@" not in email or "." not in email:
                flash("Please enter a valid college email address.", "danger")
                return render_template("register.html", form=request.form)

            if len(password) < 6:
                flash("Password must be at least 6 characters long.", "danger")
                return render_template("register.html", form=request.form)

            if password != confirm_password:
                flash("Passwords do not match.", "danger")
                return render_template("register.html", form=request.form)

            if User.query.filter_by(email=email).first():
                flash("An account with this email already exists.", "danger")
                return render_template("register.html", form=request.form)

            if User.query.filter_by(student_id=student_id).first():
                flash("This Student ID is already registered.", "danger")
                return render_template("register.html", form=request.form)

            new_student = User(
                name=name,
                email=email,
                student_id=student_id,
                course=course,
                semester=semester,
                role="student",
            )
            new_student.set_password(password)
            db.session.add(new_student)
            db.session.commit()

            session.permanent = True
            session["user_id"] = new_student.id
            session["user_role"] = new_student.role
            flash("Registration successful! Welcome to Smart Campus.", "success")
            return redirect(url_for("dashboard"))

        return render_template("register.html", form={})

    @app.route("/logout", methods=["GET", "POST"])
    def logout():
        was_admin = session.get("user_role") == "admin"
        session.clear()
        flash("You have been logged out securely.", "info")
        return redirect(url_for("admin_login" if was_admin else "login"))

    # ------------------------------------------------------------------
    # Student Dashboard & Global Search
    # ------------------------------------------------------------------
    @app.route("/dashboard")
    @login_required
    def dashboard():
        user = get_current_user()
        if user.is_admin:
            return redirect(url_for("admin_dashboard"))

        today = date.today()
        today_day_name = today.strftime("%A")

        upcoming_events_query = Event.query.filter(Event.event_date >= today).order_by(
            Event.event_date.asc(), Event.event_time.asc()
        )
        upcoming_events_count = upcoming_events_query.count()
        upcoming_events = upcoming_events_query.limit(4).all()

        user_tasks = Task.query.filter_by(user_id=user.id)
        pending_tasks_count = user_tasks.filter_by(status="Pending").count()
        completed_tasks_count = user_tasks.filter_by(status="Completed").count()
        total_tasks_count = pending_tasks_count + completed_tasks_count
        due_soon_tasks = (
            user_tasks.filter_by(status="Pending")
            .order_by(Task.deadline.asc())
            .limit(4)
            .all()
        )

        latest_notices = Notice.query.order_by(Notice.created_at.desc()).limit(4).all()
        today_timetable = (
            Timetable.query.filter_by(day=today_day_name)
            .order_by(Timetable.start_time.asc())
            .all()
        )

        # Chart data: tasks by priority (pending vs completed)
        high_pending = user_tasks.filter_by(status="Pending", priority="High").count()
        med_pending = user_tasks.filter_by(status="Pending", priority="Medium").count()
        low_pending = user_tasks.filter_by(status="Pending", priority="Low").count()

        return render_template(
            "dashboard.html",
            today_day_name=today_day_name,
            upcoming_events_count=upcoming_events_count,
            upcoming_events=upcoming_events,
            pending_tasks_count=pending_tasks_count,
            completed_tasks_count=completed_tasks_count,
            total_tasks_count=total_tasks_count,
            due_soon_tasks=due_soon_tasks,
            latest_notices=latest_notices,
            today_timetable=today_timetable,
            chart_stats={
                "completed": completed_tasks_count,
                "high": high_pending,
                "medium": med_pending,
                "low": low_pending,
            },
        )

    @app.route("/search")
    @login_required
    def global_search():
        user = get_current_user()
        q = request.args.get("q", "").strip()
        if not q:
            flash("Enter a keyword to search across notices, events, classes, and tasks.", "info")
            return redirect(url_for("admin_dashboard" if user.is_admin else "dashboard"))

        pattern = f"%{q}%"
        matched_notices = (
            Notice.query.filter(
                or_(
                    Notice.title.ilike(pattern),
                    Notice.description.ilike(pattern),
                    Notice.category.ilike(pattern),
                )
            )
            .order_by(Notice.created_at.desc())
            .all()
        )
        matched_events = (
            Event.query.filter(
                or_(
                    Event.title.ilike(pattern),
                    Event.description.ilike(pattern),
                    Event.venue.ilike(pattern),
                    Event.category.ilike(pattern),
                )
            )
            .order_by(Event.event_date.asc())
            .all()
        )
        matched_timetable = (
            Timetable.query.filter(
                or_(
                    Timetable.subject.ilike(pattern),
                    Timetable.faculty.ilike(pattern),
                    Timetable.classroom.ilike(pattern),
                    Timetable.day.ilike(pattern),
                )
            )
            .order_by(Timetable.start_time.asc())
            .all()
        )
        matched_tasks = []
        if not user.is_admin:
            matched_tasks = (
                Task.query.filter(
                    Task.user_id == user.id,
                    or_(Task.title.ilike(pattern), Task.description.ilike(pattern)),
                )
                .order_by(Task.deadline.asc())
                .all()
            )

        return render_template(
            "search.html",
            query=q,
            matched_notices=matched_notices,
            matched_events=matched_events,
            matched_timetable=matched_timetable,
            matched_tasks=matched_tasks,
        )

    # ------------------------------------------------------------------
    # Timetable Module
    # ------------------------------------------------------------------
    @app.route("/timetable")
    @login_required
    def timetable():
        selected_day = request.args.get("day", "All").strip()
        query = Timetable.query
        if selected_day != "All" and selected_day in DAYS_ORDER:
            query = query.filter_by(day=selected_day)

        entries = query.order_by(Timetable.start_time.asc()).all()
        grouped = {day: [] for day in DAYS_ORDER}
        for entry in entries:
            if entry.day in grouped:
                grouped[entry.day].append(entry)

        visible_days = [selected_day] if selected_day in DAYS_ORDER else DAYS_ORDER
        return render_template(
            "timetable.html",
            grouped_timetable=grouped,
            visible_days=visible_days,
            selected_day=selected_day,
            total_entries=len(entries),
        )

    @app.route("/admin/timetable/add", methods=["POST"])
    @admin_required
    def add_timetable():
        subject = request.form.get("subject", "").strip()
        faculty = request.form.get("faculty", "").strip()
        classroom = request.form.get("classroom", "").strip()
        day = request.form.get("day", "").strip()
        start_time = request.form.get("start_time", "").strip()
        end_time = request.form.get("end_time", "").strip()
        next_url = request.form.get("next") or url_for("timetable")

        if not all([subject, faculty, classroom, day, start_time, end_time]) or day not in DAYS_ORDER:
            flash("Please complete all timetable fields with a valid day.", "danger")
            return redirect(next_url)

        if start_time >= end_time:
            flash("End time must be later than start time.", "danger")
            return redirect(next_url)

        entry = Timetable(
            subject=subject,
            faculty=faculty,
            classroom=classroom,
            day=day,
            start_time=start_time,
            end_time=end_time,
        )
        db.session.add(entry)
        db.session.commit()
        flash(f"Added '{subject}' to {day} timetable.", "success")
        return redirect(next_url)

    @app.route("/admin/timetable/<int:entry_id>/edit", methods=["POST"])
    @admin_required
    def edit_timetable(entry_id: int):
        entry = db.get_or_404(Timetable, entry_id)
        subject = request.form.get("subject", "").strip()
        faculty = request.form.get("faculty", "").strip()
        classroom = request.form.get("classroom", "").strip()
        day = request.form.get("day", "").strip()
        start_time = request.form.get("start_time", "").strip()
        end_time = request.form.get("end_time", "").strip()
        next_url = request.form.get("next") or url_for("timetable")

        if not all([subject, faculty, classroom, day, start_time, end_time]) or day not in DAYS_ORDER:
            flash("Please provide valid timetable details.", "danger")
            return redirect(next_url)

        if start_time >= end_time:
            flash("End time must be later than start time.", "danger")
            return redirect(next_url)

        entry.subject = subject
        entry.faculty = faculty
        entry.classroom = classroom
        entry.day = day
        entry.start_time = start_time
        entry.end_time = end_time
        db.session.commit()
        flash("Timetable entry updated successfully.", "success")
        return redirect(next_url)

    @app.route("/admin/timetable/<int:entry_id>/delete", methods=["POST"])
    @admin_required
    def delete_timetable(entry_id: int):
        entry = db.get_or_404(Timetable, entry_id)
        next_url = request.form.get("next") or url_for("timetable")
        db.session.delete(entry)
        db.session.commit()
        flash("Timetable entry deleted.", "info")
        return redirect(next_url)

    # ------------------------------------------------------------------
    # Notice Board Module
    # ------------------------------------------------------------------
    @app.route("/notices")
    @login_required
    def notices():
        q = request.args.get("q", "").strip()
        selected_category = request.args.get("category", "All").strip()
        selected_priority = request.args.get("priority", "All").strip()

        query = Notice.query
        if q:
            pattern = f"%{q}%"
            query = query.filter(
                or_(Notice.title.ilike(pattern), Notice.description.ilike(pattern))
            )
        if selected_category != "All" and selected_category in NOTICE_CATEGORIES:
            query = query.filter_by(category=selected_category)
        if selected_priority != "All" and selected_priority in NOTICE_PRIORITIES:
            query = query.filter_by(priority=selected_priority)

        all_notices = query.order_by(Notice.created_at.desc()).all()
        return render_template(
            "notices.html",
            notices=all_notices,
            search_query=q,
            selected_category=selected_category,
            selected_priority=selected_priority,
        )

    @app.route("/admin/notices/add", methods=["POST"])
    @admin_required
    def add_notice():
        user = get_current_user()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "General").strip()
        priority = request.form.get("priority", "Normal").strip()
        next_url = request.form.get("next") or url_for("notices")

        if not title or not description:
            flash("Notice title and description are required.", "danger")
            return redirect(next_url)

        if category not in NOTICE_CATEGORIES:
            category = "General"
        if priority not in NOTICE_PRIORITIES:
            priority = "Normal"

        notice = Notice(
            title=title,
            description=description,
            category=category,
            priority=priority,
            admin_id=user.id,
        )
        db.session.add(notice)
        db.session.commit()
        flash("Notice published to the campus notice board.", "success")
        return redirect(next_url)

    @app.route("/admin/notices/<int:notice_id>/edit", methods=["POST"])
    @admin_required
    def edit_notice(notice_id: int):
        notice = db.get_or_404(Notice, notice_id)
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "General").strip()
        priority = request.form.get("priority", "Normal").strip()
        next_url = request.form.get("next") or url_for("notices")

        if not title or not description:
            flash("Notice title and description cannot be empty.", "danger")
            return redirect(next_url)

        notice.title = title
        notice.description = description
        notice.category = category if category in NOTICE_CATEGORIES else "General"
        notice.priority = priority if priority in NOTICE_PRIORITIES else "Normal"
        db.session.commit()
        flash("Notice updated successfully.", "success")
        return redirect(next_url)

    @app.route("/admin/notices/<int:notice_id>/delete", methods=["POST"])
    @admin_required
    def delete_notice(notice_id: int):
        notice = db.get_or_404(Notice, notice_id)
        next_url = request.form.get("next") or url_for("notices")
        db.session.delete(notice)
        db.session.commit()
        flash("Notice removed.", "info")
        return redirect(next_url)

    # ------------------------------------------------------------------
    # College Events Module
    # ------------------------------------------------------------------
    @app.route("/events")
    @login_required
    def events():
        status_filter = request.args.get("status", "upcoming").strip().lower()
        selected_category = request.args.get("category", "All").strip()
        q = request.args.get("q", "").strip()
        today = date.today()

        query = Event.query
        if q:
            pattern = f"%{q}%"
            query = query.filter(
                or_(
                    Event.title.ilike(pattern),
                    Event.description.ilike(pattern),
                    Event.venue.ilike(pattern),
                )
            )
        if selected_category != "All" and selected_category in EVENT_CATEGORIES:
            query = query.filter_by(category=selected_category)

        if status_filter == "upcoming":
            events_list = query.filter(Event.event_date >= today).order_by(
                Event.event_date.asc(), Event.event_time.asc()
            ).all()
        elif status_filter == "past":
            events_list = query.filter(Event.event_date < today).order_by(
                Event.event_date.desc(), Event.event_time.desc()
            ).all()
        else:
            status_filter = "all"
            events_list = query.order_by(Event.event_date.desc(), Event.event_time.asc()).all()

        upcoming_count = Event.query.filter(Event.event_date >= today).count()
        past_count = Event.query.filter(Event.event_date < today).count()

        return render_template(
            "events.html",
            events=events_list,
            status_filter=status_filter,
            selected_category=selected_category,
            search_query=q,
            upcoming_count=upcoming_count,
            past_count=past_count,
        )

    @app.route("/admin/events/add", methods=["POST"])
    @admin_required
    def add_event():
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        event_date_str = request.form.get("event_date", "").strip()
        event_time = request.form.get("event_time", "").strip()
        venue = request.form.get("venue", "").strip()
        category = request.form.get("category", "Campus").strip()
        next_url = request.form.get("next") or url_for("events")

        if not all([title, description, event_date_str, event_time, venue]):
            flash("All event fields are required.", "danger")
            return redirect(next_url)

        try:
            parsed_date = datetime.strptime(event_date_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Please provide a valid event date.", "danger")
            return redirect(next_url)

        event = Event(
            title=title,
            description=description,
            event_date=parsed_date,
            event_time=event_time,
            venue=venue,
            category=category if category in EVENT_CATEGORIES else "Campus",
        )
        db.session.add(event)
        db.session.commit()
        flash(f"Event '{title}' created successfully.", "success")
        return redirect(next_url)

    @app.route("/admin/events/<int:event_id>/edit", methods=["POST"])
    @admin_required
    def edit_event(event_id: int):
        event = db.get_or_404(Event, event_id)
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        event_date_str = request.form.get("event_date", "").strip()
        event_time = request.form.get("event_time", "").strip()
        venue = request.form.get("venue", "").strip()
        category = request.form.get("category", "Campus").strip()
        next_url = request.form.get("next") or url_for("events")

        if not all([title, description, event_date_str, event_time, venue]):
            flash("All event fields are required.", "danger")
            return redirect(next_url)

        try:
            parsed_date = datetime.strptime(event_date_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date format provided.", "danger")
            return redirect(next_url)

        event.title = title
        event.description = description
        event.event_date = parsed_date
        event.event_time = event_time
        event.venue = venue
        event.category = category if category in EVENT_CATEGORIES else "Campus"
        db.session.commit()
        flash("Event updated successfully.", "success")
        return redirect(next_url)

    @app.route("/admin/events/<int:event_id>/delete", methods=["POST"])
    @admin_required
    def delete_event(event_id: int):
        event = db.get_or_404(Event, event_id)
        next_url = request.form.get("next") or url_for("events")
        db.session.delete(event)
        db.session.commit()
        flash("Event deleted.", "info")
        return redirect(next_url)

    # ------------------------------------------------------------------
    # Study Planner Module (Strictly Scoped to Authenticated Student)
    # ------------------------------------------------------------------
    @app.route("/planner")
    @login_required
    def planner():
        user = get_current_user()
        if user.is_admin:
            flash("Study Planner is a student workspace. Redirected to Admin Dashboard.", "info")
            return redirect(url_for("admin_dashboard"))

        status_filter = request.args.get("status", "All").strip()
        priority_filter = request.args.get("priority", "All").strip()
        q = request.args.get("q", "").strip()

        base_query = Task.query.filter_by(user_id=user.id)
        pending_count = base_query.filter_by(status="Pending").count()
        completed_count = base_query.filter_by(status="Completed").count()
        overdue_count = base_query.filter(
            Task.status == "Pending", Task.deadline < date.today()
        ).count()

        query = base_query
        if status_filter in ("Pending", "Completed"):
            query = query.filter_by(status=status_filter)
        else:
            status_filter = "All"

        if priority_filter in TASK_PRIORITIES:
            query = query.filter_by(priority=priority_filter)
        else:
            priority_filter = "All"

        if q:
            pattern = f"%{q}%"
            query = query.filter(
                or_(Task.title.ilike(pattern), Task.description.ilike(pattern))
            )

        tasks_list = query.order_by(Task.status.desc(), Task.deadline.asc()).all()

        return render_template(
            "planner.html",
            tasks=tasks_list,
            status_filter=status_filter,
            priority_filter=priority_filter,
            search_query=q,
            pending_count=pending_count,
            completed_count=completed_count,
            overdue_count=overdue_count,
        )

    @app.route("/planner/add", methods=["POST"])
    @login_required
    def add_task():
        user = get_current_user()
        if user.is_admin:
            abort(403)

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        deadline_str = request.form.get("deadline", "").strip()
        priority = request.form.get("priority", "Medium").strip()

        if not title or not deadline_str:
            flash("Task title and deadline are required.", "danger")
            return redirect(url_for("planner"))

        try:
            deadline = datetime.strptime(deadline_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Please provide a valid deadline date.", "danger")
            return redirect(url_for("planner"))

        task = Task(
            user_id=user.id,
            title=title,
            description=description,
            deadline=deadline,
            priority=priority if priority in TASK_PRIORITIES else "Medium",
            status="Pending",
        )
        db.session.add(task)
        db.session.commit()
        flash("Study task added to your planner.", "success")
        return redirect(url_for("planner"))

    @app.route("/planner/<int:task_id>/edit", methods=["POST"])
    @login_required
    def edit_task(task_id: int):
        user = get_current_user()
        task = db.get_or_404(Task, task_id)
        if task.user_id != user.id:
            flash("You are not authorized to modify another student's task.", "danger")
            return redirect(url_for("planner")), 403

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        deadline_str = request.form.get("deadline", "").strip()
        priority = request.form.get("priority", "Medium").strip()
        status = request.form.get("status", task.status).strip()

        if not title or not deadline_str:
            flash("Task title and deadline are required.", "danger")
            return redirect(url_for("planner"))

        try:
            deadline = datetime.strptime(deadline_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid deadline format.", "danger")
            return redirect(url_for("planner"))

        task.title = title
        task.description = description
        task.deadline = deadline
        task.priority = priority if priority in TASK_PRIORITIES else "Medium"
        if status in ("Pending", "Completed"):
            task.status = status
        db.session.commit()
        flash("Study task updated.", "success")
        return redirect(url_for("planner"))

    @app.route("/planner/<int:task_id>/toggle", methods=["POST"])
    @login_required
    def toggle_task(task_id: int):
        user = get_current_user()
        task = db.get_or_404(Task, task_id)
        if task.user_id != user.id:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"error": "Forbidden"}), 403
            flash("You cannot modify another student's task.", "danger")
            return redirect(url_for("planner")), 403

        task.status = "Completed" if task.status == "Pending" else "Pending"
        db.session.commit()

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"id": task.id, "status": task.status})

        flash(f"Task marked as {task.status}.", "success")
        return redirect(request.form.get("next") or url_for("planner"))

    @app.route("/planner/<int:task_id>/delete", methods=["POST"])
    @login_required
    def delete_task(task_id: int):
        user = get_current_user()
        task = db.get_or_404(Task, task_id)
        if task.user_id != user.id:
            flash("You are not authorized to delete another student's task.", "danger")
            return redirect(url_for("planner")), 403

        db.session.delete(task)
        db.session.commit()
        flash("Study task deleted.", "info")
        return redirect(url_for("planner"))

    # ------------------------------------------------------------------
    # Profile Module
    # ------------------------------------------------------------------
    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        user = get_current_user()

        if request.method == "POST":
            action = request.form.get("action", "update_profile")

            if action == "change_password":
                current_pw = request.form.get("current_password", "")
                new_pw = request.form.get("new_password", "")
                confirm_pw = request.form.get("confirm_password", "")

                if not user.check_password(current_pw):
                    flash("Current password is incorrect.", "danger")
                    return redirect(url_for("profile"))
                if len(new_pw) < 6:
                    flash("New password must be at least 6 characters long.", "danger")
                    return redirect(url_for("profile"))
                if new_pw != confirm_pw:
                    flash("New passwords do not match.", "danger")
                    return redirect(url_for("profile"))

                user.set_password(new_pw)
                db.session.commit()
                flash("Password updated successfully.", "success")
                return redirect(url_for("profile"))

            # Update profile details
            name = request.form.get("name", "").strip()
            course = request.form.get("course", "").strip()
            semester = request.form.get("semester", "").strip()
            student_id = request.form.get("student_id", "").strip().upper()

            if not name:
                flash("Full name cannot be empty.", "danger")
                return redirect(url_for("profile"))

            if not user.is_admin:
                if not all([course, semester, student_id]):
                    flash("Student ID, course, and semester are required.", "danger")
                    return redirect(url_for("profile"))
                existing = User.query.filter(
                    User.student_id == student_id, User.id != user.id
                ).first()
                if existing:
                    flash("That Student ID is already assigned to another account.", "danger")
                    return redirect(url_for("profile"))
                user.student_id = student_id
                user.course = course
                user.semester = semester

            user.name = name
            db.session.commit()
            flash("Profile details saved.", "success")
            return redirect(url_for("profile"))

        stats = {}
        if not user.is_admin:
            stats = {
                "total_tasks": Task.query.filter_by(user_id=user.id).count(),
                "completed_tasks": Task.query.filter_by(user_id=user.id, status="Completed").count(),
                "pending_tasks": Task.query.filter_by(user_id=user.id, status="Pending").count(),
            }
        else:
            stats = {
                "notices_published": Notice.query.filter_by(admin_id=user.id).count(),
            }

        return render_template("profile.html", stats=stats)

    # ------------------------------------------------------------------
    # Admin Dashboard
    # ------------------------------------------------------------------
    @app.route("/admin/dashboard")
    @admin_required
    def admin_dashboard():
        student_search = request.args.get("student_q", "").strip()
        students_query = User.query.filter_by(role="student")
        if student_search:
            pattern = f"%{student_search}%"
            students_query = students_query.filter(
                or_(
                    User.name.ilike(pattern),
                    User.email.ilike(pattern),
                    User.student_id.ilike(pattern),
                    User.course.ilike(pattern),
                )
            )
        students = students_query.order_by(User.created_at.desc()).all()

        total_students = User.query.filter_by(role="student").count()
        total_notices = Notice.query.count()
        total_events = Event.query.count()
        total_timetable = Timetable.query.count()
        total_tasks = Task.query.count()
        completed_tasks = Task.query.filter_by(status="Completed").count()

        recent_notices = Notice.query.order_by(Notice.created_at.desc()).all()
        all_events = Event.query.order_by(Event.event_date.asc()).all()
        all_timetable = Timetable.query.order_by(Timetable.start_time.asc()).all()

        # Basic platform statistics for Chart.js
        notice_cat_rows = (
            db.session.query(Notice.category, func.count(Notice.id))
            .group_by(Notice.category)
            .all()
        )
        notice_cat_labels = [row[0] for row in notice_cat_rows]
        notice_cat_counts = [row[1] for row in notice_cat_rows]

        return render_template(
            "admin_dashboard.html",
            total_students=total_students,
            total_notices=total_notices,
            total_events=total_events,
            total_timetable=total_timetable,
            total_tasks=total_tasks,
            completed_tasks=completed_tasks,
            students=students,
            student_search=student_search,
            notices=recent_notices,
            events=all_events,
            timetable_entries=all_timetable,
            notice_cat_labels=notice_cat_labels,
            notice_cat_counts=notice_cat_counts,
        )

    # ------------------------------------------------------------------
    # REST-Style JSON Endpoints
    # ------------------------------------------------------------------
    @app.route("/api/notices", methods=["GET"])
    @login_required
    def api_notices():
        items = Notice.query.order_by(Notice.created_at.desc()).all()
        return jsonify([n.to_dict() for n in items])

    @app.route("/api/notices/<int:notice_id>", methods=["GET"])
    @login_required
    def api_notice_detail(notice_id: int):
        notice = db.get_or_404(Notice, notice_id)
        return jsonify(notice.to_dict())

    @app.route("/api/events", methods=["GET"])
    @login_required
    def api_events():
        items = Event.query.order_by(Event.event_date.asc()).all()
        return jsonify([e.to_dict() for e in items])

    @app.route("/api/timetable", methods=["GET"])
    @login_required
    def api_timetable():
        day = request.args.get("day")
        query = Timetable.query
        if day in DAYS_ORDER:
            query = query.filter_by(day=day)
        items = query.order_by(Timetable.start_time.asc()).all()
        return jsonify([t.to_dict() for t in items])

    @app.route("/api/tasks", methods=["GET"])
    @login_required
    def api_tasks():
        user = get_current_user()
        if user.is_admin:
            return jsonify([])
        items = Task.query.filter_by(user_id=user.id).order_by(Task.deadline.asc()).all()
        return jsonify([t.to_dict() for t in items])

    @app.route("/api/admin/stats", methods=["GET"])
    @admin_required
    def api_admin_stats():
        return jsonify(
            {
                "students": User.query.filter_by(role="student").count(),
                "notices": Notice.query.count(),
                "events": Event.query.count(),
                "timetable": Timetable.query.count(),
                "tasks": Task.query.count(),
            }
        )

    # ------------------------------------------------------------------
    # Error Handlers
    # ------------------------------------------------------------------
    @app.errorhandler(403)
    def forbidden(error):
        flash("Access forbidden.", "danger")
        user = get_current_user()
        if user:
            return redirect(url_for("admin_dashboard" if user.is_admin else "dashboard"))
        return redirect(url_for("login"))

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found."}), 404
        flash("The requested page or record was not found.", "warning")
        user = get_current_user()
        if user:
            return redirect(url_for("admin_dashboard" if user.is_admin else "dashboard"))
        return redirect(url_for("login"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
