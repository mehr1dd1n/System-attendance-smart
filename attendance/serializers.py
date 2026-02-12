from rest_framework import serializers
from .models import School, ClassModel, Teacher, Student, Attendance, DashboardStats


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = ['id', 'name', 'address', 'phone', 'email', 'created_at']


class ClassModelSerializer(serializers.ModelSerializer):
    school = SchoolSerializer(read_only=True)
    student_count = serializers.IntegerField(read_only=True)
    today_attendance_rate = serializers.FloatField(read_only=True)

    class Meta:
        model = ClassModel
        fields = [
            'id', 'school', 'grade', 'section', 'class_teacher',
            'room_number', 'student_count', 'today_attendance_rate'
        ]


class TeacherSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = Teacher
        fields = [
            'id', 'full_name', 'school', 'telegram_id', 'phone',
            'subject', 'is_admin', 'is_active', 'created_at'
        ]


class StudentSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    late_count_this_month = serializers.IntegerField(read_only=True)
    absent_count_this_month = serializers.IntegerField(read_only=True)
    present_count_this_month = serializers.IntegerField(read_only=True)
    status_badge = serializers.CharField(read_only=True)
    today_marked = serializers.BooleanField(read_only=True)

    class Meta:
        model = Student
        fields = [
            'id', 'class_model', 'full_name', 'first_name', 'last_name',
            'birth_date', 'enrollment_date', 'parent_phone', 'is_active',
            'late_count_this_month', 'absent_count_this_month',
            'present_count_this_month', 'status_badge', 'today_marked'
        ]


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    class_name = serializers.CharField(source='class_model.__str__', read_only=True)
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    status_display = serializers.CharField(read_only=True)

    class Meta:
        model = Attendance
        fields = [
            'id', 'student', 'student_name', 'class_model', 'class_name',
            'teacher', 'teacher_name', 'date', 'time', 'status',
            'status_display', 'notes', 'created_at', 'updated_at'
        ]

    def validate(self, data):
        """Kuniga faqat 1 marta belgilash tekshirish"""
        student = data.get('student')
        date = data.get('date')

        if student and date:
            existing = Attendance.objects.filter(
                student=student,
                date=date
            ).exclude(id=self.instance.id if self.instance else None)

            if existing.exists():
                raise serializers.ValidationError(
                    f"⚠️ {student.first_name} bu kunda allaqachon belgilangan!"
                )

        return data


class DashboardStatsSerializer(serializers.ModelSerializer):
    class Meta:
        model = DashboardStats
        fields = [
            'id', 'school', 'date', 'total_present', 'total_late',
            'total_absent', 'total_marked', 'updated_at'
        ]