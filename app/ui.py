"""Matnlar va tugmalar."""
from aiogram.types import (InlineKeyboardButton as IB, InlineKeyboardMarkup, KeyboardButton as KB,
                           ReplyKeyboardMarkup, ReplyKeyboardRemove)

BTN_TEST = "📝 Test ishlash"
BTN_PROFILE = "👤 Profil"
BTN_RESULTS = "📊 Natijalarim"
BTN_RATING = "🏆 Reyting"
BTN_STOP = "⏹ Testni yakunlash"
BTN_CONTACT = "📱 Kontaktni yuborish"

# Telegram xabar effektlari (faqat shaxsiy chatda ishlaydi)
EFFECT_PARTY, EFFECT_LIKE, EFFECT_HEART, EFFECT_FIRE = (
    "5046509860389126442", "5107584321108051014", "5159385139981059251", "5104841245755180586")

REMOVE = ReplyKeyboardRemove()


def main_menu():
    return ReplyKeyboardMarkup(keyboard=[[KB(text=BTN_TEST)], [KB(text=BTN_PROFILE), KB(text=BTN_RESULTS)],
                                         [KB(text=BTN_RATING)]],
                               resize_keyboard=True, input_field_placeholder="Bo‘limni tanlang")


def test_menu_kb():
    return ReplyKeyboardMarkup(keyboard=[[KB(text=BTN_STOP)]], resize_keyboard=True)


def groups_kb(groups):
    rows = [[KB(text=g) for g in groups[i:i + 2]] for i in range(0, len(groups), 2)]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, one_time_keyboard=True)


def contact_kb():
    return ReplyKeyboardMarkup(keyboard=[[KB(text=BTN_CONTACT, request_contact=True)]], resize_keyboard=True,
                               one_time_keyboard=True)


def resume_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [IB(text="▶️ Davom ettirish", callback_data="t:resume")],
        [IB(text="🔄 Yangi test boshlash", callback_data="t:new")]])


def profile_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[IB(text="✏️ Ma’lumotlarni yangilash", callback_data="p:edit")]])


def grade(pct: float) -> str:
    if pct >= 86:
        return "A’lo (5)"
    if pct >= 71:
        return "Yaxshi (4)"
    if pct >= 56:
        return "Qoniqarli (3)"
    return "Qoniqarsiz (2)"


def bar(pct: float, n=10) -> str:
    k = round(pct / 100 * n)
    return "▰" * k + "▱" * (n - k)
