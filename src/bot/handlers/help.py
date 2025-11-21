from aiogram import Router, types, Dispatcher
from aiogram.filters import Command
from ..keyboards.common import main_menu_kb

router = Router()

HELP_TEXT = (
    "<b>Помощь</b>\n"
    "/add — добавить расход/доход\n"
    "/stats — статистика за период\n"
    "/details — показать все операции за период\n"
    "/import — импорт банковского CSV\n"
    "/load — информация о текущем CSV"
)

@router.message(Command(commands=["help"]))
async def cmd_help(message: types.Message):
    await message.answer(HELP_TEXT, reply_markup=main_menu_kb())

def register_help(dp: Dispatcher):
    dp.include_router(router)
