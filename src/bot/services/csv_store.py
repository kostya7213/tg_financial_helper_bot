import pandas as pd
from pathlib import Path
from typing import Optional, Literal
from datetime import date

Columns = ["date", "amount", "category", "comment", "type"]

class CsvStore:
    def __init__(self, path: str):
        self.path = Path(path)

    def ensure_exists(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            pd.DataFrame(columns=Columns).to_csv(self.path, index=False)

    def read(self) -> pd.DataFrame:
        self.ensure_exists()
        df = pd.read_csv(self.path)
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.date
        df["amount"] = pd.to_numeric(df.get("amount", 0), errors="coerce").fillna(0.0)
        df["category"] = df.get("category", "").astype(str)
        df["comment"] = df.get("comment", "").astype(str)
        df["type"] = df.get("type", "expense").astype(str)
        return df

    def write_df(self, df: pd.DataFrame):
        df.to_csv(self.path, index=False)

    def append(self, d: date, amount: float, category: str,
               comment: Optional[str], kind: Literal["expense","income"]="expense"):
        df = self.read()
        row = {
            "date": d.isoformat(),
            "amount": float(amount),
            "category": category,
            "comment": (comment or ""),
            "type": kind,
        }
        df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        self.write_df(df)

    def update_row_category(self, idx: int, new_category: str) -> bool:
        df = self.read()
        if idx < 0 or idx >= len(df):
            return False
        df.at[idx, "category"] = new_category
        self.write_df(df)
        return True

    def delete_row(self, idx: int) -> bool:
        df = self.read()
        if idx < 0 or idx >= len(df):
            return False
        df = df.drop(index=idx).reset_index(drop=True)
        self.write_df(df)
        return True

    def update_last_category(self, new_category: str) -> bool:
        df = self.read()
        if df.empty:
            return False
        idx = df.index[-1]
        df.at[idx, "category"] = new_category
        self.write_df(df)
        return True
