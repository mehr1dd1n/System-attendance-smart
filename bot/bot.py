from aiogram import Bot, Dispatcher, types
from aiogram.types import BotCommand
from asgiref.sync import sync_to_async
import logging
import os
import sys
import django

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = "8317209626:AAHMh0rD2M8Uw6EimZNJd7wD2jf2zhbHvYI"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

async def set_commands():
    commands = [
        BotCommand(command="start", description="🏠 Boshlanish"),
        BotCommand(command="help", description="❓ Yordam"),
        BotCommand(command="stats", description="📊 Statistika"),
        BotCommand(command="settings", description="⚙️ Sozlamalar"),
    ]
    await bot.set_my_commands(commands)


async def on_startup():
    await set_commands()
    logger.info("✅ Bot ishga tushdi!")

async def main():
    await on_startup()
    try:
        logger.info("🔄 Bot polling boshlandi...")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
