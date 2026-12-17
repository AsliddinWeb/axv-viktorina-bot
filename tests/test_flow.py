"""To'liq oqim sinovi: webhook -> ro'yxat -> test -> javoblar -> natijalar.
Telegram o'rniga soxta sessiya: yuborilgan so'rovlar yoziladi, javoblar o'ylab topiladi."""
import itertools
import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(BOT_TOKEN="123456:TEST-token-ABCDEFGHIJKLMNOPQRSTUVWXYZ", WEBHOOK_SECRET="s3cret",
                  DB_PATH=os.path.join(tempfile.mkdtemp(), "t.db"), GROUPS="Toq 15:00 - 16:20,Toq 16:30-17:50,Juft 15:00 - 16:20,Juft 16:30-17:50",
                  ADMIN_IDS="999", FEEDBACK_DELAY="0", MODE="webhook")

from aiogram.client.session.aiohttp import AiohttpSession  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app, make_bot  # noqa: E402

UID = 555
ids = itertools.count(1)


class FakeSession(AiohttpSession):
    def __init__(self):
        super().__init__()
        self.calls = []
        self.poll_ids = []

    async def make_request(self, bot, method, timeout=None):
        files = {}
        data = {k: self.prepare_value(v, bot=bot, files=files) for k, v in method.model_dump(warnings=False).items()}
        data = {k: v for k, v in data.items() if v}
        name = type(method).__name__
        self.calls.append((name, data))
        if name in ("SetWebhook", "DeleteWebhook", "AnswerCallbackQuery"):
            return True
        if name == "SendMessage" and data.get("message_effect_id") == "BAD":
            raise AssertionError
        msg = {"message_id": next(ids), "date": 0, "chat": {"id": UID, "type": "private"},
               "text": data.get("text", "")}
        if name == "SendPoll":
            opts = json.loads(data["options"])
            self.poll_ids.append(f"poll{next(ids)}")
            msg["poll"] = {"id": self.poll_ids[-1], "question": data["question"], "total_voter_count": 0,
                           "is_closed": False, "is_anonymous": False, "type": "quiz",
                           "allows_multiple_answers": False,
                           "options": [{"text": o["text"], "voter_count": 0} for o in opts]}
        return method.__returning__.model_validate(msg, context={"bot": bot}) if name != "EditMessageReplyMarkup" else True


u = lambda: {"id": UID, "is_bot": False, "first_name": "Vali", "username": "vali"}
upd = itertools.count(1)


def msg(text=None, **extra):
    m = {"message_id": next(ids), "date": 0, "chat": {"id": UID, "type": "private"}, "from": u()}
    if text is not None:
        m["text"] = text
    m.update(extra)
    return {"update_id": next(upd), "message": m}


def cb(data):
    return {"update_id": next(upd), "callback_query": {"id": str(next(ids)), "from": u(), "chat_instance": "x",
            "data": data, "message": {"message_id": 1, "date": 0, "chat": {"id": UID, "type": "private"}, "text": "."}}}


def answer(poll_id, opt):
    return {"update_id": next(upd), "poll_answer": {"poll_id": poll_id, "user": u(), "option_ids": [opt]}}


def test_full_flow():
    s = FakeSession()
    app = create_app(make_bot(s))
    with TestClient(app) as c:
        def post(d):
            r = c.post("/webhook", json=d, headers={"X-Telegram-Bot-Api-Secret-Token": "s3cret"})
            assert r.status_code == 200, r.text
        assert c.post("/webhook", json=msg("/start")).status_code == 403  # sirsiz kirish yopiq
        assert s.calls[0][0] == "SetWebhook" and s.calls[0][1]["url"] == "https://axvbot.neonsoft.uz/webhook"
        assert json.loads(s.calls[0][1]["allowed_updates"]) == ["message", "callback_query", "poll_answer"]
        last = lambda: s.calls[-1][1].get("text", "")
        post(msg("/start")); assert "Guruhingizni" in last()
        kbg = [b["text"] for row in json.loads(s.calls[-1][1]["reply_markup"])["keyboard"] for b in row]
        assert kbg == ["Toq 15:00 - 16:20", "Toq 16:30-17:50", "Juft 15:00 - 16:20", "Juft 16:30-17:50", "Boshqa"], kbg
        post(msg("3-guruh")); assert "tugmalardan" in last()
        post(msg("Toq 15:00 - 16:20")); assert "Ism va familiyangizni" in last()
        post(msg("vali")); assert "bo‘sh joy" in last()
        post(msg("aliyev vali")); assert "Kontaktni" in last() or "telefon" in last()
        post(msg(contact={"phone_number": "998901234567", "first_name": "X", "user_id": 777}))
        assert "o‘zingizning" in last()
        post(msg(contact={"phone_number": "998901234567", "first_name": "Vali", "user_id": UID}))
        assert "ro‘yxatdan o‘tdingiz" in last() and "Aliyev Vali" in last()
        kb = json.loads(s.calls[-1][1]["reply_markup"])["keyboard"]
        assert [[b["text"] for b in r] for r in kb] == [["📝 Test ishlash"], ["👤 Profil", "📊 Natijalarim"], ["🏆 Reyting"]]

        n0 = len(s.calls)
        post(msg("📝 Test ishlash"))  # menyusiz, darhol namunaviy aralash test
        polls = [d for n, d in s.calls[n0:] if n == "SendPoll"]
        assert len(polls) == 1
        p = polls[0]
        # parse_mode yuborilmasligi kerak (savollarda < > belgilar bor)
        assert "question_parse_mode" not in p and "parse_mode" not in json.dumps(json.loads(p["options"]))
        assert p["type"] == "quiz" and p["is_anonymous"] == "false" and p["question"].startswith("1/25 · ")
        assert any(x in p["question"] for x in ("(easy)", "(medium)", "(medium_plus)"))
        rnd = random.Random(1)
        right = 0
        for i in range(25):
            name, p = [(n, d) for n, d in s.calls if n == "SendPoll"][-1]
            assert p["question"].startswith(f"{i + 1}/25 ·"), p["question"]
            assert len(p["question"]) <= 300 and all(len(o["text"]) <= 100 for o in json.loads(p["options"]))
            pid = s.poll_ids[-1]
            opt = int(p["correct_option_id"]) if rnd.random() < .7 else (int(p["correct_option_id"]) + 1) % 4
            right += opt == int(p["correct_option_id"])
            n0 = len(s.calls)
            post(answer(pid, opt))
            fb = [d["text"] for n, d in s.calls[n0:] if n == "SendMessage"][0]
            assert fb.startswith("✅") == (opt == int(p["correct_option_id"])), fb
            post(answer(pid, opt))  # takroriy javob e'tiborga olinmaydi
        texts = [d.get("text", "") for n, d in s.calls if n == "SendMessage"]
        res = texts[-1]
        assert f"{right} / 25" in res and f"Ball: <b>{right * 3} / 75" in res, res
        assert any(d.get("message_effect_id") for n, d in s.calls if n == "SendMessage")
        assert sum(n == "SendPoll" for n, _ in s.calls) == 25

        # yangi test: savollar yana 25 ta, aralash darajalar; 1 ta javobdan keyin davom ettirish
        post(msg("📝 Test ishlash"))
        p = [d for n, d in s.calls if n == "SendPoll"][-1]
        assert p["question"].startswith("1/25 ·"), p["question"]
        post(answer(_poll_ids(s)[-1], 0))
        post(msg("📝 Test ishlash")); assert "Davom ettirish" in s.calls[-1][1]["reply_markup"]
        post(cb("t:resume")); assert [n for n, _ in s.calls][-1] == "SendPoll"
        assert s.calls[-1][1]["question"].startswith("2/25 ·")
        post(msg("⏹ Testni yakunlash")); assert "to‘xtatildi" in last()

        post(msg("📊 Natijalarim")); r = last()
        assert "Natijalarim" in r and "Testlar: <b>2</b>" in r and "Darajalar" in r, r
        post(msg("🏆 Reyting")); r = last()
        assert "🥇 <b>Aliyev Vali</b> · Toq 15:00 - 16:20" in r and "1 ta test" in r and f"{right * 3}/75 ball" in r, r
        assert "1-o‘rindasiz" in r, r
        post(msg("👤 Profil")); r = last()
        assert "Aliyev Vali" in r and "Toq 15:00 - 16:20" in r and "+998901234567" in r
        post(msg("/stat")); assert "Pastdagi menyudan" in last()  # admin emas
        assert c.get("/").json()["questions"] > 500


def _poll_ids(s):
    return s.poll_ids
