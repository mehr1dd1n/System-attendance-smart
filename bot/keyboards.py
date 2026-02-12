from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton


# ========== SINF TANLASH TUGMALARI ==========
def get_classes_keyboard(classes):
    """Sinflarni tugma ko'rinishida"""
    buttons = []

    for cls in classes:
        buttons.append([
            InlineKeyboardButton(
                text=f"📚 {cls.grade}-{cls.section}",
                callback_data=f"class_{cls.id}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ========== O'QUVCHILAR RO'YXATI ==========
def get_students_keyboard(students, class_id):
    """O'quvchilar ro'yxati (har biri uchun 3 ta tugma)"""
    keyboard = []

    for student in students:
        keyboard.append([
            InlineKeyboardButton(
                text=f"✅ Keldi",
                callback_data=f"mark_present_{student.id}_{class_id}"
            ),
            InlineKeyboardButton(
                text=f"⏰ Kech",
                callback_data=f"mark_late_{student.id}_{class_id}"
            ),
            InlineKeyboardButton(
                text=f"❌ Kelmadi",
                callback_data=f"mark_absent_{student.id}_{class_id}"
            ),
        ])

    # Pastda tugmalar
    keyboard.append([
        InlineKeyboardButton(text="➕ O'quvchi qo'shish", callback_data=f"add_student_{class_id}"),
        InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_classes")
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# ========== TASDIQLASH ==========
def get_confirm_keyboard():
    """Ha/Yo'q tugmalari"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Saqlash", callback_data="confirm_save"),
                InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_add"),
            ]
        ]
    )


# ========== ASOSIY MENYUSI ==========
def get_main_menu():
    """Asosiy menu tugmalari"""
    keyboard = [
        [KeyboardButton(text="📚 Sinf tanlash")],
        [KeyboardButton(text="📊 Statistika"), KeyboardButton(text="⚙️ Sozlamalar")],
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)


# ========== ORQAGA TUGMASI ==========
def get_back_button():
    """Orqaga tugmasi"""
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_classes")]]
    )