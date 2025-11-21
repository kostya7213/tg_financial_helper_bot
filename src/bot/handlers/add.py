from aiogram import Router, types, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from datetime import date

from ..config import settings
from ..services.csv_store import CsvStore
from ..keyboards.common import (
    categories_kb,
    DEFAULT_EXPENSE_CATEGORIES,
    DEFAULT_INCOME_CATEGORIES,
    quick_add_kb,
    last_change_category_kb,
)

router = Router()


class AddTxn(StatesGroup):
    choosing_kind = State()
    waiting_for_category = State()
    waiting_for_amount = State()
    waiting_for_comment = State()


@router.message(Command(commands=["add"]))
async def cmd_add(message: types.Message, state: FSMContext):
    await state.set_state(AddTxn.choosing_kind)

    kb = types.ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text="Расход"), types.KeyboardButton(text="Доход")]],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Выбери тип операции",
    )

    await message.answer("Что добавляем?", reply_markup=kb)
    await message.answer("Быстрые варианты:", reply_markup=quick_add_kb())


@router.message(AddTxn.choosing_kind, F.text.in_(["Расход", "Доход"]))
async def choose_kind(message: types.Message, state: FSMContext):
    kind = "expense" if message.text == "Расход" else "income"
    await state.update_data(kind=kind)

    cats = DEFAULT_EXPENSE_CATEGORIES if kind == "expense" else DEFAULT_INCOME_CATEGORIES
    await state.set_state(AddTxn.waiting_for_category)
    await message.answer("Выбери категорию:", reply_markup=categories_kb(cats))


@router.callback_query(F.data.startswith("quick:"))
async def quick_add(call: types.CallbackQuery):
    _, cat, amt = call.data.split(":")
    store = CsvStore(settings.CSV_PATH)
    store.append(date.today(), float(amt), cat, "быстрое добавление", "expense")

    await call.message.edit_text(f"✅ Записал расход {amt}₽ в категории <b>{cat}</b>.")
    await call.message.answer(
        "Нужно поменять категорию последней записи?",
        reply_markup=last_change_category_kb(),
    )


@router.callback_query(F.data.startswith("cat:"))
async def cb_category(call: types.CallbackQuery, state: FSMContext):
    cat = call.data.split(":")[1]
    await state.update_data(category=cat)
    await state.set_state(AddTxn.waiting_for_amount)
    await call.message.edit_text("Введи сумму (например, 350):")


@router.message(AddTxn.waiting_for_amount)
async def amount_entered(message: types.Message, state: FSMContext):
    text = message.text.replace(",", ".").strip()
    try:
        amount = round(float(text), 2)
        if amount <= 0:
            raise ValueError
    except Exception:
        await message.reply("Некорректная сумма. Пример: 199.99")
        return

    await state.update_data(amount=amount)
    await state.set_state(AddTxn.waiting_for_comment)
    await message.answer("Комментарий (необязательно). Отправь текст или '-' чтобы пропустить.")


@router.message(AddTxn.waiting_for_comment)
async def comment_entered(message: types.Message, state: FSMContext):
    data = await state.get_data()
    comment = None if message.text.strip() == "-" else message.text.strip()

    store = CsvStore(settings.CSV_PATH)
    store.append(date.today(), data["amount"], data["category"], comment, data["kind"])

    await state.clear()
    await message.answer("✅ Записал операцию.")
    await message.answer(
        "Нужно поменять категорию последней записи?",
        reply_markup=last_change_category_kb(),
    )


@router.callback_query(F.data.startswith("lastcat:"))
async def change_last_category(call: types.CallbackQuery):
    new_cat = call.data.split(":")[1]
    store = CsvStore(settings.CSV_PATH)
    ok = store.update_last_category(new_cat)

    if ok:
        await call.message.edit_text(f"♻️ Последняя запись перемещена в категорию: <b>{new_cat}</b>")
    else:
        await call.message.edit_text("Нет записей для изменения категории.")


def register_add(dp: Dispatcher):
    dp.include_router(router)
