"""Matnlar va tugmalar."""
from aiogram.types import (InlineKeyboardButton as IB, InlineKeyboardMarkup, KeyboardButton as KB,
                           ReplyKeyboardMarkup, ReplyKeyboardRemove)

BTN_TEST = "📝 Test ishlash"
BTN_PROFILE = "👤 Profil"
BTN_RESULTS = "📊 Natijalarim"
BTN_STOP = "⏹ Testni yakunlash"
BTN_CONTACT = "📱 Kontaktni yuborish"

WEEKS = ["Kompyuter va OT", "Qurilmalar, internet, xavfsizlik", "Raqamli savodxonlik", "Internet va bulut",
         "Bulut va Git", "Git va IT yo‘nalishlari", "Kiberxavfsizlik va algoritm", "Dasturlash asoslari",
         "Shartlar va sikllar", "While va kalkulyator", "Baholash va bankomat", "Login va takrorlash"]

# Telegram xabar effektlari (faqat shaxsiy chatda ishlaydi)
EFFECT_PARTY, EFFECT_LIKE, EFFECT_HEART, EFFECT_FIRE = (
    "5046509860389126442", "5107584321108051014", "5159385139981059251", "5104841245755180586")

REMOVE = ReplyKeyboardRemove()


def main_menu():
    return ReplyKeyboardMarkup(keyboard=[[KB(text=BTN_TEST)], [KB(text=BTN_PROFILE), KB(text=BTN_RESULTS)]],
                               resize_keyboard=True, input_field_placeholder="Bo‘limni tanlang")


def test_menu_kb():
    return ReplyKeyboardMarkup(keyboard=[[KB(text=BTN_STOP)]], resize_keyboard=True)


def groups_kb(groups):
    rows = [[KB(text=g) for g in groups[i:i + 2]] for i in range(0, len(groups), 2)]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, one_time_keyboard=True)


def contact_kb():
    return ReplyKeyboardMarkup(keyboard=[[KB(text=BTN_CONTACT, request_contact=True)]], resize_keyboard=True,
                               one_time_keyboard=True)


def modes_kb(has_active=False):
    rows = []
    if has_active:
        rows.append([IB(text="▶️ Boshlangan testni davom ettirish", callback_data="t:resume")])
    rows += [
        [IB(text="🎯 Namunaviy imtihon · 25 savol", callback_data="t:exam")],
        [IB(text="🟢 Oson · 10", callback_data="t:lv:easy"), IB(text="🟡 O‘rta · 10", callback_data="t:lv:medium")],
        [IB(text="🔴 O‘rta+ · 10", callback_data="t:lv:medium_plus")],
        [IB(text="📚 Hafta bo‘yicha · 20 savol", callback_data="t:weeks")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def weeks_kb():
    rows = [[IB(text=f"{w}-hafta", callback_data=f"t:w:{w}") for w in range(i, i + 3)] for i in range(1, 13, 3)]
    rows.append([IB(text="⬅️ Orqaga", callback_data="t:back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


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
