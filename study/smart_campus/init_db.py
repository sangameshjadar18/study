from datetime import date, timedelta
from flask import Flask
from config import Config
from models import Event, Notice, Task, Timetable, User, db


def seed_database(app: Flask, force_reset: bool = False) -> None:
    """Create tables and populate realistic sample data if the database is empty."""
    with app.app_context():
        if force_reset:
            db.drop_all()
        db.create_all()

        if User.query.first() is not None:
            return

        # 1. Users (1 Admin + 3 Students)
        admin = User(
            name="Dr. Elena Vance",
            email="admin@smartcampus.edu",
            student_id="ADM-001",
            course="Campus Administration",
            semester="Staff",
            role="admin",
        )
        admin.set_password("Admin@123")

        student1 = User(
            name="Aarav Sharma",
            email="aarav@smartcampus.edu",
            student_id="CS2024018",
            course="B.Tech Computer Science",
            semester="Semester 5",
            role="student",
        )
        student1.set_password("Student@123")

        student2 = User(
            name="Maya Lin",
            email="maya@smartcampus.edu",
            student_id="DS2024042",
            course="B.Sc Data Science",
            semester="Semester 3",
            role="student",
        )
        student2.set_password("Student@123")

        student3 = User(
            name="Rohan Kapoor",
            email="rohan@smartcampus.edu",
            student_id="EC2023091",
            course="B.Tech Electronics",
            semester="Semester 7",
            role="student",
        )
        student3.set_password("Student@123")

        db.session.add_all([admin, student1, student2, student3])
        db.session.flush()

        # 2. Notices
        notices = [
            Notice(
                title="End-Semester Examination Schedule Released",
                description=(
                    "The final theory and practical examination timetable for all undergraduate "
                    "programs has been published by the Controller of Examinations. Students are "
                    "advised to verify their course codes, hall numbers, and reporting times at least "
                    "48 hours before their first paper. Carry your physical Student ID card to every exam."
                ),
                category="Examination",
                priority="Urgent",
                admin_id=admin.id,
            ),
            Notice(
                title="Winter Hackathon 2026 Team Registration Deadline",
                description=(
                    "Registrations for the 36-hour Smart Campus Winter Hackathon close this Friday at "
                    "5:00 PM. Teams of 2 to 4 students across any department can submit their problem "
                    "statement track (AI/ML, FinTech, HealthTech, or Sustainability) at the Innovation Hub."
                ),
                category="Campus",
                priority="Important",
                admin_id=admin.id,
            ),
            Notice(
                title="Extended Central Library Hours During Exam Prep",
                description=(
                    "Starting next Monday, the Central Knowledge Resource Center and Reading Halls "
                    "will remain open until 11:30 PM on weekdays and 9:00 PM on weekends. Quiet study "
                    "pods can be reserved at the circulation desk."
                ),
                category="Library",
                priority="Normal",
                admin_id=admin.id,
            ),
            Notice(
                title="Pre-Placement Talk: Cloud & Systems Engineering",
                description=(
                    "Apex Cloud Systems is conducting an on-campus technical orientation and resume "
                    "review clinic for final-year and pre-final-year students in Auditorium B. "
                    "Bring two printed copies of your updated CV."
                ),
                category="Placement",
                priority="Important",
                admin_id=admin.id,
            ),
            Notice(
                title="Updated Lab Safety & Equipment Checkout Guidelines",
                description=(
                    "All students using the Embedded Systems and Robotics Laboratories must complete "
                    "the updated safety checklist with their lab instructor before borrowing IoT kits "
                    "or oscilloscope probes for semester mini-projects."
                ),
                category="Academic",
                priority="Normal",
                admin_id=admin.id,
            ),
        ]
        db.session.add_all(notices)

        # 3. Events (both upcoming and past relative to today)
        today = date.today()
        events = [
            Event(
                title="AI & Distributed Systems Symposium",
                description=(
                    "Keynote talks by industry researchers and alumni on building resilient LLM pipelines, "
                    "edge inference, and scalable microservices, followed by an interactive Q&A panel."
                ),
                event_date=today + timedelta(days=2),
                event_time="10:30",
                venue="Main Auditorium, Block A",
                category="Seminar",
            ),
            Event(
                title="Full-Stack Flask & Cloud Workshop",
                description=(
                    "Hands-on 3-hour coding workshop covering RESTful API architecture, SQLAlchemy ORM "
                    "modeling, authentication security, and live deployment workflows."
                ),
                event_date=today + timedelta(days=5),
                event_time="14:00",
                venue="Innovation Lab 302",
                category="Workshop",
            ),
            Event(
                title="Annual Inter-Department Tech & Cultural Fest",
                description=(
                    "A full-day campus showcase featuring live project expos, UI/UX design sprints, "
                    "acoustic music performances, and food stalls across the Central Quadrangle."
                ),
                event_date=today + timedelta(days=10),
                event_time="09:30",
                venue="Central Quadrangle & Amphitheater",
                category="Cultural",
            ),
            Event(
                title="Campus Coding League: Autumn Finals",
                description=(
                    "Competitive programming finals testing graph algorithms, dynamic programming, and "
                    "optimization under time constraints. Top 3 teams earn mentorship vouchers."
                ),
                event_date=today + timedelta(days=15),
                event_time="15:30",
                venue="Computer Center 1",
                category="Technical",
            ),
            Event(
                title="Inter-College Basketball Invitational",
                description=(
                    "Quarterfinal and semifinal matches hosted on the newly resurfaced floodlit campus court. "
                    "Student cheering sections open 30 minutes prior to tip-off."
                ),
                event_date=today - timedelta(days=6),
                event_time="17:00",
                venue="Sports Complex Court 1",
                category="Sports",
            ),
            Event(
                title="Freshers Orientation & Club Fair",
                description=(
                    "Welcome showcase introducing 22 student-led technical, literary, robotics, and "
                    "entrepreneurship clubs across the university."
                ),
                event_date=today - timedelta(days=18),
                event_time="11:00",
                venue="Student Activity Center",
                category="Campus",
            ),
        ]
        db.session.add_all(events)

        # 4. Timetable (Monday through Saturday)
        timetable_entries = [
            Timetable(
                subject="Data Structures & Algorithms",
                faculty="Prof. Vikram Mehta",
                classroom="LH-201",
                day="Monday",
                start_time="09:00",
                end_time="10:00",
            ),
            Timetable(
                subject="Database Management Systems",
                faculty="Dr. Priya Nair",
                classroom="LH-204",
                day="Monday",
                start_time="10:15",
                end_time="11:15",
            ),
            Timetable(
                subject="Operating Systems Lab",
                faculty="Prof. Daniel Brooks",
                classroom="SysLab-02",
                day="Monday",
                start_time="13:30",
                end_time="15:30",
            ),
            Timetable(
                subject="Computer Networks",
                faculty="Dr. Kavita Rao",
                classroom="LH-105",
                day="Tuesday",
                start_time="09:00",
                end_time="10:00",
            ),
            Timetable(
                subject="Software Engineering",
                faculty="Prof. Arjun Sen",
                classroom="LH-201",
                day="Tuesday",
                start_time="11:00",
                end_time="12:00",
            ),
            Timetable(
                subject="Machine Learning Foundations",
                faculty="Dr. Elena Vance",
                classroom="AI-Lab-01",
                day="Tuesday",
                start_time="14:00",
                end_time="15:30",
            ),
            Timetable(
                subject="Data Structures & Algorithms",
                faculty="Prof. Vikram Mehta",
                classroom="LH-201",
                day="Wednesday",
                start_time="09:30",
                end_time="10:30",
            ),
            Timetable(
                subject="Web Application Architecture",
                faculty="Prof. Sophia Patel",
                classroom="Tech-304",
                day="Wednesday",
                start_time="11:30",
                end_time="12:30",
            ),
            Timetable(
                subject="Database Management Systems",
                faculty="Dr. Priya Nair",
                classroom="LH-204",
                day="Thursday",
                start_time="09:00",
                end_time="10:00",
            ),
            Timetable(
                subject="Computer Networks Lab",
                faculty="Dr. Kavita Rao",
                classroom="NetLab-01",
                day="Thursday",
                start_time="13:00",
                end_time="15:00",
            ),
            Timetable(
                subject="Machine Learning Foundations",
                faculty="Dr. Elena Vance",
                classroom="LH-302",
                day="Friday",
                start_time="10:00",
                end_time="11:00",
            ),
            Timetable(
                subject="Technical Communication & Ethics",
                faculty="Prof. Hannah Cole",
                classroom="Seminar-B",
                day="Friday",
                start_time="14:00",
                end_time="15:00",
            ),
            Timetable(
                subject="Capstone Project Mentoring",
                faculty="Prof. Arjun Sen",
                classroom="Innovation Hub",
                day="Saturday",
                start_time="10:00",
                end_time="12:00",
            ),
        ]
        db.session.add_all(timetable_entries)

        # 5. Study Tasks (scoped per student)
        tasks = [
            Task(
                user_id=student1.id,
                title="Revise B-Trees and Query Optimization",
                description="Summarize Chapter 14 notes and solve 5 indexing practice problems for DBMS.",
                deadline=today + timedelta(days=1),
                priority="High",
                status="Pending",
            ),
            Task(
                user_id=student1.id,
                title="Complete Dijkstra & Bellman-Ford Lab Sheet",
                description="Submit edge-case test cases and time complexity analysis on the course portal.",
                deadline=today + timedelta(days=3),
                priority="High",
                status="Pending",
            ),
            Task(
                user_id=student1.id,
                title="Draft Software Architecture ER Diagram",
                description="Finalize entities and foreign keys for the semester mini-project review.",
                deadline=today + timedelta(days=6),
                priority="Medium",
                status="Pending",
            ),
            Task(
                user_id=student1.id,
                title="Read Research Paper on TCP Congestion Control",
                description="Highlight key differences between Reno and CUBIC for Friday seminar.",
                deadline=today - timedelta(days=1),
                priority="Low",
                status="Completed",
            ),
            Task(
                user_id=student1.id,
                title="Submit OS Process Scheduling Assignment",
                description="Uploaded Round Robin and MLFQ simulation in Python.",
                deadline=today - timedelta(days=3),
                priority="Medium",
                status="Completed",
            ),
            Task(
                user_id=student2.id,
                title="Prepare Linear Regression Notebook",
                description="Plot residual diagnostics and cross-validation metrics.",
                deadline=today + timedelta(days=2),
                priority="High",
                status="Pending",
            ),
            Task(
                user_id=student3.id,
                title="Verify Verilog UART Testbench",
                description="Run waveform simulation before Thursday lab evaluation.",
                deadline=today + timedelta(days=4),
                priority="Medium",
                status="Pending",
            ),
        ]
        db.session.add_all(tasks)
        db.session.commit()


def main():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    seed_database(app, force_reset=True)
    print("Smart Campus database initialized with demonstration data.")


if __name__ == "__main__":
    main()
