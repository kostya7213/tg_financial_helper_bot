from __future__ import annotations
import pandas as pd
from pathlib import Path

BASE_CATEGORIES = [
    "Еда дома", "Еда вне дома", "Транспорт", "Подписки", "Коммуналка",
    "Развлечения", "Здоровье", "Одежда", "Прочее",
    "Зарплата", "Подарок", "Прочие доходы",
]

CATEGORY_NORMALIZATION = {
    "пятёрочка": "Еда дома",
    "пятерочка": "Еда дома",
    "ашан": "Еда дома",
    "spar": "Еда дома",
    "перекрёсток": "Еда дома",
    "перекресток": "Еда дома",
    "малинка": "Еда дома",
    "красное и белое": "Еда дома",
    "магнит": "Еда дома",
    "продукты": "Еда дома",

    "burger": "Еда вне дома",
    "бург": "Еда вне дома",
    "кафе": "Еда вне дома",
    "макдоналдс": "Еда вне дома",
    "макдональдс": "Еда вне дома",
    "kfc": "Еда вне дома",
    "coffee": "Еда вне дома",
    "кофе": "Еда вне дома",

    "делимобиль": "Транспорт",
    "delimobil": "Транспорт",
    "yandex go": "Транспорт",
    "яндекс го": "Транспорт",
    "яндекс такси": "Транспорт",
    "яндекс.такси": "Транспорт",
    "такси": "Транспорт",
    "автосервис": "Транспорт",

    "империя грез": "Развлечения",
    "cinema": "Развлечения",
    "кино": "Развлечения",
    "театр": "Развлечения",

    "cashback": "Прочие доходы",
    "кэшбэк": "Прочие доходы",
    "кэшбек": "Прочие доходы",
    "зарплата": "Зарплата",
    "salary": "Зарплата",

    "gloria jeans": "Одежда",
    "одежда": "Одежда",
    "ozon": "Прочее",
}

def normalize_category(raw: str | None) -> str:
    if not raw:
        return "Прочее"
    key = str(raw).strip().lower()
    for k, v in CATEGORY_NORMALIZATION.items():
        if k in key:
            return v
    return "Прочее"

def load_mcc_map(path: str | Path) -> dict[int, str]:
    p = Path(path)
    if not p.exists():
        return {}
    df = pd.read_csv(p)
    mapping: dict[int, str] = {}
    if "mcc" in df.columns and "base_category" in df.columns:
        for _, row in df.iterrows():
            try:
                mcc = int(row["mcc"])
            except Exception:
                continue
            mapping[mcc] = str(row["base_category"])
    return mapping

def load_merchant_map(path: str | Path) -> dict[str, str]:
    p = Path(path)
    if not p.exists():
        return {}
    df = pd.read_csv(p)
    mapping: dict[str, str] = {}
    if "pattern" in df.columns and "base_category" in df.columns:
        for _, row in df.iterrows():
            pattern = str(row["pattern"]).strip().lower()
            base_cat = str(row["base_category"]).strip()
            if pattern:
                mapping[pattern] = base_cat
    return mapping

def category_from_merchant(comment: str, merchant_map: dict[str, str]) -> str | None:
    key = str(comment).strip().lower()
    for pattern, cat in merchant_map.items():
        if pattern in key:
            return cat
    return None
