from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'schools', views.SchoolViewSet)
router.register(r'classes', views.ClassViewSet)
router.register(r'teachers', views.TeacherViewSet)
router.register(r'students', views.StudentViewSet)
router.register(r'attendance', views.AttendanceViewSet)

urlpatterns = [
    path('api/', include(router.urls)),

    path('api/dashboard/today/', views.DashboardTodayView.as_view(), name='dashboard-today'),
    path('api/dashboard/stats/', views.DashboardStatsView.as_view(), name='dashboard-stats'),
    path('api/dashboard/red-list/', views.RedListView.as_view(), name='red-list'),
    path('api/dashboard/class-stats/<int:class_id>/', views.ClassStatsView.as_view(), name='class-stats'),
    path('api/dashboard/student-history/<int:student_id>/', views.StudentHistoryView.as_view(), name='student-history'),

    path('api/reports/weekly/', views.WeeklyReportView.as_view(), name='weekly-report'),
    path('api/reports/monthly/', views.MonthlyReportView.as_view(), name='monthly-report'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard-html'),

]