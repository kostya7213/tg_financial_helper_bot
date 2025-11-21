from aiogram import Router, types, Dispatcher
from aiogram.filters import Command

from ..config import settings
from ..services.csv_store import CsvStore

router = Router()


@router.message(Command(commands=["load"]))
async def cmd_load(message: types.Message):
    store = CsvStore(settings.CSV_PATH)
    store.ensure_exists()
    df = store.read()

    rows = len(df)
    if rows == 0:
        await message.answer(f"CSV: <code>{settings.CSV_PATH}</code>\nСтрок: 0")
        return

    date_min = df["date"].min()
    date_max = df["date"].max()

    await message.answer(
        f"CSV: <code>{settings.CSV_PATH}</code>\n"
        f"Строк: {rows}\n"
        f"Диапазон дат: {date_min} — {date_max}"
    )


def register_load(dp: Dispatcher):
    dp.include_router(router)
