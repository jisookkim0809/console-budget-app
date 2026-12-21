import unicodedata

from budget_app.models import Transaction
from budget_app.services import MonthlySummary

HEADERS = ["ID", "날짜", "타입", "카테고리", "금액", "메모"]


def display_width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def pad(text: str, width: int, right: bool = False) -> str:
    gap = " " * max(0, width - display_width(text))
    return gap + text if right else text + gap


def format_table(rows: list[Transaction]) -> str:
    body = [[t.id, t.date, t.type, t.category, f"{t.amount:,}", t.memo] for t in rows]
    widths = [
        max(display_width(r[i]) for r in [HEADERS] + body)
        for i in range(len(HEADERS))
    ]

    def line(cells: list[str]) -> str:
        parts = [pad(c, widths[i], right=(i == 4)) for i, c in enumerate(cells)]
        return " | ".join(parts).rstrip()

    separator = "-+-".join("-" * w for w in widths)
    return "\n".join([line(HEADERS), separator] + [line(r) for r in body])


def usage_bar(percent: float, width: int = 20) -> str:
    filled = min(width, int(percent / 100 * width))
    return "█" * filled + "░" * (width - filled)


def format_summary(s: MonthlySummary) -> str:
    if s.count == 0:
        return f"[{s.month}] 데이터 없음"

    lines = [
        f"[{s.month} 요약] ({s.count}건)",
        f"총 수입: {s.income:,}원",
        f"총 지출: {s.expense:,}원",
        f"잔액: {s.balance:,}원",
    ]

    if s.budget is None:
        lines.append("예산: 미설정 (budget set으로 설정하세요)")
    else:
        percent = s.usage_percent or 0.0
        lines.append(f"예산: {s.budget:,}원 (사용률 {percent:.1f}%)")
        lines.append(f"[{usage_bar(percent)}]")
        if s.over_budget:
            lines.append(f"[경고] 예산을 {s.expense - s.budget:,}원 초과했습니다!")
        elif percent >= 80:
            lines.append("[주의] 예산의 80%를 넘었습니다.")

    lines.append("")
    if not s.top_expenses:
        lines.append("지출 내역 없음")
    else:
        lines.append(f"지출 TOP {len(s.top_expenses)}")
        width = max(display_width(name) for name, _ in s.top_expenses)
        for rank, (name, amount) in enumerate(s.top_expenses, 1):
            lines.append(f"{rank}) {pad(name, width)} {amount:,}원")

    return "\n".join(lines)