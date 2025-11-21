from aiogram import Router, types, Dispatcher, F
from aiogram.filters import Command

from ..config import settings
from ..services.csv_store import CsvStore
from ..services.importer import (
    validate_columns,
    normalize,
    merge_into,
    _read_csv_safely,
)

router = Router()


@router.message(Command(commands=["import"]))
async def cmd_import(message: types.Message):
    await message.answer(
        "Пришли CSV-файл из банка как <b>документ</b>.\n"
        "Я попробую автоматически распознать колонки (дата, сумма, описание, MCC и т.п.),\n"
        "сопоставить категории по MCC и словарю магазинов и добавить в твой CSV без дублей."
    )


@router.message(F.document)
async def on_document_csv(message: types.Message):
    doc = message.document

    if not (doc.file_name.lower().endswith(".csv") or doc.mime_type in ("text/csv", "application/vnd.ms-excel")):
        await message.answer("Это не похоже на CSV. Пришли файл с расширением .csv как документ.")
        return

    file = await message.bot.get_file(doc.file_id)
    bs = await message.bot.download_file(file.file_path)
    content = bs.read()

    try:
        df = _read_csv_safely(content)
    except Exception as e:
        await message.answer(f"❌ Ошибка чтения CSV: {e}")
        return

    ok, missing = validate_columns(df)
    if not ok:
        await message.answer(
            "❌ Не удалось распознать минимальный набор колонок.\n"
            f"Не хватает: <b>{', '.join(missing)}</b>"
        )
        return

    try:
        df_norm = normalize(df, mcc_file="./data/mcc_map.csv", merchant_file="./data/merchant_map.csv")
    except Exception as e:
        await message.answer(f"❌ Ошибка нормализации: {e}")
        return

    store = CsvStore(settings.CSV_PATH)
    store.ensure_exists()
    info = merge_into(store, df_norm)

    await message.answer(
        "✅ Импорт завершён.\n"
        f"Добавлено строк: <b>{info['added']}</b>\n"
        f"Всего строк: <b>{info['final_rows']}</b>\n"
        f"Диапазон дат: <b>{info['date_min']}</b> — <b>{info['date_max']}</b>"
    )


def register_import(dp: Dispatcher):
    dp.include_router(router)
