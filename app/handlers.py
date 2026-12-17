"""Bot mantiqi: ro'yxatdan o'tish, menyu, quiz-test, natijalar."""
from __future__ import annotations

import asyncio
import csv
import html
import io
import json
import re
import time
from datetime import datetime, timedelta, timezone

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (BufferedInputFile, CallbackQuery, InputPollOption, Message, PollAnswer)

from . import config, ui
from .bank import ORDER, LEVELS, Bank, level_label
from .db import DB

router = Router()
TZ = timezone(timedelta(hours=5))  # Toshkent
NAME_RE = re.compile(r"^[A-Za-zА-Яа-яЁёЎўҚқҒғҲҳ‘’ʻʼ'`\-]{2,}( [A-Za-zА-Яа-яЁёЎўҚқҒғҲҳ‘’ʻʼ'`\-]{2,}){1,3}$")
MODE_TITLES = {"exam": "🎯 Namunaviy imtihon", "easy": "🟢 Oson daraja", "medium": "🟡 O‘rta daraja",
               "medium_plus": "🔴 O‘rta+ daraja"}


class Reg(StatesGroup):
    group = State()
    name = State()
    phone = State()


def deps(bot: Bot):
    return bot.db, bot.bank  # main.py da biriktiriladi


esc = html.escape


# ============================================================ ro'yxatdan o'tish
@router.message(CommandStart())
async def start(m: Message, state: FSMContext, bot: Bot):
    db, _ = deps(bot)
    await state.clear()
    user = await db.get_user(m.from_user.id)
    if user:
        await m.answer(f"Xush kelibsiz, <b>{esc(user['full_name'])}</b>! 👋\n"
                       "Test ishlab, imtihonga tayyorlaning.", reply_markup=ui.main_menu())
        return
    await m.answer("Assalomu alaykum! 👋\n<b>8-sinf Computer Science Foundation</b> bo‘yicha mustaqil "
                   "tayyorlanish botiga xush kelibsiz.\n\nRo‘yxatdan o‘tamiz. <b>1/3.</b> Guruhingizni tanlang:",
                   reply_markup=ui.groups_kb(config.GROUPS))
    await state.set_state(Reg.group)


@router.message(Reg.group)
async def reg_group(m: Message, state: FSMContext):
    if (m.text or "").strip() not in config.GROUPS:
        await m.answer("Iltimos, guruhni pastdagi tugmalardan tanlang 👇", reply_markup=ui.groups_kb(config.GROUPS))
        return
    await state.update_data(group=m.text.strip())
    await state.set_state(Reg.name)
    await m.answer("<b>2/3.</b> Ism va familiyangizni yozing.\nMasalan: <i>Aliyev Vali</i>", reply_markup=ui.REMOVE)


@router.message(Reg.name)
async def reg_name(m: Message, state: FSMContext):
    name = re.sub(r"\s+", " ", (m.text or "").strip())
    if not NAME_RE.match(name) or len(name) > 60:
        await m.answer("Ism va familiyani harflar bilan, bo‘sh joy qoldirib yozing.\nMasalan: <i>Aliyev Vali</i>")
        return
    await state.update_data(name=" ".join(w[:1].upper() + w[1:] for w in name.split()))
    await state.set_state(Reg.phone)
    await m.answer("<b>3/3.</b> Pastdagi tugmani bosib, telefon raqamingizni yuboring 👇", reply_markup=ui.contact_kb())


@router.message(Reg.phone, F.contact)
async def reg_phone(m: Message, state: FSMContext, bot: Bot):
    db, _ = deps(bot)
    if m.contact.user_id != m.from_user.id:
        await m.answer("Iltimos, <b>o‘zingizning</b> kontaktingizni tugma orqali yuboring.", reply_markup=ui.contact_kb())
        return
    d = await state.get_data()
    phone = m.contact.phone_number if m.contact.phone_number.startswith("+") else "+" + m.contact.phone_number
    await db.save_user(m.from_user.id, d["name"], d["group"], phone, m.from_user.username)
    await state.clear()
    await m.answer("🎉")
    await m.answer(f"Tayyor, <b>{esc(d['name'])}</b>! Siz ro‘yxatdan o‘tdingiz.\n\n"
                   "📝 <b>Test ishlash</b> — yakuniy imtihon namunasidek aralash 25 savol (🟢 Oson, 🟡 O‘rta, 🔴 O‘rta+).\n"
                   "📊 <b>Natijalarim</b> — qaysi mavzuni takrorlash kerakligini ko‘rsatadi.",
                   reply_markup=ui.main_menu())


@router.message(Reg.phone)
async def reg_phone_text(m: Message):
    await m.answer("Raqamni yozmang — pastdagi <b>📱 Kontaktni yuborish</b> tugmasini bosing.", reply_markup=ui.contact_kb())


async def require_user(m: Message, state: FSMContext, bot: Bot):
    db, _ = deps(bot)
    user = await db.get_user(m.from_user.id)
    if not user:
        await start(m, state, bot)
    return user


# ============================================================ menyu
@router.message(F.text == ui.BTN_TEST)
async def menu_test(m: Message, state: FSMContext, bot: Bot):
    if not await require_user(m, state, bot):
        return
    db, _ = deps(bot)
    a = await db.active_attempt(m.from_user.id)
    if a and a["answered"] > 0:
        await m.answer(f"Sizda tugallanmagan test bor: {a['answered']}/{a['total']} savol bajarilgan.",
                       reply_markup=ui.resume_kb())
        return
    await start_exam(bot, m.from_user.id)


@router.callback_query(F.data.in_({"t:resume", "t:new"}))
async def cb_test(c: CallbackQuery, bot: Bot):
    db, _ = deps(bot)
    uid = c.from_user.id
    if not await db.get_user(uid):
        await c.answer("Avval /start bosib ro‘yxatdan o‘ting", show_alert=True)
        return
    await c.answer()
    try:
        await c.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    a = await db.active_attempt(uid)
    if c.data == "t:resume" and a:
        await c.message.answer(f"▶️ Davom etamiz: {a['answered']}/{a['total']} savol bajarilgan.",
                               reply_markup=ui.test_menu_kb())
        await ask(bot, a["id"], a["answered"], uid)
        return
    await start_exam(bot, uid)


async def start_exam(bot: Bot, uid: int):
    """Namunaviy imtihon tartibida aralash test: 25 savol, turli mavzu va darajalar."""
    db, bank = deps(bot)
    qs = bank.exam()
    await db.cancel_active(uid)
    aid = await db.create_attempt(uid, "exam", MODE_TITLES["exam"], qs, 3)
    lv = {k: sum(q.level == k for q in qs) for k in ORDER}
    await bot.send_message(
        uid, f"<b>{MODE_TITLES['exam']}</b> 🍀\n{len(qs)} ta savol, har biri 3 ball (jami 75): " +
        " · ".join(f"{LEVELS[k][0]} {v}" for k, v in lv.items() if v) +
        "\n\nSavollar har safar yangidan tanlanadi. Variantni tanlang — to‘g‘ri yoki xato ekanini darhol "
        "ko‘rasiz, keyin izoh 💡 chiqadi.", reply_markup=ui.test_menu_kb())
    await ask(bot, aid, 0, uid)


def poll_text(idx, total, level, topic, q):
    head = f"{idx + 1}/{total} · {level_label(level)}"
    full = f"{head}\n📘 {topic}\n\n{q}" if topic else f"{head}\n\n{q}"
    if len(full) > 300:
        full = f"{head}\n\n{q}"
    return full[:300]


async def ask(bot: Bot, aid: int, idx: int, chat_id: int):
    db, _ = deps(bot)
    a = await db.attempt(aid)
    it = await db.item(aid, idx)
    opts = json.loads(it["options"])
    msg = await bot.send_poll(
        chat_id=chat_id, question=poll_text(idx, a["total"], it["level"], it["topic"], it["q"]),
        question_parse_mode=None,
        options=[InputPollOption(text=o, text_parse_mode=None) for o in opts],
        type="quiz", correct_option_id=it["correct"], is_anonymous=False, protect_content=True,
        explanation=(it["explanation"] or None), explanation_parse_mode=None)
    await db.set_poll(aid, idx, msg.poll.id)


@router.poll_answer()
async def on_answer(pa: PollAnswer, bot: Bot):
    db, _ = deps(bot)
    it = await db.item_by_poll(pa.poll_id)
    if not it or not pa.option_ids:
        return
    a = await db.attempt(it["attempt_id"])
    if not a or a["status"] != "active" or a["user_id"] != pa.user.id:
        return
    chosen = pa.option_ids[0]
    ok = chosen == it["correct"]
    if not await db.answer(a["id"], it["idx"], chosen, ok):
        return
    a = await db.attempt(a["id"])
    uid = pa.user.id
    if ok:
        await bot.send_message(uid, f"✅ <b>To‘g‘ri!</b>  Hisob: {a['correct']}/{a['answered']}")
    else:
        right = json.loads(it["options"])[it["correct"]]
        await bot.send_message(uid, f"❌ <b>Xato.</b> To‘g‘ri javob: <b>{esc(right)}</b>\nHisob: {a['correct']}/{a['answered']}")
    if a["answered"] >= a["total"]:
        await finish(bot, a["id"], uid)
        return
    await asyncio.sleep(config.FEEDBACK_DELAY)
    await ask(bot, a["id"], it["idx"] + 1, uid)


@router.message(F.text == ui.BTN_STOP)
async def stop_test(m: Message, bot: Bot):
    db, _ = deps(bot)
    a = await db.active_attempt(m.from_user.id)
    if not a:
        await m.answer("Faol test yo‘q.", reply_markup=ui.main_menu())
        return
    if a["answered"] == 0:
        await db.finish(a["id"], "cancelled")
        await m.answer("Test bekor qilindi.", reply_markup=ui.main_menu())
        return
    await finish(bot, a["id"], m.from_user.id, stopped=True)


async def finish(bot: Bot, aid: int, uid: int, stopped=False):
    db, _ = deps(bot)
    await db.finish(aid, "stopped" if stopped else "finished")
    a = await db.attempt(aid)
    pct = 100 * a["correct"] / a["total"]
    st = await db.level_stats(aid=aid)
    lines = [f"🏁 <b>{'Test to‘xtatildi' if stopped else 'Test yakunlandi'}</b>", esc(a["title"]), "",
             f"To‘g‘ri javoblar: <b>{a['correct']} / {a['total']}</b>" +
             (f" ({a['answered']} tasiga javob berildi)" if stopped else ""),
             f"{ui.bar(pct)} <b>{pct:.0f}%</b>"]
    if a["mode"] == "exam":
        lines.append(f"Ball: <b>{a['correct'] * 3} / 75</b> (nazariy qism)")
    lines.append(f"Baho: <b>{ui.grade(pct)}</b>")
    if st:
        lines += ["", "<b>Darajalar bo‘yicha:</b>"] + [
            f"{LEVELS[k][0]} {LEVELS[k][1]}: {st[k][0]}/{st[k][1]}" for k in ORDER if k in st]
    wrong = await db.all("SELECT topic FROM items WHERE attempt_id=? AND is_correct=0 AND topic!='' GROUP BY topic", aid)
    if wrong:
        lines += ["", "📌 <b>Takrorlang:</b>"] + [f"• {esc(r['topic'])}" for r in wrong[:5]]
    emoji, effect = (("🏆", ui.EFFECT_PARTY) if pct >= 86 else ("🎉", ui.EFFECT_LIKE) if pct >= 71
                     else ("👏", ui.EFFECT_FIRE) if pct >= 56 else ("💪", ui.EFFECT_HEART))
    if pct < 56:
        lines += ["", "Xafa bo‘lmang — xatolar ustida ishlab, yana urinib ko‘ring! 💪"]
    await bot.send_message(uid, emoji)  # yakka emoji Telegramda animatsiya bilan chiqadi
    text = "\n".join(lines)
    try:
        await bot.send_message(uid, text, reply_markup=ui.main_menu(), message_effect_id=effect)
    except TelegramBadRequest:
        await bot.send_message(uid, text, reply_markup=ui.main_menu())


# ============================================================ profil va natijalar
def fmt_dt(ts):
    return datetime.fromtimestamp(ts, TZ).strftime("%d.%m.%Y %H:%M")


@router.message(F.text == ui.BTN_PROFILE)
async def profile(m: Message, state: FSMContext, bot: Bot):
    user = await require_user(m, state, bot)
    if not user:
        return
    db, _ = deps(bot)
    s = await db.summary(m.from_user.id)
    await m.answer(f"👤 <b>Profil</b>\n\n"
                   f"Ism familiya: <b>{esc(user['full_name'])}</b>\n"
                   f"Guruh: <b>{esc(user['grp'])}</b>\n"
                   f"Telefon: <b>{esc(user['phone'])}</b>\n"
                   f"Ro‘yxatdan o‘tgan: {fmt_dt(user['created_at'])}\n"
                   f"Ishlangan testlar: <b>{s['n']}</b>", reply_markup=ui.profile_kb())


@router.callback_query(F.data == "p:edit")
async def profile_edit(c: CallbackQuery, state: FSMContext):
    await state.set_state(Reg.group)
    await c.message.answer("Ma’lumotlarni yangilaymiz. <b>1/3.</b> Guruhingizni tanlang:",
                           reply_markup=ui.groups_kb(config.GROUPS))
    await c.answer()


@router.message(F.text == ui.BTN_RESULTS)
async def results(m: Message, state: FSMContext, bot: Bot):
    if not await require_user(m, state, bot):
        return
    db, _ = deps(bot)
    uid = m.from_user.id
    s = await db.summary(uid)
    if not s["n"]:
        await m.answer("Hali test ishlamadingiz. <b>📝 Test ishlash</b> tugmasini bosing!", reply_markup=ui.main_menu())
        return
    lines = ["📊 <b>Natijalarim</b>", "",
             f"Testlar: <b>{s['n']}</b> · O‘rtacha: <b>{s['avg']:.0f}%</b> · Eng yaxshi: <b>{s['best']:.0f}%</b>", "",
             "<b>Darajalar bo‘yicha aniqlik:</b>"]
    st = await db.level_stats(uid=uid)
    for k in ORDER:
        if k in st:
            ok, n = st[k]
            lines.append(f"{LEVELS[k][0]} {LEVELS[k][1]}: {ok}/{n}  {ui.bar(100 * ok / n, 8)} {100 * ok / n:.0f}%")
    weak = await db.weak_topics(uid)
    if weak:
        lines += ["", "📌 <b>Ko‘proq xato qilgan mavzular:</b>"] + [
            f"• {esc(r['topic'])} — {r['bad']}/{r['n']} xato" for r in weak]
    lines += ["", "<b>Oxirgi testlar:</b>"]
    for a in await db.history(uid):
        pct = 100 * a["correct"] / a["total"]
        lines.append(f"{fmt_dt(a['started_at'])} · {esc(a['title'])} · {a['correct']}/{a['total']} ({pct:.0f}%)")
    await m.answer("\n".join(lines), reply_markup=ui.main_menu())


@router.message(F.text == ui.BTN_RATING)
async def rating(m: Message, state: FSMContext, bot: Bot):
    if not await require_user(m, state, bot):
        return
    db, _ = deps(bot)
    rows = await db.rating()
    if not rows:
        await m.answer("🏆 Reyting hali bo‘sh. Birinchi bo‘lib testni oxirigacha ishlang!", reply_markup=ui.main_menu())
        return
    medal = {1: "🥇", 2: "🥈", 3: "🥉"}
    lines = ["🏆 <b>Reyting</b> — eng ko‘p test ishlaganlar", "<i>Faqat oxirigacha ishlangan testlar hisoblanadi</i>", ""]
    me = None
    for i, r in enumerate(rows, 1):
        if r["id"] == m.from_user.id:
            me = (i, r)
        if i <= 20:
            name = f"<b>{esc(r['full_name'])}</b>" if r["id"] == m.from_user.id else esc(r["full_name"])
            lines.append(f"{medal.get(i, f'{i}.')} {name} · {esc(r['grp'])}\n"
                         f"      📝 {r['n']} ta test · o‘rtacha {r['avg']:.0f}% · eng yaxshi {r['best_pts']}/{r['max_pts']} ball")
    lines.append("")
    if me:
        i, r = me
        lines.append(f"📍 Siz <b>{i}-o‘rindasiz</b> ({len(rows)} o‘quvchidan): {r['n']} ta test, o‘rtacha {r['avg']:.0f}%")
    else:
        lines.append("📍 Siz hali reytingda yo‘qsiz — testni oxirigacha ishlang!")
    await m.answer("\n".join(lines), reply_markup=ui.main_menu())


# ============================================================ o'qituvchi (admin)
def is_admin(m: Message):
    return m.from_user.id in config.ADMIN_IDS


@router.message(Command("stat"), is_admin)
async def admin_stat(m: Message, bot: Bot):
    db, _ = deps(bot)
    rows = await db.all("""SELECT u.grp, COUNT(DISTINCT u.id) users, COUNT(a.id) tests,
        AVG(CASE WHEN a.answered>0 THEN 100.0*a.correct/a.total END) avg FROM users u
        LEFT JOIN attempts a ON a.user_id=u.id AND a.status IN ('finished','stopped') GROUP BY u.grp""")
    text = ["📈 <b>Statistika</b>"] + [f"{esc(r['grp'])}: {r['users']} o‘quvchi, {r['tests']} test, o‘rtacha "
                                      f"{(r['avg'] or 0):.0f}%" for r in rows]
    await m.answer("\n".join(text) + "\n\n/export — natijalarni CSV faylda olish")


@router.message(Command("export"), is_admin)
async def admin_export(m: Message, bot: Bot):
    db, _ = deps(bot)
    rows = await db.all("""SELECT u.grp, u.full_name, u.phone, a.title, a.correct, a.total, a.status, a.started_at
        FROM attempts a JOIN users u ON u.id=a.user_id WHERE a.status IN ('finished','stopped') ORDER BY u.grp, u.full_name, a.id""")
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Guruh", "Ism familiya", "Telefon", "Test", "To‘g‘ri", "Jami", "Foiz", "Holat", "Sana"])
    for r in rows:
        w.writerow([r["grp"], r["full_name"], r["phone"], r["title"], r["correct"], r["total"],
                    round(100 * r["correct"] / r["total"]), r["status"], fmt_dt(r["started_at"])])
    data = ("﻿" + buf.getvalue()).encode("utf-8")
    await m.answer_document(BufferedInputFile(data, f"natijalar_{int(time.time())}.csv"),
                            caption=f"{len(rows)} ta natija")


# ============================================================ boshqa xabarlar
@router.message(StateFilter(None))
async def fallback(m: Message, state: FSMContext, bot: Bot):
    if not await require_user(m, state, bot):
        return
    db, _ = deps(bot)
    if await db.active_attempt(m.from_user.id):
        await m.answer("Test davom etmoqda: savoldagi variantlardan birini tanlang. "
                       "Tugatish uchun <b>⏹ Testni yakunlash</b>.", reply_markup=ui.test_menu_kb())
    else:
        await m.answer("Pastdagi menyudan tanlang 👇", reply_markup=ui.main_menu())
