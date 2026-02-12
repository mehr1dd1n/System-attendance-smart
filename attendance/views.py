from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Count
from datetime import datetime, timedelta
from django.utils import timezone
from .models import School, ClassModel, Teacher, Student, Attendance, DashboardStats
from .serializers import *
from django.views.generic import TemplateView


class SchoolViewSet(viewsets.ModelViewSet):
    queryset = School.objects.all()
    serializer_class = SchoolSerializer
    permission_classes = [IsAuthenticated]


class ClassViewSet(viewsets.ModelViewSet):
    queryset = ClassModel.objects.all()
    serializer_class = ClassModelSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if hasattr(user, 'teacher'):
            return ClassModel.objects.filter(school=user.teacher.school)
        return ClassModel.objects.none()


class TeacherViewSet(viewsets.ModelViewSet):
    queryset = Teacher.objects.all()
    serializer_class = TeacherSerializer
    permission_classes = [IsAuthenticated]


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.filter(is_active=True)
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        class_id = self.request.query_params.get('class_id')
        queryset = Student.objects.filter(is_active=True)

        if class_id:
            queryset = queryset.filter(class_model_id=class_id)

        return queryset


class AttendanceViewSet(viewsets.ModelViewSet):
    queryset = Attendance.objects.all()
    serializer_class = AttendanceSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        """Davomat yaratish"""
        try:
            return super().create(request, *args, **kwargs)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


# ========== DASHBOARD VIEWS ==========
class DashboardTodayView(APIView):
    """Bugungi davomat statistikasi"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.now().date()
        teacher = request.user.teacher
        school = teacher.school

        today_attendance = Attendance.objects.filter(
            date=today,
            class_model__school=school
        )

        total_students = Student.objects.filter(
            class_model__school=school,
            is_active=True
        ).count()

        data = {
            'date': today,
            'total_students': total_students,
            'total_marked': today_attendance.count(),
            'present': today_attendance.filter(status='present').count(),
            'late': today_attendance.filter(status='late').count(),
            'absent': today_attendance.filter(status='absent').count(),
            'not_marked': total_students - today_attendance.count(),
        }

        return Response(data)


class DashboardStatsView(APIView):
    """Umumiy statistika"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        teacher = request.user.teacher
        school = teacher.school

        stats = DashboardStats.objects.filter(school=school).order_by('-date')[:30]
        serializer = DashboardStatsSerializer(stats, many=True)

        return Response(serializer.data)


class RedListView(APIView):
    """3+ marta kech qolgan o'quvchilar"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.now()
        start_of_month = today.replace(day=1).date()
        teacher = request.user.teacher
        school = teacher.school

        # 3+ marta kech qolganlar
        students_with_late = Student.objects.filter(
            class_model__school=school,
            is_active=True,
            attendance__date__gte=start_of_month,
            attendance__status='late'
        ).annotate(late_count=Count('attendance')).filter(late_count__gte=3).distinct()

        serializer = StudentSerializer(students_with_late, many=True)
        return Response({
            'month': today.strftime('%Y-%m'),
            'count': students_with_late.count(),
            'red_list': serializer.data
        })


class ClassStatsView(APIView):
    """Sinf bo'yicha statistika"""
    permission_classes = [IsAuthenticated]

    def get(self, request, class_id):
        class_obj = ClassModel.objects.get(id=class_id)
        today = timezone.now().date()

        students = class_obj.students.filter(is_active=True)

        stats = {
            'class': str(class_obj),
            'total_students': students.count(),
            'present': Attendance.objects.filter(
                class_model=class_obj,
                date=today,
                status='present'
            ).count(),
            'late': Attendance.objects.filter(
                class_model=class_obj,
                date=today,
                status='late'
            ).count(),
            'absent': Attendance.objects.filter(
                class_model=class_obj,
                date=today,
                status='absent'
            ).count(),
        }

        return Response(stats)


class StudentHistoryView(APIView):
    """O'quvchining davomat tarixi"""
    permission_classes = [IsAuthenticated]

    def get(self, request, student_id):
        student = Student.objects.get(id=student_id)
        days = request.query_params.get('days', 30)

        start_date = timezone.now().date() - timedelta(days=int(days))

        attendance = Attendance.objects.filter(
            student=student,
            date__gte=start_date
        ).order_by('-date')

        serializer = AttendanceSerializer(attendance, many=True)

        return Response({
            'student': StudentSerializer(student).data,
            'attendance': serializer.data,
            'stats': {
                'present': attendance.filter(status='present').count(),
                'late': attendance.filter(status='late').count(),
                'absent': attendance.filter(status='absent').count(),
            }
        })


class WeeklyReportView(APIView):
    """Haftalik davomat hisoboti"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.now().date()
        week_start = today - timedelta(days=today.weekday())
        teacher = request.user.teacher
        school = teacher.school

        attendance_by_day = {}
        days_name = ['Dushanba', 'Seshanba', 'Chorshanba', 'Payshanba', 'Juma', 'Shanba', 'Yakshanba']

        for i in range(7):
            day = week_start + timedelta(days=i)
            day_attendance = Attendance.objects.filter(
                date=day,
                class_model__school=school
            )

            attendance_by_day[days_name[i]] = {
                'date': day.isoformat(),
                'present': day_attendance.filter(status='present').count(),
                'late': day_attendance.filter(status='late').count(),
                'absent': day_attendance.filter(status='absent').count(),
                'total': day_attendance.count(),
            }

        return Response(attendance_by_day)


class MonthlyReportView(APIView):
    """Oylik davomat hisoboti"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.now().date()
        start_of_month = today.replace(day=1)
        teacher = request.user.teacher
        school = teacher.school

        attendance = Attendance.objects.filter(
            date__gte=start_of_month,
            date__lte=today,
            class_model__school=school
        )

        data = {
            'month': today.strftime('%Y-%m'),
            'total_marked': attendance.count(),
            'total_present': attendance.filter(status='present').count(),
            'total_late': attendance.filter(status='late').count(),
            'total_absent': attendance.filter(status='absent').count(),
            'present_percentage': round(
                (attendance.filter(status='present').count() / attendance.count() * 100)
                if attendance.count() > 0 else 0, 2
            ),
        }

        return Response(data)

class DashboardView(TemplateView):
    template_name = "dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Teacher obyekti bor yoki yo'qligini tekshirish
        teacher = getattr(user, 'teacher', None)
        if teacher:
            school = teacher.school

            today = timezone.now().date()
            today_attendance = Attendance.objects.filter(
                date=today,
                class_model__school=school
            )

            total_students = Student.objects.filter(
                class_model__school=school,
                is_active=True
            ).count()

            context['today'] = {
                'date': today,
                'total_students': total_students,
                'total_marked': today_attendance.count(),
                'present': today_attendance.filter(status='present').count(),
                'late': today_attendance.filter(status='late').count(),
                'absent': today_attendance.filter(status='absent').count(),
                'not_marked': total_students - today_attendance.count(),
            }

        else:
            context['today'] = {
                'error': "Sizning useringiz teacher sifatida ro'yxatdan o'tmagan."
            }

        return context
