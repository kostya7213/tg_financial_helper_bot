import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from .config import settings
from .handlers.start import register_start
from .handlers.help import register_help
from .handlers.add import register_add
from .handlers.stats import register_stats
from .handlers.load import register_load
from .handlers.import_csv import register_import
from .handlers.details import register_details

async def main():
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode="HTML")
    )
    dp = Dispatcher(storage=MemoryStorage())

    register_start(dp)
    register_help(dp)
    register_add(dp)
    register_stats(dp)
    register_load(dp)
    register_import(dp)
    register_details(dp)

    print("✅ Bot is running (v4: MCC + словарь магазинов + кнопочное меню)...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
