import json
import os
from collections.abc import Iterable, Iterator
from dataclasses import asdict
from pathlib import Path

from budget_app.models import Transaction


def atomic_write(path: Path, lines: Iterable[str]) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for line in lines:
            f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


class TransactionRepository:
    def __init__(self, data_dir: str = "data") -> None:
        folder = Path(data_dir)
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "transactions.jsonl"
        self.path.touch(exist_ok=True)

    def add(self, t: Transaction) -> None:
        line = json.dumps(asdict(t), ensure_ascii=False)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    def stream(self) -> Iterator[Transaction]:
        with self.path.open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield Transaction(**json.loads(line))

    def rewrite(self, items: Iterable[Transaction]) -> None:
        atomic_write(
            self.path,
            (json.dumps(asdict(t), ensure_ascii=False) for t in items),
        )


class CategoryStore:
    DEFAULTS = ["food", "transport", "rent", "salary", "etc"]

    def __init__(self, data_dir: str = "data") -> None:
        folder = Path(data_dir)
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "categories.jsonl"
        if not self.path.exists() or self.path.stat().st_size == 0:
            self.save(self.DEFAULTS)

    def load(self) -> list[str]:
        with self.path.open("r", encoding="utf-8") as f:
            return [json.loads(line)["name"] for line in f if line.strip()]

    def save(self, names: list[str]) -> None:
        atomic_write(
            self.path,
            (json.dumps({"name": name}, ensure_ascii=False) for name in names),
        )


class BudgetStore:
    def __init__(self, data_dir: str = "data") -> None:
        folder = Path(data_dir)
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "budgets.jsonl"
        self.path.touch(exist_ok=True)

    def load(self) -> dict[str, int]:
        result: dict[str, int] = {}
        with self.path.open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    row = json.loads(line)
                    result[row["month"]] = row["amount"]
        return result

    def get(self, month: str) -> int | None:
        return self.load().get(month)

    def set(self, month: str, amount: int) -> None:
        budgets = self.load()
        budgets[month] = amount
        atomic_write(
            self.path,
            (
                json.dumps({"month": m, "amount": a}, ensure_ascii=False)
                for m, a in sorted(budgets.items())
            ),
        )