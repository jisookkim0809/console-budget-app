import calendar
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from budget_app.models import Transaction
from budget_app.repository import atomic_write
from budget_app.services import TransactionService
from budget_app.validators import parse_month


@dataclass
class RecurringRule:
    id: str
    day: int
    type: str
    category: str
    amount: int
    memo: str = ""
    tags: list[str] = field(default_factory=list)


@dataclass
class ApplyResult:
    created: list[Transaction]
    skipped: list[str]


def parse_day(text: str) -> int:
    if not text.isdigit() or not 1 <= int(text) <= 31:
        raise ValueError("일은 1부터 31 사이의 정수여야 합니다. 예: 25")
    return int(text)


class RecurringStore:
    def __init__(self, data_dir: str = "data") -> None:
        folder = Path(data_dir)
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "recurring.jsonl"
        self.path.touch(exist_ok=True)

    def load(self) -> list[RecurringRule]:
        with self.path.open("r", encoding="utf-8") as f:
            return [RecurringRule(**json.loads(line)) for line in f if line.strip()]

    def save(self, rules: list[RecurringRule]) -> None:
        atomic_write(
            self.path,
            (json.dumps(asdict(r), ensure_ascii=False) for r in rules),
        )

    def next_id(self) -> str:
        last = 0
        for rule in self.load():
            last = max(last, int(rule.id.split("-")[1]))
        return f"RC-{last + 1:06d}"


class RecurringService:
    def __init__(self, data_dir: str = "data") -> None:
        self.store = RecurringStore(data_dir)
        self.transactions = TransactionService(data_dir)

    def rules(self) -> list[RecurringRule]:
        return self.store.load()

    def add(
        self,
        day: int,
        type: str,
        category: str,
        amount: int,
        memo: str,
        tags: list[str],
    ) -> RecurringRule:
        if category not in self.transactions.categories.load():
            raise ValueError(f"등록되지 않은 카테고리입니다: {category}")
        rule = RecurringRule(
            id=self.store.next_id(),
            day=day,
            type=type,
            category=category,
            amount=amount,
            memo=memo,
            tags=tags,
        )
        self.store.save(self.store.load() + [rule])
        return rule

    def remove(self, rule_id: str) -> RecurringRule:
        rules = self.store.load()
        target = next((r for r in rules if r.id == rule_id), None)
        if target is None:
            raise ValueError(f"존재하지 않는 반복 규칙 id입니다: {rule_id}")
        self.store.save([r for r in rules if r.id != rule_id])
        return target

    def apply(self, month: str) -> ApplyResult:
        month = parse_month(month)
        applied = {
            tag
            for t in self.transactions.repo.stream()
            if t.date[:7] == month
            for tag in t.tags
            if tag.startswith("RC-")
        }
        year, mon = int(month[:4]), int(month[5:])
        last_day = calendar.monthrange(year, mon)[1]

        created: list[Transaction] = []
        skipped: list[str] = []
        for rule in self.store.load():
            if rule.id in applied:
                skipped.append(f"{rule.id}: 이미 {month}에 적용됨")
                continue
            date = f"{month}-{min(rule.day, last_day):02d}"
            try:
                t = self.transactions.add(
                    rule.type,
                    date,
                    rule.category,
                    rule.amount,
                    rule.memo,
                    rule.tags + [rule.id],
                )
            except ValueError as e:
                skipped.append(f"{rule.id}: {e}")
                continue
            created.append(t)
        return ApplyResult(created=created, skipped=skipped)