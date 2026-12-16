import os


def _list(name, default=""):
    return [x.strip() for x in os.getenv(name, default).split(",") if x.strip()]


BOT_TOKEN = os.getenv("BOT_TOKEN", "")
MODE = os.getenv("MODE", "webhook")  # webhook | polling
BASE_URL = os.getenv("BASE_URL", "https://axvbot.neonsoft.uz").rstrip("/")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/webhook")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
DB_PATH = os.getenv("DB_PATH", "/data/bot.db")
QUESTIONS_PATH = os.getenv("QUESTIONS_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "questions.json"))
GROUPS = _list("GROUPS", "Toq 15:00 - 16:20,Toq 16:30-17:50,Juft 15:00 - 16:20,Juft 16:30-17:50")
GROUP_OTHER = "Boshqa"
if GROUP_OTHER not in GROUPS:  # har doim oxirida "Boshqa" tugmasi bo'ladi
    GROUPS.append(GROUP_OTHER)
ADMIN_IDS = {int(x) for x in _list("ADMIN_IDS")}
FEEDBACK_DELAY = float(os.getenv("FEEDBACK_DELAY", "0.8"))
