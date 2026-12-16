"""FastAPI ilova: Telegram webhook qabul qiladi (yoki MODE=polling da o'zi so'raydi)."""
import asyncio
import logging
import os
from contextlib import asynccontextmanager

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import Update
from fastapi import FastAPI, Header, HTTPException, Request

from . import config
from .bank import Bank
from .db import DB
from .handlers import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("axvbot")
ALLOWED = ["message", "callback_query", "poll_answer"]


def make_bot(session=None) -> Bot:
    if not config.BOT_TOKEN or ":" not in config.BOT_TOKEN:
        raise SystemExit("BOT_TOKEN .env faylida yo'q yoki noto'g'ri (masalan: 123456789:AAE...)")
    return Bot(config.BOT_TOKEN, session=session, default=DefaultBotProperties(parse_mode="HTML"))


async def keep_webhook(b: Bot):
    """Webhook'ni o'rnatadi; domen/HTTPS hali tayyor bo'lmasa, ilova yiqilmaydi, 1 daqiqadan keyin qayta uradi."""
    url = config.BASE_URL + config.WEBHOOK_PATH
    while True:
        try:
            await b.set_webhook(url, secret_token=config.WEBHOOK_SECRET or None, allowed_updates=ALLOWED)
            log.info("Webhook: %s", url)
            return
        except Exception as e:  # noqa: BLE001
            log.warning("Webhook o'rnatilmadi (%s): %s. 60 soniyadan keyin qayta uriniladi", url, e)
            await asyncio.sleep(60)


def create_app(bot: Bot | None = None, setup_webhook: bool = True) -> FastAPI:
    dp = Dispatcher()
    dp.include_router(router)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        b = bot or make_bot()
        os.makedirs(os.path.dirname(config.DB_PATH) or ".", exist_ok=True)
        b.db = DB(config.DB_PATH)
        await b.db.open()
        b.bank = Bank.load(config.QUESTIONS_PATH)
        app.state.bot = b
        log.info("Savollar: %d", len(b.bank.questions))
        task = None
        if config.MODE == "polling":
            await b.delete_webhook(drop_pending_updates=False)
            task = asyncio.create_task(dp.start_polling(b, allowed_updates=ALLOWED, handle_signals=False))
        elif setup_webhook:
            task = asyncio.create_task(keep_webhook(b))
        yield
        if task:
            if config.MODE == "polling":
                await dp.stop_polling()
            task.cancel()
        await b.db.close()
        await b.session.close()

    app = FastAPI(title="AXV test bot", lifespan=lifespan, docs_url=None, redoc_url=None)

    @app.get("/")
    async def health():
        return {"ok": True, "questions": len(app.state.bot.bank.questions)}

    @app.post(config.WEBHOOK_PATH)
    async def webhook(request: Request, x_telegram_bot_api_secret_token: str | None = Header(default=None)):
        if config.WEBHOOK_SECRET and x_telegram_bot_api_secret_token != config.WEBHOOK_SECRET:
            raise HTTPException(status_code=403)
        b = app.state.bot
        update = Update.model_validate(await request.json(), context={"bot": b})
        try:
            await dp.feed_update(b, update)
        except Exception:  # Telegram xato javobda bir xil yangilanishni qayta-qayta yuboradi
            log.exception("Yangilanishni qayta ishlashda xato: %s", update.update_id)
        return {"ok": True}

    return app

