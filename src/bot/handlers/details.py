from aiogram import Router, types, Dispatcher, F
from aiogram.filters import Command

from ..keyboards.common import period_kb, categories_kb, DEFAULT_EXPENSE_CATEGORIES
from ..config import settings
from ..services.csv_store import CsvStore
from ..services.stats_csv import filter_by_period

router = Router()


@router.message(Command(commands=["details"]))
async def cmd_details(message: types.Message):
    await message.answer(
        "Выбери период для просмотра операций:",
        reply_markup=period_kb(callback_prefix="det"),
    )


def _build_details_text(dfp):
    if dfp.empty:
        return "Нет операций за выбранный период."

    lines: list[str] = []
    for idx, row in dfp.reset_index().iterrows():
        sign = "➖" if row["type"] == "expense" else "➕"
        lines.append(
            f"#{idx} {row['date']} {sign} <b>{row['amount']:.2f}₽</b> "
            f"[{row['category']}] — {row['comment']}"
        )
    return "\n".join(lines)


def _details_actions_kb():
    kb = types.InlineKeyboardMarkup(
        inline_keyboard=[
            [types.InlineKeyboardButton(text="✏️ Сменить категорию", callback_data="detact:change_cat")],
            [types.InlineKeyboardButton(text="🗑 Удалить операцию", callback_data="detact:delete")],
            [types.InlineKeyboardButton(text="↩ Назад", callback_data="det:back")],
        ]
    )
    return kb


@router.callback_query(F.data.startswith("det:"))
async def cb_details_period(call: types.CallbackQuery):
    action = call.data.split(":")[1]

    if action == "back":
        await call.message.edit_text(
            "Выбери период для просмотра операций:",
            reply_markup=period_kb(callback_prefix="det"),
        )
        return

    period = action
    store = CsvStore(settings.CSV_PATH)
    dfp = filter_by_period(store, period)
    text = _build_details_text(dfp)

    await call.message.edit_text(text, reply_markup=_details_actions_kb())


@router.callback_query(F.data == "detact:change_cat")
async def det_change_cat_start(call: types.CallbackQuery):
    await call.message.answer(
        "Введи номер операции (из списка выше), для которой нужно поменять категорию.\n"
        "Формат: просто число, например 5."
    )


@router.message(F.text.regexp(r"^\d+$"))
async def handle_index_input(message: types.Message):
    text = message.text.strip()
    try:
        idx = int(text)
    except ValueError:
        return

    message.bot["last_edit_index"] = idx
    await message.answer(
        f"Выбери новую категорию для операции #{idx}:",
        reply_markup=categories_kb(DEFAULT_EXPENSE_CATEGORIES, prefix="editcat"),
    )


@router.callback_query(F.data.startswith("editcat:"))
async def apply_new_category(call: types.CallbackQuery):
    new_cat = call.data.split(":")[1]
    idx = call.bot.get("last_edit_index", None)

    if idx is None:
        await call.message.answer("Не знаю, для какой операции менять категорию. Введи номер ещё раз.")
        return

    store = CsvStore(settings.CSV_PATH)
    ok = store.update_row_category(int(idx), new_cat)

    if ok:
        await call.message.answer(f"Категория операции #{idx} изменена на <b>{new_cat}</b>.")
    else:
        await call.message.answer("Не удалось найти операцию с таким номером.")


@router.callback_query(F.data == "detact:delete")
async def det_delete_start(call: types.CallbackQuery):
    await call.message.answer(
        "Введи номер операции (из списка выше), которую нужно удалить. "
        "Формат: <code>del 10</code>."
    )


@router.message(F.text.regexp(r"^del\s*\d+$"))
async def handle_delete_command(message: types.Message):
    parts = message.text.split()
    if len(parts) != 2:
        return

    try:
        idx = int(parts[1])
    except ValueError:
        return

    store = CsvStore(settings.CSV_PATH)
    ok = store.delete_row(idx)

    if ok:
        await message.answer(f"Операция #{idx} удалена.")
    else:
        await message.answer("Не удалось найти операцию с таким номером.")


def register_details(dp: Dispatcher):
    dp.include_router(router)
