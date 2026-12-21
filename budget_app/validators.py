from collections.abc import Callable
from datetime import datetime


def parse_date(text: str) -> str:
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        parsed = None
    if parsed is None or parsed.strftime("%Y-%m-%d") != text:
        raise ValueError("날짜 형식이 올바르지 않습니다 (YYYY-MM-DD). 예: 2024-01-15")
    return text


def parse_month(text: str) -> str:
    try:
        parsed = datetime.strptime(text, "%Y-%m")
    except ValueError:
        parsed = None
    if parsed is None or parsed.strftime("%Y-%m") != text:
        raise ValueError("월 형식이 올바르지 않습니다 (YYYY-MM). 예: 2026-12")
    return text


def parse_type(text: str) -> str:
    if text not in ("income", "expense"):
        raise ValueError("타입은 income 또는 expense 중 하나여야 합니다.")
    return text


def parse_amount(text: str) -> int:
    cleaned = text.replace(",", "")
    if not cleaned.isdigit() or int(cleaned) <= 0:
        raise ValueError("금액은 0보다 큰 정수여야 합니다. 예: 15000")
    return int(cleaned)


def parse_tags(text: str) -> list[str]:
    return [tag.strip() for tag in text.split(",") if tag.strip()]


def positive_int(label: str) -> Callable[[int], int]:
    def check(value: int) -> int:
        if value <= 0:
            raise ValueError(f"{label}은 1 이상의 정수여야 합니다.")
        return value

    return check