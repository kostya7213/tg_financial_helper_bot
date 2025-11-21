from aiogram import Router, types, Dispatcher
from aiogram.filters import Command
from ..keyboards.common import main_menu_kb

router = Router()

@router.message(Command(commands=["start"]))
async def cmd_start(message: types.Message):
    await message.answer(
        "Привет! Это твой финансовый помощник.\n"
        "Что умеет:\n"
        "• /add — добавить расход/доход\n"
        "• /stats — статистика (день/неделя/месяц)\n"
        "• /details — список операций за период\n"
        "• /import — импорт CSV из банка\n"
        "• /help — подсказки",
        reply_markup=main_menu_kb()
    )

@router.message(lambda m: m.text == "➕ Добавить")
async def menu_add(message: types.Message):
    await message.bot.send_message(message.chat.id, "Запускаю добавление операции — командой /add.")

@router.message(lambda m: m.text == "📊 Статистика")
async def menu_stats(message: types.Message):
    await message.bot.send_message(message.chat.id, "Открываю статистику — набери /stats.")

@router.message(lambda m: m.text == "📜 Операции")
async def menu_details(message: types.Message):
    await message.bot.send_message(message.chat.id, "Покажу операции — набери /details.")

@router.message(lambda m: m.text == "📥 Импорт")
async def menu_import(message: types.Message):
    await message.bot.send_message(
        message.chat.id,
        "Импорт CSV: набери /import, а затем пришли файл выгрузки как документ."
    )

def register_start(dp: Dispatcher):
    dp.include_router(router)
