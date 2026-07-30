from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import PermissionDenied
from django.db import models
from django.db.models import Count, Sum, Avg
from django.utils import timezone
from datetime import datetime

from .models import (
    User, StudentProfile, TeacherProfile, Course, Enrollment, 
    Attendance, Examination, Mark, Fee, Timetable, Notification
)
from .forms import (
    StudentRegistrationForm, LoginForm, UserProfileForm, 
    CourseForm, ExamForm, MarkForm, FeeForm, TimetableForm, NotificationForm
)

# Role Check Decorator
def role_required(*roles):
    def decorator(view_func):
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            if request.user.role in roles or request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied
        return _wrapped_view
    return decorator


def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    return render(request, 'core/home.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('dashboard_redirect')
            else:
                messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()
    return render(request, 'core/login.html', {'form': form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registration successful!")
            return redirect('dashboard_redirect')
    else:
        form = StudentRegistrationForm()
    return render(request, 'core/register.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect('home')


@login_required
def dashboard_redirect(request):
    if request.user.is_superuser or request.user.role == 'ADMIN':
        return redirect('admin_dashboard')
    elif request.user.role == 'TEACHER':
        return redirect('teacher_dashboard')
    else:
        return redirect('student_dashboard')


# --- Student Views ---
@login_required
@role_required('STUDENT')
def student_dashboard(request):
    student = get_object_or_404(StudentProfile, user=request.user)
    enrollments = Enrollment.objects.filter(student=student)
    courses = [e.course for e in enrollments]
    
    # Calculate Attendance Percentage
    total_attendance = Attendance.objects.filter(student=student).count()
    present_attendance = Attendance.objects.filter(student=student, status='PRESENT').count()
    attendance_rate = (present_attendance / total_attendance * 100) if total_attendance > 0 else 100
    
    # Get recent marks
    recent_marks = Mark.objects.filter(student=student).order_by('-examination__date')[:5]
    
    # Get pending/overdue fees
    pending_fees = Fee.objects.filter(student=student, payment_status__in=['PENDING', 'OVERDUE'])
    total_pending_fees = pending_fees.aggregate(sum_amount=Sum('amount'))['sum_amount'] or 0
    
    # Timetable
    timetables = Timetable.objects.filter(course__in=courses).order_by('day_of_week', 'start_time')
    
    # Notifications
    notifications = Notification.objects.filter(recipient_role__in=['ALL', 'STUDENT']).order_by('-created_at')[:5]
    
    context = {
        'student': student,
        'courses': courses,
        'attendance_rate': round(attendance_rate, 1),
        'total_attendance': total_attendance,
        'present_attendance': present_attendance,
        'recent_marks': recent_marks,
        'total_pending_fees': total_pending_fees,
        'pending_fees': pending_fees,
        'timetables': timetables,
        'notifications': notifications,
    }
    return render(request, 'core/student_dashboard.html', context)


# --- Teacher Views ---
@login_required
@role_required('TEACHER')
def teacher_dashboard(request):
    teacher = get_object_or_404(TeacherProfile, user=request.user)
    courses = Course.objects.filter(teacher=teacher)
    
    # Count of student enrollments in teacher's courses
    total_students = Enrollment.objects.filter(course__in=courses).values('student').distinct().count()
    
    # Recent notifications
    notifications = Notification.objects.filter(recipient_role__in=['ALL', 'TEACHER']).order_by('-created_at')[:5]
    
    context = {
        'teacher': teacher,
        'courses': courses,
        'total_students': total_students,
        'notifications': notifications,
    }
    return render(request, 'core/teacher_dashboard.html', context)


# --- Admin Views ---
@login_required
@role_required('ADMIN')
def admin_dashboard(request):
    total_students = StudentProfile.objects.count()
    total_teachers = TeacherProfile.objects.count()
    total_courses = Course.objects.count()
    total_fees_collected = Fee.objects.filter(payment_status='PAID').aggregate(sum_amt=Sum('amount'))['sum_amt'] or 0
    
    recent_announcements = Notification.objects.order_by('-created_at')[:5]
    
    context = {
        'total_students': total_students,
        'total_teachers': total_teachers,
        'total_courses': total_courses,
        'total_fees_collected': total_fees_collected,
        'recent_announcements': recent_announcements,
    }
    return render(request, 'core/admin_dashboard.html', context)


# --- Profile view ---
@login_required
def profile_view(request):
    user = request.user
    if request.method == 'POST':
        profile_form = UserProfileForm(request.POST, instance=user)
        password_form = PasswordChangeForm(user, request.POST)
        
        action = request.POST.get('action')
        if action == 'update_profile':
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profile updated successfully.")
                return redirect('profile')
        elif action == 'change_password':
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Password changed successfully.")
                return redirect('profile')
            else:
                messages.error(request, "Password change failed. Please review error messages.")
    else:
        profile_form = UserProfileForm(instance=user)
        password_form = PasswordChangeForm(user)
        
    context = {
        'profile_form': profile_form,
        'password_form': password_form,
    }
    
    if user.role == 'STUDENT':
        context['student_profile'] = getattr(user, 'student_profile', None)
    elif user.role == 'TEACHER':
        context['teacher_profile'] = getattr(user, 'teacher_profile', None)
        
    return render(request, 'core/profile.html', context)


# --- Attendance Management ---
@login_required
def attendance_manage(request):
    if request.user.role == 'TEACHER':
        teacher = get_object_or_404(TeacherProfile, user=request.user)
        courses = Course.objects.filter(teacher=teacher)
        selected_course = None
        students = []
        date_str = timezone.now().strftime('%Y-%m-%d')
        
        if 'course_id' in request.GET and 'date' in request.GET:
            course_id = request.GET.get('course_id')
            date_str = request.GET.get('date')
            selected_course = get_object_or_404(Course, id=course_id, teacher=teacher)
            enrollments = Enrollment.objects.filter(course=selected_course)
            students = [e.student for e in enrollments]
            
            # Fetch existing attendance records
            existing_records = Attendance.objects.filter(course=selected_course, date=date_str)
            existing_map = {r.student.id: r.status for r in existing_records}
            
            for student in students:
                student.attendance_status = existing_map.get(student.id, 'PENDING')
                
        if request.method == 'POST':
            course_id = request.POST.get('course_id')
            date_str = request.POST.get('date')
            course = get_object_or_404(Course, id=course_id, teacher=teacher)
            enrollments = Enrollment.objects.filter(course=course)
            
            for enrollment in enrollments:
                status = request.POST.get(f'student_{enrollment.student.id}')
                if status in ['PRESENT', 'ABSENT']:
                    Attendance.objects.update_or_create(
                        student=enrollment.student,
                        course=course,
                        date=date_str,
                        defaults={'status': status}
                    )
            # Create a notification for students
            Notification.objects.create(
                title="Attendance Updated",
                message=f"Attendance records for course {course.name} on {date_str} have been updated.",
                recipient_role='STUDENT'
            )
            messages.success(request, "Attendance records saved successfully.")
            return redirect(f'/attendance/?course_id={course_id}&date={date_str}')

        context = {
            'courses': courses,
            'selected_course': selected_course,
            'students': students,
            'date_str': date_str,
        }
        return render(request, 'core/attendance.html', context)
        
    elif request.user.role == 'STUDENT':
        student = get_object_or_404(StudentProfile, user=request.user)
        enrollments = Enrollment.objects.filter(student=student)
        
        attendance_summary = []
        for e in enrollments:
            total = Attendance.objects.filter(student=student, course=e.course).count()
            present = Attendance.objects.filter(student=student, course=e.course, status='PRESENT').count()
            rate = (present / total * 100) if total > 0 else 100
            history = Attendance.objects.filter(student=student, course=e.course).order_by('-date')
            attendance_summary.append({
                'course': e.course,
                'total': total,
                'present': present,
                'rate': round(rate, 1),
                'history': history,
            })
            
        context = {
            'attendance_summary': attendance_summary,
        }
        return render(request, 'core/attendance.html', context)
    else:
        # Admin can view attendance summary of all students
        courses = Course.objects.all()
        selected_course = None
        attendance_records = []
        
        if 'course_id' in request.GET:
            course_id = request.GET.get('course_id')
            selected_course = get_object_or_404(Course, id=course_id)
            attendance_records = Attendance.objects.filter(course=selected_course).order_by('-date')
            
        context = {
            'courses': courses,
            'selected_course': selected_course,
            'attendance_records': attendance_records,
        }
        return render(request, 'core/attendance.html', context)


# --- Marks & Exams Management ---
@login_required
def exam_manage(request):
    is_admin = request.user.role == 'ADMIN' or request.user.is_superuser
    is_teacher = request.user.role == 'TEACHER'
    
    if request.method == 'POST' and is_admin:
        form = ExamForm(request.POST)
        if form.is_valid():
            exam = form.save()
            Notification.objects.create(
                title="New Exam Scheduled",
                message=f"Exam '{exam.name}' has been scheduled for {exam.course.name} on {exam.date}.",
                recipient_role='STUDENT'
            )
            messages.success(request, f"Exam '{exam.name}' scheduled successfully.")
            return redirect('exams')
    else:
        form = ExamForm()
        
    exams = Examination.objects.all().order_by('-date')
    
    context = {
        'exams': exams,
        'form': form,
        'is_admin': is_admin,
    }
    return render(request, 'core/examinations.html', context)


@login_required
def marks_manage(request):
    user_role = request.user.role
    
    if user_role == 'TEACHER':
        teacher = get_object_or_404(TeacherProfile, user=request.user)
        courses = Course.objects.filter(teacher=teacher)
        exams = Examination.objects.filter(course__in=courses)
        selected_exam = None
        students = []
        
        if 'exam_id' in request.GET:
            exam_id = request.GET.get('exam_id')
            selected_exam = get_object_or_404(Examination, id=exam_id, course__teacher=teacher)
            enrollments = Enrollment.objects.filter(course=selected_exam.course)
            students = [e.student for e in enrollments]
            
            # Fetch existing marks
            existing_marks = Mark.objects.filter(examination=selected_exam)
            marks_map = {m.student.id: m for m in existing_marks}
            for student in students:
                student.mark_record = marks_map.get(student.id, None)
                
        if request.method == 'POST':
            exam_id = request.POST.get('exam_id')
            exam = get_object_or_404(Examination, id=exam_id, course__teacher=teacher)
            enrollments = Enrollment.objects.filter(course=exam.course)
            
            for enrollment in enrollments:
                marks_val = request.POST.get(f'marks_{enrollment.student.id}')
                remarks = request.POST.get(f'remarks_{enrollment.student.id}', '')
                
                if marks_val != '' and marks_val is not None:
                    try:
                        obtained = float(marks_val)
                        if obtained >= 0 and obtained <= exam.max_marks:
                            mark_record, created = Mark.objects.update_or_create(
                                student=enrollment.student,
                                examination=exam,
                                defaults={'marks_obtained': obtained, 'remarks': remarks, 'grade': ''}
                            )
                            # Triggers grade recalculation on save
                            mark_record.save()
                    except ValueError:
                        pass
            
            # Send Notification
            Notification.objects.create(
                title="Results Published",
                message=f"Marks for '{exam.name}' of course '{exam.course.name}' have been updated.",
                recipient_role='STUDENT'
            )
            messages.success(request, "Marks entered successfully.")
            return redirect(f'/marks/?exam_id={exam_id}')

        context = {
            'exams': exams,
            'selected_exam': selected_exam,
            'students': students,
        }
        return render(request, 'core/marks.html', context)
        
    elif user_role == 'STUDENT':
        student = get_object_or_404(StudentProfile, user=request.user)
        marks = Mark.objects.filter(student=student).order_by('-examination__date')
        context = {'marks': marks}
        return render(request, 'core/marks.html', context)
        
    else:
        # Admin view marks
        exams = Examination.objects.all()
        selected_exam = None
        marks = []
        if 'exam_id' in request.GET:
            exam_id = request.GET.get('exam_id')
            selected_exam = get_object_or_404(Examination, id=exam_id)
            marks = Mark.objects.filter(examination=selected_exam).order_by('-marks_obtained')
            
        context = {
            'exams': exams,
            'selected_exam': selected_exam,
            'marks': marks,
        }
        return render(request, 'core/marks.html', context)


# --- Course Management ---
@login_required
def course_manage(request):
    is_admin = request.user.role == 'ADMIN' or request.user.is_superuser
    is_student = request.user.role == 'STUDENT'

    if request.method == 'POST' and is_admin:
        action = request.POST.get('action', 'add_course')
        if action == 'add_course':
            form = CourseForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Course created successfully.")
                return redirect('courses_list')
        elif action == 'enroll_student':
            course_id = request.POST.get('course_id')
            student_id = request.POST.get('student_id')
            course = get_object_or_404(Course, id=course_id)
            student = get_object_or_404(StudentProfile, id=student_id)
            _, created = Enrollment.objects.get_or_create(student=student, course=course)
            if created:
                messages.success(request, f"{student.user.get_full_name()} enrolled in {course.name}.")
            else:
                messages.info(request, f"{student.user.get_full_name()} is already enrolled in {course.name}.")
            return redirect('courses_list')
        elif action == 'unenroll_student':
            course_id = request.POST.get('course_id')
            student_id = request.POST.get('student_id')
            course = get_object_or_404(Course, id=course_id)
            student = get_object_or_404(StudentProfile, id=student_id)
            deleted, _ = Enrollment.objects.filter(student=student, course=course).delete()
            if deleted:
                messages.success(request, f"{student.user.get_full_name()} unenrolled from {course.name}.")
            return redirect('courses_list')
    else:
        form = CourseForm()

    if is_student:
        # Students see ALL courses, with full stats for enrolled ones
        student = get_object_or_404(StudentProfile, user=request.user)
        enrolled_ids = set(Enrollment.objects.filter(student=student).values_list('course_id', flat=True))
        all_courses = Course.objects.all().select_related('teacher__user')
        course_data = []
        for course in all_courses:
            is_enrolled = course.id in enrolled_ids
            if is_enrolled:
                enrollment = Enrollment.objects.get(student=student, course=course)
                total_att = Attendance.objects.filter(student=student, course=course).count()
                present_att = Attendance.objects.filter(student=student, course=course, status='PRESENT').count()
                att_rate = round((present_att / total_att * 100), 1) if total_att > 0 else None
                marks_count = Mark.objects.filter(student=student, examination__course=course).count()
                timetable_slots = Timetable.objects.filter(course=course).order_by('day_of_week', 'start_time')
                enrolled_at = enrollment.enrolled_at
            else:
                total_att = present_att = att_rate = marks_count = enrolled_at = None
                timetable_slots = Timetable.objects.filter(course=course).order_by('day_of_week', 'start_time')
            course_data.append({
                'course': course,
                'is_enrolled': is_enrolled,
                'enrolled_at': enrolled_at,
                'attendance_rate': att_rate,
                'attendance_present': present_att,
                'attendance_total': total_att,
                'marks_count': marks_count,
                'timetable_slots': timetable_slots,
            })
        context = {
            'course_data': course_data,
            'enrolled_count': len(enrolled_ids),
            'total_count': all_courses.count(),
            'is_admin': False,
            'is_student': True,
        }
    else:
        courses = Course.objects.all().prefetch_related('enrollments')
        teachers = TeacherProfile.objects.all()
        students = StudentProfile.objects.all().select_related('user')
        # For each course, gather enrolled students
        course_enrollments = {}
        for course in courses:
            enrolled_students = StudentProfile.objects.filter(enrollments__course=course).select_related('user')
            unenrolled_students = students.exclude(id__in=enrolled_students.values_list('id', flat=True))
            course_enrollments[course.id] = {
                'enrolled': enrolled_students,
                'unenrolled': unenrolled_students,
            }
        context = {
            'courses': courses,
            'teachers': teachers,
            'students': students,
            'course_enrollments': course_enrollments,
            'form': form,
            'is_admin': is_admin,
            'is_student': False,
        }
    return render(request, 'core/courses.html', context)



@login_required
@role_required('ADMIN')
def delete_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    course.delete()
    messages.success(request, "Course deleted successfully.")
    return redirect('courses_list')


# --- Fee Management ---
@login_required
def fee_manage(request):
    user_role = request.user.role
    
    if user_role == 'ADMIN' or request.user.is_superuser:
        if request.method == 'POST':
            action = request.POST.get('action')
            if action == 'add_fee':
                form = FeeForm(request.POST)
                if form.is_valid():
                    fee = form.save()
                    Notification.objects.create(
                        title="Fee Bill Generated",
                        message=f"A fee invoice of amount ₹{fee.amount} has been generated. Due Date: {fee.due_date}.",
                        recipient_role='STUDENT'
                    )
                    messages.success(request, "Fee record created.")
                    return redirect('fees')
            elif action == 'update_status':
                fee_id = request.POST.get('fee_id')
                status = request.POST.get('status')
                fee = get_object_or_404(Fee, id=fee_id)
                fee.payment_status = status
                if status == 'PAID':
                    fee.payment_date = timezone.now().date()
                fee.save()
                messages.success(request, f"Fee status for {fee.student.user.get_full_name()} updated to {status}.")
                return redirect('fees')
        else:
            form = FeeForm()
            
        fees = Fee.objects.all().order_by('-due_date')
        students = StudentProfile.objects.all()
        
        context = {
            'fees': fees,
            'form': form,
            'students': students,
            'is_admin': True,
        }
        return render(request, 'core/fees.html', context)
        
    elif user_role == 'STUDENT':
        student = get_object_or_404(StudentProfile, user=request.user)
        fees = Fee.objects.filter(student=student).order_by('-due_date')
        context = {
            'fees': fees,
            'is_admin': False,
        }
        return render(request, 'core/fees.html', context)
        
    else:
        raise PermissionDenied


# --- Timetable Management ---
@login_required
def timetable_view(request):
    is_admin = request.user.role == 'ADMIN' or request.user.is_superuser
    
    if request.method == 'POST' and is_admin:
        form = TimetableForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Timetable entry added successfully.")
            return redirect('timetable')
    else:
        form = TimetableForm()
        
    timetables = Timetable.objects.all().order_by('day_of_week', 'start_time')
    
    # Organize by day
    days_names = {1: 'Monday', 2: 'Tuesday', 3: 'Wednesday', 4: 'Thursday', 5: 'Friday', 6: 'Saturday', 7: 'Sunday'}
    timetable_by_day = {day: [] for day in days_names.keys()}
    
    # Filter for student or teacher courses specifically if not admin
    if request.user.role == 'STUDENT':
        student = get_object_or_404(StudentProfile, user=request.user)
        student_courses = Enrollment.objects.filter(student=student).values_list('course_id', flat=True)
        timetables = timetables.filter(course_id__in=student_courses)
    elif request.user.role == 'TEACHER':
        teacher = get_object_or_404(TeacherProfile, user=request.user)
        timetables = timetables.filter(course__teacher=teacher)
        
    for entry in timetables:
        timetable_by_day[entry.day_of_week].append(entry)
        
    days_data = []
    for day_id, day_name in days_names.items():
        days_data.append({
            'name': day_name,
            'entries': timetable_by_day[day_id]
        })
        
    context = {
        'days_data': days_data,
        'form': form,
        'is_admin': is_admin,
    }
    return render(request, 'core/timetable.html', context)


# --- Reports view ---
@login_required
@role_required('ADMIN', 'TEACHER')
def reports_view(request):
    report_type = request.GET.get('type', 'attendance')
    context = {'report_type': report_type}
    
    if report_type == 'attendance':
        # Summary of attendance per course
        courses = Course.objects.all()
        attendance_stats = []
        for course in courses:
            total_records = Attendance.objects.filter(course=course).count()
            present_records = Attendance.objects.filter(course=course, status='PRESENT').count()
            percentage = (present_records / total_records * 100) if total_records > 0 else 100
            attendance_stats.append({
                'course': course,
                'total': total_records,
                'present': present_records,
                'absent': total_records - present_records,
                'percentage': round(percentage, 1)
            })
        context['attendance_stats'] = attendance_stats
        
    elif report_type == 'marks':
        # Average marks per examination
        exams = Examination.objects.all()
        exam_stats = []
        for exam in exams:
            avg_marks = Mark.objects.filter(examination=exam).aggregate(avg_score=Avg('marks_obtained'))['avg_score'] or 0
            max_score = Mark.objects.filter(examination=exam).aggregate(max_score=models.Max('marks_obtained'))['max_score'] or 0
            min_score = Mark.objects.filter(examination=exam).aggregate(min_score=models.Min('marks_obtained'))['min_score'] or 0
            exam_stats.append({
                'exam': exam,
                'avg': round(avg_marks, 1),
                'max': max_score,
                'min': min_score,
                'count': Mark.objects.filter(examination=exam).count()
            })
        context['exam_stats'] = exam_stats
        
    elif report_type == 'fee':
        # Total billed, collected, pending
        fee_stats = Fee.objects.aggregate(
            total_billed=Sum('amount'),
            total_collected=Sum('amount', filter=models.Q(payment_status='PAID')),
            total_pending=Sum('amount', filter=models.Q(payment_status__in=['PENDING', 'OVERDUE']))
        )
        context['fee_stats'] = {
            'total_billed': fee_stats['total_billed'] or 0,
            'total_collected': fee_stats['total_collected'] or 0,
            'total_pending': fee_stats['total_pending'] or 0
        }
        # Overdue list
        context['overdue_fees'] = Fee.objects.filter(payment_status='OVERDUE').order_by('due_date')
        
    elif report_type == 'student':
        # Student count by course
        courses = Course.objects.annotate(student_count=Count('enrollments'))
        context['courses'] = courses
        context['total_students'] = StudentProfile.objects.count()
        context['students'] = StudentProfile.objects.all().order_by('roll_number')
        
    return render(request, 'core/reports.html', context)


# --- Announcements / Notifications Management ---
@login_required
@role_required('ADMIN')
def announcement_manage(request):
    if request.method == 'POST':
        form = NotificationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Announcement published successfully.")
            return redirect('announcements')
    else:
        form = NotificationForm()
        
    announcements = Notification.objects.all().order_by('-created_at')
    
    context = {
        'form': form,
        'announcements': announcements,
    }
    return render(request, 'core/announcements.html', context)
