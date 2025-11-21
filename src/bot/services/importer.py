from __future__ import annotations
import pandas as pd
import io
from typing import Tuple, List, Dict, Optional

from .csv_store import CsvStore, Columns
from .category_map import (
    normalize_category,
    load_mcc_map,
    load_merchant_map,
    category_from_merchant,
)

# какие столбцы должны быть на выходе
REQUIRED = Columns

# возможные названия колонок в разных выгрузках
ALIASES: Dict[str, list[str]] = {
    "date": [
        "date",
        "дата",
        "операция дата",
        "дата операции",
        "posting date",
        "transaction date",
    ],
    "amount": [
        "amount",
        "сумма",
        "итого",
        "итог",
        "сумма операции",
        "сумма платежа",
        "сумма списания",
    ],
    "amount_out": [
        "расход",
        "списание",
        "debit",
        "debit amount",
    ],
    "amount_in": [
        "приход",
        "зачисление",
        "credit",
        "credit amount",
    ],
    "category": [
        "category",
        "категория",
        "mcc category",
        "section",
        "раздел",
    ],
    "comment": [
        "comment",
        "описание",
        "назначение",
        "детали",
        "details",
        "description",
        "description/purpose",
        "название",
        "контрагент",
        "merchant",
    ],
    "type": [
        "type",
        "тип",
        "доход/расход",
        "direction",
    ],
    "mcc": [
        "mcc",
        "mcc code",
        "код mcc",
        "mcc-код",
    ],
}


def _read_csv_safely(binary: bytes) -> pd.DataFrame:
    """
    Пытаемся прочитать CSV разными кодировками и разделителями.
    Используется в обработчике /import.
    """
    for enc in ("utf-8-sig", "utf-8", "cp1251"):
        for sep in (";", ",", "\t", None):
            try:
                return pd.read_csv(io.BytesIO(binary), encoding=enc, sep=sep)
            except Exception:
                continue
    # если ничего не помогло — пробуем ещё раз максимально универсально
    return pd.read_csv(io.BytesIO(binary), engine="python")


def _detect_mapping(cols: list[str]) -> Dict[str, Optional[str]]:
    """
    Определяем, какая колонка в файле соответствует нашей "date", "amount" и т.п.
    """
    cols_l = [c.strip().lower() for c in cols]
    mapping: Dict[str, Optional[str]] = {k: None for k in REQUIRED}
    mapping["amount_in"] = None  # type: ignore
    mapping["amount_out"] = None  # type: ignore
    mapping["mcc"] = None  # type: ignore

    def find_exact(needles: list[str]) -> Optional[str]:
        for n in needles:
            if n in cols_l:
                return cols[cols_l.index(n)]
        return None

    for canonical, aliases in ALIASES.items():
        mapping[canonical] = find_exact(aliases)  # type: ignore

    # если нет одной общей "amount", ищем раздельные приход/расход
    if mapping.get("amount") is None:
        mapping["amount_out"] = find_exact(["расход", "списание", "debit"])  # type: ignore
        mapping["amount_in"] = find_exact(["приход", "зачисление", "credit"])  # type: ignore

    return mapping


def validate_columns(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Проверяем, что в файле есть минимум:
    - дата
    - сумма (или раздельные приход/расход)
    """
    cols = list(df.columns)
    mapping = _detect_mapping(cols)

    has_date = mapping.get("date") is not None
    has_amount = (mapping.get("amount") is not None) or (
        mapping.get("amount_in") or mapping.get("amount_out")
    )

    missing: List[str] = []
    if not has_date:
        missing.append("date")
    if not has_amount:
        missing.append("amount (или приход/расход)")

    return (has_date and has_amount), missing


def _coerce_amount_series(s: pd.Series) -> pd.Series:
    """
    Нормализуем числа:
    - убираем пробелы и лишние символы
    - меняем запятую на точку
    """
    s = s.astype(str).str.replace(" ", "", regex=False)
    s = s.str.replace(",", ".", regex=False)
    s = s.str.replace("\u00A0", "", regex=False)
    s = s.str.replace(r"[^0-9\.-]+", "", regex=True)
    return pd.to_numeric(s, errors="coerce").fillna(0.0)


def normalize(
    df: pd.DataFrame,
    mcc_file: str = "./data/mcc_map.csv",
    merchant_file: str = "./data/merchant_map.csv",
) -> pd.DataFrame:
    """
    Приводим банковскую выгрузку к формату:
    date, amount, category, comment, type
    +:
    - определяем доход/расход
    - выкидываем переводы между своими счетами
    - определяем категорию по mcc + словарю магазинов
    """

    cols = list(df.columns)
    mapping = _detect_mapping(cols)

    # --- дата ---
    date_col = mapping.get("date")
    if date_col is None:
        raise ValueError("Не удалось определить колонку даты.")
    d_date = pd.to_datetime(df[date_col], errors="coerce").dt.date

    # --- сумма ---
    if mapping.get("amount"):
        amt = _coerce_amount_series(df[mapping["amount"]])  # type: ignore
    else:
        inc = (
            _coerce_amount_series(df[mapping["amount_in"]])
            if mapping.get("amount_in")
            else 0  # type: ignore
        )
        out = (
            _coerce_amount_series(df[mapping["amount_out"]])
            if mapping.get("amount_out")
            else 0  # type: ignore
        )
        # приход минус расход
        amt = inc - out

    # --- комментарий ---
    c_col = mapping.get("comment")
    if c_col:
        comment = df[c_col].astype(str)
    else:
        comment = pd.Series([""] * len(df))
    comment_l = comment.astype(str).str.lower()

    # --- тип операции (доход/расход) ---
    t_col = mapping.get("type")
    if t_col:
        t_raw = df[t_col].astype(str).str.lower()

        def _map_type(x: str) -> str:
            x = x.strip()
            if any(w in x for w in ["income", "доход", "зачисление", "+"]):
                return "income"
            if any(w in x for w in ["expense", "расход", "списание", "-"]):
                return "expense"
            return ""

        t_norm = t_raw.map(_map_type).replace("", pd.NA)
    else:
        t_norm = pd.Series(pd.NA, index=df.index)

    def detect_type_from_comment(cmt: str, amount_val: float) -> str:
        if any(x in cmt for x in ["перевод", "между своими счетами", "между счетами"]):
            return "transfer"
        if any(x in cmt for x in ["cashback", "кэшбэк", "кэшбек"]):
            return "income"
        if any(x in cmt for x in ["зарплата", "salary", "заработная плата"]):
            return "income"
        return "expense"

    if t_norm.isna().any():
        t_norm = t_norm.copy()
        for i in t_norm.index:
            if pd.isna(t_norm.at[i]):
                t_norm.at[i] = detect_type_from_comment(
                    comment_l.at[i], float(amt.at[i])
                )

    t_norm = t_norm.fillna("expense")

    # --- MCC + словарь магазинов ---
    mcc_map = load_mcc_map(mcc_file)
    merchant_map = load_merchant_map(merchant_file)

    mcc_col = mapping.get("mcc")
    if mcc_col and mcc_map:
        mcc_series = pd.to_numeric(df[mcc_col], errors="coerce")
    else:
        mcc_series = pd.Series([None] * len(df))

    def detect_category(i: int) -> str:
        mcc_val = mcc_series.iat[i] if len(mcc_series) > i else None
        if mcc_val in mcc_map:
            return mcc_map[int(mcc_val)]

        cm = comment_l.iat[i]
        cat_merchant = category_from_merchant(cm, merchant_map)
        if cat_merchant:
            return cat_merchant

        return normalize_category(cm)

    categories = [detect_category(i) for i in range(len(df))]

    result = pd.DataFrame(
        {
            "date": d_date,
            "amount": _coerce_amount_series(amt).abs(),
            "category": categories,
            "comment": comment,
            "type": t_norm,
        }
    )

    # убираем переводы между своими счетами
    result = result[result["type"] != "transfer"]

    # убираем явный мусор
    result = result.dropna(subset=["date", "amount"])
    result = result[REQUIRED]

    return result


def merge_into(store: CsvStore, incoming: pd.DataFrame) -> dict:
    """
    Сливаем новые операции с основным CSV без дублей.
    """
    base = store.read()
    before = len(base)

    full = pd.concat([base, incoming], ignore_index=True)
    full = full.drop_duplicates(
        subset=["date", "amount", "category", "comment", "type"]
    )

    added = len(full) - before
    store.write_df(full)

    return {
        "added": int(added),
        "final_rows": int(len(full)),
        "date_min": str(full["date"].min()) if not full.empty else None,
        "date_max": str(full["date"].max()) if not full.empty else None,
    }
