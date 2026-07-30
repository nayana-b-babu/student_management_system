from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import date, time, timedelta
from core.models import (
    StudentProfile, TeacherProfile, Course, Enrollment,
    Attendance, Examination, Mark, Fee, Timetable, Notification
)

User = get_user_model()

class Command(BaseCommand):
    help = "Seed database with initial records for testing"

    def handle(self, *args, **kwargs):
        self.stdout.write("Starting database seeding...")

        # 1. Create Admin
        if not User.objects.filter(username="admin").exists():
            admin_user = User.objects.create_superuser(
                username="admin",
                email="admin@school.edu",
                password="password123",
                first_name="Admin",
                last_name="User",
                role="ADMIN"
            )
            self.stdout.write(self.style.SUCCESS("Created admin user: admin / password123"))
        else:
            admin_user = User.objects.get(username="admin")

        # 2. Create Teachers
        if not User.objects.filter(username="teacher").exists():
            teacher_user = User.objects.create_user(
                username="teacher",
                email="teacher@school.edu",
                password="password123",
                first_name="Jane",
                last_name="Doe",
                role="TEACHER",
                phone_number="555-0101"
            )
            teacher_profile = TeacherProfile.objects.create(
                user=teacher_user,
                specialization="Computer Science"
            )
            self.stdout.write(self.style.SUCCESS("Created teacher user: teacher / password123"))
        else:
            teacher_profile = TeacherProfile.objects.get(user__username="teacher")

        if not User.objects.filter(username="teacher2").exists():
            teacher2_user = User.objects.create_user(
                username="teacher2",
                email="teacher2@school.edu",
                password="password123",
                first_name="Mark",
                last_name="Williams",
                role="TEACHER",
                phone_number="555-0102"
            )
            teacher2_profile = TeacherProfile.objects.create(
                user=teacher2_user,
                specialization="Mathematics"
            )
            self.stdout.write(self.style.SUCCESS("Created teacher2 user: teacher2 / password123"))
        else:
            teacher2_profile = TeacherProfile.objects.get(user__username="teacher2")

        # 3. Create Students
        students_data = [
            {"username": "student1", "email": "alice@school.edu", "first_name": "Alice", "last_name": "Smith", "roll": "CS-2026-001", "phone": "555-0201"},
            {"username": "student2", "email": "bob@school.edu", "first_name": "Bob", "last_name": "Jones", "roll": "CS-2026-002", "phone": "555-0202"},
            {"username": "student3", "email": "charlie@school.edu", "first_name": "Charlie", "last_name": "Brown", "roll": "CS-2026-003", "phone": "555-0203"},
        ]

        student_profiles = []
        for s in students_data:
            if not User.objects.filter(username=s["username"]).exists():
                u = User.objects.create_user(
                    username=s["username"],
                    email=s["email"],
                    password="password123",
                    first_name=s["first_name"],
                    last_name=s["last_name"],
                    role="STUDENT",
                    phone_number=s["phone"]
                )
                sp = StudentProfile.objects.create(user=u, roll_number=s["roll"])
                student_profiles.append(sp)
                self.stdout.write(self.style.SUCCESS(f"Created student user: {s['username']} / password123"))
            else:
                student_profiles.append(StudentProfile.objects.get(user__username=s["username"]))

        # Also handle student_demo if it exists
        if User.objects.filter(username="student_demo").exists():
            demo_sp = StudentProfile.objects.filter(user__username="student_demo").first()
            if demo_sp and demo_sp not in student_profiles:
                student_profiles.append(demo_sp)
                self.stdout.write(self.style.SUCCESS("Included student_demo in seeding"))

        # 4. Create Courses
        course1, _ = Course.objects.get_or_create(
            code="CS-101",
            defaults={
                "name": "Introduction to Programming",
                "description": "Learn python, algorithms, and logical structures.",
                "teacher": teacher_profile
            }
        )
        course2, _ = Course.objects.get_or_create(
            code="CS-202",
            defaults={
                "name": "Data Structures & Algorithms",
                "description": "Analyze complexity, trees, graphs, and search strategies.",
                "teacher": teacher_profile
            }
        )
        course3, _ = Course.objects.get_or_create(
            code="MATH-101",
            defaults={
                "name": "Engineering Mathematics",
                "description": "Calculus, linear algebra, and probability theory.",
                "teacher": teacher2_profile
            }
        )
        self.stdout.write(self.style.SUCCESS("Courses ready"))

        # 5. Enroll ALL Students in all courses
        for sp in student_profiles:
            Enrollment.objects.get_or_create(student=sp, course=course1)
            Enrollment.objects.get_or_create(student=sp, course=course2)
            Enrollment.objects.get_or_create(student=sp, course=course3)
        self.stdout.write(self.style.SUCCESS("Enrolled all students in CS-101, CS-202, MATH-101"))

        # 6. Create Timetables (if missing)
        Timetable.objects.get_or_create(course=course1, day_of_week=1, defaults={"start_time": time(9, 0), "end_time": time(10, 30), "classroom": "Room 101"})
        Timetable.objects.get_or_create(course=course1, day_of_week=3, defaults={"start_time": time(9, 0), "end_time": time(10, 30), "classroom": "Room 101"})
        Timetable.objects.get_or_create(course=course2, day_of_week=2, defaults={"start_time": time(11, 0), "end_time": time(12, 30), "classroom": "Lab 3"})
        Timetable.objects.get_or_create(course=course2, day_of_week=4, defaults={"start_time": time(11, 0), "end_time": time(12, 30), "classroom": "Lab 3"})
        Timetable.objects.get_or_create(course=course3, day_of_week=2, defaults={"start_time": time(14, 0), "end_time": time(15, 30), "classroom": "Room 205"})
        Timetable.objects.get_or_create(course=course3, day_of_week=5, defaults={"start_time": time(10, 0), "end_time": time(11, 30), "classroom": "Room 205"})
        self.stdout.write(self.style.SUCCESS("Timetable entries ready"))

        # 7. Create Examinations
        exam1, _ = Examination.objects.get_or_create(
            name="Midterm Exam", course=course1,
            defaults={"date": date(2026, 7, 20), "time": time(10, 0), "max_marks": 100}
        )
        exam2, _ = Examination.objects.get_or_create(
            name="Unit Test 1", course=course2,
            defaults={"date": date(2026, 7, 10), "time": time(11, 0), "max_marks": 50}
        )
        exam3, _ = Examination.objects.get_or_create(
            name="Quiz 1", course=course3,
            defaults={"date": date(2026, 7, 5), "time": time(14, 0), "max_marks": 30}
        )
        self.stdout.write(self.style.SUCCESS("Examinations ready"))

        # 8. Enter Marks for all students
        marks_data = [
            # (student_profile, exam, marks, remarks)
            (student_profiles[0], exam1, 88.5, "Excellent grasp of control structures."),
            (student_profiles[0], exam2, 42.0, "Good understanding of trees and graphs."),
            (student_profiles[0], exam3, 27.0, "Strong performance in calculus."),
            (student_profiles[1], exam1, 65.0, "Needs practice with debugging techniques."),
            (student_profiles[1], exam2, 35.5, "Average understanding; review recursion."),
            (student_profiles[1], exam3, 19.0, "Needs improvement in linear algebra."),
        ]
        # Add marks for student3 (index 2) if it exists
        if len(student_profiles) > 2:
            marks_data += [
                (student_profiles[2], exam1, 75.0, "Good performance overall."),
                (student_profiles[2], exam2, 38.0, "Solid grasp of algorithms."),
                (student_profiles[2], exam3, 22.5, "Average performance in mathematics."),
            ]
        # Also seed student_demo (index 3) if it exists
        if len(student_profiles) > 3:
            marks_data += [
                (student_profiles[3], exam1, 80.0, "Well done on the midterm."),
                (student_profiles[3], exam2, 40.0, "Good understanding of data structures."),
                (student_profiles[3], exam3, 25.0, "Satisfactory performance."),
            ]

        for sp, exam, marks, remarks in marks_data:
            obj, created = Mark.objects.get_or_create(
                student=sp, examination=exam,
                defaults={"marks_obtained": marks, "remarks": remarks}
            )
            if created:
                obj.save()  # trigger grade calculation
        self.stdout.write(self.style.SUCCESS("Marks entered for all students"))

        # 9. Create Attendance records (last 10 class days per course per student)
        today = date.today()
        # Generate 10 recent dates (skipping weekends roughly)
        def get_past_dates(n):
            dates = []
            d = today - timedelta(days=1)
            while len(dates) < n:
                if d.weekday() < 5:  # Mon-Fri
                    dates.append(d)
                d -= timedelta(days=1)
            return dates

        past_dates = get_past_dates(10)
        import random
        random.seed(42)

        for sp in student_profiles:
            for course in [course1, course2, course3]:
                for i, att_date in enumerate(past_dates):
                    # 80% attendance rate
                    status = "PRESENT" if random.random() < 0.8 else "ABSENT"
                    Attendance.objects.get_or_create(
                        student=sp, course=course, date=att_date,
                        defaults={"status": status}
                    )
        self.stdout.write(self.style.SUCCESS("Attendance records created for all students"))

        # 10. Create Fee records
        fee_data = [
            (student_profiles[0], 1200.00, date(2026, 8, 1), "PENDING"),
            (student_profiles[0], 800.00, date(2026, 6, 1), "PAID"),
            (student_profiles[1], 1200.00, date(2026, 6, 1), "OVERDUE"),
            (student_profiles[1], 800.00, date(2026, 5, 1), "PAID"),
        ]
        if len(student_profiles) > 2:
            fee_data += [
                (student_profiles[2], 1200.00, date(2026, 8, 15), "PENDING"),
                (student_profiles[2], 800.00, date(2026, 6, 15), "PAID"),
            ]
        if len(student_profiles) > 3:
            fee_data += [
                (student_profiles[3], 1200.00, date(2026, 7, 30), "PENDING"),
                (student_profiles[3], 800.00, date(2026, 5, 30), "PAID"),
            ]

        for sp, amount, due_date, status in fee_data:
            paid_date = today if status == "PAID" else None
            Fee.objects.get_or_create(
                student=sp, amount=amount, due_date=due_date,
                defaults={"payment_status": status, "payment_date": paid_date}
            )
        self.stdout.write(self.style.SUCCESS("Fee records created for all students"))

        # 11. Notifications
        Notification.objects.get_or_create(
            title="Welcome to the New SMS Portal!",
            defaults={
                "message": "We are thrilled to launch the new Student Management Portal. Please verify your details in My Profile.",
                "recipient_role": "ALL"
            }
        )
        Notification.objects.get_or_create(
            title="Exam Schedule Notice",
            defaults={
                "message": "Midterm exam schedules for CS-101 are published. Please check the Exams section.",
                "recipient_role": "STUDENT"
            }
        )
        Notification.objects.get_or_create(
            title="Fee Payment Reminder",
            defaults={
                "message": "Semester fees are due by August 1st. Please clear your dues to avoid penalty.",
                "recipient_role": "STUDENT"
            }
        )
        self.stdout.write(self.style.SUCCESS("Notifications created"))

        self.stdout.write(self.style.SUCCESS("\nDatabase seeding completed successfully!"))
        self.stdout.write("=" * 50)
        self.stdout.write("Login credentials:")
        self.stdout.write("  Admin    → admin / password123")
        self.stdout.write("  Teacher  → teacher / password123")
        self.stdout.write("  Student  → student1 / password123")
        self.stdout.write("  Student  → student2 / password123")
        self.stdout.write("  Student  → student3 / password123")
        self.stdout.write("=" * 50)
