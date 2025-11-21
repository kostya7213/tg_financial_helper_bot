from aiogram import Router, types, Dispatcher, F
from aiogram.filters import Command

from ..keyboards.common import period_kb
from ..config import settings
from ..services.csv_store import CsvStore
from ..services.stats_csv import stats_by_category, stats_summary
from ..services.insights_service import basic_insights

router = Router()


@router.message(Command(commands=["stats"]))
async def cmd_stats(message: types.Message):
    await message.answer("Выбери период:", reply_markup=period_kb(callback_prefix="stat"))


@router.callback_query(F.data.startswith("stat:"))
async def cb_period(call: types.CallbackQuery):
    period = call.data.split(":")[1]

    store = CsvStore(settings.CSV_PATH)
    rows, expenses, incomes, dfp = stats_by_category(store, period)
    summary = stats_summary(expenses, incomes)

    emoji = summary["emoji"]
    label = summary["label"]
    net = summary["net"]

    period_name = "Сегодня" if period == "today" else "Неделя" if period == "week" else "Месяц"

    lines: list[str] = [f"<b>Статистика</b>", f"Период: <b>{period_name}</b>", ""]

    if rows:
        total_exp = expenses if expenses > 0 else 1.0
        for name, total in rows:
            share = total / total_exp * 100
            bar = "▮" * max(1, int(share / 10))
            lines.append(f"{name:.<18} {total:.0f}₽ ({share:.1f}%){bar}")
    else:
        lines.append("Нет данных по расходам.")

    lines.append("")
    lines.append(f"Расходы: <b>{expenses:.2f}₽</b>  Доходы: <b>{incomes:.2f}₽</b>")
    lines.append(f"Баланс: <b>{net:+.2f}₽</b>  {emoji} {label}")

    tips = basic_insights(dfp, expenses, incomes)
    if tips:
        lines.append("")
        lines.append("<b>Комментарий:</b>")
        for t in tips:
            lines.append("• " + t)

    await call.message.edit_text("\n".join(lines), reply_markup=period_kb(callback_prefix="stat"))


def register_stats(dp: Dispatcher):
    dp.include_router(router)
