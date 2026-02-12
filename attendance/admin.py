from django.contrib import admin
from .models import School, ClassModel, Teacher, Student, Attendance, DashboardStats

@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ['name', 'address', 'phone', 'created_at']
    search_fields = ['name', 'address']


@admin.register(ClassModel)
class ClassModelAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'school', 'class_teacher', 'student_count', 'room_number']
    list_filter = ['school', 'grade', 'section']
    search_fields = ['school__name']


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'school', 'subject', 'is_admin', 'is_active']
    list_filter = ['school', 'is_admin', 'is_active']
    search_fields = ['user__first_name', 'user__last_name', 'telegram_id']


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'class_model', 'status_badge', 'late_count_this_month', 'is_active']
    list_filter = ['class_model', 'is_active', 'created_at']
    search_fields = ['first_name', 'last_name']


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['student', 'date', 'status', 'teacher', 'time']
    list_filter = ['status', 'date', 'class_model']
    search_fields = ['student__first_name', 'student__last_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(DashboardStats)
class DashboardStatsAdmin(admin.ModelAdmin):
    list_display = ['school', 'date', 'total_marked', 'total_present', 'total_late', 'total_absent']
    list_filter = ['school', 'date']
    readonly_fields = ['updated_at']