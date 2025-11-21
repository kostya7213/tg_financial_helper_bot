from __future__ import annotations
from typing import List, Dict
import pandas as pd

def basic_insights(df: pd.DataFrame, expenses: float, incomes: float) -> List[str]:
    tips: List[str] = []
    if incomes > 0:
        savings = incomes - expenses
        rate = savings / incomes
        if savings < 0:
            tips.append(
                "Расходы превысили доходы. Ок, если это разовый скачок, "
                "но полезно проверить, нет ли крупных трат, которые можно сократить."
            )
        elif rate < 0.1:
            tips.append(
                "Сбережения меньше 10% от дохода. "
                "Если хочешь ускорить движение к целям, попробуй найти 5–10% трат, "
                "от которых готов отказаться."
            )
        else:
            tips.append(
                "Ты сохраняешь больше 10% дохода — это хороший уровень. "
                "Главное — удерживать его стабильно."
            )

    if not df.empty:
        exp = df[df["type"] == "expense"]
        if not exp.empty:
            top = (exp.groupby("category")["amount"]
                   .sum()
                   .sort_values(ascending=False)
                   .head(3))
            if not top.empty:
                cats = ", ".join([f"{k}: {v:.0f}₽" for k, v in top.items()])
                tips.append(
                    f"Топ категорий по расходам: {cats}. "
                    "Если нужно что-то оптимизировать — логично начать с них."
                )
    return tips

def ai_commentary(context: Dict) -> str:
    # Заглушка под будущий вызов AI (OpenAI и т.п.).
    return ""
