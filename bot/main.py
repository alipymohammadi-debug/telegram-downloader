
import logging
import os
import traceback

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.webhook.aiohttp_server import (
    SimpleRequestHandler,
    setup_application,
)
from dotenv import load_dotenv

from bot.handlers import router


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

WEBHOOK_BASE_URL = (
    os.getenv("WEBHOOK_BASE_URL")
    or os.getenv("RENDER_EXTERNAL_URL")
)

WEBHOOK_PATH = "/webhook"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def create_app():

    print("DIAGNOSTIC: create_app started", flush=True)
    print(f"BOT_TOKEN exists: {bool(BOT_TOKEN)}", flush=True)
    print(f"WEBHOOK_SECRET exists: {bool(WEBHOOK_SECRET)}", flush=True)
    print(f"WEBHOOK_BASE_URL exists: {bool(WEBHOOK_BASE_URL)}", flush=True)

    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN is missing!")

    if not WEBHOOK_SECRET:
        raise ValueError("WEBHOOK_SECRET is missing!")

    if not WEBHOOK_BASE_URL:
        raise ValueError("WEBHOOK_BASE_URL is missing!")

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    dp.include_router(router)

    async def on_startup(bot: Bot):

        print("DIAGNOSTIC: webhook startup started", flush=True)

        webhook_url = (
            f"{WEBHOOK_BASE_URL.rstrip('/')}"
            f"{WEBHOOK_PATH}"
        )

        await bot.set_webhook(
            url=webhook_url,
            secret_token=WEBHOOK_SECRET,
            drop_pending_updates=True,
        )

        print("DIAGNOSTIC: webhook registered", flush=True)

    async def on_shutdown(bot: Bot):

        logger.info("Shutting down bot...")
        await bot.session.close()

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    app = web.Application()

    app.router.add_get(
        "/",
        lambda request: web.Response(
            text="Telegram Downloader Bot is running!"
        ),
    )

    app.router.add_get(
        "/health",
        lambda request: web.Response(text="OK"),
    )

    SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=WEBHOOK_SECRET,
    ).register(
        app,
        path=WEBHOOK_PATH,
    )

    setup_application(app, dp, bot=bot)

    print("DIAGNOSTIC: application created", flush=True)

    return app


if __name__ == "__main__":

    print("DIAGNOSTIC: main started", flush=True)

    port = int(os.getenv("PORT", "10000"))

    try:
        web.run_app(
            create_app(),
            host="0.0.0.0",
            port=port,
        )

    except Exception:
        print("DIAGNOSTIC: application crashed", flush=True)
        traceback.print_exc()
        raise
