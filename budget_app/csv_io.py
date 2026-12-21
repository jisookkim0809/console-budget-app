import csv
from collections.abc import Iterable, Iterator
from pathlib import Path

from budget_app.models import Transaction

COLUMNS = ["date", "type", "category", "amount", "memo", "tags"]
REQUIRED = ["date", "type", "category", "amount"]


def write_csv(path: Path, rows: Iterable[Transaction]) -> int:
    count = 0
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        for t in rows:
            writer.writerow(
                [t.date, t.type, t.category, t.amount, t.memo, ",".join(t.tags)]
            )
            count += 1
    return count


def read_csv(path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"CSV에 필수 열이 없습니다: {', '.join(missing)}")
        for line_no, row in enumerate(reader, start=2):
            yield line_no, {k: (v or "") for k, v in row.items() if k}