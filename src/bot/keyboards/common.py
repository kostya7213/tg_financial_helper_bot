from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

DEFAULT_EXPENSE_CATEGORIES = [
    "Еда дома", "Еда вне дома", "Транспорт", "Подписки", "Коммуналка",
    "Развлечения", "Здоровье", "Одежда", "Прочее"
]
DEFAULT_INCOME_CATEGORIES = ["Зарплата", "Подарок", "Прочие доходы"]

def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Добавить"), KeyboardButton(text="📊 Статистика")],
            [KeyboardButton(text="📜 Операции"), KeyboardButton(text="📥 Импорт")],
        ],
        resize_keyboard=True
    )

def categories_kb(cats: list[str], prefix: str = "cat") -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for name in cats:
        kb.button(text=name, callback_data=f"{prefix}:{name}")
    kb.adjust(2)
    return kb.as_markup()

def period_kb(callback_prefix: str = "period") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Сегодня", callback_data=f"{callback_prefix}:today")],
        [InlineKeyboardButton(text="Неделя", callback_data=f"{callback_prefix}:week")],
        [InlineKeyboardButton(text="Месяц", callback_data=f"{callback_prefix}:month")],
    ])

def quick_add_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="☕ 150", callback_data="quick:Еда вне дома:150")
    kb.button(text="🚗 300", callback_data="quick:Транспорт:300")
    kb.button(text="🥐 250", callback_data="quick:Еда вне дома:250")
    kb.adjust(3)
    return kb.as_markup()

def last_change_category_kb() -> InlineKeyboardMarkup:
    return categories_kb(DEFAULT_EXPENSE_CATEGORIES, prefix="lastcat")
