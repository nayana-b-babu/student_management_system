from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    
    path('dashboard/', views.dashboard_redirect, name='dashboard_redirect'),
    path('dashboard/student/', views.student_dashboard, name='student_dashboard'),
    path('dashboard/teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    
    path('profile/', views.profile_view, name='profile'),
    path('attendance/', views.attendance_manage, name='attendance'),
    path('exams/', views.exam_manage, name='exams'),
    path('marks/', views.marks_manage, name='marks'),
    
    path('courses/', views.course_manage, name='courses_list'),
    path('courses/delete/<int:course_id>/', views.delete_course, name='delete_course'),
    
    path('fees/', views.fee_manage, name='fees'),
    path('timetable/', views.timetable_view, name='timetable'),
    path('reports/', views.reports_view, name='reports'),
    path('announcements/', views.announcement_manage, name='announcements'),
]
