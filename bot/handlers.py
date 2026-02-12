from aiogram import types, Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime
from bot.keyboards import *
from asgiref.sync import sync_to_async
import os
import django

# Django setup
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from attendance.models import Teacher, ClassModel, Student, Attendance

router = Router()

# ========== FSM STATES ==========
class AttendanceStates(StatesGroup):
    select_class = State()
    select_student = State()
    mark_attendance = State()


class AddStudentStates(StatesGroup):
    choosing_class = State()
    waiting_for_first_name = State()
    waiting_for_last_name = State()
    confirm_student = State()


# ========== START COMMAND ==========
@router.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    """Bot boshlanishi"""
    teacher_id = message.from_user.id

    try:
        teacher = await sync_to_async(Teacher.objects.get)(telegram_id=teacher_id)
        school = teacher.school

        await message.answer(
            f"🎓 Xush kelibsiz, {teacher.user.first_name}!\n\n"
            f"🏫 Maktab: {school.name}\n\n"
            "Davomat olish uchun sinfni tanlang:",
            reply_markup=get_classes_keyboard(await sync_to_async(list)(school.classes.all()))
        )
        await state.set_state(AttendanceStates.select_class)
    except Teacher.DoesNotExist:
        await message.answer(
            "❌ Siz tizimdagi o'qituvchilar ro'yxatida topilmadingiz.\n"
            "Admin bilan bog'laning."
        )


# ========== SINF TANLASH ==========
@router.callback_query(AttendanceStates.select_class, F.data.startswith("class_"))
async def choose_class(query: types.CallbackQuery, state: FSMContext):
    """Sinf tanlash callback"""
    class_id = int(query.data.split('_')[1])

    try:
        class_obj = await sync_to_async(ClassModel.objects.get)(id=class_id)
        await state.update_data(class_id=class_id, class_obj=class_obj)

        students = await sync_to_async(list)(class_obj.students.filter(is_active=True))
        if not students:
            await query.message.edit_text(
                f"📚 **{class_obj}**\n\n"
                "⚠️ Bu sinf hozircha bo'sh.\n\n"
                "O'quvchi qo'shing yoki boshqa sinfni tanlang.",
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [InlineKeyboardButton(
                            text="➕ O'quvchi qo'shish",
                            callback_data=f"add_student_{class_id}"
                        )],
                        [InlineKeyboardButton(
                            text="⬅️ Orqaga",
                            callback_data="back_to_classes"
                        )],
                    ]
                ),
                parse_mode="Markdown"
            )
        else:
            await show_students(query, class_obj)

        await state.set_state(AttendanceStates.select_student)

    except ClassModel.DoesNotExist:
        await query.answer("❌ Sinf topilmadi!", show_alert=True)


# ========== O'QUVCHILAR RO'YXATINI KO'RSATISH ==========
async def show_students(query: types.CallbackQuery, class_obj):
    students = await sync_to_async(list)(class_obj.students.filter(is_active=True))
    today = datetime.now().date()

    text = f"📚 **{class_obj} — O'quvchilar**\n\n"

    for student in students:
        today_attendance = await sync_to_async(lambda s: Attendance.objects.filter(student=s, date=today).first())(student)

        if today_attendance:
            emoji = {
                'present': '✅',
                'late': '⏰',
                'absent': '❌',
            }.get(today_attendance.status, '❓')

            status_uz = {
                'present': 'Keldi',
                'late': 'Kech keldi',
                'absent': 'Kelmadi',
            }.get(today_attendance.status, 'Noma\'lum')

            text += f"{emoji} {student.first_name} {student.last_name} — {status_uz}\n"
        else:
            text += f"❓ {student.first_name} {student.last_name} — Belgilanmagan\n"

    text += "\n🔴 **QIZIL STATUSGA O'TGANLAR (3+ kech qolgan):**\n"
    red_students = [s for s in students if s.status_badge == 'RED']
    if red_students:
        for student in red_students:
            text += f"⚠️ {student.full_name} ({student.late_count_this_month} marta kech)\n"
    else:
        text += "✅ Hech kim qizil statusga o'tmagan\n"

    keyboard = []
    for student in students:
        keyboard.append([
            InlineKeyboardButton(text=f"✅ {student.first_name}", callback_data=f"mark_present_{student.id}"),
            InlineKeyboardButton(text="⏰", callback_data=f"mark_late_{student.id}"),
            InlineKeyboardButton(text="❌", callback_data=f"mark_absent_{student.id}"),
        ])
    keyboard.append([
        InlineKeyboardButton(text="➕ O'quvchi qo'shish", callback_data=f"add_student_{class_obj.id}"),
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_classes"),
    ])

    await query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
        parse_mode="Markdown"
    )


# ========== DAVOMAT BELGILASH ==========
@router.callback_query(F.data.startswith("mark_"))
async def mark_attendance(query: types.CallbackQuery, state: FSMContext):
    parts = query.data.split('_')
    status_map = {'present': 'present', 'late': 'late', 'absent': 'absent'}
    status = status_map[parts[1]]
    student_id = int(parts[2])

    try:
        student = await sync_to_async(Student.objects.get)(id=student_id)
        teacher = await sync_to_async(Teacher.objects.get)(telegram_id=query.from_user.id)
        today = datetime.now().date()

        attendance, created = await sync_to_async(Attendance.objects.update_or_create)(
            student=student,
            date=today,
            defaults={
                'teacher': teacher,
                'class_model': student.class_model,
                'status': status,
            }
        )

        status_emoji = {'present': '✅', 'late': '⏰', 'absent': '❌'}[status]
        status_uz = {'present': 'Keldi', 'late': 'Kech keldi', 'absent': 'Kelmadi'}[status]

        response_text = f"{status_emoji} {student.first_name} {student.last_name} — {status_uz} sifatida belgilandi"

        if student.late_count_this_month >= 3:
            response_text += f"\n\n⚠️ **OGOHLANTIRISH:**\n{student.first_name} bu oyda {student.late_count_this_month} marta kech qolgan!\n🔴 QIZIL STATUSGA O'TGAN"

        await query.answer(response_text, show_alert=True)

        data = await state.get_data()
        class_obj = data.get('class_obj')
        if class_obj:
            await show_students(query, class_obj)

    except Student.DoesNotExist:
        await query.answer("❌ O'quvchi topilmadi!", show_alert=True)
    except Teacher.DoesNotExist:
        await query.answer("❌ Siz sistemada ro'yxatga olinmagansiz!", show_alert=True)


# ========== O'QUVCHI QO'SHISH ==========
@router.callback_query(F.data.startswith("add_student_"))
async def add_student_start(query: types.CallbackQuery, state: FSMContext):
    class_id = int(query.data.split('_')[2])
    await state.update_data(class_id=class_id)
    await query.message.edit_text("📝 O'quvchi ismini kiriting:")
    await state.set_state(AddStudentStates.waiting_for_first_name)


@router.message(AddStudentStates.waiting_for_first_name)
async def receive_first_name(message: types.Message, state: FSMContext):
    await state.update_data(first_name=message.text)
    await message.answer("👤 O'quvchi familiyasini kiriting:")
    await state.set_state(AddStudentStates.waiting_for_last_name)


@router.message(AddStudentStates.waiting_for_last_name)
async def receive_last_name(message: types.Message, state: FSMContext):
    data = await state.get_data()
    first_name = data['first_name']
    last_name = message.text
    class_id = data['class_id']

    class_obj = await sync_to_async(ClassModel.objects.get)(id=class_id)

    text = (
        f"📋 **Tasdiqlaysizmi?**\n\n"
        f"✏️ Ism: {first_name}\n"
        f"✏️ Familiya: {last_name}\n"
        f"📚 Sinf: {class_obj}\n"
    )

    await message.answer(text, reply_markup=get_confirm_keyboard(), parse_mode="Markdown")
    await state.update_data(last_name=last_name)
    await state.set_state(AddStudentStates.confirm_student)


@router.callback_query(AddStudentStates.confirm_student)
async def confirm_student(query: types.CallbackQuery, state: FSMContext):
    if query.data == "confirm_save":
        data = await state.get_data()
        try:
            class_obj = await sync_to_async(ClassModel.objects.get)(id=data['class_id'])
            student = await sync_to_async(Student.objects.create)(
                class_model=class_obj,
                first_name=data['first_name'],
                last_name=data['last_name'],
            )

            await query.message.edit_text(
                f"✅ **Saqlandi!**\n\n"
                f"O'quvchi: {student.first_name} {student.last_name}\n"
                f"Sinf: {class_obj}\n\n"
                "Davomat olish ro'yxatiga qo'shildi.",
                parse_mode="Markdown"
            )

            await show_students(query, class_obj)

        except Exception as e:
            await query.answer(f"❌ Xatolik: {str(e)}", show_alert=True)

    elif query.data == "cancel_add":
        await query.message.edit_text("❌ Bekor qilindi.")

    await state.clear()


# ========== ORQAGA ==========
@router.callback_query(F.data == "back_to_classes")
async def back_to_classes(query: types.CallbackQuery, state: FSMContext):
    teacher = await sync_to_async(Teacher.objects.get)(telegram_id=query.from_user.id)
    school = teacher.school
    await query.message.edit_text(
        "📚 Sinfni tanlang:",
        reply_markup=get_classes_keyboard(await sync_to_async(list)(school.classes.all()))
    )
    await state.set_state(AttendanceStates.select_class)
