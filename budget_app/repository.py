import json
import os
import time
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from budget_app.models import Transaction


_held_locks: set[Path] = set()


@contextmanager
def file_lock(path: Path, timeout: float = 3.0) -> Iterator[None]:
    """같은 파일을 두 프로그램이 동시에 고치지 못하게 잠금 파일로 막는다."""
    key = path.resolve()
    if key in _held_locks:
        yield
        return

    lock_path = path.with_name(path.name + ".lock")
    deadline = time.monotonic() + timeout
    while True:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise ValueError(
                    f"다른 프로그램이 {path.name}을 사용 중입니다. "
                    f"잠시 후 다시 시도하세요. (계속되면 {lock_path.name} 파일을 삭제하세요)"
                )
            time.sleep(0.1)

    _held_locks.add(key)
    try:
        yield
    finally:
        _held_locks.discard(key)
        lock_path.unlink(missing_ok=True)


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

    def lock(self):
        return file_lock(self.path)

    def add(self, t: Transaction) -> None:
        line = json.dumps(asdict(t), ensure_ascii=False)
        with self.lock():
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")

    def stream(self) -> Iterator[Transaction]:
        with self.path.open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield Transaction(**json.loads(line))

    def rewrite(self, items: Iterable[Transaction]) -> None:
        with self.lock():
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
        with file_lock(self.path):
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
        with file_lock(self.path):
            budgets = self.load()
            budgets[month] = amount
            atomic_write(
                self.path,
                (
                    json.dumps({"month": m, "amount": a}, ensure_ascii=False)
                    for m, a in sorted(budgets.items())
                ),
            )