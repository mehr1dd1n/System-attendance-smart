from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta
from django.core.exceptions import ValidationError


class School(models.Model):
    name = models.CharField(max_length=255, verbose_name="Maktab nomi")
    address = models.TextField(verbose_name="Manzili")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Telefon")
    email = models.EmailField(blank=True, verbose_name="Email")
    logo = models.ImageField(upload_to='schools/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Maktab"
        verbose_name_plural = "Maktablar"
        ordering = ['name']

    def __str__(self):
        return self.name


class ClassModel(models.Model):
    GRADES = [(i, str(i)) for i in range(5, 12)]
    SECTIONS = [('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='classes')
    grade = models.IntegerField(choices=GRADES, verbose_name="Sinf")
    section = models.CharField(max_length=1, choices=SECTIONS, verbose_name="Seksiya")
    class_teacher = models.ForeignKey(
        'Teacher',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='head_classes',
        verbose_name="Sinf rahbari"
    )
    room_number = models.CharField(max_length=10, blank=True, verbose_name="Xona raqami")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('school', 'grade', 'section')
        ordering = ['grade', 'section']
        verbose_name = "Sinf"
        verbose_name_plural = "Sinflar"

    def __str__(self):
        return f"{self.grade}-{self.section}"

    @property
    def student_count(self):
        return self.students.filter(is_active=True).count()

    @property
    def today_attendance_rate(self):
        """Bugungi davomat foizi"""
        today = timezone.now().date()
        total = self.students.filter(is_active=True).count()
        if total == 0:
            return 0

        attended = Attendance.objects.filter(
            class_model=self,
            date=today,
            status__in=['present', 'late']
        ).count()

        return round((attended / total) * 100, 2)


class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='teachers')
    telegram_id = models.BigIntegerField(unique=True, null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=100, blank=True, verbose_name="Predmet")
    is_admin = models.BooleanField(default=False, verbose_name="Admin")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "O'qituvchi"
        verbose_name_plural = "O'qituvchilar"
        ordering = ['user__last_name', 'user__first_name']

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name}"

    @property
    def full_name(self):
        return f"{self.user.first_name} {self.user.last_name}"


class Student(models.Model):
    class_model = models.ForeignKey(
        ClassModel,
        on_delete=models.CASCADE,
        related_name='students',
        verbose_name="Sinf"
    )
    first_name = models.CharField(max_length=100, verbose_name="Ism")
    last_name = models.CharField(max_length=100, verbose_name="Familiya")
    birth_date = models.DateField(null=True, blank=True, verbose_name="Tug'ilgan sana")
    enrollment_date = models.DateField(auto_now_add=True, verbose_name="Ro'yxatga olish sanasi")
    parent_phone = models.CharField(max_length=20, blank=True, verbose_name="Ota-ona telefoni")
    is_active = models.BooleanField(default=True, verbose_name="Faol")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['last_name', 'first_name']
        verbose_name = "O'quvchi"
        verbose_name_plural = "O'quvchilar"

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.class_model})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def late_count_this_month(self):
        """Bu oyda kech qolish sonini hisoblash"""
        today = timezone.now()
        start_of_month = today.replace(day=1).date()

        return self.attendance_set.filter(
            date__gte=start_of_month,
            date__lte=today.date(),
            status='late'
        ).count()

    @property
    def absent_count_this_month(self):
        """Bu oyda kelmagan kunlar"""
        today = timezone.now()
        start_of_month = today.replace(day=1).date()

        return self.attendance_set.filter(
            date__gte=start_of_month,
            date__lte=today.date(),
            status='absent'
        ).count()

    @property
    def present_count_this_month(self):
        """Bu oyda kelgan kunlar"""
        today = timezone.now()
        start_of_month = today.replace(day=1).date()

        return self.attendance_set.filter(
            date__gte=start_of_month,
            date__lte=today.date(),
            status='present'
        ).count()

    @property
    def status_badge(self):
        """Intizom statusi: RED (3+ kech) yoki NORMAL"""
        if self.late_count_this_month >= 3:
            return 'RED'
        return 'NORMAL'

    @property
    def today_marked(self):
        """Bugun belgilanganmi?"""
        today = timezone.now().date()
        return self.attendance_set.filter(date=today).exists()


# ========== ATTENDANCE (DAVOMAT) ==========
class Attendance(models.Model):
    STATUS_CHOICES = [
        ('present', '✅ Keldi'),
        ('late', '⏰ Kech keldi'),
        ('absent', '❌ Kelmadi'),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        verbose_name="O'quvchi"
    )
    class_model = models.ForeignKey(
        ClassModel,
        on_delete=models.CASCADE,
        verbose_name="Sinf"
    )
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        verbose_name="O'qituvchi"
    )
    date = models.DateField(verbose_name="Sana")
    time = models.TimeField(auto_now_add=True, verbose_name="Vaqt")
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        verbose_name="Statusi"
    )
    notes = models.TextField(blank=True, verbose_name="Izohlar")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('student', 'date')  # Kuniga faqat 1 marta!
        ordering = ['-date', 'student']
        verbose_name = "Davomat"
        verbose_name_plural = "Davomat"
        indexes = [
            models.Index(fields=['date', 'status']),
            models.Index(fields=['student', 'date']),
        ]

    def __str__(self):
        return f"{self.student} - {self.date} - {self.get_status_display()}"

    def clean(self):
        """Kuniga faqat 1 marta belgilash tekshirish"""
        existing = Attendance.objects.filter(
            student=self.student,
            date=self.date
        ).exclude(id=self.id)

        if existing.exists():
            raise ValidationError(
                f"⚠️ {self.student.first_name} bugun allaqachon belgilangan!"
            )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    @property
    def status_display(self):
        return dict(self.STATUS_CHOICES).get(self.status)


# ========== DASHBOARD STATISTICS (STATISTIKA CACHE) ==========
class DashboardStats(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE)
    date = models.DateField(auto_now=True)
    total_present = models.IntegerField(default=0)
    total_late = models.IntegerField(default=0)
    total_absent = models.IntegerField(default=0)
    total_marked = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('school', 'date')
        verbose_name = "Dashboard Statistikasi"
        verbose_name_plural = "Dashboard Statistikalar"

    def __str__(self):
        return f"{self.school} - {self.date}"

    @staticmethod
    def update_stats(school, date=None):
        """Statistikani yangilash"""
        if date is None:
            date = timezone.now().date()

        attendance = Attendance.objects.filter(
            class_model__school=school,
            date=date
        )

        stats, _ = DashboardStats.objects.get_or_create(
            school=school,
            date=date
        )

        stats.total_present = attendance.filter(status='present').count()
        stats.total_late = attendance.filter(status='late').count()
        stats.total_absent = attendance.filter(status='absent').count()
        stats.total_marked = attendance.count()
        stats.save()

        return stats


# ========== SIGNAL - STATISTIKANI AVTOMATIK YANGILASH ==========
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=Attendance)
def update_stats_on_attendance(sender, instance, created, **kwargs):
    """Davomat qo'shilganda statistikani yangilash"""
    if created:
        DashboardStats.update_stats(instance.class_model.school, instance.date)