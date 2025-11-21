from datetime import datetime, timedelta, timezone, date
from typing import Dict, Any
import pandas as pd
from .csv_store import CsvStore

def _period_bounds(period: str) -> tuple[date, date]:
    now = datetime.now(timezone.utc).date()
    if period == "today":
        start, end = now, now
    elif period == "week":
        start = now - timedelta(days=now.weekday())
        end = start + timedelta(days=6)
    else:
        start = now.replace(day=1)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1) - timedelta(days=1)
        else:
            end = start.replace(month=start.month + 1) - timedelta(days=1)
    return start, end

def filter_by_period(store: CsvStore, period: str) -> pd.DataFrame:
    df = store.read()
    if df.empty:
        return df
    start, end = _period_bounds(period)
    return df[(df["date"] >= start) & (df["date"] <= end)].copy()

def stats_by_category(store: CsvStore, period: str = "today"):
    dfp = filter_by_period(store, period)
    if dfp.empty:
        return [], 0.0, 0.0, dfp
    expenses = dfp.loc[dfp["type"] == "expense", "amount"].sum()
    incomes = dfp.loc[dfp["type"] == "income", "amount"].sum()
    agg = (dfp[dfp["type"] == "expense"]
           .groupby("category")["amount"]
           .sum()
           .sort_values(ascending=False))
    rows = [(k, float(v)) for k, v in agg.items()]
    return rows, float(expenses), float(incomes), dfp

def stats_summary(expenses: float, incomes: float) -> Dict[str, Any]:
    net = incomes - expenses
    savings_rate = 0.0
    if incomes > 0:
        savings_rate = max(net, 0) / incomes

    if net < 0:
        status = "red"
        emoji = "🔴"
        label = "Перерасход"
    elif savings_rate < 0.1:
        status = "yellow"
        emoji = "🟡"
        label = "Почти в ноль"
    else:
        status = "green"
        emoji = "🟢"
        label = "Хороший запас"

    return {
        "net": net,
        "savings_rate": savings_rate,
        "status": status,
        "emoji": emoji,
        "label": label,
    }
