import heapq
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import chain
from pathlib import Path
from typing import Any

from budget_app.csv_io import read_csv, write_csv
from budget_app.models import Transaction
from budget_app.repository import BudgetStore, CategoryStore, TransactionRepository
from budget_app.validators import parse_amount, parse_date, parse_tags, parse_type


@dataclass
class MonthlySummary:
    month: str
    count: int
    income: int
    expense: int
    balance: int
    top_expenses: list[tuple[str, int]]
    budget: int | None
    usage_percent: float | None
    over_budget: bool


@dataclass
class ImportResult:
    imported: int
    skipped: int
    errors: list[str]


class CategoryService:
    def __init__(self, data_dir: str = "data") -> None:
        self.categories = CategoryStore(data_dir)
        self.transactions = TransactionRepository(data_dir)

    def names(self) -> list[str]:
        return self.categories.load()

    def add(self, name: str) -> None:
        names = self.names()
        if not name:
            raise ValueError("카테고리 이름이 비어 있습니다.")
        if name in names:
            raise ValueError(f"이미 있는 카테고리입니다: {name}")
        self.categories.save(names + [name])

    def remove(self, name: str) -> None:
        names = self.names()
        if name not in names:
            raise ValueError(f"없는 카테고리입니다: {name}")
        if any(t.category == name for t in self.transactions.stream()):
            raise ValueError(f"사용 중인 카테고리는 삭제할 수 없습니다: {name}")
        names.remove(name)
        self.categories.save(names)


class TransactionService:
    def __init__(self, data_dir: str = "data") -> None:
        self.repo = TransactionRepository(data_dir)
        self.categories = CategoryStore(data_dir)

    def next_id(self) -> str:
        last = 0
        for t in self.repo.stream():
            last = max(last, int(t.id.split("-")[1]))
        return f"TX-{last + 1:06d}"

    def add(
        self,
        type: str,
        date: str,
        category: str,
        amount: int,
        memo: str,
        tags: list[str],
    ) -> Transaction:
        if category not in self.categories.load():
            raise ValueError(f"등록되지 않은 카테고리입니다: {category}")
        with self.repo.lock():
            t = Transaction(
                id=self.next_id(),
                type=type,
                date=date,
                amount=amount,
                category=category,
                memo=memo,
                tags=tags,
            )
            self.repo.add(t)
        return t

    def get(self, tx_id: str) -> Transaction | None:
        for t in self.repo.stream():
            if t.id == tx_id:
                return t
        return None

    def delete(self, tx_id: str) -> Transaction:
        with self.repo.lock():
            target = self.get(tx_id)
            if target is None:
                raise ValueError(f"존재하지 않는 거래 id입니다: {tx_id}")
            self.repo.rewrite(t for t in self.repo.stream() if t.id != tx_id)
        return target

    def update(self, tx_id: str, changes: dict[str, Any]) -> Transaction:
        if not changes:
            raise ValueError("수정할 항목이 없습니다. -amount, -memo 같은 옵션을 함께 지정하세요.")
        if "category" in changes and changes["category"] not in self.categories.load():
            raise ValueError(f"등록되지 않은 카테고리입니다: {changes['category']}")
        with self.repo.lock():
            target = self.get(tx_id)
            if target is None:
                raise ValueError(f"존재하지 않는 거래 id입니다: {tx_id}")
            updated = replace(target, **changes)
            self.repo.rewrite(
                updated if t.id == tx_id else t for t in self.repo.stream()
            )
        return updated

    def latest(self, limit: int) -> list[Transaction]:
        return heapq.nlargest(limit, self.repo.stream(), key=lambda t: (t.date, t.id))

    def search(
        self,
        date_from: str | None = None,
        date_to: str | None = None,
        category: str | None = None,
        type_: str | None = None,
        keyword: str | None = None,
        tag: str | None = None,
    ) -> list[Transaction]:
        def matches() -> Iterator[Transaction]:
            for t in self.repo.stream():
                if date_from and t.date < date_from:
                    continue
                if date_to and t.date > date_to:
                    continue
                if category and t.category != category:
                    continue
                if type_ and t.type != type_:
                    continue
                if keyword and keyword.lower() not in t.memo.lower():
                    continue
                if tag and tag not in t.tags:
                    continue
                yield t

        return sorted(matches(), key=lambda t: (t.date, t.id), reverse=True)

    def export_csv(
        self,
        path: Path,
        month: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> int:
        if month and (date_from or date_to):
            raise ValueError("-month와 -from/-to는 함께 쓸 수 없습니다. 하나만 지정하세요.")
        if not month and not date_from and not date_to:
            raise ValueError("export에는 -month 또는 -from/-to 조건이 필요합니다.")
        if month:
            date_from, date_to = f"{month}-01", f"{month}-31"
        if date_from and date_to and date_from > date_to:
            raise ValueError("-from 날짜는 -to 날짜보다 늦을 수 없습니다.")
        rows = reversed(self.search(date_from=date_from, date_to=date_to))
        return write_csv(path, rows)

    def import_csv(self, path: Path) -> ImportResult:
        if not path.is_file():
            raise ValueError(f"CSV 파일을 찾을 수 없습니다: {path}")

        with self.repo.lock():
            return self._import_rows(path)

    def _import_rows(self, path: Path) -> ImportResult:
        names = self.categories.load()
        next_num = int(self.next_id().split("-")[1])
        valid: list[Transaction] = []
        errors: list[str] = []

        for line_no, row in read_csv(path):
            try:
                category = row["category"].strip()
                if category not in names:
                    raise ValueError(f"등록되지 않은 카테고리입니다: {category}")
                t = Transaction(
                    id=f"TX-{next_num + len(valid):06d}",
                    type=parse_type(row["type"].strip()),
                    date=parse_date(row["date"].strip()),
                    amount=parse_amount(row["amount"].strip()),
                    category=category,
                    memo=row.get("memo", "").strip(),
                    tags=parse_tags(row.get("tags", "")),
                )
            except ValueError as e:
                errors.append(f"{line_no}행: {e}")
                continue
            valid.append(t)

        if valid:
            self.repo.rewrite(chain(self.repo.stream(), valid))
        return ImportResult(imported=len(valid), skipped=len(errors), errors=errors)


class BudgetService:
    def __init__(self, data_dir: str = "data") -> None:
        self.store = BudgetStore(data_dir)

    def set(self, month: str, amount: int) -> None:
        self.store.set(month, amount)

    def get(self, month: str) -> int | None:
        return self.store.get(month)


class SummaryService:
    def __init__(self, data_dir: str = "data") -> None:
        self.repo = TransactionRepository(data_dir)
        self.budgets = BudgetStore(data_dir)

    def summarize(self, month: str, top: int = 3) -> MonthlySummary:
        count = 0
        income = 0
        expense = 0
        by_category: Counter[str] = Counter()

        for t in self.repo.stream():
            if t.date[:7] != month:
                continue
            count += 1
            if t.type == "income":
                income += t.amount
            else:
                expense += t.amount
                by_category[t.category] += t.amount

        budget = self.budgets.get(month)
        usage = round(expense / budget * 100, 1) if budget else None
        return MonthlySummary(
            month=month,
            count=count,
            income=income,
            expense=expense,
            balance=income - expense,
            top_expenses=by_category.most_common(top),
            budget=budget,
            usage_percent=usage,
            over_budget=bool(budget and expense > budget),
        )